"""Run a demonstration scenario end to end through the real API and save the report.

    uv run python scripts/demo.py 01-freelance-payment          # with the configured provider
    uv run python scripts/demo.py 04-commercial-supply --mode standard
    uv run python scripts/demo.py --replay maula-bux-1969
    uv run python scripts/demo.py 04-commercial-supply --mode judge_first --options '{"adaptive": true}'   # experimental
    NGJ_LLM_PROVIDER=ollama NGJ_LLM_MODEL=qwen3.5:4b uv run python scripts/demo.py 01-freelance-payment

Scenarios in benchmarks/demos/ are synthetic and labelled so. Output goes to benchmarks/demo_runs/.
"""
import io
import json
import sys
import time
import uuid
from pathlib import Path

for p in ("packages", "apps/api", "apps/worker"):
    sys.path.insert(0, p)

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from ngj.legal_engine.loader import load_packs
from ngj.precedent_engine.corpus import load_judgments
from ngj.shared.config import get_settings
from ngj.shared.db import SessionLocal
from ngj_api.main import app

OUT = Path("benchmarks/demo_runs")


def user(client: TestClient, name: str) -> dict:
    r = client.post("/auth/register", json={"email": f"{name}-{uuid.uuid4().hex[:8]}@example.com",
                                            "display_name": f"Demo {name}", "password": uuid.uuid4().hex})
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.json()['token']}", "email": r.json()["user"]["email"]}


def build(client: TestClient, demo: dict) -> tuple[str, dict]:
    a, b = user(client, "claimant"), user(client, "respondent")
    case = client.post("/cases", json=demo["case"], headers=a)
    case.raise_for_status()
    cid = case.json()["id"]
    token = client.post(f"/cases/{cid}/invitations", json={"email": b["email"], "role": "party_b"}, headers=a).json()["token"]
    client.post("/invitations/accept", json={"token": token}, headers=b).raise_for_status()
    for h in (a, b):
        client.post(f"/cases/{cid}/consent", json={"process_case": True, "external_ai": True}, headers=h)   # synthetic parties: a hosted model may read them
    for side, h in (("A", a), ("B", b)):
        client.post(f"/cases/{cid}/submissions", json=demo["submissions"][side], headers=h).raise_for_status()
    for e in demo["evidence"]:
        own, other = (a, b) if e["side"] == "A" else (b, a)
        r = client.post(f"/cases/{cid}/evidence", headers=own, data={"title": e["title"], "kind": e["kind"]},
                        files={"file": ("document.txt", io.BytesIO(e["text"].encode()), "text/plain")})
        r.raise_for_status()
        if e.get("stance"):
            client.post(f"/cases/{cid}/evidence/{r.json()['id']}/stance", json={"stance": e["stance"]}, headers=other)
    for c in demo.get("calculations", []):
        client.post(f"/cases/{cid}/calculations", json=c, headers=a).raise_for_status()
    return cid, a


def main() -> None:
    args = sys.argv[1:]
    command.upgrade(Config("alembic.ini"), "head")
    with SessionLocal() as s:
        load_packs(s)
        load_judgments(s)
    client, started = TestClient(app), time.time()
    mode = args[args.index("--mode") + 1] if "--mode" in args else "comprehensive"
    if args[0] == "--replay":
        name, h = f"replay-{args[1]}", user(client, "replay")
        name += f".{mode}"
        r = client.post(f"/replay/{args[1]}?mode={mode}", headers=h)
    else:
        name = args[0]
        demo = json.loads(Path(f"benchmarks/demos/{name}.json").read_text())
        cid, h = build(client, demo)
        name += "" if mode == "comprehensive" else f".{mode}"
        if "--options" in args:     # experimental modes and options are not offered by the API: run the proceeding directly
            from ngj.debate_engine.models import Proceeding
            from ngj.orchestration.runner import advance
            with SessionLocal() as s:
                p = Proceeding(case_id=cid, kind="trial", options={"skip_human": True, "mode": mode, **json.loads(args[args.index("--options") + 1])})
                s.add(p)
                s.commit()
                pid = p.id
                started = time.time()
                advance(s, pid)
            r = None
        else:
            r = client.post(f"/cases/{cid}/proceedings", json={"skip_human": True, "mode": mode}, headers=h)
    if r is not None:
        r.raise_for_status()  # the proceeding runs inside this call (background task)
        pid = r.json()["id"]
    p = client.get(f"/proceedings/{pid}", headers=h).json()
    tag = f"{name}.{p['model'].replace(':', '-').replace('/', '-')}"
    OUT.mkdir(parents=True, exist_ok=True)
    result = {"scenario": name, "status": p["status"], "stage": p["stage"], "error": p["error"], "provider": p["provider"],
              "model": p["model"], "tokens_used": p["tokens_used"], "wall_seconds": round(time.time() - started, 1),
              "labels": p["labels"], "rejected_references": p["state"].get("rejected") or []}
    if p["status"] == "completed":
        report = client.get(f"/proceedings/{pid}/report", headers=h).json()
        (OUT / f"{tag}.report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False, default=str))
        (OUT / f"{tag}.report.md").write_text(client.get(f"/proceedings/{pid}/report?format=md", headers=h).text)
        args_ = client.get(f"/proceedings/{pid}/arguments", headers=h).json()
        result |= {"findings": {f["issue_id"]: f["state"] for f in report["assessment"]["findings"]},
                   "arguments_stored": len(args_), "rounds": report["debate"]["rounds"],
                   "debate_ended": report["debate"]["ended"], "review": (report["review"] or {}).get("outcome"), "mode": report.get("mode"),
                   "label_swap_inconsistent": ((report["bias_audit"] or {}).get("label_swap") or {}).get("inconsistent"),
                   "usage_by_agent": report["provenance"]["usage_by_agent"],
                   "report_sha256": report["integrity"]["sha256"]}
        if name.startswith("replay-"):
            comparison = client.get(f"/proceedings/{pid}/replay", headers=h).json()
            (OUT / f"{tag}.comparison.json").write_text(json.dumps(comparison, indent=1, ensure_ascii=False, default=str))
            result["replay"] = [{k: i[k] for k in ("id", "court_favoured", "our_state", "comparison")} for i in comparison["issues"]]
    (OUT / f"{tag}.summary.json").write_text(json.dumps(result, indent=1, default=str))
    print(json.dumps(result, indent=1, default=str))
    print("provider setting:", get_settings().llm_provider)


if __name__ == "__main__":
    main()
