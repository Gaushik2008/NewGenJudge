"""Evidence support as read by the configured model, alone and behind the rules.

    NGJ_LLM_PROVIDER=nvidia uv run python benchmarks/support/model_check.py cases-v7.jsonl [fast|main] [limit]

For each claim the model names one of the six classes and quotes the passage it relies on. Three scores:
  model      the model's class against the label
  rules      benchmarks/support/evaluate.py (no model)
  combined   a claim is accepted as directly supported only if the rules find nothing wrong, the model says it is
             supported, and the passage it quotes is really in the document; a rule objection always stands
Appends one row to benchmarks/results/support_models.jsonl. The claims are synthetic; nothing private is sent.
"""
import json
import sys
import time
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

sys.path.insert(0, "packages")
from ngj.agents.provider import LLMError, get_provider
from ngj.debate_engine import support
from ngj.debate_engine.support import _norm

HERE = Path(__file__).parent
GOOD = "directly_supported"
SYSTEM = ("You check whether a document supports a claim. Answer with exactly one class.\n"
          "directly_supported: the document states it (restated or faithfully paraphrased; right party, date, quantity; conditions kept; "
          "simple correct arithmetic from stated figures counts).\n"
          "partially_supported: part is in the document but the claim drops a condition or limit, or states a part as the whole.\n"
          "contradicted: the document says the opposite, or a different party, figure, date or quantity for the same fact.\n"
          "insufficient_evidence: the document does not address it; or states only an obligation where the claim asserts performance; "
          "or the claim is an inference about cause or intent the document does not state; or it quotes words that are not there.\n"
          "ambiguous: the document is tentative or open to two readings and the claim states it as settled.\n"
          "requires_human_review: the document is marked disputed, or the opposing document conflicts with it on this point.\n"
          "A document that mentions a party does not thereby support that party. If unsure, do not answer directly_supported. "
          "In `passage` copy, word for word, the one sentence of the document you relied on (empty if none).")


class Reading(BaseModel):
    classification: Literal["directly_supported", "partially_supported", "contradicted", "insufficient_evidence", "ambiguous", "requires_human_review"]
    passage: str = ""


def main() -> None:
    name, tier = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "fast")
    rows = [json.loads(line) for line in (HERE / name).read_text().splitlines()][: int(sys.argv[3]) if len(sys.argv) > 3 else None]
    docs = json.loads((HERE / "documents.json").read_text())["documents"] | json.loads((HERE / "documents-v7.json").read_text())["documents"]
    llm, got, failed, tokens, started, model = get_provider(), [], 0, 0, time.time(), ""
    for r in rows:
        doc = docs[r["cited"]]
        user = (f"DOCUMENT ({'disputed by the other side' if r['stance'] == 'disputed' else 'admitted'}):\n{doc}\n\n" +
                (f"OPPOSING DOCUMENT:\n{docs[r['opposing']]}\n\n" if r["opposing"] else "") + f"CLAIM: {r['claim']}")
        rules = support.assess(r["claim"], "", {1: {"text": doc, "stance": r["stance"]}},
                               {2: {"text": docs[r["opposing"]], "stance": "admitted"}} if r["opposing"] else None)["classification"]
        try:
            out, usage = llm.complete(agent="SupportReader", system=SYSTEM, user=user, schema=Reading, max_tokens=300, tier=tier)
            said, quoted, tokens, model = out.classification, len(out.passage.split()) >= 3 and _norm(out.passage) in _norm(doc), tokens + usage.total, usage.model
        except LLMError:
            said, quoted, failed = "requires_human_review", False, failed + 1     # no answer is never an acceptance
        flagged = rules not in (GOOD, "requires_human_review")
        combined = rules if flagged else GOOD if said == GOOD and quoted else rules if said == GOOD else said
        got.append({"id": r["id"], "label": r["class"], "model": said, "rules": rules, "combined": combined})
        print(r["id"], r["class"], "| model", said, "| rules", rules, "| combined", combined, flush=True)

    def score(col: str) -> dict:
        bad, ok = [g for g in got if g["label"] != GOOD], [g for g in got if g["label"] == GOOD]
        return {"class_correct": sum(g[col] == g["label"] for g in got), "unsupported_accepted": f"{sum(g[col] == GOOD for g in bad)} of {len(bad)}",
                "supported_not_passed": f"{sum(g[col] != GOOD for g in ok)} of {len(ok)}"}
    row = {"dataset": name, "items": len(got), "provider": llm.name, "model": model, "tier": tier, "calls_failed": failed, "tokens": tokens,
           "seconds": round(time.time() - started, 1), "ran_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           **{col: score(col) for col in ("model", "rules", "combined")}, "answers": got}
    with Path("benchmarks/results/support_models.jsonl").open("a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps({k: v for k, v in row.items() if k != "answers"}, indent=1))


if __name__ == "__main__":
    main()
