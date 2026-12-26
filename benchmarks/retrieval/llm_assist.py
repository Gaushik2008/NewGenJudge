"""Does a hosted model improve retrieval? Query expansion and reranking against the product's own pipeline.

    NGJ_LLM_PROVIDER=nvidia uv run python benchmarks/retrieval/llm_assist.py dev fast      # Lightning
    NGJ_LLM_PROVIDER=nvidia uv run python benchmarks/retrieval/llm_assist.py frozen main   # Super; frozen only to confirm a dev gain

  pipeline   search_provisions / search_judgments as the product calls them
  expand     the model names the legal issues, statutory terms and likely provisions; they are appended to the query
  rerank     the pipeline's first 30 results, reordered by the model from their titles and opening words
  both       expand, then rerank
Same labels and metrics as evaluate.py. The queries are headnote narratives of reported cases, which a large model may
have seen: a gain here can be recall of the case, not reasoning. Appends a row to benchmarks/results/retrieval_llm.jsonl.
The product uses expansion with a hosted main model (Ctx.expansion); reranking is not used.
"""
import json
import sys
import time
from datetime import date
from pathlib import Path

from pydantic import BaseModel

sys.path.insert(0, "packages")
sys.path.insert(0, "benchmarks/retrieval")
from evaluate import K, mean, metrics
from sqlalchemy import select

from ngj import models  # noqa: F401
from ngj.agents.provider import LLMError, get_provider
from ngj.legal_engine.models import Act
from ngj.legal_engine.search import search_provisions
from ngj.precedent_engine.corpus import search_judgments
from ngj.shared.db import SessionLocal


class Expansion(BaseModel):
    issues: list[str] = []
    statutory_terms: list[str] = []
    likely_provisions: list[str] = []


class Order(BaseModel):
    ids: list[int]


def main() -> None:
    name, tier = sys.argv[1], sys.argv[2]
    queries = [json.loads(line) for line in Path(f"benchmarks/retrieval/queries-{name}.jsonl").read_text().splitlines()]
    queries = queries[: int(sys.argv[3]) if len(sys.argv) > 3 else None]
    llm, s, stats, started = get_provider(), SessionLocal(), {"calls": 0, "failed": 0, "tokens": 0}, time.time()
    acts = [k for k in s.scalars(select(Act.key)) if k != "constitution-of-india"]
    rows = {t: {c: [] for c in ("pipeline", "expand", "rerank", "both")} for t in ("statutes", "judgments")}

    def ask(system, user, schema):
        try:
            out, usage = llm.complete(agent="Retrieval", system=system, user=user, schema=schema, max_tokens=500, tier=tier)
        except LLMError:
            stats["failed"] += 1
            return None
        stats["calls"] += 1
        stats["tokens"] += usage.total
        return out

    def rerank(query, items):      # items: [(label, text)], pipeline order; a failed or partial answer keeps that order
        got = ask("You rank legal sources for a dispute under Indian law. Return the ids of the sources most relevant to deciding "
                  "it, best first, at most 10. Use only the ids given.",
                  f"DISPUTE: {query[:1500]}\n\nSOURCES:\n" + "\n".join(f"{i}: {t[:260]}" for i, (_, t) in enumerate(items)), Order)
        first = list(dict.fromkeys(i for i in (got.ids if got else []) if 0 <= i < len(items)))
        return [items[i][0] for i in first] + [lab for i, (lab, _) in enumerate(items) if i not in first]

    for n, q in enumerate(queries):
        e = ask("You prepare a search of Indian statutes and Supreme Court judgments. From the facts, name the legal issues, the "
                "statutory terms a provision on them would use, and the provisions likely to apply (Act and section). Short phrases.",
                q["query"][:1800], Expansion)
        wide = q["query"] + " " + " ".join([*e.issues, *e.statutory_terms, *e.likely_provisions]) if e else q["query"]
        if q["relevant_provisions"]:
            rel = set(q["relevant_provisions"])
            for cfg, text in (("pipeline", q["query"]), ("expand", wide)):
                hits = search_provisions(s, text, acts, 30, exclude_judgments={q["id"]})
                items = [(f"{h['act_key']}:{h['number']}", f"{h.get('act_title', h['act_key'])} s.{h['number']} {h.get('title', '')}. {h.get('text', '')}") for h in hits]
                rows["statutes"][cfg].append(metrics([lab for lab, _ in items], rel))
                rows["statutes"]["rerank" if cfg == "pipeline" else "both"].append(metrics(rerank(q["query"], items), rel))
        if q["relevant_judgments"]:
            rel, cutoff = set(q["relevant_judgments"]), date.fromisoformat(q["decided"])
            for cfg, text in (("pipeline", q["query"]), ("expand", wide)):
                hits = search_judgments(s, text, decided_before=cutoff, exclude_keys={q["id"]}, k=30)
                items = [(h["key"], f"{h.get('title', h['key'])} ({h.get('decision_date', '')}). {h.get('excerpt', '')}") for h in hits]
                rows["judgments"][cfg].append(metrics([lab for lab, _ in items], rel))
                rows["judgments"]["rerank" if cfg == "pipeline" else "both"].append(metrics(rerank(q["query"], items), rel))
        print(n + 1, "of", len(queries), flush=True)
    result = {"dataset": name, "queries": len(queries), "k": K, "model": llm.fast_model if tier == "fast" else llm.model, **stats,
              "seconds": round(time.time() - started), "ran_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "results": {t: {c: mean(r) for c, r in by.items()} for t, by in rows.items()}}
    with Path("benchmarks/results/retrieval_llm.jsonl").open("a") as f:
        f.write(json.dumps(result) + "\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
