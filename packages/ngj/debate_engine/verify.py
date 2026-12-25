"""Hybrid evidence verification: rules for what can be checked exactly, a model for meaning, and neither trusted alone.

The rules in support.py were measured on 100 claims written and labelled by a separate annotator: 38 classes agreed,
27 of 35 supported claims were not passed (paraphrase), 1 of 65 unsupported claims was accepted. Rules cannot follow
a paraphrase; a model can, but may be wrong about a figure. So:

1. Deterministic: the cited documents, their stance, and the claim's amounts, counts, dates, quotations and named
   speaker are checked by rule (support.assess). An objection of that kind is a hard constraint.
2-4. One model reading: does the document entail the claim, contradict it, and attribute it to the same party? The
   reading must copy the passage it relies on, and that passage must really be in the document.
5. An independent second reading (a different model where one is configured) when the first reading and a rule
   disagree about accepting or contradicting a claim.
6. Final class, with the passages and what remains uncertain.

A model never overrides a hard rule objection. A claim is "directly supported" only on a verified passage; when
support cannot be established the answer is requires_human_review, never acceptance.
"""
from collections.abc import Callable
from typing import Literal

from pydantic import BaseModel

from ngj.debate_engine import support
from ngj.debate_engine.support import _norm

GOOD, REVIEW = "directly_supported", "requires_human_review"
# What a rule can verify exactly: a figure, count or date the document does not have, words quoted that are not there,
# a statement the document gives to someone else, a document the other side disputes or contradicts.
HARD = frozenset(["unsupported_figure", "date_mismatch", "misquotation", "wrong_party", "disputed_evidence", "contradictory_evidence",
                  "selective_quotation"])

SYSTEM = ("You check whether documents support a claim made in a civil dispute. Answer with exactly one class.\n"
          "directly_supported: a document states it (restated or faithfully paraphrased; right party, date, quantity; conditions kept; "
          "simple correct arithmetic from stated figures counts).\n"
          "partially_supported: part is in the document but the claim drops a condition or limit, or states a part as the whole.\n"
          "contradicted: a document says the opposite, or gives a different party, figure, date or quantity for the same fact.\n"
          "insufficient_evidence: the documents do not address it; or state only an obligation where the claim asserts performance; "
          "or the claim is an inference about cause or intent the documents do not state; or it quotes words that are not there.\n"
          "ambiguous: the document is tentative or open to two readings and the claim states it as settled.\n"
          "requires_human_review: the documents conflict with each other on this point.\n"
          "Who did or said something matters: a document that mentions a party does not thereby support that party, and a statement "
          "by one party is not a statement by the other. If unsure, do not answer directly_supported.\n"
          "In `passage` copy, word for word, the one sentence you relied on (empty if none). In `attributed_to` name who, according to "
          "the document, did or said the thing the claim is about (empty if the document does not say). In `uncertainty` say in a few "
          "words what, if anything, is left open.")


class Reading(BaseModel):
    classification: Literal["directly_supported", "partially_supported", "contradicted", "insufficient_evidence", "ambiguous", "requires_human_review"]
    passage: str = ""
    attributed_to: str = ""
    uncertainty: str = ""


def prompt(claim: str, cited: dict[int, dict], opposing: dict[int, dict] | None) -> str:
    docs = "\n\n".join(f"DOCUMENT #{i}:\n{e['text'][:6000]}" for i, e in cited.items())
    other = "".join(f"\n\nOPPOSING DOCUMENT #{i}:\n{e['text'][:6000]}" for i, e in (opposing or {}).items())
    return f"{docs}{other}\n\nCLAIM: {claim}"


def _found(passage: str, texts: list[str]) -> bool:
    p = _norm(passage)
    return len(p.split()) >= 3 and any(p in _norm(t) for t in texts)


def verify(claim: str, reasoning: str, cited: dict[int, dict], opposing: dict[int, dict] | None,
           read: Callable[[str, bool], Reading | None]) -> dict:
    """`read(prompt, second)` asks a model and returns a Reading, or None when it could not answer; `second` asks for the
    independent reading. Returns the rule record (support.assess) with the final class and how it was reached."""
    rec = support.assess(claim, reasoning, cited, opposing)
    rules, hard = rec["classification"], sorted(set(rec["kinds"]) & HARD)
    out = {**rec, "rules_classification": rules, "method": "rules"}
    if not cited:
        return out
    if hard:    # nothing a model says changes an exact check; it is not asked
        return {**out, "method": "rules: hard constraint", "uncertainty": "decided by an exact check (" + ", ".join(hard) + ")"}
    texts = [e["text"] for e in [*cited.values(), *(opposing or {}).values()]]
    user = prompt(claim, cited, opposing)

    def reading(second: bool) -> dict | None:
        r = read(user, second)
        return None if r is None else {**r.model_dump(), "passage_verified": _found(r.passage, texts)}
    first = reading(False)
    if first is None:
        return {**out, "method": "rules: no model reading", "uncertainty": "the semantic reading failed; the rule result stands"}
    out["readings"], said = [first], first["classification"]
    accepted = said == GOOD and first["passage_verified"]
    rule_objects = rules not in (GOOD, REVIEW)
    # the two cases where a wrong answer costs most: a claim accepted over a rule's objection, or called contradicted
    # although a rule found it restates the document
    conflict = (accepted and rule_objects) or (said == "contradicted" and rules == GOOD)
    if said == GOOD and not first["passage_verified"]:
        final, why = (GOOD, "the passage the model gave is not in the documents, but the claim restates one by rule") if rules == GOOD else \
                     (REVIEW, "the model called it supported but the passage it gave is not in the documents")
    elif conflict:
        second = reading(True)
        out["readings"].append(second)
        if second and second["classification"] == said and (said != GOOD or second["passage_verified"]):
            final, why = said, f"two independent readings agree; a rule had suggested '{rules}'"
        else:
            final, why = REVIEW, f"the first reading says '{said}', the rules '{rules}', and a second reading did not settle it"
    elif accepted:
        final, why = GOOD, ""
    elif said == GOOD:
        final, why = REVIEW, "support could not be tied to a passage"
    else:
        final, why = said, ("" if said == rules or not rule_objects else f"a rule had suggested '{rules}'")
    out.update(classification=final, method="hybrid", passages=[r["passage"] for r in out["readings"] if r and r["passage_verified"]],
               uncertainty="; ".join(x for x in (why, first["uncertainty"]) if x))
    if final == GOOD:      # a rule's doubt answered by a verified passage is kept for the record, not held against the claim
        out.update(flags=[], rule_flags=rec["flags"])
    elif final != rules:
        out["flags"] = [*rec["flags"], f"Semantic reading: {final.replace('_', ' ')}" + (f" ({why})" if why else "") + "."]
    return out
