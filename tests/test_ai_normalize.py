"""Unit tests for workload volume normalization engine (SPEC 7.1)."""
from __future__ import annotations

import pytest

from tokenwatt.ai.normalize import (
    compute_daily_volume,
    normalize_period,
    normalize_workload,
    parse_number,
)
from tokenwatt.ai.schemas import ExtractedWorkload


def test_parse_number():
    assert parse_number(40000) == 40000.0
    assert parse_number(12.5) == 12.5
    assert parse_number("40k") == 40000.0
    assert parse_number("40K") == 40000.0
    assert parse_number("20M") == 20000000.0
    assert parse_number("2.5 million") == 2500000.0
    assert parse_number("10,000") == 10000.0
    assert parse_number("about 30 million") == 30000000.0
    assert parse_number("half a million") == 500000.0
    assert parse_number("three quarters of a million") == 750000.0
    assert parse_number("an eighth of a million") == 125000.0
    assert parse_number("1.5 billion") == 1500000000.0
    assert parse_number(None) is None
    assert parse_number("invalid") is None


def test_normalize_period():
    assert normalize_period("sec") == "second"
    assert normalize_period("minute") == "minute"
    assert normalize_period("hr") == "hour"
    assert normalize_period("daily") == "day"
    assert normalize_period("weekly") == "week"
    assert normalize_period("monthly") == "month"
    assert normalize_period("annual") == "year"
    assert normalize_period(None, default="day") == "day"


def test_compute_daily_volume_daily_totals():
    vol = {
        "kind": "daily_totals",
        "prompt_tokens": 8000000,
        "completion_tokens": 1000000,
        "period": "day",
    }
    t_in, t_out, formula, summary = compute_daily_volume(vol)
    assert t_in == 8000000.0
    assert t_out == 1000000.0
    assert "8,000,000 prompt tokens/day" in formula
    assert summary["kind"] == "daily_totals"


def test_compute_daily_volume_daily_totals_independent_periods():
    vol = {
        "kind": "daily_totals",
        "prompt_tokens": 100,
        "completion_tokens": 1000,
        "prompt_period": "hour",
        "completion_period": "day",
    }
    t_in, t_out, formula, _ = compute_daily_volume(vol)
    assert t_in == 2400.0
    assert t_out == 1000.0
    assert "100 prompt tok/hr x 24 h = 2,400 prompt tokens/day" in formula


def test_compute_daily_volume_per_request_day():
    vol = {
        "kind": "per_request",
        "requests": 10000,
        "requests_period": "day",
        "prompt_tokens_per_request": 400,
        "completion_tokens_per_request": 100,
    }
    t_in, t_out, formula, summary = compute_daily_volume(vol)
    assert t_in == 4000000.0
    assert t_out == 1000000.0
    assert "10000 req/day x 400 in-tok = 4,000,000 prompt tokens/day" in formula
    assert summary["computed_daily_requests"] == 10000.0


def test_compute_daily_volume_per_request_rate_shift():
    # Example from Build Step 8 brief:
    # 25 req/min x 60 x 6 h x 260 = 2,340,000 prompt tokens/day
    vol = {
        "kind": "per_request",
        "requests": 25,
        "requests_period": "minute",
        "active_hours_per_day": 6,
        "prompt_tokens_per_request": 260,
        "completion_tokens_per_request": 90,
    }
    t_in, t_out, formula, summary = compute_daily_volume(vol)
    assert t_in == 2340000.0
    assert t_out == 810000.0
    assert "25 req/min x 60 x 6 h x 260 = 2,340,000 prompt tokens/day" in formula
    assert "25 req/min x 60 x 6 h x 90 = 810,000 completion tokens/day" in formula
    assert summary["computed_daily_requests"] == 9000.0


def test_compute_daily_volume_per_request_seconds_and_weeks():
    # 10 req/s across 8 hours
    vol_s = {
        "kind": "per_request",
        "requests": 10,
        "requests_period": "second",
        "active_hours_per_day": 8,
        "prompt_tokens_per_request": 100,
        "completion_tokens_per_request": 50,
    }
    t_in, t_out, formula, _ = compute_daily_volume(vol_s)
    # 10 * 3600 * 8 = 288,000 requests/day
    assert t_in == 288000.0 * 100
    assert t_out == 288000.0 * 50

    # Weekly volume: 7,000 requests per week over 5 business days
    vol_w = {
        "kind": "per_request",
        "requests": 7000,
        "requests_period": "week",
        "active_days_per_week": 5,
        "prompt_tokens_per_request": 100,
        "completion_tokens_per_request": 20,
    }
    t_in_w, t_out_w, _, _ = compute_daily_volume(vol_w)
    # 7000 / 5 = 1400 req/day
    assert t_in_w == 140000.0
    assert t_out_w == 28000.0


def test_normalize_workload_end_to_end():
    raw = {
        "model_mention": "Llama 3.1 70B",
        "precision": "int8",
        "utilization_percent": 60,
        "latency_s": 2.5,
        "volume": {
            "kind": "per_request",
            "requests": "15,000",
            "requests_period": "day",
            "prompt_tokens_per_request": 1000,
            "completion_tokens_per_request": 200,
        },
    }
    res = normalize_workload(raw)
    assert isinstance(res, ExtractedWorkload)
    assert res.model_id == "meta-llama/llama-3.1-70b-instruct"
    assert res.tokens_in_per_day == 15000000.0
    assert res.tokens_out_per_day == 3000000.0
    assert res.utilization == 0.60
    assert res.precision == "int8"
    assert res.target_latency_s == 2.5
    assert res.tier == "medium"
    assert "15000 req/day x 1000 in-tok = 15,000,000 prompt tokens/day" in res.audit_formula
    assert res.raw_volume["kind"] == "per_request"


def test_normalize_workload_legacy_dict():
    legacy = {
        "model_id": "meta-llama/llama-3.1-8b-instruct",
        "tokens_in_per_day": 4000000.0,
        "tokens_out_per_day": 1000000.0,
        "utilization": 0.50,
        "precision": "fp16",
        "target_latency_s": 2.0,
    }
    res = normalize_workload(legacy)
    assert res.model_id == "meta-llama/llama-3.1-8b-instruct"
    assert res.tokens_in_per_day == 4000000.0
    assert res.tokens_out_per_day == 1000000.0
    assert res.utilization == 0.50
    assert res.tier == "small"
