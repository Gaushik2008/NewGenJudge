# Questions a judge might ask

**Is this an AI judge?** No. It is a non-binding assessment tool. It refuses criminal matters, issues no orders, and abstains when the record does not support a view.

**What is new here?** Two advocates argue opposite sides under one protocol, and nothing they or the judge cite is accepted unless it exists in the case record or the verified corpus. On top of that: ReverseTrial (each advocate re-prepares the other side), a label-swap consistency test of the judge, a stress test of each finding, and a replay of a real judgment with the law frozen in time.

**How do you stop invented citations?** Structurally. Agents may cite statutes and judgments only by corpus key; prose is scanned for statute and case citations; anything that does not resolve is removed or the point is rejected, and the refusal is logged in the report. On 1,158 generated fabricated statute citations none was accepted; tests also cover a prompt-injection document.

**Where does the law come from?** Statutes from India Code's public API (20 Acts, 1,817 sections, each with a checksum). Judgments from the Supreme Court's e-SCR reports via the AWS Open Data mirror (20 reports). Nothing is generated from model memory.

**How big is the corpus really?** Small: 20 Acts (1,817 sections), 13 Articles of the Constitution, 20 Supreme Court judgments. No State law, no High Courts, no consumer commissions. The target of 500+ judgments is not met. docs/CORPUS_AUDIT.md has the exact counts and a live re-check against India Code (60 of 60 sampled sections identical).

**Does it know if a case was overruled?** No. Authority ranking uses court and bench strength only. Overruling would come from a lawyer-reviewed file that does not exist yet.

**Did you compare it with ChatGPT, Gemini or Claude?** No, and no superiority claim is made.

**Does the debate actually help?** Not shown. One ablation was run on a small local model: a single model with retrieval, and the express debate, on the same synthetic case. Both ended with the judge taking no side on every issue. The debate produced six evidence-cited arguments and two support flags that the single model had no equivalent of, but one run per arm on a 4-billion-parameter model proves nothing either way.

**Has it run on a real model end to end?** Yes, once in full: 20 model calls, 107 minutes on a CPU, every stage executed, trace committed (docs/REAL_MODEL_RUN.md). It invented a date and once wrote like a court; both are now caught by rule.

**What happens with dates?** They are read by fixed rules, day-first. A date a model writes that is not in the documents is struck out. A date like 03/04/2026 is put to the party as a question; no model chooses.

**Which model runs it?** Any OpenAI-compatible endpoint. Development used a deterministic mock (labelled MOCK everywhere) and `qwen3.5:4b` on a CPU. No hosted model was used, so hosted speed is unmeasured. Reasoning quality depends on the model and has not been graded by a lawyer.

**How fast is it?** On the CPU: express 9.6 minutes, comprehensive 107 minutes. Express and standard are designed for a few minutes on a hosted provider; that is a target, not a measurement.

**Can one party read the other's private material?** No. Tests attack this directly (other users, other cases, undisclosed evidence, confidential submissions). No agent sees confidential material either.

**What happens if a party does not take part?** The result is labelled a one-sided preliminary assessment and nothing is inferred from silence.

**Is it production-ready?** No. It is a working, tested system with a small corpus, no legal review, and Docker files that were never run. HACKATHON_READINESS.md scores it honestly.
