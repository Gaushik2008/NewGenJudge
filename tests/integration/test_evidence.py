import hashlib
import io

import pytest

from ngj.evidence_engine import files, graph
from ngj.shared.config import get_settings

INVOICE = (b"INVOICE No. 17\nDate: 01/03/2026\nWebsite build - final milestone\nAmount due: Rs. 30,000.00\n"
           b"Payment due by 15 March 2026. Advance of INR 20,000 received on 2026-01-10.\n")


def up(client, case_id, headers, data=INVOICE, name="invoice.txt", **form):
    form = {"title": "Final invoice", "kind": "invoice", **form}
    return client.post(f"/cases/{case_id}/evidence", headers=headers, data=form,
                       files={"file": (name, io.BytesIO(data), "application/octet-stream")})


def test_upload_hashes_extracts_and_logs_custody(client, two_party_case):
    case_id, a, b = two_party_case
    r = up(client, case_id, a)
    assert r.status_code == 201, r.text
    e = r.json()
    assert e["sha256"] == hashlib.sha256(INVOICE).hexdigest() and e["media_type"] == "text/plain"
    assert "does not show that its contents are true" in e["integrity_note"]
    full = client.get(f"/cases/{case_id}/evidence/{e['id']}", headers=b).json()
    assert full["amounts"] == ["30000.00", "20000"]
    assert [d["date"] for d in full["dates"]] == ["2026-03-01", "2026-03-15", "2026-01-10"]
    assert client.get(f"/cases/{case_id}/evidence/{e['id']}/file", headers=b).content == INVOICE
    events = [x["type"] for x in client.get(f"/cases/{case_id}/audit", headers=a).json()]
    assert "evidence.uploaded" in events and "evidence.downloaded" in events


def test_chronology_is_ordered_and_sourced(client, two_party_case):
    case_id, a, _ = two_party_case
    eid = up(client, case_id, a).json()["id"]
    rows = client.get(f"/cases/{case_id}/chronology", headers=a).json()
    assert [r["date"] for r in rows] == ["2026-01-10", "2026-03-01", "2026-03-15"]
    assert all(r["evidence_id"] == eid and r["snippet"] for r in rows)


def test_undisclosed_evidence_is_invisible_to_the_other_side(client, two_party_case):
    case_id, a, b = two_party_case
    eid = up(client, case_id, a, disclosed="false").json()["id"]
    assert client.get(f"/cases/{case_id}/evidence", headers=b).json() == []
    assert client.get(f"/cases/{case_id}/evidence/{eid}", headers=b).status_code == 404
    assert client.get(f"/cases/{case_id}/evidence/{eid}/file", headers=b).status_code == 404
    assert client.get(f"/cases/{case_id}/chronology", headers=b).json() == []
    assert all(n["ref"] != f"evidence:{eid}" for n in client.get(f"/cases/{case_id}/graph", headers=b).json()["nodes"])
    assert client.post(f"/cases/{case_id}/evidence/{eid}/disclose", headers=b).status_code == 404
    assert client.post(f"/cases/{case_id}/evidence/{eid}/disclose", headers=a).status_code == 200
    assert client.get(f"/cases/{case_id}/evidence/{eid}", headers=b).status_code == 200


def test_outsider_and_other_case_cannot_reach_evidence(client, two_party_case, signup):
    case_id, a, _ = two_party_case
    eid = up(client, case_id, a).json()["id"]
    mallory = signup("mallory")
    from tests.conftest import FREELANCE
    other = client.post("/cases", json=FREELANCE, headers=mallory).json()["id"]
    for path in (f"/cases/{case_id}/evidence/{eid}", f"/cases/{case_id}/evidence/{eid}/file",
                 f"/cases/{other}/evidence/{eid}", f"/cases/{other}/evidence/{eid}/file"):
        assert client.get(path, headers=mallory).status_code == 404, path


@pytest.mark.parametrize("data,name", [
    (b"MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00\xff\xff", "invoice.pdf"),       # Windows executable
    (b"PK\x03\x04\x14\x00\x00\x00\x08\x00", "contract.docx"),                     # zip container
    (b"\x7fELF\x02\x01\x01\x00\x00\x00", "photo.png"),                           # ELF binary
])
def test_disallowed_file_types_are_rejected_whatever_they_are_called(client, two_party_case, data, name):
    case_id, a, _ = two_party_case
    assert up(client, case_id, a, data=data, name=name).status_code == 415


def test_size_limit_and_empty_file(client, two_party_case, monkeypatch):
    case_id, a, _ = two_party_case
    monkeypatch.setattr(files, "MAX_BYTES", 100)
    assert up(client, case_id, a, data=b"x" * 101).status_code == 413
    assert up(client, case_id, a, data=b"").status_code == 422


def test_path_traversal_filename_is_neutralised(client, two_party_case):
    case_id, a, _ = two_party_case
    e = up(client, case_id, a, name="../../../../etc/passwd").json()
    assert e["filename"] == "passwd"
    stored = files.stored_path(case_id, e["sha256"])
    assert stored.exists() and str(stored.resolve()).startswith(str((
        __import__("pathlib").Path(get_settings().storage_dir) / case_id).resolve()))
    with pytest.raises(ValueError):
        files.stored_path("../" + case_id, e["sha256"])


def test_tampered_stored_file_is_detected_on_download(client, two_party_case):
    case_id, a, _ = two_party_case
    e = up(client, case_id, a).json()
    files.stored_path(case_id, e["sha256"]).write_bytes(INVOICE.replace(b"30,000", b"80,000"))
    assert client.get(f"/cases/{case_id}/evidence/{e['id']}/file", headers=a).status_code == 409
    assert "evidence.integrity_failure" in [x["type"] for x in client.get(f"/cases/{case_id}/audit", headers=a).json()]


def test_duplicates_and_versions(client, two_party_case):
    case_id, a, b = two_party_case
    first = up(client, case_id, a).json()
    again = up(client, case_id, a, title="Same file again").json()
    assert again["duplicate_of"] == first["id"]
    v2 = up(client, case_id, a, data=INVOICE + b"Corrected.\n", version_of=str(first["id"])).json()
    assert v2["version_of"] == first["id"] and v2["sha256"] != first["sha256"]
    assert up(client, case_id, b, data=b"B tries to replace A's file", version_of=str(first["id"])).status_code == 403


def test_only_the_opposing_side_can_admit_or_dispute(client, two_party_case):
    case_id, a, b = two_party_case
    eid = up(client, case_id, a).json()["id"]
    assert client.post(f"/cases/{case_id}/evidence/{eid}/stance", json={"stance": "admitted"}, headers=a).status_code == 403
    r = client.post(f"/cases/{case_id}/evidence/{eid}/stance", json={"stance": "disputed", "note": "Never received"},
                    headers=b)
    assert r.json()["other_side_stance"] == "disputed"


def test_graph_rejects_unknown_types_and_cross_case_edges(session, client, two_party_case, signup):
    from tests.conftest import FREELANCE
    case_id = two_party_case[0]
    other = client.post("/cases", json=FREELANCE, headers=signup("z")).json()["id"]
    with pytest.raises(graph.GraphError):
        graph.node(session, case_id, "vibe", "x", "x")
    n1 = graph.node(session, case_id, "fact", "f1", "Invoice was sent")
    n2 = graph.node(session, case_id, "claim", "c1", "Rs 30,000 is due")
    with pytest.raises(graph.GraphError):
        graph.edge(session, n1, "proves beyond doubt", n2)
    assert graph.edge(session, n1, "supports", n2).id == graph.edge(session, n1, "supports", n2).id
    with pytest.raises(graph.GraphError):
        graph.edge(session, n1, "supports", graph.node(session, other, "claim", "c1", "x"))
    session.rollback()


def test_pdf_text_and_scan_indicator(client, two_party_case):
    from pypdf import PdfWriter
    buf = io.BytesIO()
    w = PdfWriter()
    w.add_blank_page(width=200, height=200)
    w.write(buf)
    case_id, a, _ = two_party_case
    e = up(client, case_id, a, data=buf.getvalue(), name="scan.pdf").json()
    assert e["media_type"] == "application/pdf"
    assert any("No text layer" in i for i in e["indicators"])


def test_deleting_a_case_removes_its_files(client, two_party_case):
    case_id, a, b = two_party_case
    e = up(client, case_id, a).json()
    stored = files.stored_path(case_id, e["sha256"])
    assert stored.exists()
    client.delete(f"/cases/{case_id}", headers=a)
    assert stored.exists()  # one party alone cannot delete
    assert client.delete(f"/cases/{case_id}", headers=b).json() == {"deleted": True}
    assert not stored.exists() and not stored.parent.exists()
