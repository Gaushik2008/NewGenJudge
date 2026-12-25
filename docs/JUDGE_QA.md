# Questions a judge might ask

**Is this an AI judge?** No. It is a non-binding assessment tool. It refuses criminal matters, issues no orders, and abstains when the record does not support a view.

**What is new here?** Two advocates argue opposite sides under one protocol, and nothing they or the judge cite is accepted unless it exists in the case record or the verified corpus. On top of that: ReverseTrial (each advocate re-prepares the other side), a label-swap consistency test of the judge, a stress test of each finding, and a replay of a real judgment with the law frozen in time.

**How do you stop invented citations?** Structurally. Agents may cite statutes and judgments only by corpus key; prose is scanned for statute and case citations; anything that does not resolve is removed or the point is rejected, and the refusal is logged in the report. On 1,158 generated fabricated statute citations none was accepted; tests also cover a prompt-injection document.

**Where does the law come from?** Statutes from India Code's public API (20 Acts, 1,817 sections, each with a checksum). Judgments from the Supreme Court's e-SCR reports via the AWS Open Data mirror (20 reports). Nothing is generated from model memory.

**How big is the corpus really?** Small: 20 Acts, 20 judgments. No Constitution, no State law, no High Courts. The brief's targets of 500+ judgments are not met. See LEGAL_LIMITATIONS.md.

**Does it know if a case was overruled?** No. Authority ranking uses court and bench strength only. Overruling would come from a lawyer-reviewed file that does not exist yet.

**Did you compare it with ChatGPT, Gemini or Claude?** No. No comparative evaluation or ablation was run and no superiority claim is made.

**Which model runs it?** Any OpenAI-compatible endpoint. Development used a deterministic mock (labelled MOCK everywhere) and a small local model on a CPU. Reasoning quality depends on the model and has not been graded by a lawyer.

**Can one party read the other's private material?** No. Tests attack this directly (other users, other cases, undisclosed evidence, confidential submissions). No agent sees confidential material either.

**What happens if a party does not take part?** The result is labelled a one-sided preliminary assessment and nothing is inferred from silence.

**Is it production-ready?** No. It is a working, tested system with a small corpus, no legal review, and Docker files that were never run. HACKATHON_READINESS.md scores it honestly.
