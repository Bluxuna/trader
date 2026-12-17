"""LLM clients. Both return a parsed JSON object, so agents do not care which provider is used.

Switch provider with LLM_PROVIDER=gemini|azure in .env.
Every call reports its token usage to an optional `on_usage` callback.
"""
import json
import logging
import re
import time
from dataclasses import dataclass
from typing import Callable, Protocol

import httpx

from trader.config import Settings

log = logging.getLogger(__name__)


class LLMError(RuntimeError):
    pass


@dataclass(frozen=True)
class Usage:
    label: str  # what the call was for, e.g. "prediction:BTC/USDT"
    model: str
    input_tokens: int
    output_tokens: int
    thinking_tokens: int
    seconds: float

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens + self.thinking_tokens


UsageCallback = Callable[[Usage], None]


class LLMClient(Protocol):
    def complete_json(self, system: str, user: str, label: str = "") -> dict: ...


def post_json(url: str, headers: dict, body: dict, attempts: int = 3) -> dict:
    """POST with a small retry for rate limits and temporary server errors."""
    last = "unknown error"
    for attempt in range(attempts):
        try:
            resp = httpx.post(url, headers=headers, json=body, timeout=120)
        except httpx.TransportError as exc:
            last = str(exc) or type(exc).__name__
        else:
            if resp.status_code < 400:
                return resp.json()
            last = f"HTTP {resp.status_code}: {resp.text[:300]}"
            if resp.status_code not in (429, 500, 502, 503, 504):
                break
        log.warning("LLM request failed (%s), attempt %d/%d", last, attempt + 1, attempts)
        time.sleep(2 ** (attempt + 1))
    raise LLMError(f"LLM request failed: {last}")


def _parse_json(text: str) -> dict:
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise LLMError(f"Model did not return valid JSON: {text[:200]}") from exc
    if not isinstance(data, dict):
        raise LLMError("Model JSON must be an object.")
    return data


class GeminiClient:
    def __init__(self, api_key: str, model: str, on_usage: UsageCallback | None = None):
        self._key, self._model, self._on_usage = api_key, model, on_usage

    def complete_json(self, system: str, user: str, label: str = "") -> dict:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self._model}:generateContent"
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
        }
        started = time.monotonic()
        data = post_json(url, {"x-goog-api-key": self._key}, body)
        seconds = time.monotonic() - started
        try:
            parts = data["candidates"][0]["content"]["parts"]
        except (KeyError, IndexError) as exc:
            raise LLMError(f"Unexpected Gemini response: {str(data)[:300]}") from exc
        if self._on_usage:
            u = data.get("usageMetadata", {})
            self._on_usage(
                Usage(
                    label, self._model,
                    u.get("promptTokenCount", 0),
                    u.get("candidatesTokenCount", 0),
                    u.get("thoughtsTokenCount", 0),
                    seconds,
                )
            )
        return _parse_json("".join(p.get("text", "") for p in parts if not p.get("thought")))


class AzureOpenAIClient:
    def __init__(self, endpoint: str, api_key: str, deployment: str, api_version: str,
                 on_usage: UsageCallback | None = None):
        self._url = f"{endpoint}/openai/deployments/{deployment}/chat/completions?api-version={api_version}"
        self._key, self._model, self._on_usage = api_key, deployment, on_usage

    def complete_json(self, system: str, user: str, label: str = "") -> dict:
        body = {
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "response_format": {"type": "json_object"},
        }
        started = time.monotonic()
        data = post_json(self._url, {"api-key": self._key}, body)
        seconds = time.monotonic() - started
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as exc:
            raise LLMError(f"Unexpected Azure response: {str(data)[:300]}") from exc
        if self._on_usage:
            u = data.get("usage", {})
            thinking = u.get("completion_tokens_details", {}).get("reasoning_tokens", 0)
            self._on_usage(
                Usage(label, self._model, u.get("prompt_tokens", 0),
                      u.get("completion_tokens", 0) - thinking, thinking, seconds)
            )
        return _parse_json(text)


def build_llm(s: Settings, on_usage: UsageCallback | None = None) -> LLMClient:
    if s.llm_provider == "gemini":
        if not s.gemini_api_key:
            raise SystemExit("Set GEMINI_API_KEY in .env")
        return GeminiClient(s.gemini_api_key, s.gemini_model, on_usage)
    if s.llm_provider == "azure":
        if not (s.azure_endpoint and s.azure_api_key and s.azure_deployment):
            raise SystemExit("Set AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY and AZURE_OPENAI_DEPLOYMENT in .env")
        return AzureOpenAIClient(s.azure_endpoint, s.azure_api_key, s.azure_deployment, s.azure_api_version, on_usage)
    raise SystemExit(f"Unknown LLM_PROVIDER '{s.llm_provider}'. Use 'gemini' or 'azure'.")
