# Historical Case Replay

Runs the whole pipeline on a packet written from a real reported judgment, with the outcome hidden, then reveals the judgment and compares.

## Packet (`legal_data/replay/<key>.json`)

Written by hand from the report text. It holds: anonymised statements for Party A and Party B, the documents and record facts (each with the SCR page it comes from), the issues the court decided, and, kept away from the agents, what the court held on each issue, the disposition, the provisions it applied and the authorities it relied on.

One packet exists: *Maula Bux v. Union of India* [1970] 1 SCR 928. The brief's target of 50 scenarios is not met.

## Controls that are enforced

- The target judgment is excluded from retrieval and cannot be cited (the reference checker's allowed set omits it).
- Retrieval and citation are limited to judgments decided before the target's date.
- Names are replaced by Party A / Party B. A test asserts the agent-visible packet does not contain the case name, court, reporter, or outcome words.
- The issues used are the ones the court decided, so the comparison is like for like.
- The reveal endpoint refuses until the run has completed.

## What cannot be controlled

- A language model may have read the judgment during training.
- The statute text is today's text, not the text in force then.
- The packet is a summary; the court had the full record.

So the comparison is descriptive (same direction / opposite / we took no side). A match is not a score of legal correctness, and the interface says so.
