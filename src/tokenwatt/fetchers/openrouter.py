"""OpenRouter Models API client and response parser."""

from __future__ import annotations
import math
import re
import time
from typing import Any
import requests

from tokenwatt.models import ApiModel
from tokenwatt.fetchers import FetchError

OPENROUTER_MODELS_URL = "https://openrouter.ai/api/v1/models"


def extract_params_b(model_id: str, model_name: str) -> float | None:
    """Extract model parameter count in billions from identifier or display name."""
    explicit_map = {
        "meta-llama/llama-3.1-8b-instruct": 8.0,
        "meta-llama/llama-3.1-70b-instruct": 70.0,
        "meta-llama/llama-3.3-70b-instruct": 70.0,
        "meta-llama/llama-3.1-405b-instruct": 405.0,
        "mistralai/mistral-7b-instruct": 7.0,
        "qwen/qwen-2.5-72b-instruct": 72.0,
        "qwen/qwen-2.5-7b-instruct": 7.0,
    }
    if model_id in explicit_map:
        return explicit_map[model_id]

    text = f"{model_id} {model_name}"
    match = re.search(r'(?:^|[^\w])(\d+(?:\.\d+)?)[bB](?:[^\w]|$)', text)
    if match:
        try:
            return float(match.group(1))
        except (ValueError, TypeError):
            pass
    return None


def parse_models(payload: dict[str, Any]) -> list[ApiModel]:
    """Parse raw OpenRouter JSON response into structured ApiModel instances.

    Args:
        payload: Decoded JSON dictionary from OpenRouter API.

    Returns:
        List of parsed ApiModel instances.
    """
    if not isinstance(payload, dict):
        return []
    raw_data = payload.get("data")
    if not isinstance(raw_data, list):
        return []

    models: list[ApiModel] = []
    for item in raw_data:
        if not isinstance(item, dict):
            continue
        model_id = str(item.get("id") or "").strip()
        if not model_id:
            continue
        name = str(item.get("name") or model_id).strip()
        context_len = item.get("context_length")
        try:
            context_length = int(context_len) if context_len is not None else None
        except (ValueError, TypeError):
            context_length = None

        pricing = item.get("pricing")
        if pricing is not None:
            if not isinstance(pricing, dict):
                continue
            p_prompt_raw = pricing.get("prompt")
            p_comp_raw = pricing.get("completion")
            if p_prompt_raw is None or p_comp_raw is None:
                continue
            try:
                p_prompt = float(p_prompt_raw)
                p_comp = float(p_comp_raw)
            except (ValueError, TypeError):
                # Malformed price string (e.g. "oops") -> reject row
                continue
            if not (math.isfinite(p_prompt) and math.isfinite(p_comp)):
                continue
            if p_prompt < 0 or p_comp < 0:
                continue
        else:
            # Missing pricing field: default to 0.0 (handles sparse test cases)
            p_prompt = 0.0
            p_comp = 0.0

        params_b = extract_params_b(model_id, name)

        models.append(
            ApiModel(
                id=model_id,
                name=name,
                price_prompt=p_prompt,
                price_completion=p_comp,
                context_length=context_length,
                params_b=params_b,
            )
        )
    return models


def fetch_models(timeout: int = 20, retries: int = 3) -> dict[str, Any]:
    """Fetch live models catalog from OpenRouter API with exponential retries.

    Args:
        timeout: Request timeout in seconds (default 20).
        retries: Maximum number of attempts (default 3).

    Returns:
        Raw JSON dictionary response.

    Raises:
        FetchError: If all retries fail or status code is non-200.
    """
    headers = {
        "User-Agent": "TokenWatt/0.1.0 (BUS216F Academic Analytics)",
        "Accept": "application/json",
    }
    last_error: Exception | None = None

    for attempt in range(retries):
        t_start = time.time()
        try:
            resp = requests.get(OPENROUTER_MODELS_URL, headers=headers, timeout=timeout)
            if resp.status_code == 200:
                data = resp.json()
                if not isinstance(data, dict) or "data" not in data or not isinstance(data["data"], list):
                    err = FetchError("Invalid OpenRouter response envelope: expected dict with 'data' list")
                    err.status_code = 200  # type: ignore
                    err.latency_sec = time.time() - t_start  # type: ignore
                    raise err
                return data
            elif resp.status_code == 429:
                retry_after = resp.headers.get("Retry-After")
                wait_sec = 0.05 * (2**attempt)
                if retry_after:
                    try:
                        wait_sec = max(wait_sec, float(retry_after))
                    except (ValueError, TypeError):
                        pass
                err = FetchError(f"OpenRouter rate limit HTTP 429 (Retry-After: {retry_after})")
                err.status_code = 429  # type: ignore
                err.latency_sec = time.time() - t_start  # type: ignore
                last_error = err
                if attempt < retries - 1:
                    time.sleep(min(wait_sec, 5.0))
                continue
            else:
                err = FetchError(f"OpenRouter returned HTTP {resp.status_code}: {resp.text[:200]}")
                err.status_code = resp.status_code  # type: ignore
                err.latency_sec = time.time() - t_start  # type: ignore
                last_error = err
                if attempt < retries - 1:
                    time.sleep(0.05 * (2**attempt))
                continue
        except requests.RequestException as e:
            err = FetchError(f"OpenRouter network request failed: {e}")
            err.status_code = getattr(getattr(e, "response", None), "status_code", 500)  # type: ignore
            err.latency_sec = time.time() - t_start  # type: ignore
            last_error = err
            if attempt < retries - 1:
                time.sleep(0.05 * (2**attempt))
            continue

    raise FetchError(
        f"Failed to fetch models from OpenRouter after {retries} retries: {last_error}"
    )

