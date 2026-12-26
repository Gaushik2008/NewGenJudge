"""Evidence support three ways on one labelled set: rules only, model only, and the hybrid the product uses.

    NGJ_LLM_PROVIDER=nvidia uv run python benchmarks/support/model_check.py cases-v7.jsonl [limit]

  rules    support.assess (no model)
  model    the first model reading alone (NGJ_LLM_MODEL_FAST), whatever passage it gives
  hybrid   debate_engine.verify: exact checks are hard constraints, the reading must quote a passage that is in the
           document, a second reading (NGJ_LLM_MODEL) settles a conflict or the claim goes to review
Appends one row to benchmarks/results/support_models.jsonl. The claims are synthetic; nothing private is sent.
"""
import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, "packages")
from ngj.agents.provider import LLMError, get_provider
from ngj.debate_engine import verify as V

HERE = Path(__file__).parent
GOOD = V.GOOD


def main() -> None:
    name = sys.argv[1]
    rows = [json.loads(line) for line in (HERE / name).read_text().splitlines()][: int(sys.argv[2]) if len(sys.argv) > 2 else None]
    docs = json.loads((HERE / "documents.json").read_text())["documents"]
    for extra in sorted(HERE.glob("documents-v*.json")):
        docs |= json.loads(extra.read_text())["documents"]
    llm, got, stats, started = get_provider(), [], Counter(), time.time()

    def read(user: str, second: bool):
        try:
            out, usage = llm.complete(agent="EvidenceReviewer" if second else "EvidenceVerifier", system=V.SECOND if second else V.SYSTEM, user=user,
                                      schema=V.Reading, max_tokens=400, tier="main" if second else "fast")
        except LLMError:
            stats["calls_failed"] += 1
            return None
        stats["calls"] += 1
        stats["tokens"] += usage.total
        stats["schema_repairs"] += usage.repairs
        stats["second_readings"] += second
        return out
    for r in rows:
        cited = {1: {"text": docs[r["cited"]], "stance": r["stance"]}}
        opposing = {2: {"text": docs[r["opposing"]], "stance": "admitted"}} if r["opposing"] else None
        first = read(V.prompt(r["claim"], cited, opposing), False)      # asked for every claim, so "model" covers the whole set
        replay = iter([first])
        res = V.verify(r["claim"], "", cited, opposing, lambda user, second, replay=replay: read(user, True) if second else next(replay))
        got.append({"id": r["id"], "type": r.get("type", ""), "label": r["class"], "rules": res["rules_classification"],
                    "model": first.classification if first else V.REVIEW, "hybrid": res["classification"], "method": res["method"]})
        print(r["id"], r["class"], "| rules", got[-1]["rules"], "| model", got[-1]["model"], "| hybrid", got[-1]["hybrid"], flush=True)

    def score(col: str) -> dict:
        bad, ok = [g for g in got if g["label"] != GOOD], [g for g in got if g["label"] == GOOD]
        def of(pred):
            sel = [g for g in got if pred(g)]
            return f"{sum(g[col] == g['label'] for g in sel)} of {len(sel)}"
        return {"class_correct": sum(g[col] == g["label"] for g in got), "unsupported_accepted": f"{sum(g[col] == GOOD for g in bad)} of {len(bad)}",
                "supported_not_passed": f"{sum(g[col] != GOOD for g in ok)} of {len(ok)}",
                "paraphrase_recognised": of(lambda g: g["type"] in ("supported_paraphrase", "supported_derived", "supported_condition_kept", "supported_negative")),
                "contradiction_detected": of(lambda g: g["label"] == "contradicted"),
                "party_attribution": of(lambda g: g["type"] in ("party_attribution", "multi_party")),
                "abstention_when_disputed": of(lambda g: g["label"] == V.REVIEW)}
    row = {"dataset": name, "items": len(got), "provider": llm.name, "first_model": llm.fast_model, "second_model": llm.model,
           "reasoning_effort": llm.reasoning_effort, "second_reader_reasons": "EvidenceReviewer" in llm.deep_agents, **stats, "seconds": round(time.time() - started, 1),
           "ran_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           **{col: score(col) for col in ("rules", "model", "hybrid")}, "answers": got}
    with Path("benchmarks/results/support_models.jsonl").open("a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps({k: v for k, v in row.items() if k != "answers"}, indent=1))


if __name__ == "__main__":
    main()
