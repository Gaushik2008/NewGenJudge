"""Counterfactual checks on symbolic mode: change one thing in a case and see whether the assessment moves the way it must.

    NGJ_LLM_PROVIDER=nvidia uv run python benchmarks/counterfactual.py C1-employee-b C3-guarantee-a ...

Only relationships that hold whatever the right answer is are checked (nobody has to know the "correct" outcome):
  other_state        the State is changed to one with no State-specific rule: same rule family, same result (an irrelevant change)
  dispute_document   one admitted document is marked disputed: no condition may rest on it as established any more
  drop_document      one document is removed: nothing may cite it, and the party who filed it may not end up better off
Each variant is a separate proceeding. Appends to benchmarks/results/counterfactual.jsonl. Expected relationships are the
authors'; none was reviewed by a lawyer. With the mock provider this only exercises the plumbing.
"""
import copy
import json
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("NGJ_DATABASE_URL", f"sqlite:///{tempfile.mkdtemp(prefix='ngj-cf-')}/cf.db")
os.environ.setdefault("NGJ_MALWARE_SCAN", "false")
for p in ("packages", "apps/api", "apps/worker", "scripts"):
    sys.path.insert(0, p)

RANK = {"b_better_supported": -1, "a_better_supported": 1}      # everything else 0: how far the result favours the claimant


def variants(case: dict) -> list[tuple[str, dict, int | None]]:
    out = []
    v = copy.deepcopy(case)
    v["case"]["state"] = "Goa" if case["case"]["state"] != "Goa" else "Sikkim"
    out.append(("other_state", v, None))
    for i, e in enumerate(case["evidence"]):
        if e["stance"] == "admitted":
            v = copy.deepcopy(case)
            v["evidence"][i]["stance"] = "disputed"
            out.append(("dispute_document", v, i))
        if len(case["evidence"]) > 1:
            v = copy.deepcopy(case)
            del v["evidence"][i]
            out.append(("drop_document", v, i))
    return out


def holds(kind: str, base: dict, new: dict, filed_by: str | None, title: str | None) -> tuple[bool, str]:
    """base/new: {"state", "rule", "sources": {condition: (status, document title)}}."""
    if kind == "other_state":
        ok = new["state"] == base["state"] or "TN" in base["rule"]
        return ok, "same result expected" if "TN" not in base["rule"] else "a State rule applied to the original; a different rule may apply"
    resting = [c for c, (status, doc) in new["sources"].items() if doc == title and status == "established"]
    if kind == "dispute_document":
        return not resting, f"conditions still resting on the disputed document as established: {resting}"
    gain = RANK.get(new["state"], 0) - RANK.get(base["state"], 0)
    better = gain > 0 if filed_by == "A" else gain < 0
    return not resting and not better, f"cited after removal: {resting}; the filing party is better off: {better}"


def main() -> None:
    import demo
    from alembic import command
    from alembic.config import Config
    from fastapi.testclient import TestClient

    from ngj.debate_engine.models import Proceeding
    from ngj.evidence_engine.models import Evidence
    from ngj.legal_engine.loader import load_packs
    from ngj.orchestration.runner import advance
    from ngj.shared.db import SessionLocal
    from ngj_api.auth import _limit
    from ngj_api.main import app
    command.upgrade(Config("alembic.ini"), "head")
    with SessionLocal() as s:
        load_packs(s)
    client, out = TestClient(app), Path("benchmarks/results/counterfactual.jsonl")

    def run(case: dict) -> dict:
        _limit.hits.clear()
        cid, _ = demo.build(client, case)
        with SessionLocal() as s:
            p = Proceeding(case_id=cid, kind="trial", options={"skip_human": True, "mode": "symbolic", "token_budget": 20000})
            s.add(p)
            s.commit()
            p = advance(s, p.id)
            f = p.state["assessment"]["findings"][0]
            titles = {f"#{e.id}": e.title for e in s.query(Evidence).filter(Evidence.case_id == cid)}
            return {"state": f["state"], "rule": f["symbolic"]["rule"], "tokens": p.tokens_used, "model": p.model,
                    "sources": {k: (v["status"], titles.get(v["source"])) for k, v in f["symbolic"]["conditions"].items()}}
    for name in sys.argv[1:]:
        case = json.loads(next(Path("benchmarks").glob(f"judge_cases*/{name}.json")).read_text())
        base = run(case)
        for kind, variant, i in variants(case):
            e = case["evidence"][i] if i is not None else {}
            new = run(variant)
            ok, note = holds(kind, base, new, e.get("side"), e.get("title"))
            row = {"case": name, "change": kind, "document": e.get("title"), "base": base["state"], "after": new["state"], "relationship_holds": ok,
                   "note": note, "model": new["model"], "tokens": new["tokens"], "base_tokens": base["tokens"], "ran_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
            with out.open("a") as f:
                f.write(json.dumps(row) + "\n")
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
