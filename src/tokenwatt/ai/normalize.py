"""Workload Volume Normalization Engine for TokenWatt.

Adheres to SPEC Section 7.1: The LLM/rule extractor only extracts quantities
stated in the text (requests, tokens per request, shift hours, direct totals).
Python computes the daily token totals deterministically and produces an
auditable mathematical trace.

Mathematical Formulas:
----------------------
1. Daily Totals (kind = 'daily_totals'):
   T_in_day  = T_in_raw * multiplier(period)
   T_out_day = T_out_raw * multiplier(period)
   Where:
     period == 'day':    multiplier = 1.0
     period == 'hour':   multiplier = active_hours (default 24.0)
     period == 'minute': multiplier = 60.0 * active_hours (default 1,440.0)
     period == 'second': multiplier = 3600.0 * active_hours (default 86,400.0)
     period == 'week':   multiplier = 1.0 / active_days (default 1/7.0)
     period == 'month':  multiplier = 1.0 / 30.0
     period == 'year':   multiplier = 1.0 / 365.0

2. Per-Request Volume (kind = 'per_request'):
   R_day = R_raw * rate_multiplier(requests_period, active_hours, active_days)
   T_in_day  = R_day * P_in
   T_out_day = R_day * P_out
   Where:
     requests_period == 'day':    R_day = R_raw
     requests_period == 'hour':   R_day = R_raw * active_hours (default 24.0)
     requests_period == 'minute': R_day = R_raw * 60.0 * active_hours (default 24.0)
     requests_period == 'second': R_day = R_raw * 3600.0 * active_hours (default 24.0)
     requests_period == 'week':   R_day = R_raw / active_days (default 7.0)
     requests_period == 'month':  R_day = R_raw / 30.0
     requests_period == 'year':   R_day = R_raw / 365.0
"""
from __future__ import annotations

import math
import re
import sqlite3
from dataclasses import dataclass
from typing import Any, Literal

from tokenwatt.ai.schemas import ExtractedWorkload


_NULL_MODEL_STRINGS = frozenset({
    "",
    "none",
    "null",
    "n/a",
    "na",
    "unknown",
    "unspecified",
    "not specified",
    "not stated",
    "not mentioned",
    "missing",
    "no model",
    "no model specified",
})


def parse_number(val: Any) -> float | None:
    """Parse numeric values from int, float, or formatted strings with unit suffixes.

    Supports:
        40000 -> 40000.0
        '40k' -> 40000.0
        '20M' -> 20000000.0
        '2.5 million' -> 2500000.0
        'half a million' -> 500000.0
        'three quarters of a million' -> 750000.0
        'an eighth of a million' -> 125000.0
        '10,000' -> 10000.0
    """
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        f = float(val)
        return f if math.isfinite(f) else None

    if not isinstance(val, str):
        return None

    cleaned = val.strip().lower().replace(",", "")
    cleaned = re.sub(r"^(?:about|approximately|around|roughly|nearly|almost)\s+", "", cleaned)

    # Idiomatic fractional quantities
    if "three quarters of a million" in cleaned or "three-quarters of a million" in cleaned:
        return 750_000.0
    if "half a million" in cleaned or "half million" in cleaned:
        return 500_000.0
    if "an eighth of a million" in cleaned or "one eighth of a million" in cleaned:
        return 125_000.0
    if "quarter million" in cleaned or "a quarter of a million" in cleaned:
        return 250_000.0

    # Written number words + unit
    word_map = {
        "a": 1.0,
        "an": 1.0,
        "one": 1.0,
        "two": 2.0,
        "three": 3.0,
        "four": 4.0,
        "five": 5.0,
        "six": 6.0,
        "seven": 7.0,
        "eight": 8.0,
        "nine": 9.0,
        "ten": 10.0,
        "eleven": 11.0,
        "twelve": 12.0,
        "fifteen": 15.0,
        "twenty": 20.0,
        "thirty": 30.0,
        "forty": 40.0,
        "fifty": 50.0,
        "sixty": 60.0,
        "seventy": 70.0,
        "eighty": 80.0,
        "ninety": 90.0,
        "hundred": 100.0,
    }
    w_match = re.search(
        r"^(?:a\s+)?(a|an|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred)\s+(million|millions|thousand|thousands|billion|billions)$",
        cleaned,
    )
    if w_match:
        w_val = word_map[w_match.group(1)]
        unit = w_match.group(2)
        mult = 1e6 if unit.startswith("million") else (1e3 if unit.startswith("thousand") else 1e9)
        return w_val * mult

    # Unit suffixes: M, k, B
    m_match = re.search(r"^([\d.]+)\s*(million|millions|m)\b$", cleaned)
    if m_match:
        try:
            f = float(m_match.group(1)) * 1_000_000.0
            return f if math.isfinite(f) else None
        except ValueError:
            return None

    k_match = re.search(r"^([\d.]+)\s*(thousand|thousands|k)\b$", cleaned)
    if k_match:
        try:
            f = float(k_match.group(1)) * 1_000.0
            return f if math.isfinite(f) else None
        except ValueError:
            return None

    b_match = re.search(r"^([\d.]+)\s*(billion|billions|b)\b$", cleaned)
    if b_match:
        try:
            f = float(b_match.group(1)) * 1_000_000_000.0
            return f if math.isfinite(f) else None
        except ValueError:
            return None

    # Plain float
    try:
        f = float(cleaned)
        return f if math.isfinite(f) else None
    except ValueError:
        return None


def normalize_period(period_str: str | None, default: str = "day") -> str:
    """Normalize period token to canonical representation."""
    if not period_str:
        return default
    p = period_str.strip().lower()
    if p in {"s", "sec", "second", "seconds", "per_second"}:
        return "second"
    if p in {"m", "min", "minute", "minutes", "per_minute"}:
        return "minute"
    if p in {"h", "hr", "hour", "hours", "hourly", "per_hour"}:
        return "hour"
    if p in {"d", "day", "days", "daily", "per_day", "night", "nightly"}:
        return "day"
    if p in {"w", "wk", "week", "weeks", "weekly", "per_week"}:
        return "week"
    if p in {"mo", "month", "months", "monthly", "per_month"}:
        return "month"
    if p in {"y", "yr", "year", "years", "annual", "annually", "per_year"}:
        return "year"
    return default


def compute_daily_volume(
    volume: dict[str, Any] | None,
) -> tuple[float, float, str, dict[str, Any]]:
    """Compute (tokens_in_per_day, tokens_out_per_day, audit_formula, extracted_summary) from volume specification.

    Pure mathematical function without external state or model calls.
    """
    if not isinstance(volume, dict):
        return 0.0, 0.0, "No volume data provided", {}

    kind = volume.get("kind", "daily_totals")

    if kind == "per_request":
        # Extract per-request quantities
        r_raw = parse_number(volume.get("requests")) or 0.0
        period = normalize_period(volume.get("requests_period"), default="day")
        h_shift = parse_number(volume.get("active_hours_per_day"))
        w_days = parse_number(volume.get("active_days_per_week"))

        p_in = parse_number(volume.get("prompt_tokens_per_request")) or 0.0
        p_out = parse_number(volume.get("completion_tokens_per_request")) or 0.0

        # Compute daily request multiplier and audit step string
        if period == "day":
            r_day = r_raw
            step_in = f"{r_raw:g} req/day x {p_in:g} in-tok = {r_day * p_in:,.0f} prompt tokens/day"
            step_out = f"{r_raw:g} req/day x {p_out:g} out-tok = {r_day * p_out:,.0f} completion tokens/day"
        elif period == "hour":
            hours = h_shift if h_shift is not None and h_shift > 0 else 24.0
            r_day = r_raw * hours
            step_in = f"{r_raw:g} req/hr x {hours:g} h x {p_in:g} in-tok = {r_day * p_in:,.0f} prompt tokens/day"
            step_out = f"{r_raw:g} req/hr x {hours:g} h x {p_out:g} out-tok = {r_day * p_out:,.0f} completion tokens/day"
        elif period == "minute":
            hours = h_shift if h_shift is not None and h_shift > 0 else 24.0
            r_day = r_raw * 60.0 * hours
            step_in = f"{r_raw:g} req/min x 60 x {hours:g} h x {p_in:g} = {r_day * p_in:,.0f} prompt tokens/day"
            step_out = f"{r_raw:g} req/min x 60 x {hours:g} h x {p_out:g} = {r_day * p_out:,.0f} completion tokens/day"
        elif period == "second":
            hours = h_shift if h_shift is not None and h_shift > 0 else 24.0
            r_day = r_raw * 3600.0 * hours
            step_in = f"{r_raw:g} req/s x 3600 x {hours:g} h x {p_in:g} = {r_day * p_in:,.0f} prompt tokens/day"
            step_out = f"{r_raw:g} req/s x 3600 x {hours:g} h x {p_out:g} = {r_day * p_out:,.0f} completion tokens/day"
        elif period == "week":
            days = w_days if w_days is not None and w_days > 0 else 7.0
            r_day = r_raw / days
            step_in = f"{r_raw:g} req/week / {days:g} days x {p_in:g} = {r_day * p_in:,.0f} prompt tokens/day"
            step_out = f"{r_raw:g} req/week / {days:g} days x {p_out:g} = {r_day * p_out:,.0f} completion tokens/day"
        elif period == "month":
            r_day = r_raw / 30.0
            step_in = f"{r_raw:g} req/month / 30 days x {p_in:g} = {r_day * p_in:,.0f} prompt tokens/day"
            step_out = f"{r_raw:g} req/month / 30 days x {p_out:g} = {r_day * p_out:,.0f} completion tokens/day"
        elif period == "year":
            r_day = r_raw / 365.0
            step_in = f"{r_raw:g} req/year / 365 days x {p_in:g} = {r_day * p_in:,.0f} prompt tokens/day"
            step_out = f"{r_raw:g} req/year / 365 days x {p_out:g} = {r_day * p_out:,.0f} completion tokens/day"
        else:
            r_day = r_raw
            step_in = f"{r_raw:g} req x {p_in:g} = {r_day * p_in:,.0f} prompt tokens/day"
            step_out = f"{r_raw:g} req x {p_out:g} = {r_day * p_out:,.0f} completion tokens/day"

        tokens_in = r_day * p_in
        tokens_out = r_day * p_out
        audit_formula = f"{step_in}; {step_out}"

        summary = {
            "kind": "per_request",
            "requests": r_raw,
            "period": period,
            "requests_period": period,
            "active_hours_per_day": h_shift,
            "active_days_per_week": w_days,
            "prompt_tokens_per_request": p_in,
            "completion_tokens_per_request": p_out,
            "computed_daily_requests": r_day,
        }
        return tokens_in, tokens_out, audit_formula, summary

    # Default / kind == 'daily_totals'
    t_in_raw = parse_number(volume.get("prompt_tokens")) or 0.0
    t_out_raw = parse_number(volume.get("completion_tokens")) or 0.0
    in_period = normalize_period(volume.get("prompt_period") or volume.get("in_period") or volume.get("period"), default="day")
    out_period = normalize_period(volume.get("completion_period") or volume.get("out_period") or volume.get("period"), default="day")

    def calc_daily(tok_raw: float, p: str, role: str) -> tuple[float, str]:
        if p == "day":
            return tok_raw, f"{tok_raw:,.0f} {role} tokens/day (direct daily total)"
        elif p == "hour":
            hours = parse_number(volume.get("active_hours_per_day") or volume.get("active_hours")) or 24.0
            res = tok_raw * hours
            return res, f"{tok_raw:,.0f} {role} tok/hr x {hours:g} h = {res:,.0f} {role} tokens/day"
        elif p == "minute":
            hours = parse_number(volume.get("active_hours_per_day") or volume.get("active_hours")) or 24.0
            res = tok_raw * 60.0 * hours
            return res, f"{tok_raw:,.0f} {role} tok/min x 60 x {hours:g} h = {res:,.0f} {role} tokens/day"
        elif p == "second":
            hours = parse_number(volume.get("active_hours_per_day") or volume.get("active_hours")) or 24.0
            res = tok_raw * 3600.0 * hours
            return res, f"{tok_raw:,.0f} {role} tok/s x 3600 x {hours:g} h = {res:,.0f} {role} tokens/day"
        elif p == "week":
            days = parse_number(volume.get("active_days_per_week") or volume.get("active_days")) or 7.0
            res = tok_raw / days
            return res, f"{tok_raw:,.0f} {role} tok/week / {days:g} days = {res:,.0f} {role} tokens/day"
        elif p == "month":
            res = tok_raw / 30.0
            return res, f"{tok_raw:,.0f} {role} tok/month / 30 days = {res:,.0f} {role} tokens/day"
        elif p == "year":
            res = tok_raw / 365.0
            return res, f"{tok_raw:,.0f} {role} tok/year / 365 days = {res:,.0f} {role} tokens/day"
        return tok_raw, f"{tok_raw:,.0f} {role} tokens/day"

    tokens_in, step_in = calc_daily(t_in_raw, in_period, "prompt")
    tokens_out, step_out = calc_daily(t_out_raw, out_period, "completion")
    audit_formula = f"{step_in}; {step_out}"

    h_raw = parse_number(volume.get("active_hours_per_day") or volume.get("active_hours"))
    d_raw = parse_number(volume.get("active_days_per_week") or volume.get("active_days"))
    summary = {
        "kind": "daily_totals",
        "prompt_period": in_period,
        "completion_period": out_period,
        "prompt_tokens_raw": t_in_raw,
        "completion_tokens_raw": t_out_raw,
        "active_hours_per_day": h_raw,
        "active_days_per_week": d_raw,
    }
    return tokens_in, tokens_out, audit_formula, summary


def is_null_model_mention(raw_model: Any) -> bool:
    """Return True if raw_model represents an absent/null model mention."""
    if raw_model is None:
        return True
    if not isinstance(raw_model, str):
        return False
    return raw_model.strip().lower() in _NULL_MODEL_STRINGS


def normalize_workload(
    raw: dict[str, Any],
    original_text: str = "",
    extraction_method: str = "llm",
    conn: sqlite3.Connection | None = None,
) -> ExtractedWorkload:
    """Normalize extracted workload dictionary into a fully resolved ExtractedWorkload instance.

    Performs:
    1. Deterministic token volume calculation via compute_daily_volume.
    2. Canonical model identification.
    3. Utilization validation and percentage scaling.
    4. Quantization precision normalization.
    5. Workload tier classification.
    6. Audit trace construction.
    """
    from tokenwatt.ai.rules import extract_model_id, resolve_model_mention

    # 1. Volume resolution
    # Check if nested volume object is present
    if "volume" in raw and isinstance(raw["volume"], dict):
        tokens_in, tokens_out, audit_formula, raw_volume = compute_daily_volume(raw["volume"])
    elif "tokens_in_per_day" in raw or "tokens_out_per_day" in raw:
        # Backward compatibility with legacy flat payloads
        t_in = parse_number(raw.get("tokens_in_per_day")) or 0.0
        t_out = parse_number(raw.get("tokens_out_per_day")) or 0.0
        tokens_in, tokens_out, audit_formula, raw_volume = compute_daily_volume(
            {"kind": "daily_totals", "prompt_tokens": t_in, "completion_tokens": t_out, "period": "day"}
        )
    else:
        tokens_in, tokens_out, audit_formula, raw_volume = 0.0, 0.0, "No volume found", {}

    # 2. Model resolution (distinguish absent/null from unrecognized non-empty strings)
    raw_model = raw.get("model_mention")
    if is_null_model_mention(raw_model):
        raw_model = raw.get("model_id")

    model_id: str | None = None
    unrecognized_model_str: str | None = None
    if not is_null_model_mention(raw_model) and isinstance(raw_model, str):
        model_id = resolve_model_mention(raw_model, conn=conn)
        if model_id is None:
            unrecognized_model_str = raw_model.strip()

    if model_id is None and original_text:
        model_id = extract_model_id(original_text, conn=conn)
        if model_id is not None:
            unrecognized_model_str = None

    # 3. Utilization normalization
    notes_list: list[str] = []
    utilization_assumed = False
    if raw.get("utilization_invalid"):
        utilization = None
        notes_list.append("utilization is outside 5%-100%")
    else:
        u_val = raw.get("utilization_percent")
        is_percent = u_val is not None
        if u_val is None:
            u_val = raw.get("utilization")

        if u_val is None:
            utilization = 0.50
            utilization_assumed = True
            notes_list.append("assumed 50%, not stated")
        else:
            f_u = parse_number(u_val)
            if f_u is not None and math.isfinite(f_u):
                if is_percent:
                    f_u = f_u / 100.0
                elif f_u > 1.0 and f_u <= 100.0:
                    f_u = f_u / 100.0

                if 0.05 <= f_u <= 1.00:
                    utilization = f_u
                    if (
                        original_text
                        and abs(f_u - 0.50) < 1e-6
                        and not re.search(r"\b50\s*%|\b0\.50?\b|\bhalf\b", original_text, re.I)
                    ):
                        utilization_assumed = True
                        notes_list.append("assumed 50%, not stated")
                else:
                    utilization = None
                    notes_list.append(f"utilization is outside 5%-100% ({f_u * 100:.1f}%)")
            else:
                utilization = None
                notes_list.append(f"Non-numeric utilization: {u_val!r}")

    # 4. Precision normalization
    raw_p = raw.get("precision")
    precision = "fp16"
    if raw_p and isinstance(raw_p, str):
        norm_p = raw_p.strip().lower()
        if norm_p in {"fp16", "int8", "int4", "fp8", "bf16", "awq"}:
            precision = norm_p
        elif norm_p in {"default", "standard", "none", "null", ""}:
            precision = "fp16"
        else:
            notes_list.append(f"Unknown precision {raw_p!r}, defaulted to fp16")

    # 5. Latency normalization (supports latency_s, target_latency_s, latency_ms, or '<num> ms')
    lat_val = raw.get("latency_s")
    if lat_val is None:
        lat_val = raw.get("target_latency_s")
    latency_s: float | None = None
    if lat_val is not None:
        if isinstance(lat_val, str) and ("ms" in lat_val.lower() or "milli" in lat_val.lower()):
            num_part = re.search(r"(\d+(?:\.\d+)?)", lat_val)
            latency_s = (float(num_part.group(1)) / 1000.0) if num_part else None
        else:
            latency_s = parse_number(lat_val)
    elif raw.get("latency_ms") is not None:
        ms_val = parse_number(raw.get("latency_ms"))
        latency_s = (ms_val / 1000.0) if ms_val is not None else None

    # 6. Workload Tier classification
    total = tokens_in + tokens_out
    if total < 10_000_000:
        tier = "small"
    elif total <= 50_000_000:
        tier = "medium"
    else:
        tier = "large"

    # Validation notes from extraction
    if raw.get("validation_notes"):
        for note in raw["validation_notes"]:
            if note not in notes_list:
                notes_list.append(note)

    if model_id is None:
        if unrecognized_model_str:
            notes_list.append(f"Unrecognized model {unrecognized_model_str!r}; no model specified")
        elif "No model specified in text" not in notes_list:
            notes_list.append("No model specified in text")

    if tokens_in > 0 and tokens_out <= 0:
        if not any("completion" in n.lower() or "output" in n.lower() for n in notes_list):
            notes_list.append("Missing completion token volume")
    elif tokens_out > 0 and tokens_in <= 0:
        if not any("prompt" in n.lower() or "input" in n.lower() for n in notes_list):
            notes_list.append("Missing prompt token volume")
    elif tokens_in <= 0 and tokens_out <= 0:
        if not any("volume" in n.lower() or "token" in n.lower() for n in notes_list):
            notes_list.append("Missing token volume")

    notes_str = "; ".join(notes_list) if notes_list else f"Audit: {audit_formula}"

    has_issue = (
        bool(raw.get("validation_notes"))
        or (tokens_in <= 0 and tokens_out <= 0)
        or model_id is None
        or utilization is None
        or (tokens_out <= 0 and any("completion" in n.lower() or "output" in n.lower() for n in notes_list))
        or (tokens_in <= 0 and any("prompt" in n.lower() or "input" in n.lower() for n in notes_list))
    )
    confidence = 0.50 if has_issue else 0.98

    return ExtractedWorkload(
        model_id=model_id,
        tokens_in_per_day=tokens_in,
        tokens_out_per_day=tokens_out,
        utilization=utilization,
        utilization_assumed=utilization_assumed,
        precision=precision,
        target_latency_s=latency_s,
        tier=tier,
        confidence=confidence,
        extraction_method=extraction_method,
        notes=notes_str,
        audit_formula=audit_formula,
        raw_volume=raw_volume,
    )
