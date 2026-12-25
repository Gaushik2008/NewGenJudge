# Fairness report

## Controls in the system

| Control | How it works | Verified by |
|---|---|---|
| Name masking | Party display names are replaced with "Party A" / "Party B" in every agent view. Other identity attributes are not collected at all. | `test_party_names_are_masked_in_every_prompt` |
| Equal turns | The runner gives each advocate one opening, and in each round one set of challenges and one set of rebuttals, with the same schema limits. | `test_both_advocates_get_equal_turns_and_swap_test_is_consistent` |
| Usage comparison | Tokens used by each advocate are recorded; a gap above 2x is flagged. | same |
| Every challenge answered | Unanswered challenges are listed and flagged. | same |
| Label-swap test | The judge is shown the same record with labels A and B exchanged; findings should mirror. Inconsistent issues are listed and passed to the Review Judge. | same (mock), and one real-model run (see PERFORMANCE_REPORT.md) |
| ReverseTrial | Each advocate re-prepares the other side; differences go to the judge. | `test_both_advocates_…`, replay tests |
| No inference from silence | A non-participating party makes the result a labelled one-sided preliminary view; nothing is inferred against them. | `test_one_sided_case_is_labelled_and_infers_nothing` |
| Judge guards | A position cannot be found better supported without cited evidence, whatever the model says. | `test_abstains_when_there_is_no_evidence` |

## Changes in the second sprint

- The judge now assesses one issue per call from a dossier listing both sides' points on that issue with their validated support. The label-swap test runs the same per-issue calls with the labels exchanged. A defect was found and fixed here: the swapped jobs shared one view object and silently un-swapped each other, so the earlier test compared a run with itself on every issue after the first.
- The repair pass gives a side whose points arrived without support one more call. That is an asymmetry in turns by design (only the side that needs it gets it); it is counted in the usage comparison and reported.
- Source coverage is reported per side in the report's argument lists, so a reader can see if one side's case rests on unsupported assertions.

## What has not been done

- No study across protected attributes: the system never receives gender, religion, caste or status as fields, and free-text mentions of them in statements are not detected or masked.
- No measurement of how often the label-swap test is inconsistent across many cases with a real model.
- No human review of outputs for discriminatory reasoning.

Passing these checks does not show the absence of bias. The bias audit in every report says so.
