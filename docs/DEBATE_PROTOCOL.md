# Debate protocol

## Argument record (`arguments` table)

`ref` (e.g. `A-open-1`, `B-chal-2-1`, `A-reb-2-3`), proceeding and case id, agent, side, stage, round, kind (opening / challenge / rebuttal), issue id, claim, basis (evidence / law / allegation / inference), references (evidence ids, opposing evidence ids, statutes, judgments with SCR page), `responds_to`, challenge ground, rebuttal outcome, reasoning summary, weaknesses, uncertainty, verification (verified / downgraded), model, timestamp.

Reasoning is a short explanation tied to the cited material. Private model reasoning is neither requested nor stored.

## Sequence

1. **Openings** (parallel): position, one point per issue, resolution sought, own weaknesses, adverse authorities.
2. **Cross-examination**: questions go to the real parties. The run pauses. Unanswered questions are recorded as unanswered; no answer is ever supplied by a model.
3. **Rounds**: each side challenges the other's points (grounds: unsupported fact, contradictory evidence, missing legal element, wrong statutory reading, inapplicable or distinguishable precedent, alternative explanation, procedural objection). The challenged side must answer each one: accepted, refuted, partially refuted, conceded, unresolved, more evidence needed.
4. **Closings**.

## When the debate stops

- no new challenges were raised (repeats of an earlier challenge are dropped by a token-overlap test), or
- every challenge was accepted, conceded or left for evidence, or
- the round limit (default 2, maximum 4) is reached, or
- the token budget is reached, or a party cancels.

The reason is recorded in the report.

## Reference rules

- Evidence may be cited only if it exists in this case and is disclosed.
- A statute may be cited only as `(act_key, number)` present in the corpus.
- A judgment may be cited only by a corpus key; a page must exist in that report. In a replay, only judgments decided before the target.
- Prose is scanned for statute and case citations; any that do not resolve reject the point.
- A point claiming an evidence basis without citable evidence is reclassified as an allegation.
