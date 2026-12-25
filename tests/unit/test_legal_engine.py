import json
import shutil
from datetime import date

import pytest

from ngj.legal_engine import citations, registry
from ngj.legal_engine.loader import LEGAL_DATA, PackIntegrityError, load_packs, parse_plain_date
from ngj.legal_engine.models import Act
from ngj.legal_engine.search import search_provisions
from ngj.legal_engine.text import html_to_text


def test_corpus_matches_lock_file(session):
    lock = json.loads((LEGAL_DATA / "manifests/statutes.lock.json").read_text())["packs"]
    acts = {a.key: a for a in session.query(Act)}
    assert set(acts) == set(lock)
    for key, meta in lock.items():
        assert len(acts[key].provisions) == meta["provisions"]
        assert acts[key].source_url.startswith("https://indiacode.gov.in/handle/")


def test_tampered_pack_is_refused(session, tmp_path):
    shutil.copytree(LEGAL_DATA / "manifests", tmp_path / "manifests")
    (tmp_path / "statutes").mkdir()
    for f in (LEGAL_DATA / "statutes").glob("*.json"):
        shutil.copy(f, tmp_path / "statutes")
    target = tmp_path / "statutes/interest-act-1978.json"
    target.write_text(target.read_text().replace("interest", "INTEREST", 1))
    with pytest.raises(PackIntegrityError):
        load_packs(session, tmp_path)


@pytest.mark.parametrize("text,expected", [
    ("1872-09-01", date(1872, 9, 1)), ("01-03-1964", date(1964, 3, 1)), ("1-7-2024", date(2024, 7, 1)),
    ("24th July, 2020.-- S. 2 clauses (4)", None), ("1932-10-01 (except section 69) 1933-10-01", None),
    (None, None), ("31-02-2020", None),
])
def test_commencement_date_is_never_guessed(text, expected):
    assert parse_plain_date(text) == expected


def test_html_to_text_keeps_words_in_order():
    assert html_to_text("<p>When a <b>contract</b> has been broken,</p><br/>the party") == \
        "When a contract has been broken,\nthe party"


def test_real_statute_citations_verify(session):
    found = citations.verify(session, "Damages are claimed under Section 73 of the Indian Contract Act, 1872 "
                                      "and s. 74 of the Contract Act; see also Section 9 of the CPC.")
    assert [(c.act_key, c.number, c.status) for c in found] == [
        ("contract-act-1872", "73", "verified"), ("contract-act-1872", "74", "verified"), ("cpc-1908", "9", "verified")]
    assert all(c.source_url.startswith("https://indiacode.gov.in/") for c in found)


@pytest.mark.parametrize("text,status", [
    ("Section 999 of the Indian Contract Act, 1872", "unknown_provision"),
    ("Section 12 of the Digital Contracts Enforcement Act, 2021", "unknown_act"),
    ("Section 73 of the Indian Contract Act, 1999", "unknown_act"),  # real name, wrong year
])
def test_fabricated_statute_citations_are_caught(session, text, status):
    (c,) = citations.verify(session, text)
    assert c.status == status and c.provision_id is None


def test_case_citations_are_extracted_but_not_called_verified(session):
    found = citations.verify(session, "See (2015) 4 SCC 136 and AIR 1963 SC 1405 and 2031 INSC 99999.")
    assert [c.kind for c in found] == ["case"] * 3
    assert {c.status for c in found} == {"not_in_corpus"}


def test_search_finds_the_damages_section(session):
    hits = search_provisions(session, "compensation for loss or damage caused by breach of contract", k=5)
    assert ("contract-act-1872", "73") in [(h["act_key"], h["number"]) for h in hits]
    only_limitation = search_provisions(session, "period of limitation", ["limitation-act-1963"], k=5)
    assert only_limitation and {h["act_key"] for h in only_limitation} == {"limitation-act-1963"}


def test_act_status_by_date(session):
    acts = {a.key: a for a in session.query(Act)}
    assert registry.status_on(acts["bsa-2023"], date(2024, 6, 30))["status"] == "not_commenced"
    assert registry.status_on(acts["bsa-2023"], date(2024, 7, 1))["status"] == "in_force"
    staged = registry.status_on(acts["consumer-protection-act-2019"], date(2021, 1, 1))
    assert staged["status"] == "commencement_unverified" and staged["requires_review"]


def test_evidence_law_before_commencement_needs_review(session):
    before = registry.evidence_law_for(session, date(2023, 1, 1))
    assert before["requires_review"] and before["act_key"] is None
    after = registry.evidence_law_for(session, date(2025, 1, 1))
    assert after["act_key"] == "bsa-2023" and not after["requires_review"]


def test_legal_api(client):
    acts = client.get("/legal/acts").json()
    assert len(acts) == 20
    p = client.get("/legal/acts/contract-act-1872/provisions/73").json()
    assert p["text"].startswith("When a contract has been broken")
    assert client.get("/legal/acts/contract-act-1872/provisions/9999").status_code == 404
    assert client.get("/legal/acts/made-up-act/provisions").status_code == 404
    r = client.post("/legal/citations/verify", json={"text": "Section 74 of the Indian Contract Act, 1872"}).json()
    assert r[0]["status"] == "verified"
