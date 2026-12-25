# ReverseTrial

After the debate, each advocate prepares the **other** party's opening from scratch: Advocate A for Party B, Advocate B for Party A, with fresh retrieval and no access to the earlier arguments. The evidence and rules are identical.

The engine then compares, per party, what the fresh preparation relied on against what the original advocacy relied on across all its turns: evidence ids, provisions and judgments used only in the reversal, and only originally.

- Material used only in the reversal (evidence or judgments) is treated as possibly overlooked and is passed to the Neutral Judge.
- The report shows both lists and the weaknesses the fresh advocate named.

A difference between two advocates' choices is a prompt to look again. The report says so; it is never presented as proof of bias or error.

Limit: both advocates use the same underlying model, so the reversal mainly exposes variance and position effects of that model, not the judgment of an independent mind.
