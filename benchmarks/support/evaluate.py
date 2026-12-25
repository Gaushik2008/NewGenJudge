"""Score the evidence-support checks on a labelled set.  uv run python benchmarks/support/evaluate.py cases-test.jsonl"""
import json
import sys
from pathlib import Path

sys.path.insert(0, "packages")
from ngj.debate_engine import support

HERE = Path(__file__).parent


def run(name: str) -> dict:
    docs = json.loads((HERE / "documents.json").read_text())["documents"]
    rows = [json.loads(line) for line in (HERE / name).read_text().splitlines()]
    kinds = sorted({k for r in rows for k in r["expect"]} | {"citation_does_not_address_claim"})
    got = []
    for r in rows:
        opposing = {2: {"text": docs[r["opposing"]], "stance": "admitted"}} if r["opposing"] else None
        res = support.assess(r["claim"], "", {1: {"text": docs[r["cited"]], "stance": r["stance"]}}, opposing)
        got.append((r, set(res["kinds"])))
    per = {}
    for k in kinds:
        tp = sum(k in r["expect"] and k in g for r, g in got)
        fp = sum(k not in r["expect"] and k in g for r, g in got)
        fn = sum(k in r["expect"] and k not in g for r, g in got)
        per[k] = {"tp": tp, "fp": fp, "fn": fn, "precision": round(tp / (tp + fp), 3) if tp + fp else None,
                  "recall": round(tp / (tp + fn), 3) if tp + fn else None}
    clean = [(r, g) for r, g in got if not r["expect"]]
    flagged = [(r, g) for r, g in got if r["expect"]]
    return {"dataset": name, "items": len(rows), "exact_match": sum(set(r["expect"]) == g for r, g in got),
            "exact_match_share": round(sum(set(r["expect"]) == g for r, g in got) / len(rows), 3),
            "problem_detected_share": round(sum(bool(g) for _, g in flagged) / len(flagged), 3) if flagged else None,
            "clean_claims": len(clean), "clean_claims_wrongly_flagged": sum(bool(g) for _, g in clean), "per_kind": per,
            "failures": [{"id": r["id"], "claim": r["claim"], "expected": r["expect"], "got": sorted(g)} for r, g in got if set(r["expect"]) != g]}


if __name__ == "__main__":
    out = run(sys.argv[1] if len(sys.argv) > 1 else "cases-test.jsonl")
    print(json.dumps({k: v for k, v in out.items() if k != "failures"}, indent=1))
    for f in out["failures"]:
        print("FAIL", f["id"], f["expected"], "->", f["got"], "|", f["claim"][:90])
