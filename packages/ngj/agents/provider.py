"""Model providers behind one interface.

`OpenAICompatible` talks to any /v1/chat/completions endpoint (Ollama, NVIDIA NIM, Nebius, ...).
`MockProvider` is deterministic and everything it produces is labelled mock.
A provider failure raises; nothing downstream substitutes invented output for a failed call.
"""
import json
import os
import re
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel, ValidationError

from ngj.agents.budget import (  # noqa: F401  # re-exported for orchestration/runner.py
    BudgetExceeded,
    TokenBudget,
)
from ngj.shared.config import get_settings


class LLMError(RuntimeError):
    pass


@dataclass
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    seconds: float = 0.0
    repairs: int = 0  # times the model had to be asked again for valid structured output
    model: str = ""   # the model that actually answered (the fast tier and the main tier are different models)

    @property
    def total(self) -> int:
        return self.prompt_tokens + self.completion_tokens


def parse_json_object(text: str) -> dict:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no JSON object in model output")
    return json.loads(text[start:end + 1])


class Limits:
    """Shared by every provider object that talks to the same endpoint: how many calls may run at once, and how
    often one may start. Held per endpoint for the life of the process."""

    def __init__(self, concurrency: int, per_minute: int):
        self.slots = threading.BoundedSemaphore(max(1, concurrency))
        self.gap = 60.0 / per_minute if per_minute else 0.0
        self._next, self._gate = 0.0, threading.Lock()

    def wait_turn(self) -> None:
        if not self.gap:
            return
        with self._gate:
            now = time.monotonic()
            start = max(now, self._next)
            self._next = start + self.gap
        time.sleep(max(0.0, start - now))


_LIMITS: dict[str, Limits] = {}
_LIMITS_LOCK = threading.Lock()


def limits_for(endpoint: str, concurrency: int, per_minute: int) -> Limits:
    with _LIMITS_LOCK:
        return _LIMITS.setdefault(f"{endpoint}|{concurrency}|{per_minute}", Limits(concurrency, per_minute))


def free_memory_mb() -> int | None:
    try:
        with open("/proc/meminfo") as f:
            return next(int(line.split()[1]) // 1024 for line in f if line.startswith("MemAvailable"))
    except (OSError, StopIteration, ValueError):
        return None   # not Linux, or unreadable: the check is skipped, never guessed


class OpenAICompatible:
    is_mock = False

    def __init__(self, base_url: str, model: str, api_key: str = "", timeout: float = 900,
                 client: httpx.Client | None = None, reasoning_effort: str = "", fast_model: str = "",
                 max_concurrency: int = 0, requests_per_minute: int = 0, min_free_mb: int = 0,
                 budget: TokenBudget | None = None):
        self.base_url, self.model, self.reasoning_effort = base_url.rstrip("/"), model, reasoning_effort
        self.fast_model = fast_model or model
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self.client = client or httpx.Client(timeout=timeout, headers=headers)
        self._failures, self._open_until = 0, 0.0
        self.min_free_mb, self.unload_wait = min_free_mb, 3.0
        self.limits = limits_for(self.base_url, max_concurrency or (4 if self.is_external else 1), requests_per_minute)
        self.budget = budget          # persistent cumulative ledger; None outside a funded validation run
        self.deep_agents, self.deep_effort = frozenset(), ""   # agents given their own reasoning effort (NGJ_LLM_DEEP_AGENTS)
        self.plain_json = False   # set when the endpoint refuses response_format; the schema then goes in the prompt

    @property
    def name(self) -> str:
        return f"openai_compatible:{urlparse(self.base_url).netloc}"

    @property
    def is_external(self) -> bool:
        return urlparse(self.base_url).hostname not in ("localhost", "127.0.0.1", "::1")

    def models(self) -> list[str]:
        r = self.client.get(f"{self.base_url}/models", timeout=20)
        r.raise_for_status()
        return [m["id"] for m in r.json().get("data", [])]

    def _post(self, payload: dict) -> dict:
        if time.monotonic() < self._open_until:
            raise LLMError("provider circuit is open after repeated failures; try again shortly")
        if not self.is_external and self.min_free_mb and (free := free_memory_mb()) is not None and free < self.min_free_mb:
            # Seen over four hours of back-to-back runs: the local model server grew from 6.8 GB to 10.6 GB and the machine
            # ran out. Unloading the model gives the memory back (it reloads on the next call), so try that once first.
            try:
                self.client.post(self.base_url.removesuffix("/v1") + "/api/generate", json={"model": payload["model"], "keep_alive": 0}, timeout=30)
                time.sleep(self.unload_wait)
            except httpx.HTTPError:
                pass
            free = free_memory_mb() or 0
        if not self.is_external and self.min_free_mb and free is not None and free < self.min_free_mb:
            # Better to stop at a checkpoint than to have the machine kill the model server, or the application, mid-call.
            raise LLMError(f"not enough free memory for a local model call ({free} MB free, {self.min_free_mb} MB required); "
                           "free memory or unload the model (ollama stop <model>) and resume the proceeding")
        last: Exception | None = None
        for attempt in range(3):
            wait = min(2 ** attempt, 8)
            try:
                with self.limits.slots:        # bounded concurrency, shared across proceedings
                    self.limits.wait_turn()    # and the provider's request rate
                    r = self.client.post(f"{self.base_url}/chat/completions", json=payload)
                if r.status_code == 400 and "response_format" in payload and not self.plain_json:
                    self.plain_json = True     # this endpoint does not take a JSON schema: say so to complete(), which re-asks
                    raise LLMError("response_format refused")
                if r.status_code in (429, 500, 502, 503, 504):
                    wait = min(float(r.headers.get("retry-after", wait) or wait), 60) if r.status_code == 429 else wait
                    raise httpx.HTTPStatusError(f"HTTP {r.status_code}", request=r.request, response=r)
                r.raise_for_status()
                self._failures = 0
                return r.json()
            except (httpx.HTTPError, ValueError) as exc:
                last = exc
                time.sleep(wait)
        self._failures += 1
        if self._failures >= 3:
            self._open_until = time.monotonic() + 60
        raise LLMError(f"provider call failed: {last!r}")

    def complete(self, *, agent: str, system: str, user: str, schema: type[BaseModel],
                 context: dict | None = None, max_tokens: int = 2000, tier: str = "main",
                 case_id: str | None = None) -> tuple[BaseModel, Usage]:
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        usage, started = Usage(model=self.fast_model if tier == "fast" else self.model), time.monotonic()
        # Hosted reasoning models spend output tokens on hidden reasoning before the answer (seen: 400 to 950 on a two-line
        # question, and an empty answer when the limit ran out first), so they get headroom on top of the answer's own limit.
        budget = max_tokens + 4000 if self.is_external else max_tokens
        if agent in self.deep_agents:
            budget += 8000      # a reasoning agent was cut off and re-asked on almost every call at +4000 (34 repairs in 16 cases)
        for _ in range(3):  # initial try + two repairs
            if self.budget is not None:
                # Reserve before the call: remaining total budget and the per-case cap must
                # both cover input plus this call's output ceiling.  Repairs re-reserve.
                reservation = self.budget.reserve_for_call(system, user, budget, 0, case_id)
            payload = {"model": usage.model, "messages": messages, "temperature": 0.2, "max_tokens": budget}
            if self.plain_json:
                payload["messages"] = [*messages, {"role": "user", "content": "Reply with one JSON object that matches this JSON schema "
                                                   "exactly, and nothing else:\n" + json.dumps(schema.model_json_schema())[:6000]}]
            else:
                payload["response_format"] = {"type": "json_schema", "json_schema": {"name": schema.__name__, "schema": schema.model_json_schema()}}
            effort = self.deep_effort if agent in self.deep_agents else self.reasoning_effort
            if effort:
                payload["reasoning_effort"] = effort
            try:
                body = self._post(payload)
            except LLMError as exc:
                if str(exc) != "response_format refused":
                    raise
                continue   # same question again, schema in the prompt this time
            u = body.get("usage") or {}
            usage.prompt_tokens += u.get("prompt_tokens", 0)
            usage.completion_tokens += u.get("completion_tokens", 0)
            content = body["choices"][0]["message"].get("content") or ""
            if body["choices"][0].get("finish_reason") == "length":
                usage.repairs += 1
                budget = min(budget * 2, 32000)     # cut off mid-answer: the same question again with more room
                continue
            try:
                result = schema.model_validate(parse_json_object(content))
                usage.seconds = time.monotonic() - started
                if self.budget is not None:
                    self.budget.ledger.record(case_id, usage.prompt_tokens, usage.completion_tokens,
                                              usage.repairs, reservation)
                return result, usage
            except (ValueError, ValidationError) as exc:
                usage.repairs += 1
                messages += [{"role": "assistant", "content": content[:4000]},
                             {"role": "user", "content": f"That did not match the required JSON schema: {str(exc)[:800]}\n"
                                                         "Reply again with one corrected JSON object only."}]
        raise LLMError(f"{agent}: model did not return valid structured output after 3 attempts")


class MockProvider:
    """Deterministic stand-in. `script(agent, schema, context) -> dict` builds each reply from
    the structured context only, so runs are repeatable and need no model."""
    is_mock, is_external, name, model = True, False, "mock", "mock-extractive-v1"

    def __init__(self, script=None):
        from ngj.agents.mock_script import default_script
        self.script = script or default_script
        self.calls: list[dict] = []

    def complete(self, *, agent: str, system: str, user: str, schema: type[BaseModel],
                 context: dict | None = None, max_tokens: int = 2000, tier: str = "main",
                 case_id: str | None = None) -> tuple[BaseModel, Usage]:
        self.calls.append({"tier": tier, "agent": agent, "system": system, "user": user, "schema": schema.__name__,
                           "case_id": case_id})
        result = schema.model_validate(self.script(agent, schema, context or {}))
        return result, Usage(len(user) // 4, len(result.model_dump_json()) // 4, 0.0)


def get_provider():
    s = get_settings()
    if s.llm_provider == "mock":
        return MockProvider()
    # A funded validation run loads its machine-readable manifest from the environment.
    # The manifest fixes total budget, per-case cap, model and configuration before the
    # first call; nothing here is changed after results are read.
    budget = None
    manifest_path = os.environ.get("NGJ_VALIDATION_BUDGET")
    if manifest_path:
        try:
            manifest = json.loads(Path(manifest_path).read_text())
        except (OSError, json.JSONDecodeError) as exc:
            raise LLMError(f"NGJ_VALIDATION_BUDGET manifest {manifest_path} is unreadable: {exc}") from exc
        budget = TokenBudget(manifest)
    if s.llm_provider in ("ollama", "openai_compatible", "nvidia"):
        # nvidia: traced on one express case, the larger model spent 6,000 to 8,000 hidden reasoning tokens on every call at
        # the endpoint's default effort and at "low" alike (75 to 120 s a call, answers cut off at the limit); with "none" the
        # same calls take seconds. "none" is also how the local model runs, so the two are compared like for like. Set
        # NGJ_LLM_REASONING_EFFORT to change it.
        effort = s.llm_reasoning_effort or ("none" if s.llm_provider in ("ollama", "nvidia") else "")
        base, key, model, fast = s.llm_base_url, s.llm_api_key, s.llm_model, s.llm_model_fast
        if s.llm_provider == "nvidia":
            # Hosted NVIDIA endpoint. The key comes from the environment only (NGJ_LLM_API_KEY or NVIDIA_API_KEY); it is
            # never written to a file by this code and never logged. The larger model does the reasoning, the smaller
            # one the reading and structuring. If either is unavailable the run fails: nothing is swapped in for it.
            base = base if "localhost" not in base else "https://integrate.api.nvidia.com/v1"
            key = key or os.environ.get("NVIDIA_API_KEY", "")
            model = model or "nvidia/nemotron-3.5-super-vl-120b-a12b"
            fast = fast or "nvidia/nemotron-3.5-lightning-30b-a3b"
            if not key:
                raise LLMError("NGJ_LLM_PROVIDER=nvidia needs NGJ_LLM_API_KEY or NVIDIA_API_KEY in the environment")
        provider = OpenAICompatible(base, model, key, reasoning_effort=effort, fast_model=fast, timeout=s.llm_timeout_seconds,
                                    max_concurrency=s.llm_max_concurrency, requests_per_minute=s.llm_requests_per_minute,
                                    min_free_mb=s.llm_min_free_mb, budget=budget)
        # nvidia: the second evidence reader reasons before answering (blind set: 5 of 65 unsupported claims accepted without, 0 with)
        deep = s.llm_deep_agents or ("EvidenceReviewer" if s.llm_provider == "nvidia" else "")
        provider.deep_agents, provider.deep_effort = frozenset(x.strip() for x in deep.split(",") if x.strip()), s.llm_deep_effort
        try:
            available = provider.models()
        except (httpx.HTTPError, ValueError, KeyError) as exc:  # unreachable provider must fail the run, not strand it
            raise LLMError(f"cannot reach the model provider at {base}: {type(exc).__name__}") from exc
        if not available:
            raise LLMError("the configured provider lists no models")
        if not provider.model:
            raise LLMError(f"set NGJ_LLM_MODEL to one of: {', '.join(available[:20])}")
        if provider.fast_model not in available:
            raise LLMError(f"fast model {provider.fast_model!r} is not offered by the provider")
        if provider.model not in available:
            raise LLMError(f"model {provider.model!r} is not offered by the provider; available: {', '.join(available[:20])}")
        return provider
    raise LLMError(f"unknown NGJ_LLM_PROVIDER {s.llm_provider!r}")
