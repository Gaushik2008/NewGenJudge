"""Model providers behind one interface.

`OpenAICompatible` talks to any /v1/chat/completions endpoint (Ollama, NVIDIA NIM, Nebius, ...).
`MockProvider` is deterministic and everything it produces is labelled mock.
A provider failure raises; nothing downstream substitutes invented output for a failed call.
"""
import json
import re
import time
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel, ValidationError

from ngj.shared.config import get_settings


class LLMError(RuntimeError):
    pass


class BudgetExceeded(LLMError):
    pass


@dataclass
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    seconds: float = 0.0
    repairs: int = 0  # times the model had to be asked again for valid structured output

    @property
    def total(self) -> int:
        return self.prompt_tokens + self.completion_tokens


def parse_json_object(text: str) -> dict:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no JSON object in model output")
    return json.loads(text[start:end + 1])


class OpenAICompatible:
    is_mock = False

    def __init__(self, base_url: str, model: str, api_key: str = "", timeout: float = 900,
                 client: httpx.Client | None = None, reasoning_effort: str = "", fast_model: str = ""):
        self.base_url, self.model, self.reasoning_effort = base_url.rstrip("/"), model, reasoning_effort
        self.fast_model = fast_model or model
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self.client = client or httpx.Client(timeout=timeout, headers=headers)
        self._failures, self._open_until = 0, 0.0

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
        last: Exception | None = None
        for attempt in range(3):
            try:
                r = self.client.post(f"{self.base_url}/chat/completions", json=payload)
                if r.status_code in (429, 500, 502, 503, 504):
                    raise httpx.HTTPStatusError(f"HTTP {r.status_code}", request=r.request, response=r)
                r.raise_for_status()
                self._failures = 0
                return r.json()
            except (httpx.HTTPError, ValueError) as exc:
                last = exc
                time.sleep(min(2 ** attempt, 8))
        self._failures += 1
        if self._failures >= 3:
            self._open_until = time.monotonic() + 60
        raise LLMError(f"provider call failed: {last!r}")

    def complete(self, *, agent: str, system: str, user: str, schema: type[BaseModel],
                 context: dict | None = None, max_tokens: int = 2000, tier: str = "main") -> tuple[BaseModel, Usage]:
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        usage, started = Usage(), time.monotonic()
        for _ in range(3):  # initial try + two repairs
            payload = {
                "model": self.fast_model if tier == "fast" else self.model, "messages": messages,
                "temperature": 0.2, "max_tokens": max_tokens,
                "response_format": {"type": "json_schema", "json_schema": {
                    "name": schema.__name__, "schema": schema.model_json_schema()}},
            }
            if self.reasoning_effort:
                payload["reasoning_effort"] = self.reasoning_effort
            body = self._post(payload)
            u = body.get("usage") or {}
            usage.prompt_tokens += u.get("prompt_tokens", 0)
            usage.completion_tokens += u.get("completion_tokens", 0)
            content = body["choices"][0]["message"].get("content") or ""
            try:
                result = schema.model_validate(parse_json_object(content))
                usage.seconds = time.monotonic() - started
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
                 context: dict | None = None, max_tokens: int = 2000, tier: str = "main") -> tuple[BaseModel, Usage]:
        self.calls.append({"tier": tier, "agent": agent, "system": system, "user": user, "schema": schema.__name__})
        result = schema.model_validate(self.script(agent, schema, context or {}))
        return result, Usage(len(user) // 4, len(result.model_dump_json()) // 4, 0.0)


def get_provider():
    s = get_settings()
    if s.llm_provider == "mock":
        return MockProvider()
    if s.llm_provider in ("ollama", "openai_compatible"):
        effort = s.llm_reasoning_effort or ("none" if s.llm_provider == "ollama" else "")
        provider = OpenAICompatible(s.llm_base_url, s.llm_model, s.llm_api_key, reasoning_effort=effort,
                                    fast_model=s.llm_model_fast)
        try:
            available = provider.models()
        except (httpx.HTTPError, ValueError, KeyError) as exc:  # unreachable provider must fail the run, not strand it
            raise LLMError(f"cannot reach the model provider at {s.llm_base_url}: {type(exc).__name__}") from exc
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
