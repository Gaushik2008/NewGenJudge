"""Why does retrieval miss? Every missed label of a query set is put in one class, and one remedy is tried. No model is called.

    uv run python benchmarks/retrieval/failure_analysis.py dev|frozen

Classes for a relevant provision or judgment that is not in the first ten:
  not_in_corpus          the label names something the corpus does not hold (coverage)
  after_the_query_date   the labelled judgment was decided on or after the query case (temporal filter; a label problem)
  ranked_11_to_50        retrieved, ranked too low (ranking)
  cited_in_query_missed  the query itself names the section or the case, and it still was not in the first ten (exact lookup or indexing)
  no_shared_terms        fewer than three distinctive words of the provision's title, or of the judgment's title, occur in the query (terminology or query formulation)
  not_retrieved_other    retrieved beyond 50 or not at all although words are shared
Remedy tried: multi-query retrieval. The query is cut into three parts, each is searched, and the lists are fused by
reciprocal rank with the whole-query list. Jurisdiction filtering is not a cause here: neither task filters by State.
Writes benchmarks/results/retrieval_failures.json (one entry per dataset).
"""
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, "packages")
sys.path.insert(0, "benchmarks/retrieval")
from evaluate import K, mean, metrics
from sqlalchemy import select

from ngj import models  # noqa: F401
from ngj.legal_engine.models import Act, Provision
from ngj.legal_engine.search import search_provisions, tokens
from ngj.precedent_engine.corpus import search_judgments
from ngj.precedent_engine.models import Judgment
from ngj.shared.db import SessionLocal


def fuse(lists: list[list[str]]) -> list[str]:
    score = Counter()
    for ranked in lists:
        for n, x in enumerate(ranked):
            score[x] += 1 / (60 + n)
    return [x for x, _ in score.most_common()]


def parts(q: str) -> list[str]:
    w = q.split()
    n = max(1, len(w) // 3)
    return [" ".join(w[i:i + n]) for i in range(0, len(w), n)][:3]


def main() -> None:
    name = sys.argv[1]
    queries = [json.loads(x) for x in Path(f"benchmarks/retrieval/queries-{name}.jsonl").read_text().splitlines()]
    s = SessionLocal()
    acts = [k for k in s.scalars(select(Act.key)) if k != "constitution-of-india"]
    prov = {f"{k}:{n}": t or "" for k, n, t in s.execute(select(Act.key, Provision.number, Provision.title).join(Provision.act))}
    judg = {j.key: j for j in s.scalars(select(Judgment))}
    why = {"statutes": Counter(), "judgments": Counter()}
    rows = {t: {c: [] for c in ("pipeline", "multi_query")} for t in why}
    shared = lambda text, q: len({w for w in tokens(text) if len(w) > 4} & set(tokens(q)))
    for q in queries:
        if q["relevant_provisions"]:
            find = lambda text, q=q: [f"{h['act_key']}:{h['number']}" for h in search_provisions(s, text, acts, 50, exclude_judgments={q["id"]})]
            base = find(q["query"])
            rows["statutes"]["pipeline"].append(metrics(base, set(q["relevant_provisions"])))
            rows["statutes"]["multi_query"].append(metrics(fuse([base, *(find(p) for p in parts(q["query"]))]), set(q["relevant_provisions"])))
            for lab in q["relevant_provisions"]:
                num = lab.split(":")[1]
                why["statutes"]["found_in_first_10" if lab in base[:K] else "not_in_corpus" if lab not in prov else "ranked_11_to_50" if lab in base else
                                "cited_in_query_missed" if re.search(rf"\b(?:section|s\.|article|order|rule)\s*{re.escape(num)}\b", q["query"], re.IGNORECASE) else
                                "no_shared_terms" if shared(prov[lab], q["query"]) < 3 else "not_retrieved_other"] += 1
        if q["relevant_judgments"]:
            cutoff = date.fromisoformat(q["decided"])
            find = lambda text, q=q, cutoff=cutoff: [h["key"] for h in search_judgments(s, text, decided_before=cutoff, exclude_keys={q["id"]}, k=50)]
            base = find(q["query"])
            rows["judgments"]["pipeline"].append(metrics(base, set(q["relevant_judgments"])))
            rows["judgments"]["multi_query"].append(metrics(fuse([base, *(find(p) for p in parts(q["query"]))]), set(q["relevant_judgments"])))
            for lab in q["relevant_judgments"]:
                j = judg.get(lab)
                named = j is not None and any(len(x) > 5 and x.lower() in q["query"].lower() for x in re.split(r"\s+v\.?\s+|\s+versus\s+", j.title)[:1])
                why["judgments"]["found_in_first_10" if lab in base[:K] else "not_in_corpus" if j is None else "after_the_query_date" if j.decision_date >= cutoff else
                                 "ranked_11_to_50" if lab in base else "cited_in_query_missed" if named else
                                 "no_shared_terms" if shared(j.title, q["query"]) < 3 else "not_retrieved_other"] += 1
    out = {"dataset": name, "queries": len(queries), "k": K, "labels_by_outcome": {t: dict(c.most_common()) for t, c in why.items()},
           "recall@10": {t: {c: mean(r)["recall@10"] for c, r in by.items()} for t, by in rows.items()},
           "ceiling_recall@10_if_ranking_were_perfect": {t: round(1 - sum(v for k, v in c.items() if k in ("not_in_corpus", "after_the_query_date")) / max(1, sum(c.values())), 3) for t, c in why.items()}}
    path = Path("benchmarks/results/retrieval_failures.json")
    runs = [r for r in (json.loads(path.read_text()) if path.exists() else []) if r["dataset"] != name] + [out]
    path.write_text(json.dumps(runs, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
