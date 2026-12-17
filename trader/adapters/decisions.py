"""Client for the Gemini Decisions API (gemini-decision-2): closed questions in, probabilities out.

Docs: https://aistudio.google.com/docs/decisions-api
One shared input plus several independent questions per request. It returns no text.
"""
import time

from trader.adapters.llm import LLMError, Usage, UsageCallback, post_json

URL = "https://generativelanguage.googleapis.com/v1beta/decisions"


class DecisionsClient:
    def __init__(self, api_key: str, model: str, on_usage: UsageCallback | None = None):
        self._key, self._model, self._on_usage = api_key, model, on_usage

    def ask(self, text: str, questions: dict, label: str = "") -> dict:
        """Returns the `answers` object, keyed by question name."""
        body = {"model": self._model, "input": text, "questions": questions}
        started = time.monotonic()
        data = post_json(URL, {"x-goog-api-key": self._key}, body)
        seconds = time.monotonic() - started
        answers = data.get("answers")
        if not answers:
            raise LLMError(f"Unexpected Decisions response: {str(data)[:300]}")
        if self._on_usage:
            tokens = data.get("usage", {}).get("total_input_tokens", 0)
            self._on_usage(Usage(label, self._model, tokens, 0, 0, seconds))
        return answers
