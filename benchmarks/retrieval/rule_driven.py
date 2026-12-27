"""Does the rule library improve retrieval? No model is called.

    uv run python benchmarks/retrieval/rule_driven.py dev|frozen

  pipeline   search_provisions / search_judgments as the product calls them
  rule       the dispute is matched to a rule template (symbolic.engine.compile_issue); the template's conditions, answers
             and exceptions are appended to the query, and for statutes the provisions the template cites are put first
Queries that match no specific template are left as the pipeline has them, and are counted. The benchmark's queries are
Supreme Court headnotes across all of civil and public law; the eight templates cover money claims, refunds, supply,
delay, consumer complaints and deposits, so most queries are outside the library. Appends to benchmarks/results/retrieval_rules.jsonl.
"""
import json
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, "packages")
sys.path.insert(0, "benchmarks/retrieval")
from evaluate import K, mean, metrics
from sqlalchemy import select

from ngj import models  # noqa: F401
from ngj.legal_engine.models import Act
from ngj.legal_engine.search import search_provisions
from ngj.precedent_engine.corpus import search_judgments
from ngj.shared.db import SessionLocal
from ngj.symbolic import engine as E


def main() -> None:
    name = sys.argv[1]
    queries = [json.loads(line) for line in Path(f"benchmarks/retrieval/queries-{name}.jsonl").read_text().splitlines()]
    s = SessionLocal()
    acts = [k for k in s.scalars(select(Act.key)) if k != "constitution-of-india"]
    rows = {t: {c: [] for c in ("pipeline", "rule", "pipeline_matched_only", "rule_matched_only")} for t in ("statutes", "judgments")}
    matched = {}
    for q in queries:
        rule, general = E.compile_issue(q["query"])
        terms = E.query_terms(rule) if not general else ""
        matched[rule["id"]] = matched.get(rule["id"], 0) + (not general)
        if q["relevant_provisions"]:
            rel = set(q["relevant_provisions"])
            base = [f"{h['act_key']}:{h['number']}" for h in search_provisions(s, q["query"], acts, 30, exclude_judgments={q["id"]})]
            wide = [f"{h['act_key']}:{h['number']}" for h in search_provisions(s, q["query"] + " " + terms, acts, 30, exclude_judgments={q["id"]})] if terms else base
            first = [f"{p['act_key']}:{p['number']}" for p in rule["provisions"]] if terms else []
            ruled = list(dict.fromkeys(first[:5] + wide))
            rows["statutes"]["pipeline"].append(metrics(base, rel))
            rows["statutes"]["rule"].append(metrics(ruled, rel))
            if terms:
                rows["statutes"]["pipeline_matched_only"].append(metrics(base, rel))
                rows["statutes"]["rule_matched_only"].append(metrics(ruled, rel))
        if q["relevant_judgments"]:
            rel, cutoff = set(q["relevant_judgments"]), date.fromisoformat(q["decided"])
            find = lambda text, q=q, cutoff=cutoff: [h["key"] for h in search_judgments(s, text, decided_before=cutoff, exclude_keys={q["id"]}, k=30)]
            base = find(q["query"])
            ruled = find(q["query"] + " " + terms) if terms else base
            rows["judgments"]["pipeline"].append(metrics(base, rel))
            rows["judgments"]["rule"].append(metrics(ruled, rel))
            if terms:
                rows["judgments"]["pipeline_matched_only"].append(metrics(base, rel))
                rows["judgments"]["rule_matched_only"].append(metrics(ruled, rel))
    out = {"dataset": name, "queries": len(queries), "k": K, "ran_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "library_version": E.load_rules()[0]["library_version"], "queries_matching_a_specific_template": sum(matched.values()),
           "by_template": {k: v for k, v in matched.items() if v},
           "results": {t: {c: (mean(r) if r else None) for c, r in by.items()} for t, by in rows.items()}}
    with Path("benchmarks/results/retrieval_rules.jsonl").open("a") as f:
        f.write(json.dumps(out) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
