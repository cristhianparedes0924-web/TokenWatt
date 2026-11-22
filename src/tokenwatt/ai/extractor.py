"""High-level workload extraction orchestrator with LLM and rule-based fallback."""
from __future__ import annotations

import json
import math
import re
import sqlite3
import time
from typing import Any

from tokenwatt import storage
from tokenwatt.ai.normalize import is_null_model_mention, normalize_workload, parse_number
from tokenwatt.ai.providers import BaseLlmProvider, get_provider
from tokenwatt.ai.rules import extract_model_id, extract_workload_rules, resolve_model_mention
from tokenwatt.ai.schemas import ExtractedWorkload


def _validate_optional_schedule_field(
    vol: dict[str, Any],
    key: str,
    max_val: float,
) -> tuple[bool, str | None]:
    val = vol.get(key)
    if val is None:
        return True, None
    f_val = parse_number(val)
    if f_val is None or not math.isfinite(f_val):
        return False, f"Non-numeric or non-finite {key}: {val!r}"
    if f_val < 0 or f_val > max_val:
        return False, f"Out-of-range {key}: {f_val} (must be within [0, {max_val:g}])"
    return True, None


def validate_extracted_payload(
    parsed: dict[str, Any],
    conn: sqlite3.Connection | None = None,
) -> tuple[bool, str | None]:
    """Strictly validate parsed LLM payload fields (Finding 3).

    Supports both:
    1. Structured schema with 'volume' ({kind: 'daily_totals'|'per_request', ...})
    2. Legacy flat schema ({'tokens_in_per_day': ..., 'tokens_out_per_day': ...})

    Preserves partial extractions when one token side is explicitly None (missing
    in the source text) and the other side is positive and valid, while rejecting
    negative, non-finite, non-numeric, zero+zero, or unrecognized non-empty model strings.

    Returns:
        (is_valid, rejection_reason).
    """
    if not isinstance(parsed, dict):
        return False, "Payload is not a dictionary"

    # 0. Model mention validation: allow None/null-like, reject malformed/unrecognized non-empty model strings
    raw_model = parsed.get("model_mention")
    if raw_model is None and "model_id" in parsed:
        raw_model = parsed.get("model_id")
    if raw_model is not None:
        if not isinstance(raw_model, str):
            return False, f"Invalid model_mention type: {type(raw_model).__name__}"
        if not is_null_model_mention(raw_model):
            if resolve_model_mention(raw_model, conn=conn) is None:
                return False, f"Unrecognized or malformed model mention: {raw_model!r}"

    # 1. Volume validation
    if "volume" in parsed and isinstance(parsed["volume"], dict):
        vol = parsed["volume"]
        kind = vol.get("kind")
        if kind not in {"daily_totals", "per_request"}:
            return False, f"Invalid volume kind: {kind!r} (must be 'daily_totals' or 'per_request')"

        ok_h, err_h = _validate_optional_schedule_field(vol, "active_hours_per_day", 24.0)
        if not ok_h:
            return False, err_h
        ok_d, err_d = _validate_optional_schedule_field(vol, "active_days_per_week", 7.0)
        if not ok_d:
            return False, err_d

        if kind == "per_request":
            req = vol.get("requests")
            p_in = vol.get("prompt_tokens_per_request")
            p_out = vol.get("completion_tokens_per_request")

            f_req = parse_number(req)
            if req is None or f_req is None:
                return False, f"Missing or non-numeric per_request requests: {req!r}"
            if f_req <= 0:
                return False, f"Non-positive per_request requests: {f_req}"

            if p_in is not None:
                f_in = parse_number(p_in)
                if f_in is None:
                    return False, f"Non-numeric or non-finite prompt_tokens_per_request: {p_in!r}"
                if f_in < 0:
                    return False, f"Negative prompt_tokens_per_request: {f_in}"
            else:
                f_in = None

            if p_out is not None:
                f_out = parse_number(p_out)
                if f_out is None:
                    return False, f"Non-numeric or non-finite completion_tokens_per_request: {p_out!r}"
                if f_out < 0:
                    return False, f"Negative completion_tokens_per_request: {f_out}"
            else:
                f_out = None

            if ((f_in or 0.0) + (f_out or 0.0)) <= 0:
                return False, f"Zero or missing per_request token volume: req={f_req}, in={p_in!r}, out={p_out!r}"

        elif kind == "daily_totals":
            t_in = vol.get("prompt_tokens")
            t_out = vol.get("completion_tokens")

            if t_in is not None:
                f_in = parse_number(t_in)
                if f_in is None:
                    return False, f"Non-numeric or non-finite prompt_tokens: {t_in!r}"
                if f_in < 0:
                    return False, f"Negative daily_totals prompt_tokens: {f_in}"
            else:
                f_in = None

            if t_out is not None:
                f_out = parse_number(t_out)
                if f_out is None:
                    return False, f"Non-numeric or non-finite completion_tokens: {t_out!r}"
                if f_out < 0:
                    return False, f"Negative daily_totals completion_tokens: {f_out}"
            else:
                f_out = None

            if ((f_in or 0.0) + (f_out or 0.0)) <= 0:
                return False, f"Total daily token volume is zero or missing (in={t_in!r}, out={t_out!r})"

    elif "tokens_in_per_day" in parsed and "tokens_out_per_day" in parsed:
        # Legacy flat format
        t_in = parsed["tokens_in_per_day"]
        t_out = parsed["tokens_out_per_day"]
        if isinstance(t_in, bool) or isinstance(t_out, bool):
            return False, f"Invalid boolean token counts: in={t_in!r}, out={t_out!r}"
        try:
            f_in = float(t_in)
            f_out = float(t_out)
        except (ValueError, TypeError):
            return False, f"Non-numeric token counts: in={t_in!r}, out={t_out!r}"

        if not (math.isfinite(f_in) and math.isfinite(f_out)):
            return False, f"Non-finite token values: in={f_in}, out={f_out}"

        if f_in < 0 or f_out < 0:
            return False, f"Negative token values: in={f_in}, out={f_out}"

        if f_in + f_out <= 0:
            return False, f"Total daily token volume is zero or negative ({f_in + f_out})"
    else:
        return False, "Missing required 'volume' object or token volume keys"

    # 2. Utilization validation
    u_pct = parsed.get("utilization_percent")
    u_dec = parsed.get("utilization")
    if isinstance(u_pct, bool) or isinstance(u_dec, bool):
        return False, "Boolean utilization is invalid"
    if u_pct is not None:
        try:
            f_u = float(u_pct) / 100.0
        except (ValueError, TypeError):
            return False, f"Non-numeric utilization_percent: {u_pct!r}"
    elif u_dec is not None:
        try:
            f_u = float(u_dec)
            if 1.0 < f_u <= 100.0:
                f_u = f_u / 100.0
        except (ValueError, TypeError):
            return False, f"Non-numeric utilization: {u_dec!r}"
    else:
        f_u = None

    if f_u is not None:
        if not math.isfinite(f_u):
            return False, f"Non-finite utilization: {f_u}"
        if f_u <= 0 or f_u > 1.0:
            return False, f"Out-of-range utilization {f_u} (must be within [0.05, 1.00])"

    # 3. Precision validation
    p = parsed.get("precision")
    if p is not None:
        if not isinstance(p, str):
            return False, f"Precision must be a string: {p!r}"
        norm_p = p.strip().lower()
        if norm_p in {"default", "standard", "none", "null", ""}:
            parsed["precision"] = "fp16"
            norm_p = "fp16"
        valid_precisions = {"fp16", "int8", "int4", "fp8", "bf16", "awq"}
        if norm_p not in valid_precisions:
            return False, f"Invalid precision value: {p!r}"

    # 4. Latency validation (supports latency_s, target_latency_s, latency_ms, or '<num> ms')
    lat = parsed.get("latency_s")
    if lat is None:
        lat = parsed.get("target_latency_s")
    if lat is not None:
        if isinstance(lat, bool):
            return False, f"Invalid boolean latency: {lat!r}"
        if isinstance(lat, str) and ("ms" in lat.lower() or "milli" in lat.lower()):
            num_m = re.search(r"(-?\d+(?:\.\d+)?)", lat)
            if not num_m:
                return False, f"Non-numeric target_latency_s: {lat!r}"
            f_lat = float(num_m.group(1)) / 1000.0
        else:
            try:
                f_lat = float(lat)
            except (ValueError, TypeError):
                return False, f"Non-numeric target_latency_s: {lat!r}"
        if not math.isfinite(f_lat):
            return False, f"Non-finite target_latency_s: {f_lat}"
        if f_lat <= 0:
            return False, f"Non-positive target latency: {f_lat}"
    elif parsed.get("latency_ms") is not None:
        lat_ms = parsed.get("latency_ms")
        if isinstance(lat_ms, bool):
            return False, f"Invalid boolean latency_ms: {lat_ms!r}"
        try:
            f_ms = float(lat_ms)
        except (ValueError, TypeError):
            return False, f"Non-numeric latency_ms: {lat_ms!r}"
        if not math.isfinite(f_ms) or f_ms <= 0:
            return False, f"Non-positive or non-finite latency_ms: {f_ms}"

    return True, None


def extract_workload(
    text: str,
    provider_name: str | None = None,
    conn: sqlite3.Connection | None = None,
) -> ExtractedWorkload:
    """Extract structured workload parameters from plain English.

    Uses configured LLM provider (Gemini or OpenAI-compatible) if available,
    falling back automatically to deterministic rule-based regex parsing.
    All calls are audited in the ai_log database table.

    Args:
        text: User plain-English workload description.
        provider_name: Optional provider ('rules', 'local-llm', 'gemini', 'openai').
        conn: Optional SQLite connection for audit logging.

    Returns:
        Validated ExtractedWorkload instance.
    """
    provider = get_provider(provider_name)
    raw_response: str | None = None
    latency_sec = 0.0
    is_fallback = False
    fallback_reason: str | None = None
    extracted: ExtractedWorkload | None = None

    if provider is not None and provider.is_configured():
        t0 = time.time()
        try:
            parsed_dict, raw_response, latency_sec = provider.extract(text)
        except Exception as exc:
            is_fallback = True
            fallback_reason = f"Provider exception: {exc}"
            parsed_dict = None
            latency_sec = time.time() - t0

        if parsed_dict:
            is_valid, reason = validate_extracted_payload(parsed_dict, conn=conn)
            if is_valid:
                try:
                    extracted = normalize_workload(
                        parsed_dict,
                        original_text=text,
                        extraction_method=provider.name,
                        conn=conn,
                    )
                    # Preserve provider attribution in notes while keeping audit trail
                    if extracted.notes:
                        extracted.notes = f"{extracted.notes} (via {provider.name}:{provider.model_name})"
                    else:
                        extracted.notes = f"Extracted via LLM ({provider.name}:{provider.model_name})"
                except Exception as exc:
                    is_fallback = True
                    fallback_reason = f"Construction error: {exc}"
            else:
                is_fallback = True
                fallback_reason = reason
        else:
            if not is_fallback:
                is_fallback = True
                fallback_reason = "Empty or unparseable JSON from provider"
    else:
        # Provider unconfigured or explicit 'rules' requested
        if provider_name and provider_name != "rules":
            is_fallback = True
            fallback_reason = f"Provider '{provider_name}' not configured"

    # Fallback to rule-based extractor
    if extracted is None:
        t0 = time.time()
        extracted = extract_workload_rules(text, conn=conn)
        rule_latency = time.time() - t0
        latency_sec = rule_latency if latency_sec == 0.0 else latency_sec

    # Log to ai_log audit table if DB connection is active
    if conn is not None:
        try:
            if provider is not None and not is_fallback:
                model_used_label = f"{provider.name}:{provider.model_name}"
            elif provider is not None and is_fallback:
                model_used_label = f"{provider.name}:{provider.model_name}->rules (fallback: {fallback_reason})"
            elif provider_name and provider_name != "rules":
                model_used_label = f"{provider_name}->rules (unconfigured)"
            else:
                model_used_label = "rules"

            storage.log_ai_call(
                conn=conn,
                prompt=text,
                model_used=model_used_label,
                raw_response=raw_response,
                parsed_json=extracted.to_json(),
                is_fallback=is_fallback,
                latency_sec=latency_sec,
            )
        except Exception:
            # Audit logging failure should never crash the user workflow
            pass

    return extracted
