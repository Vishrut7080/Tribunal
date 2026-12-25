"""LLM access. OpenRouter client plus the error type the runner expects."""
import os

import httpx

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = os.environ.get("TRIBUNAL_MODEL", "openai/gpt-4o-mini")


class LLMError(Exception):
    """Provider failure: network error, bad status, timeout, empty reply."""


class OpenRouterClient:
    def __init__(self, api_key, model=DEFAULT_MODEL, timeout=90.0):
        if not api_key:
            raise LLMError("OPENROUTER_API_KEY is not set")
        self.api_key, self.model, self.timeout = api_key, model, timeout

    def complete(self, system, user, model=None):
        body = {"model": model or self.model,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": user}]}
        try:
            r = httpx.post(OPENROUTER_URL, json=body, timeout=self.timeout,
                           headers={"Authorization": f"Bearer {self.api_key}"})
        except httpx.HTTPError as e:
            raise LLMError(f"provider request failed: {type(e).__name__}: {e}")
        if r.status_code != 200:
            raise LLMError(f"provider returned HTTP {r.status_code}: {r.text[:200]}")
        try:
            text = r.json()["choices"][0]["message"]["content"]
        except (KeyError, IndexError, ValueError, TypeError):
            raise LLMError("provider reply had an unexpected shape")
        if not isinstance(text, str) or not text.strip():
            raise LLMError("provider returned an empty reply")
        return text


def client_from_env():
    return OpenRouterClient(os.environ.get("OPENROUTER_API_KEY"),
                            os.environ.get("TRIBUNAL_MODEL", DEFAULT_MODEL))
