"""Score the evidence-support checks on a labelled set.

    uv run python benchmarks/support/evaluate.py cases-test.jsonl    # problem kinds (and the class they imply)
    uv run python benchmarks/support/evaluate.py cases-v2.jsonl      # six support classes, labelled directly

cases.jsonl and cases-test.jsonl were both read while the rules were written: they are development
sets. cases-v2.jsonl was written before the rules were last changed and was not used to change them;
its labels are by the same author as the rules and have not been reviewed by anyone else.

False acceptance (a claim that is not supported, passed as directly supported) is reported apart
from false rejection, because accepting unsupported evidence is the costlier mistake."""
import json
import sys
from pathlib import Path

sys.path.insert(0, "packages")
from ngj.debate_engine import support

HERE = Path(__file__).parent


def run(name: str) -> dict:
    docs = json.loads((HERE / "documents.json").read_text())["documents"]
    for extra in sorted(HERE.glob("documents-v*.json")):     # the separate annotators' documents
        docs |= json.loads(extra.read_text())["documents"]
    rows = [json.loads(line) for line in (HERE / name).read_text().splitlines()]
    kinds = sorted({k for r in rows for k in r.get("expect", [])} | {"citation_does_not_address_claim"})
    got = []
    for r in rows:
        opposing = {2: {"text": docs[r["opposing"]], "stance": "admitted"}} if r["opposing"] else None
        res = support.assess(r["claim"], "", {1: {"text": docs[r["cited"]], "stance": r["stance"]}}, opposing)
        got.append((r, set(res["kinds"])))
        r["got_class"] = res["classification"]
        r["supported"] = r["class"] == "directly_supported" if "class" in r else not r["expect"]
    if "expect" not in rows[0]:
        return by_class(name, rows)
    per = {}
    for k in kinds:
        tp = sum(k in r["expect"] and k in g for r, g in got)
        fp = sum(k not in r["expect"] and k in g for r, g in got)
        fn = sum(k in r["expect"] and k not in g for r, g in got)
        per[k] = {"tp": tp, "fp": fp, "fn": fn, "precision": round(tp / (tp + fp), 3) if tp + fp else None,
                  "recall": round(tp / (tp + fn), 3) if tp + fn else None}
    clean = [(r, g) for r, g in got if not r["expect"]]
    flagged = [(r, g) for r, g in got if r["expect"]]
    return by_class(name, rows) | {"dataset": name, "items": len(rows), "exact_match": sum(set(r["expect"]) == g for r, g in got),
            "exact_match_share": round(sum(set(r["expect"]) == g for r, g in got) / len(rows), 3),
            "problem_detected_share": round(sum(bool(g) for _, g in flagged) / len(flagged), 3) if flagged else None,
            "clean_claims": len(clean), "clean_claims_wrongly_flagged": sum(bool(g) for _, g in clean), "per_kind": per,
            "failures": [{"id": r["id"], "claim": r["claim"], "expected": r["expect"], "got": sorted(g)} for r, g in got if set(r["expect"]) != g]}


def by_class(name: str, rows: list[dict]) -> dict:
    good = "directly_supported"
    unsupported = [r for r in rows if not r["supported"]]
    supported = [r for r in rows if r["supported"]]
    out = {"dataset": name, "items": len(rows),
           "false_acceptance": f"{sum(r['got_class'] == good for r in unsupported)} of {len(unsupported)} unsupported claims passed as directly supported",
           "false_rejection": f"{sum(r['got_class'] != good for r in supported)} of {len(supported)} supported claims not passed",
           "class_failures": []}
    if "class" in rows[0]:   # sets labelled with one of the six classes
        out |= {"class_correct": sum(r["class"] == r["got_class"] for r in rows),
                "class_accuracy": round(sum(r["class"] == r["got_class"] for r in rows) / len(rows), 3),
                "class_failures": [{"id": r["id"], "type": r.get("type"), "claim": r["claim"], "expected": r["class"], "got": r["got_class"]}
                                   for r in rows if r["class"] != r["got_class"]]}
    return out


if __name__ == "__main__":
    out = run(sys.argv[1] if len(sys.argv) > 1 else "cases-test.jsonl")
    print(json.dumps({k: v for k, v in out.items() if k not in ("failures", "class_failures")}, indent=1))
    for f in out["class_failures"]:
        print("CLASS", f["id"], f["type"], f["expected"], "->", f["got"], "|", f["claim"][:90])
    for f in out.get("failures", []):
        print("FAIL", f["id"], f["expected"], "->", f["got"], "|", f["claim"][:90])
