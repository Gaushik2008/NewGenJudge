"""Agreement between the first labels of the evidence sets and a second, independent annotator.

    uv run python benchmarks/support/agreement.py

The second annotator was a language model that saw only the claims and documents, never the first labels or the
verifier (labels2-v8.jsonl, labels2-v9.jsonl). Neither annotator is a lawyer. Reports raw agreement and Cohen's kappa,
then the stored hybrid verifier answers (benchmarks/results/support_models.jsonl, last run on each set) scored against
each annotator and on the claims where the two agree. No model is called. Writes benchmarks/results/annotator_agreement.json.
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
GOOD = "directly_supported"


def main() -> None:
    runs = [json.loads(x) for x in Path("benchmarks/results/support_models.jsonl").read_text().splitlines()]
    out = []
    for v in ("v8", "v9"):
        first = {r["id"]: r["class"] for r in map(json.loads, (HERE / f"cases-{v}.jsonl").read_text().splitlines())}
        second = {r["id"]: r["class"] for r in map(json.loads, (HERE / f"labels2-{v}.jsonl").read_text().splitlines())}
        n = len(first)
        same = [i for i in first if first[i] == second[i]]
        pa, pb = Counter(first.values()), Counter(second.values())
        chance = sum(pa[k] * pb[k] for k in pa) / n ** 2
        run = next(r for r in reversed(runs) if r["dataset"] == f"cases-{v}.jsonl")
        got = {a["id"]: a["hybrid"] for a in (json.loads(run["answers"]) if isinstance(run["answers"], str) else run["answers"])}
        acc = lambda lab, ids, got=got: f"{sum(got[i] == lab[i] for i in ids)} of {len(ids)}"
        out.append({"dataset": f"cases-{v}.jsonl", "items": n, "labels_agree": len(same), "cohens_kappa": round((len(same) / n - chance) / (1 - chance), 3),
                    "accept_or_not_agree": sum((first[i] == GOOD) == (second[i] == GOOD) for i in first),
                    "disagreements": dict(Counter(f"{first[i]} / {second[i]}" for i in first if first[i] != second[i])),
                    "verifier_run": run["ran_at"], "hybrid_vs_first_labels": acc(first, list(first)), "hybrid_vs_second_labels": acc(second, list(first)),
                    "hybrid_on_claims_both_annotators_agree": acc(first, same),
                    "unsupported_accepted_where_both_say_unsupported": f"{sum(got[i] == GOOD for i in same if first[i] != GOOD)} of {sum(first[i] != GOOD for i in same)}",
                    "supported_not_passed_where_both_say_supported": f"{sum(got[i] != GOOD for i in same if first[i] == GOOD)} of {sum(first[i] == GOOD for i in same)}"})
    Path("benchmarks/results/annotator_agreement.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
