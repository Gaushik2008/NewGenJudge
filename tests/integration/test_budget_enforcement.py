"""Budget enforcement integrated with the real provider execution path (NEWGenJudge 5.5, Phase 2).

These tests use a scripted provider (httpx.MockTransport answering canned responses) so no
hosted model is called.  They exercise OpenAICompatible.complete with a live TokenBudget:

* a call whose reservation exceeds remaining total budget is refused before the provider
  is touched (BudgetExceeded);
* the per-case cap stops a single case from consuming the budget;
* every attempt (initial try plus repairs) re-reserves, so retries are charged;
* the cumulative ledger persists to disk: an interrupted run resumes without
  double-counting completed cases;
* concurrent calls against one shared budget can never overspend it.

The validation manifest (benchmarks/validation_v6.json) is the single authoritative source
for total budget, per-case cap, model and configuration.
"""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pytest

from ngj.agents.budget import TokenBudget, TokenLedger
from ngj.agents.provider import BudgetExceeded, LLMError, OpenAICompatible

MANIFEST = Path("benchmarks/validation_v6.json")


def post_200(prompt_tokens: int = 100, completion_tokens: int = 200):
    def handler(request: httpx.Request) -> httpx.Response:
        body = {"usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens},
                "choices": [{"message": {"content": '{"x": 1}'}, "finish_reason": "stop"}]}
        return httpx.Response(200, json=body)
    return httpx.MockTransport(handler)


def pydantic_schema():
    from pydantic import BaseModel

    class S(BaseModel):
        x: int

    return S


def provider_with_budget(total: int, per_case: int,
                         path: Path | None = None) -> OpenAICompatible:
    manifest = {"token_budget": {"proposed_maximum_tokens": total,
                                 "per_case_upper_bound_tokens": per_case},
                "model_configuration": {"model": "test-model"}}
    budget = TokenBudget(manifest, ledger_path=path) if path else TokenBudget(manifest)
    return OpenAICompatible("http://localhost/test/v1", "test-model", "key",
                            client=httpx.Client(transport=post_200()), budget=budget)


# ---------------------------------------------------------------- manifest
def test_manifest_is_the_single_authoritative_budget_source():
    manifest = json.loads(MANIFEST.read_text())
    tb = manifest["token_budget"]
    total = sum(s["estimate_tokens"] for s in manifest["suites"])
    assert tb["proposed_maximum_tokens"] == manifest["total_with_contingency_tokens"] == 210000
    assert manifest["subtotal_estimate_tokens"] == total == 170000
    assert tb["contingency_tokens"] == 40000
    assert manifest["base_commit"] == "7d69f61e0cd54dd4b4bf880ec583f883b2146c6c"
    stages = {s["name"] for s in manifest["suites"]}
    assert stages == {"previously_unused_validation_cases",
                      "targeted_authority_identity_regressions", "w13_repeatability"}


# ---------------------------------------------------------------- ledger
@pytest.fixture
def tmp_ledger(tmp_path: Path) -> Path:
    return tmp_path / "ledger.json"


def test_ledger_refuses_calls_that_exceed_remaining_total_budget(tmp_ledger):
    led = TokenLedger(total_budget=1000, per_case_cap=10000, path=tmp_ledger)
    led.reserve(600)        # first call: 600 reserved
    led.record("c1", 550, 0, reservation=600)  # actual usage recorded afterwards
    assert led.remaining() == 450   # 1000 - 550 actual
    with pytest.raises(BudgetExceeded, match="remain"):
        led.reserve(500)    # not enough left for this call
    assert led.stopped


def test_ledger_enforces_per_case_cap(tmp_ledger):
    led = TokenLedger(total_budget=100000, per_case_cap=1000, path=tmp_ledger)
    led.reserve(900, "c1")      # under the per-case cap
    led.record("c1", 850, 0, reservation=900)
    with pytest.raises(BudgetExceeded, match="case c1"):
        led.reserve(300, "c1")  # would push the case over its cap
    # a different case can still run: a per-case refusal does not halt the ledger
    assert led.can_afford(500, "c2")
    assert not led.stopped


def test_ledger_persists_and_resumes_without_double_counting(tmp_ledger):
    led = TokenLedger(total_budget=5000, per_case_cap=5000, path=tmp_ledger)
    led.reserve(1200, "c1")
    led.record("c1", 1100, 0, reservation=1200)
    led.save()
    # simulate crash and resume: a fresh ledger object loads the same file
    resumed = TokenLedger.load(5000, 5000, tmp_ledger)
    assert resumed.used == 1100
    assert resumed.remaining() == 3900
    resumed.reserve(900, "c2")
    resumed.record("c2", 800, 0)
    assert resumed.used == 1900
    # c1's usage is not counted again
    resumed2 = TokenLedger.load(5000, 5000, tmp_ledger)
    assert resumed2.cases["c1"].calls == 1
    assert resumed2.cases["c1"].input_tokens == 1100


def test_ledger_records_retries_and_truncation(tmp_ledger):
    led = TokenLedger(total_budget=5000, per_case_cap=5000, path=tmp_ledger)
    led.reserve(700, "c1")
    led.record("c1", 600, 100, retries=2, reservation=700)
    assert led.cases["c1"].retries == 2
    led.reserve(900, "c2")
    led.record("c2", 850, 50, truncated=True, reservation=900)
    assert led.cases["c2"].truncated
    assert "c2" in led.truncated_cases
    # truncated is an incomplete case, not a successful assessment: usage still counts
    assert led.used == 600 + 100 + 850 + 50


# ---------------------------------------------------------------- provider path
def test_provider_refuses_call_before_it_is_made(tmp_ledger):
    p = provider_with_budget(total=300, per_case=10000, path=tmp_ledger)
    # reservation is input estimate (~84) + output ceiling (2000 + 4000 headroom)
    with pytest.raises(BudgetExceeded):
        p.complete(agent="T", system="s" * 300, user="u" * 40, schema=pydantic_schema())


def test_provider_records_actual_usage_after_each_call(tmp_ledger):
    p = provider_with_budget(total=100000, per_case=10000, path=tmp_ledger)
    out, _ = p.complete(agent="T", system="s" * 300, user="u" * 40,
                        schema=pydantic_schema(), case_id="c1")
    assert out.x == 1
    assert json.loads(tmp_ledger.read_text())["used"] == 100 + 200


def test_provider_stops_before_overspending(tmp_ledger):
    p = provider_with_budget(total=5000, per_case=10000, path=tmp_ledger)
    raised = False
    for i in range(60):
        try:
            p.complete(agent="T", system="hi", user="u", schema=pydantic_schema(),
                       case_id=f"c{i}")
        except BudgetExceeded:
            raised = True
            break
    assert raised, "budget should have refused a call before overspending"
    assert p.budget.ledger.stopped
    used = json.loads(tmp_ledger.read_text())["used"]
    assert 0 < used <= 5000


def test_retries_are_charged_to_the_budget(tmp_ledger):
    def flaky(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": "try again"})

    p = OpenAICompatible("http://localhost/test/v1", "test-model", "key",
                         client=httpx.Client(transport=httpx.MockTransport(flaky)),
                         budget=TokenBudget({"token_budget": {"proposed_maximum_tokens": 50000,
                                                              "per_case_upper_bound_tokens": 10000}}))
    with pytest.raises(LLMError):
        p.complete(agent="T", system="s" * 300, user="u" * 40, schema=pydantic_schema(),
                   case_id="c1")
    led = p.budget.ledger
    # three attempts each reserved input + output ceiling; none was refunded because none
    # succeeded
    assert led.used == 0
    assert 0 < led.remaining() < 50000


def test_concurrent_calls_cannot_overspend_the_shared_budget(tmp_ledger):
    manifest = {"token_budget": {"proposed_maximum_tokens": 20000,
                                 "per_case_upper_bound_tokens": 10000},
                "model_configuration": {"model": "test-model"}}
    shared = TokenBudget(manifest, ledger_path=tmp_ledger)
    p = OpenAICompatible("http://localhost/test/v1", "test-model", "key",
                         client=httpx.Client(transport=post_200(100, 200)), budget=shared)

    def one_call(i: int) -> bool:
        try:
            p.complete(agent="T", system="s" * 300, user="u" * 40,
                       schema=pydantic_schema(), case_id=f"c{i}")
            return True
        except BudgetExceeded:
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(one_call, range(200)))
    used = json.loads(tmp_ledger.read_text())["used"]
    assert used <= 20000                      # never overspent
    succeeded = sum(results)
    refused = 200 - succeeded
    assert succeeded > 0 and refused > 0      # contention really happened
    # every succeeded call was recorded exactly once
    assert sum(u["calls"] for u in json.loads(tmp_ledger.read_text())["cases"].values()) == succeeded


def test_case_cap_applies_even_when_total_budget_remains(tmp_ledger):
    p = provider_with_budget(total=100000, per_case=2500, path=tmp_ledger)
    p.complete(agent="T", system="s" * 300, user="u" * 40, schema=pydantic_schema(), case_id="c1")
    p.complete(agent="T", system="s" * 300, user="u" * 40, schema=pydantic_schema(), case_id="c1")
    # c1 has used 300+300=600 actual; its remaining cap is 1900, below the next reservation
    with pytest.raises(BudgetExceeded, match="case c1"):
        p.complete(agent="T", system="s" * 300, user="u" * 40, schema=pydantic_schema(),
                   case_id="c1")
    # a different case is unaffected
    p.complete(agent="T", system="hi", user="u", schema=pydantic_schema(), case_id="c2")
