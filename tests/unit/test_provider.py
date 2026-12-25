"""Calls to a model endpoint: shared limits, memory guard, schema fallback, hosted preset."""
import threading
import time

import httpx
import pytest
from pydantic import BaseModel

from ngj.agents import provider as P


class Out(BaseModel):
    answer: str


def client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def ok(text='{"answer": "x"}'):
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}], "usage": {"prompt_tokens": 3, "completion_tokens": 2}})


def test_calls_to_one_endpoint_never_exceed_the_shared_limit():
    running, peak, lock = 0, 0, threading.Lock()

    def handler(request):
        nonlocal running, peak
        with lock:
            running += 1
            peak = max(peak, running)
        time.sleep(0.05)
        with lock:
            running -= 1
        return ok()
    # two provider objects, as two proceedings would have, same endpoint: one limit between them
    a, b = (P.OpenAICompatible("http://localhost:9/v1", "m", client=client(handler), max_concurrency=2) for _ in range(2))
    threads = [threading.Thread(target=lambda p=p: p.complete(agent="x", system="s", user="u", schema=Out)) for p in (a, b, a, b, a, b)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert peak == 2 and a.limits is b.limits
    assert P.OpenAICompatible("http://localhost:10/v1", "m", client=client(handler)).limits.slots._initial_value == 1     # local default: one at a time
    assert P.OpenAICompatible("https://example.com/v1", "m", client=client(handler)).limits.slots._initial_value == 4


def test_request_rate_is_spaced():
    limits = P.Limits(4, per_minute=1200)        # one every 50 ms
    started = time.monotonic()
    for _ in range(4):
        limits.wait_turn()
    assert time.monotonic() - started >= 0.14


def test_a_local_call_is_refused_when_memory_is_short_and_a_hosted_one_is_not(monkeypatch):
    monkeypatch.setattr(P, "free_memory_mb", lambda: 300)
    local = P.OpenAICompatible("http://localhost:11/v1", "m", client=client(lambda r: ok()), min_free_mb=1500)
    with pytest.raises(P.LLMError, match="not enough free memory"):
        local.complete(agent="x", system="s", user="u", schema=Out)
    hosted = P.OpenAICompatible("https://example.org/v1", "m", client=client(lambda r: ok()), min_free_mb=1500)
    assert hosted.complete(agent="x", system="s", user="u", schema=Out)[0].answer == "x"


def test_short_memory_unloads_the_local_model_once_and_goes_on_if_that_frees_enough(monkeypatch):
    free, asked = iter([300, 4000]), []

    def handler(request):
        asked.append((request.url.path, request.content))
        return ok()
    monkeypatch.setattr(P, "free_memory_mb", lambda: next(free))
    local = P.OpenAICompatible("http://localhost:11/v1", "m", client=client(handler), min_free_mb=1500)
    local.unload_wait = 0
    assert local.complete(agent="x", system="s", user="u", schema=Out)[0].answer == "x"
    assert asked[0][0] == "/api/generate" and b'"keep_alive":0' in asked[0][1].replace(b" ", b"") and asked[1][0] == "/v1/chat/completions"


def test_an_endpoint_that_refuses_a_json_schema_is_asked_again_with_the_schema_in_the_prompt():
    seen = []

    def handler(request):
        import json
        body = json.loads(request.content)
        seen.append(body)
        return httpx.Response(400, json={"error": "response_format unsupported"}) if "response_format" in body else ok()
    p = P.OpenAICompatible("https://example.net/v1", "big", client=client(handler), fast_model="small")
    out, usage = p.complete(agent="x", system="s", user="u", schema=Out, tier="fast")
    assert out.answer == "x" and usage.model == "small" and p.plain_json
    assert "response_format" not in seen[-1] and "JSON schema" in seen[-1]["messages"][-1]["content"]


def test_the_hosted_preset_takes_its_key_from_the_environment_and_fails_without_one(monkeypatch):
    from ngj.shared.config import get_settings
    s = get_settings()
    monkeypatch.setattr(s, "llm_provider", "nvidia")
    monkeypatch.setattr(s, "llm_api_key", "")
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    with pytest.raises(P.LLMError, match="needs NGJ_LLM_API_KEY or NVIDIA_API_KEY"):
        P.get_provider()


def test_an_answer_cut_off_by_the_token_limit_is_asked_again_with_more_room():
    sent = []

    def handler(request):
        import json
        sent.append(json.loads(request.content)["max_tokens"])
        if len(sent) == 1:
            return httpx.Response(200, json={"choices": [{"message": {"content": '{"answ'}, "finish_reason": "length"}], "usage": {}})
        return ok()
    hosted = P.OpenAICompatible("https://example.org/v1", "m", client=client(handler))
    out, usage = hosted.complete(agent="x", system="s", user="u", schema=Out, max_tokens=500)
    assert out.answer == "x" and sent == [4500, 9000] and usage.repairs == 1
