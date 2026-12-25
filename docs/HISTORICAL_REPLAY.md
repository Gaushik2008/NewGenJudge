# Historical Case Replay

Runs the whole pipeline on a packet written from a real reported judgment, with the outcome hidden, then reveals the judgment and compares.

## Packet (`legal_data/replay/<key>.json`)

Written by hand from the report text. It holds: anonymised statements for Party A and Party B, the documents and record facts (each with the SCR page it comes from), the issues the court decided, and, kept away from the agents, what the court held on each issue, the disposition, the provisions it applied and the authorities it relied on.

Two packets exist: *Maula Bux v. Union of India* [1970] 1 SCR 928 and *Murlidhar Chiranjilal v. Harishchandra Dwarkadas* [1962] 1 SCR 653. The brief's target of 50 scenarios is **not met**: a packet has to be written by a person reading the report, with page references, and that was done for two. Generating packets with a model would put a model's reading of the judgment in place of the judgment and was not done.

## Controls that are enforced

- The target judgment is excluded from retrieval and cannot be cited (the reference checker's allowed set omits it).
- Retrieval and citation are limited to judgments decided before the target's date.
- Names are replaced by Party A / Party B. A test asserts the agent-visible packet does not contain the case name, court, reporter, or outcome words.
- The issues used are the ones the court decided, so the comparison is like for like.
- An automatic leakage check (`replay.engine.leakage`) refuses to start a replay whose agent-visible text contains a party's name or outcome words ("appeal allowed", "set aside", "Supreme Court", reporter abbreviations, …); its result is shown in the comparison.
- The reveal endpoint refuses until the run has completed.

## What cannot be controlled

- A language model may have read the judgment during training.
- The statute text is today's text, not the text in force then.
- The packet is a summary; the court had the full record.

So the comparison is descriptive (same direction / opposite / we took no side). A match is not a score of legal correctness, and the interface says so.
