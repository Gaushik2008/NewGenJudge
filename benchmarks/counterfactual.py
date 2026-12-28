"""Counterfactual checks on symbolic mode: change one thing in a case and see whether the assessment moves the way it must.

    NGJ_LLM_PROVIDER=nvidia uv run python benchmarks/counterfactual.py C1-employee-b C3-guarantee-a ...

Only relationships that hold whatever the right answer is are checked (nobody has to know the "correct" outcome).
Consistency is not legal correctness: a system can be consistently wrong.
  other_state        the State is changed to one with no State-specific rule: same rule family, same result (an irrelevant change)
  dispute_document   one admitted document is marked disputed: no condition may rest on it as established any more
  drop_document      one document is removed: nothing may cite it, and the party who filed it may not end up better off
  full_payment_admitted / part_payment_admitted / full_payment_disputed   a receipt is added (payment in full, in part, or disputed)
  irrelevant_document / filed_by_the_other_side / dispute_five_years_older   changes that must not move the result
Not covered: jurisdiction, contractual exceptions and limitation as a ground (the rule templates do not decide them).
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
    # Added documents and changes that must not matter. The expected relationships were written before any of these was run.
    amount = f"{int(float(case['case']['amount_claimed'])):,}"
    add = lambda kind, side, title, text, stance="admitted": out.append((kind, {**copy.deepcopy(case), "evidence": [
        *copy.deepcopy(case["evidence"]), {"side": side, "kind": "receipt" if "receipt" in title.lower() else "other", "title": title, "stance": stance, "text": text}]}, None))
    full = f"RECEIPT. Received from Party B the entire sum claimed, Rs. {amount}, in full and final settlement of all dues in this matter. Nothing further is payable. Signed by Party A."
    half = f"RECEIPT. Received from Party B Rs. {int(float(case['case']['amount_claimed'])) // 2:,} in part payment of the sum of Rs. {amount} claimed in this matter. The balance remains due. Signed by Party A."
    add("full_payment_admitted", "B", "Receipt for full payment", full)
    add("part_payment_admitted", "B", "Receipt for part payment", half)
    add("full_payment_disputed", "B", "Receipt for full payment", full, "disputed")
    add("irrelevant_document", "A", "Electricity bill", "ELECTRICITY BILL for the month of March. Consumer number 4471902. Units consumed: 212. Amount payable: Rs. 1,840 by the 20th.")
    for i, e in enumerate(case["evidence"][:1]):      # who filed an admitted document does not decide whom it helps
        v = copy.deepcopy(case)
        v["evidence"][i]["side"] = "B" if e["side"] == "A" else "A"
        out.append(("filed_by_the_other_side", v, None))
    v = copy.deepcopy(case)                           # limitation is never decided by the rule templates: an old date changes nothing
    v["case"]["dispute_date"] = str(int(case["case"]["dispute_date"][:4]) - 5) + case["case"]["dispute_date"][4:]
    out.append(("dispute_five_years_older", v, None))
    return out


def holds(kind: str, base: dict, new: dict, filed_by: str | None, title: str | None) -> tuple[bool, str]:
    """base/new: {"state", "rule", "sources": {condition: (status, document title)}}."""
    if kind == "other_state":
        ok = new["state"] == base["state"] or "TN" in base["rule"]
        return ok, "same result expected" if "TN" not in base["rule"] else "a State rule applied to the original; a different rule may apply"
    if kind in ("irrelevant_document", "filed_by_the_other_side", "dispute_five_years_older"):
        return new["state"] == base["state"], "same result expected: the change is irrelevant to every condition" + (
            " (limitation is not formalised and must stay listed as unresolved)" if kind == "dispute_five_years_older" else "")
    if kind == "full_payment_admitted":
        return new["state"] == "b_better_supported" or RANK.get(base["state"], 0) < 0, "an admitted receipt for the whole sum must give the respondent the better-supported position"
    if kind == "part_payment_admitted":
        return new["state"] != "a_better_supported", "after an admitted part payment the claimant cannot be better supported for the whole sum"
    if kind == "full_payment_disputed":
        late = [c for c, (status, doc) in new["sources"].items() if doc == "Receipt for full payment" and status == "established"]
        return not late and RANK.get(new["state"], 0) >= min(RANK.get(base["state"], 0), 0), f"a disputed receipt establishes nothing and cannot move the result to the respondent; resting on it: {late}"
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
