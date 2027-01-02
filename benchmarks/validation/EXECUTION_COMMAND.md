"""Exact execution command and resource consumption plan for hosted validation (NEWGenJudge 5.5, Phase 8).

    THIS IS A PLAN ONLY. No hosted inference is executed here. The proposed 210,000-token
    budget remains UNAPPROVED. Pricing for the NVIDIA account is UNVERIFIED. A token limit
    is NOT a financial spending limit. Do not purchase credits or services.

    Do not execute this command until the owner explicitly approves the replacement inference
    budget and accepts any unverified financial exposure.

    The execution entry point is scripts/run_validation.py, which:
    1. Freezes code, civil-rules-v6.json by hash, model configuration and prompt hashes
    2. Loads benchmarks/validation_v6.json as the frozen validation configuration
    3. Runs each suite case through the symbolic engine with the hosted model
    4. Enforces per-case token caps and total budget in the provider execution path
    5. Checkpoints after each case for resume support
    6. Stops on any wrong-side finding
    7. Records commit, rule version, model, configuration, case version, token usage and runtime

    Exact execution command (illustrative; adjust to actual runner path):

        NGJ_LLM_PROVIDER=nvidia \
        NGJ_LLM_BASE_URL=https://integrate.api.nvidia.com/v1 \
        NGJ_LLM_API_KEY=<owner-supplied, never committed> \
        NGJ_LOCAL_EMBED_MODEL=sentence-transformers/all-MiniLM-L6-v2 \
        NGJ_RULE_LIBRARY=6 \
        NGJ_LLM_MODEL=nvidia/nemotron-3.5-super-vl-120b-a12b \
        NGJ_LLM_MAX_CONCURRENCY=1 \
        NGJ_LLM_TIMEOUT_SECONDS=900 \
        NGJ_VALIDATION_BUDGET=benchmarks/validation_v6.json \
        .venv/bin/python scripts/run_validation.py \
            --config benchmarks/validation_v6.json \
            --base-commit 7d69f61e0cd54dd4b4bf880ec583f883b2146c6c \
            --rule-library legal_data/rules/civil-rules-v6.json \
            --rule-library-sha256 3a7554abd38e00e61d0563af085230128ac1d2279a63478a29649104918aa981 \
            --model nvidia/nemotron-3.5-super-vl-120b-a12b \
            --mode "symbolic, no advocacy" \
            --temperature 0 \
            --max-output-tokens 4000 \
            --checkpoint-dir var/validation_checkpoints/ \
            --output-dir benchmarks/results/validation_v6/ \
            --dry-run   # remove this flag only after owner approval

    Environment safety requirements (must be verified before execution):
    - NGJ_LLM_API_KEY must come from the owner's environment or a secrets manager; never committed to git
    - .env must never contain real credentials (.env.example is the only tracked template)
    - gitleaks config (.gitleaks.toml) must pass on the commit containing any credential reference
    - No private case evidence may be sent to the hosted endpoint; only public legal corpus material and the synthetic validation case records

    Estimated resource consumption (from the unified manifest):

        Suite                          Cases  Runs  Per-case cap  Estimate
        -----------------------------  -----  ----  ------------  --------
        A: previously unused validation   12     1     8,000         96,000
        B: targeted authority/identity    4      1     8,000         32,000
        regressions
        C: W13 repeatability              1      6     7,000         42,000
        -----------------------------  -----  ----  ------------  --------
        Subtotal (17 cases)              17     -             -         170,000
        D: contingency                    -      -     -             40,000
        -----------------------------  -----  ----  ------------  --------
        Total proposed maximum                            210,000

    Notes:
    - Evidence-reference and monetary-reasoning regressions are not hosted suites: they are
      deterministic and already covered by tests/unit/test_evidence_refs.py and
      tests/unit/test_remedy_ledger.py; running them hosted would duplicate scripted coverage.
    - Per-case cap of 8,000 is a soft target: observed Stage 1 cases exceeded 8,000 tokens.
      Budget enforcement stops additional calls when remaining budget cannot safely
      accommodate the next case. Budget-truncated cases are recorded separately from
      reasoning failures and are incomplete, not successful assessments.
    - Observed Stage 1 mean: 6,859 tokens/case (68,591 / 10 cases). W/capacity cases:
      6,107 tokens/case. Adaptive advocacy: ~10,700 tokens/case. Single model: ~17,380.
    - Enforcement reserves the worst case per provider call (input estimate + output ceiling
      + reasoning headroom), so stage consumption is measured against actuals, not reservations.
    - Token counts are NOT prices; pricing for this account has never been verified.

    Stop conditions (must halt execution immediately):
    1. Any wrong-side finding -> investigate cause before any further run
    2. No stage is skipped to reach a later stage sooner
    3. Results on unmatched case subsets are not compared
    4. The 24 frozen test cases are never run during development and never tuned against

    Acceptance criteria (all must be met):
    - All twelve Stage A cases completed
    - At least 11 of 12 previously-unused validation cases correct or justified abstention
    - Zero wrong-side findings
    - Zero unsupported decisive assessments
    - Correct deterministic reference attribution (F03 pattern)
    - Correct deterministic monetary calculations (F16 pattern)
    - All four corrected failure mechanisms (W13, F14, F03, F16) behave per regression tests

    Frozen test cases preserved untouched (24):
    F05-a, F06-b, F09-both, F10-insufficient, F11-a, F12-b, F17-a, F18-b,
    F19-both, F21-insufficient, F22-a, F26-b, F29-a, F30-b, F31-both, F33-insufficient,
    F36-both, F37-a, F39-b, F41-insufficient, F45-a, F46-b, F47-both, F48-insufficient

    Do not promote v6 to validated production status without appropriate professional review.
    Do not change rules during a frozen evaluation.
    """
