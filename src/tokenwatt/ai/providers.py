"""LLM Provider abstraction for TokenWatt GenAI Assistant.

Supports:
1. Google Gemini (via google-genai or direct Google AI Studio REST endpoint)
2. OpenAI-compatible endpoints (Ollama, Groq, vLLM, OpenAI)
"""
from __future__ import annotations

import json
import os
import re
import time
from abc import ABC, abstractmethod
from typing import Any

import requests

EXTRACTION_SYSTEM_PROMPT = """You are an AI workload parameter extraction assistant for TokenWatt.
Extract structured parameters from the user's workload description into JSON.

CRITICAL RULES:
1. NEVER multiply request counts by tokens per request to compute daily token totals.
2. Copy numbers VERBATIM from text without expanding units or changing zeros!
   - If the text says "200M", "50M", "72k", "180 million", or "400,000,000", copy that exact token verbatim inside quotes (e.g. "200M", "50M", "72k", "180 million", "400,000,000" — digits, commas, k/M/B/million ONLY; NEVER expand "M" or "k" into zeros and never include words like "tokens").
   - For simple small numbers (e.g. 900, 180, 3.5, 400), emit plain JSON numbers.

FIELD RULES:
- model_mention: Model name mentioned (e.g. "Llama-3.1-70B-Instruct", "Qwen-2.5-7B-Instruct", "Mistral-7B-Instruct"), or null if NO model is stated. Never treat model size numbers (7B, 8B, 70B, 72B) as request or token counts.
- precision: "fp16", "bf16", "int8", "int4", "awq", or "fp8", or null if not stated (preserve "bf16" and "awq").
- utilization_percent: Target/average/sustained cluster utilization percentage (e.g. 60 for "60%"), or null if utilization is NOT stated (do NOT guess 50). Ignore peak surge percentages if a target/average utilization is stated.
- latency_s: Latency SLA in SECONDS (convert milliseconds: 800 ms -> 0.8), or null if not stated.

VOLUME RULES:
1. Use kind = "per_request" whenever a count/rate of discrete requests/events is given (requests, queries, conversations, emails, calls, tickets, lookups, reviews, summaries, alerts, logs, jobs, incidents, visits, articles, clauses) WITH per-item token length ("each", "per request", "per item", "N-token reply/answer", "average prompt/email length"), even if one token side (prompt OR completion) is unmentioned (set ONLY the unmentioned side to null). Never put million-token totals into "requests".
   - requests: Count or rate of requests/events (REQUIRED in per_request).
   - requests_period: "second", "minute", "hour", "day", "week", "month", or "year".
   - active_hours_per_day: Total daily operating hours if stated, else null. Sum multi-shift daily schedules ("two 6-hour shifts" -> 12, "three 8-hour shifts" -> 24, "10-hour window" -> 10, "24/7" -> 24).
   - active_days_per_week: Operating days per week if stated ("Monday through Friday" or "5 working days" -> 5, "Monday through Saturday" or "6 operating days" -> 6), else null.
   - prompt_tokens_per_request: Input/prompt/context tokens per item, or null ONLY if unmentioned.
   - completion_tokens_per_request: Output/completion/generated/drafted/reply/answer tokens per item (e.g. "180-token answer" -> 180), or null ONLY if unmentioned.

2. Use kind = "daily_totals" whenever aggregate input/output token totals are stated directly (e.g. "8,000,000 input tokens and 1,000,000 output tokens", "150,000,000 input tokens and 15,000,000 output tokens", "16,000,000 prompt tokens and 4,000,000 reasoning tokens") WITHOUT per-item token lengths ("each", "per request", "per query").
   - prompt_tokens: Total input/prompt/context token quantity copied verbatim (extract from "input tokens", "prompt tokens", or "context tokens"). NEVER set to null when input or prompt token count is stated!
   - completion_tokens: Total output/completion/generated/drafted/reasoning token quantity copied verbatim (extract from "output tokens", "completion tokens", "reasoning tokens", "drafted tokens"). NEVER set to null when output or completion token count is stated!
   - period: Shared period ("hour", "day", "week", "month", "year") when both share one period.
   - prompt_period / completion_period: Set only if input and output have different periods; else null.
   - active_hours_per_day / active_days_per_week: Operating hours/days if stated, else null.

EXAMPLES:
User: "Legal triage API handling 4.2 queries per second across two 6-hour shifts Monday through Saturday using Qwen-2.5-7B-Instruct in BF16. Average prompt is 900 tokens with a 180-token answer, 60% target utilization, 800 ms latency SLA."
JSON: {"model_mention": "Qwen-2.5-7B-Instruct", "precision": "bf16", "utilization_percent": 60, "latency_s": 0.8, "volume": {"kind": "per_request", "requests": 4.2, "requests_period": "second", "active_hours_per_day": 12, "active_days_per_week": 6, "prompt_tokens_per_request": 900, "completion_tokens_per_request": 180}}

User: "Automated alert classifier processing 72k alert logs each month across 5 working days per week. Each log averages 450 context tokens and produces 90 generated tokens."
JSON: {"model_mention": null, "precision": null, "utilization_percent": null, "latency_s": null, "volume": {"kind": "per_request", "requests": "72k", "requests_period": "month", "active_hours_per_day": null, "active_days_per_week": 5, "prompt_tokens_per_request": 450, "completion_tokens_per_request": 90}}

User: "Live lookup service handling 1,200 requests daily over a 10-hour window on Llama-3.1-8B-Instruct at INT8, 1,500 prompt tokens each, 55% utilization."
JSON: {"model_mention": "Llama-3.1-8B-Instruct", "precision": "int8", "utilization_percent": 55, "latency_s": null, "volume": {"kind": "per_request", "requests": "1,200", "requests_period": "day", "active_hours_per_day": 10, "active_days_per_week": null, "prompt_tokens_per_request": "1,500", "completion_tokens_per_request": null}}

User: "Enterprise ETL summarization running Monday through Friday pushes 12,000,000 input tokens and 500,000 output tokens each month on Llama-3.3-70B-Instruct in AWQ at 70% utilization, under 4s latency."
JSON: {"model_mention": "Llama-3.3-70B-Instruct", "precision": "awq", "utilization_percent": 70, "latency_s": 4.0, "volume": {"kind": "daily_totals", "prompt_tokens": "12,000,000", "completion_tokens": "500,000", "period": "month", "prompt_period": null, "completion_period": null, "active_hours_per_day": null, "active_days_per_week": 5}}
"""

_QUANTITY_SCHEMA = {"type": ["number", "string"]}

_NULLABLE_QUANTITY_SCHEMA = {"type": ["number", "string", "null"]}

_NULLABLE_PERIOD_SCHEMA = {
    "anyOf": [
        {"type": "string", "enum": ["hour", "day", "week", "month", "year"]},
        {"type": "null"},
    ]
}

WORKLOAD_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "model_mention": {"type": ["string", "null"]},
        "precision": {
            "anyOf": [
                {"type": "string", "enum": ["fp16", "bf16", "int8", "int4", "fp8", "awq"]},
                {"type": "null"},
            ]
        },
        "utilization_percent": {"type": ["number", "null"]},
        "latency_s": {"type": ["number", "null"]},
        "volume": {
            "anyOf": [
                {
                    "type": "object",
                    "properties": {
                        "kind": {"type": "string", "const": "per_request"},
                        "requests": _QUANTITY_SCHEMA,
                        "requests_period": {
                            "type": "string",
                            "enum": ["second", "minute", "hour", "day", "week", "month", "year"],
                        },
                        "active_hours_per_day": {"type": ["number", "null"]},
                        "active_days_per_week": {"type": ["number", "null"]},
                        "prompt_tokens_per_request": _NULLABLE_QUANTITY_SCHEMA,
                        "completion_tokens_per_request": _NULLABLE_QUANTITY_SCHEMA,
                    },
                    "required": [
                        "kind",
                        "requests",
                        "requests_period",
                        "active_hours_per_day",
                        "active_days_per_week",
                        "prompt_tokens_per_request",
                        "completion_tokens_per_request",
                    ],
                    "additionalProperties": False,
                },
                {
                    "type": "object",
                    "properties": {
                        "kind": {"type": "string", "const": "daily_totals"},
                        "prompt_tokens": _NULLABLE_QUANTITY_SCHEMA,
                        "completion_tokens": _NULLABLE_QUANTITY_SCHEMA,
                        "period": _NULLABLE_PERIOD_SCHEMA,
                        "prompt_period": _NULLABLE_PERIOD_SCHEMA,
                        "completion_period": _NULLABLE_PERIOD_SCHEMA,
                        "active_hours_per_day": {"type": ["number", "null"]},
                        "active_days_per_week": {"type": ["number", "null"]},
                    },
                    "required": [
                        "kind",
                        "prompt_tokens",
                        "completion_tokens",
                        "period",
                        "prompt_period",
                        "completion_period",
                        "active_hours_per_day",
                        "active_days_per_week",
                    ],
                    "additionalProperties": False,
                },
            ]
        },
    },
    "required": ["model_mention", "precision", "utilization_percent", "latency_s", "volume"],
    "additionalProperties": False,
}


class BaseLlmProvider(ABC):
    """Abstract base class for LLM providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider identifier."""
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Configured model identifier."""
        pass

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if environment credentials and endpoints are present."""
        pass

    @abstractmethod
    def complete(
        self,
        prompt: str,
        system: str | None = None,
        schema: dict[str, Any] | None = None,
    ) -> tuple[str | None, float]:
        """Submit prompt and return (raw_response_text, latency_sec)."""
        pass

    def extract(self, user_text: str) -> tuple[dict[str, Any] | None, str | None, float]:
        """Submit extraction prompt and return (parsed_json_dict, raw_response, latency_sec)."""
        prompt = f"User Workload Description:\n{user_text}"
        try:
            raw, latency = self.complete(prompt, system=EXTRACTION_SYSTEM_PROMPT, schema=WORKLOAD_JSON_SCHEMA)
        except TypeError:
            raw, latency = self.complete(f"{EXTRACTION_SYSTEM_PROMPT}\n\n{prompt}")
        if not raw:
            return None, raw, latency

        # Strip markdown fences if present
        cleaned = raw.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        elif cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

        try:
            parsed = json.loads(cleaned)
            if isinstance(parsed, dict):
                return parsed, raw, latency
        except json.JSONDecodeError:
            # Try extracting inner JSON if there is surrounding preamble
            m = re.search(r"\{.*\}", cleaned, re.DOTALL)
            if m:
                try:
                    parsed = json.loads(m.group(0))
                    if isinstance(parsed, dict):
                        return parsed, raw, latency
                except json.JSONDecodeError:
                    pass

        return None, raw, latency


class GeminiProvider(BaseLlmProvider):
    """Google Gemini provider (supports google-genai or REST fallback)."""

    def __init__(self) -> None:
        self._api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        self._model = os.environ.get("TOKENWATT_LLM_MODEL", "gemini-2.5-flash").strip()

    @property
    def name(self) -> str:
        return "gemini"

    @property
    def model_name(self) -> str:
        return self._model

    def is_configured(self) -> bool:
        return bool(self._api_key)

    def complete(
        self,
        prompt: str,
        system: str | None = None,
        schema: dict[str, Any] | None = None,
    ) -> tuple[str | None, float]:
        if not self.is_configured():
            return None, 0.0

        full_prompt = f"{system}\n\n{prompt}" if system else prompt
        t0 = time.time()
        # Attempt google-genai library if installed
        try:
            from google import genai  # type: ignore

            client = genai.Client(api_key=self._api_key)
            response = client.models.generate_content(
                model=self._model,
                contents=full_prompt,
            )
            lat = time.time() - t0
            return getattr(response, "text", str(response)), lat
        except ImportError:
            pass
        except Exception:
            return None, time.time() - t0

        # REST API fallback
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self._model}:generateContent?key={self._api_key}"
        headers = {"Content-Type": "application/json"}
        payload = {
            "contents": [{"parts": [{"text": full_prompt}]}],
            "generationConfig": {"temperature": 0.0, "responseMimeType": "application/json"},
        }
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=20)
            lat = time.time() - t0
            if resp.status_code == 200:
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return text, lat
            return None, lat
        except Exception:
            return None, time.time() - t0


class OpenAiCompatibleProvider(BaseLlmProvider):
    """Generic OpenAI-compatible provider (Ollama, Groq, vLLM, OpenAI, llama-cpp-python)."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        self._base_url = (base_url or os.environ.get("TOKENWATT_LLM_BASE_URL", "")).strip()
        self._api_key = (api_key or os.environ.get("TOKENWATT_LLM_API_KEY", "")).strip()
        self._model = (
            model
            or os.environ.get(
                "TOKENWATT_LLM_MODEL",
                "qwen2.5-3b-instruct" if ("8765" in self._base_url or "localhost" in self._base_url) else "llama-3.3-70b-versatile",
            )
        ).strip()

    @property
    def name(self) -> str:
        return "openai"

    @property
    def model_name(self) -> str:
        return self._model

    def is_configured(self) -> bool:
        return bool(self._base_url)

    def complete(
        self,
        prompt: str,
        system: str | None = None,
        schema: dict[str, Any] | None = None,
    ) -> tuple[str | None, float]:
        if not self.is_configured():
            return None, 0.0

        t0 = time.time()
        url = f"{self._base_url.rstrip('/')}/chat/completions"
        headers = {
            "Content-Type": "application/json",
        }
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": 0.0,
        }
        if schema:
            payload["response_format"] = {"type": "json_object", "schema": schema}
        else:
            payload["response_format"] = {"type": "json_object"}

        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=20)
            lat = time.time() - t0
            if resp.status_code == 200:
                data = resp.json()
                text = data["choices"][0]["message"]["content"]
                return text, lat
            if resp.status_code == 400 and schema:
                # Retry without schema if endpoint does not support grammar constraint
                payload["response_format"] = {"type": "json_object"}
                resp = requests.post(url, headers=headers, json=payload, timeout=20)
                lat = time.time() - t0
                if resp.status_code == 200:
                    data = resp.json()
                    text = data["choices"][0]["message"]["content"]
                    return text, lat
            return None, lat
        except Exception:
            return None, time.time() - t0


class LocalLlmProvider(OpenAiCompatibleProvider):
    """Local LLM provider hosted via llama-cpp-python server on 127.0.0.1:8765."""

    def __init__(self, base_url: str = "http://127.0.0.1:8765/v1") -> None:
        configured_url = os.environ.get("TOKENWATT_LLM_BASE_URL", base_url).strip()
        super().__init__(
            base_url=configured_url,
            api_key=os.environ.get("TOKENWATT_LLM_API_KEY", "").strip(),
            model=os.environ.get("TOKENWATT_LLM_MODEL", "qwen2.5-3b-instruct").strip(),
        )

    @property
    def name(self) -> str:
        return "local-llm"

    def is_configured(self) -> bool:
        if not self._base_url:
            return False
        try:
            resp = requests.get(f"{self._base_url.rstrip('/')}/models", timeout=1.0)
            return resp.status_code == 200
        except Exception:
            return False


def get_provider(name: str | None = None) -> BaseLlmProvider | None:
    """Resolve requested LLM provider or return None for rule-based extraction.

    Args:
        name: Explicit provider name ('rules', 'local-llm', 'openai', 'gemini'), or None to auto-detect.

    Returns:
        BaseLlmProvider instance (or None if 'rules').
    """
    if name == "rules":
        return None

    if name in ("local-llm", "local"):
        return LocalLlmProvider()

    if name == "gemini":
        return GeminiProvider()

    if name == "openai":
        return OpenAiCompatibleProvider()

    # Auto-detection:
    # 1. Prefer local LLM if running on 127.0.0.1:8765
    local = LocalLlmProvider()
    if local.is_configured():
        return local

    # 2. Check OpenAI-compatible custom URL
    openai = OpenAiCompatibleProvider()
    if openai.is_configured():
        return openai

    # 3. Check Gemini API key
    gemini = GeminiProvider()
    if gemini.is_configured():
        return gemini

    return None
