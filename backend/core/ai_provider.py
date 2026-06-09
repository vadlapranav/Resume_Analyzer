"""
AI Provider Abstraction Layer
==============================
Provider-agnostic interface for LLM calls.

Supports: Google Gemini, OpenAI, Anthropic Claude.

Why an abstraction layer?
  - Swap providers by changing one env var (AI_PROVIDER)
  - Consistent interface: generate(prompt, schema) → JSON
  - Centralized retry logic and error handling
  - No vendor lock-in

Usage:
    from backend.core.ai_provider import get_ai_provider
    ai = get_ai_provider()
    result = ai.generate(prompt, response_schema)
"""

import json
import re
import time
import logging
from abc import ABC, abstractmethod
from typing import Any

from backend.config import (
    AI_PROVIDER, GEMINI_API_KEY, GEMINI_MODEL,
    OPENAI_API_KEY, OPENAI_MODEL,
    CLAUDE_API_KEY, CLAUDE_MODEL,
)

logger = logging.getLogger(__name__)


class AIProvider(ABC):
    """Abstract base class for AI providers."""

    @abstractmethod
    def generate(self, prompt: str, max_tokens: int = 4096) -> str:
        """Generate text from a prompt. Returns raw string."""
        pass

    def generate_json(self, prompt: str, max_tokens: int = 4096) -> dict:
        """
        Generate structured JSON from a prompt.
        Includes retry logic and JSON extraction from markdown fences.
        """
        # Append JSON instruction to prompt
        full_prompt = (
            prompt
            + "\n\nIMPORTANT: Respond ONLY with valid JSON. "
            "No markdown fences, no prose, no explanation. Just the JSON object."
        )

        max_retries = 3
        for attempt in range(max_retries):
            try:
                raw = self.generate(full_prompt, max_tokens)
                return self._extract_json(raw)
            except (json.JSONDecodeError, ValueError) as e:
                logger.warning(
                    f"JSON parse attempt {attempt + 1}/{max_retries} failed: {e}"
                )
                if attempt < max_retries - 1:
                    time.sleep(1 * (attempt + 1))
                else:
                    logger.error(f"All JSON parse attempts failed. Raw output: {raw[:500]}")
                    raise ValueError(f"Failed to parse AI response as JSON after {max_retries} attempts") from e

    @staticmethod
    def _extract_json(text: str) -> dict:
        """
        Extract JSON from AI response, handling markdown fences and extra text.
        """
        text = text.strip()

        # Try direct parse first
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Try extracting from markdown code fences
        json_match = re.search(r'```(?:json)?\s*\n?(.*?)\n?\s*```', text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group(1).strip())

        # Try finding JSON object boundaries
        brace_start = text.find('{')
        brace_end = text.rfind('}')
        if brace_start != -1 and brace_end != -1 and brace_end > brace_start:
            return json.loads(text[brace_start:brace_end + 1])

        # Try finding JSON array boundaries
        bracket_start = text.find('[')
        bracket_end = text.rfind(']')
        if bracket_start != -1 and bracket_end != -1 and bracket_end > bracket_start:
            return json.loads(text[bracket_start:bracket_end + 1])

        raise ValueError(f"No valid JSON found in response: {text[:200]}")


class GeminiProvider(AIProvider):
    """Google Gemini AI Provider."""

    def __init__(self):
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not set in .env")
        self.api_key = GEMINI_API_KEY
        self.model = GEMINI_MODEL
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"

    def generate(self, prompt: str, max_tokens: int = 4096) -> str:
        import urllib.request
        import urllib.error

        url = f"{self.base_url}/models/{self.model}:generateContent?key={self.api_key}"

        payload = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "maxOutputTokens": max_tokens,
                "temperature": 0.3,
            }
        })

        req = urllib.request.Request(
            url,
            data=payload.encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["candidates"][0]["content"]["parts"][0]["text"]
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8") if e.fp else ""
            logger.error(f"Gemini API error {e.code}: {error_body[:300]}")
            raise RuntimeError(f"Gemini API error {e.code}: {error_body[:200]}") from e
        except Exception as e:
            logger.error(f"Gemini request failed: {e}")
            raise


class OpenAIProvider(AIProvider):
    """OpenAI GPT Provider."""

    def __init__(self):
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY not set in .env")
        self.api_key = OPENAI_API_KEY
        self.model = OPENAI_MODEL

    def generate(self, prompt: str, max_tokens: int = 4096) -> str:
        import urllib.request

        url = "https://api.openai.com/v1/chat/completions"

        payload = json.dumps({
            "model": self.model,
            "messages": [
                {"role": "system", "content": "You are an expert ATS resume optimizer. Always respond with valid JSON only."},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": max_tokens,
            "temperature": 0.3,
        })

        req = urllib.request.Request(
            url,
            data=payload.encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]


class GrokProvider(AIProvider):
    """Grok / Groq / Custom OpenAI Compatible Provider."""

    def __init__(self):
        from backend.config import GROK_API_KEY, GROK_MODEL, GROK_BASE_URL
        if not GROK_API_KEY:
            raise ValueError("GROK_API_KEY not set in .env")
        self.api_key = GROK_API_KEY
        self.model = GROK_MODEL
        self.base_url = GROK_BASE_URL

    def generate(self, prompt: str, max_tokens: int = 4096) -> str:
        import urllib.request
        import urllib.error

        payload = json.dumps({
            "model": self.model,
            "messages": [
                {"role": "system", "content": "You are an expert ATS resume optimizer. Always respond with valid JSON only."},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": max_tokens,
            "temperature": 0.3,
        })

        req = urllib.request.Request(
            self.base_url,
            data=payload.encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8") if e.fp else ""
            logger.error(f"Grok/Groq API error {e.code}: {error_body[:300]}")
            raise RuntimeError(f"Grok/Groq API error {e.code}: {error_body[:200]}") from e
        except Exception as e:
            logger.error(f"Grok/Groq request failed: {e}")
            raise


class ClaudeProvider(AIProvider):
    """Anthropic Claude Provider."""

    def __init__(self):
        if not CLAUDE_API_KEY:
            raise ValueError("CLAUDE_API_KEY not set in .env")
        self.api_key = CLAUDE_API_KEY
        self.model = CLAUDE_MODEL

    def generate(self, prompt: str, max_tokens: int = 4096) -> str:
        import urllib.request

        url = "https://api.anthropic.com/v1/messages"

        payload = json.dumps({
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
        })

        req = urllib.request.Request(
            url,
            data=payload.encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
            },
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["content"][0]["text"]


# ── Singleton Provider ─────────────────────────────────────
_provider_instance: AIProvider | None = None


def get_ai_provider() -> AIProvider:
    """
    Get the configured AI provider (singleton).
    Provider is determined by AI_PROVIDER env var.
    """
    global _provider_instance
    if _provider_instance is not None:
        return _provider_instance

    providers = {
        "gemini": GeminiProvider,
        "openai": OpenAIProvider,
        "claude": ClaudeProvider,
        "grok": GrokProvider,
    }

    provider_name = AI_PROVIDER.lower()
    if provider_name not in providers:
        raise ValueError(
            f"Unknown AI provider: '{provider_name}'. "
            f"Choose from: {', '.join(providers.keys())}"
        )

    logger.info(f"Initializing AI provider: {provider_name}")
    _provider_instance = providers[provider_name]()
    return _provider_instance


def reset_provider():
    """Reset the singleton (for testing or provider switching)."""
    global _provider_instance
    _provider_instance = None
