"""Unit tests for Build Step 10 AI extraction, validation, CLI, and memo hardening."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from tokenwatt import cli_ai, storage
from tokenwatt.ai import extractor, memo, normalize, providers, rules


@pytest.fixture
def temp_seeded_db(tmp_path: Path) -> str:
    """Create an isolated temporary SQLite DB with reference CSVs and sample models/offers."""
    db_path = tmp_path / "build10_test.db"
    conn = storage.init_db(db_path)

    ref_dir = Path(__file__).resolve().parent.parent / "data" / "reference"
    if ref_dir.exists():
        storage.load_reference_csvs(conn, ref_dir)

    samples_dir = Path(__file__).resolve().parent.parent / "data" / "samples"
    or_files = sorted(samples_dir.glob("openrouter*.json"))
    if or_files:
        from tokenwatt.fetchers.openrouter import parse_models

        with open(or_files[0], "r", encoding="utf-8") as f:
            storage.upsert_models(conn, parse_models(json.load(f)))

    vast_files = sorted(samples_dir.glob("vastai*.json"))
    if vast_files:
        from tokenwatt.fetchers.vastai import parse_offers

        with open(vast_files[0], "r", encoding="utf-8") as f:
            storage.upsert_offers(conn, parse_offers(json.load(f)))

    conn.close()
    return str(db_path)


# ---------------------------------------------------------------------------
# 1. Rules grammar parser: model size protection, compound shifts, weekdays,
#    open-class nouns, shared trailing/leading periods, completion forms
# ---------------------------------------------------------------------------


def test_rules_does_not_treat_model_sizes_as_billions() -> None:
    """Model sizes like 7B, 8B, 70B, 72B must never become request/token volumes."""
    r1 = rules.extract_workload_rules(
        "Deploying Qwen-2.5-7B-Instruct to handle 500 code audits daily, "
        "1,200 input tokens and 300 output tokens each."
    )
    assert r1.model_id == "qwen/qwen-2.5-7b-instruct"
    assert r1.tokens_in_per_day == pytest.approx(600_000.0)
    assert r1.tokens_out_per_day == pytest.approx(150_000.0)

    r2 = rules.extract_workload_rules(
        "Using Llama-3.1-8B-Instruct for 400 ticket reviews per day, "
        "600 prompt tokens and 80 reply tokens."
    )
    assert r2.model_id == "meta-llama/llama-3.1-8b-instruct"
    assert r2.tokens_in_per_day == pytest.approx(240_000.0)
    assert r2.tokens_out_per_day == pytest.approx(32_000.0)

    r3 = rules.extract_workload_rules(
        "Pipeline on Llama-3.3-70B-Instruct processes 20 million prompt tokens "
        "and 5 million generated tokens per day."
    )
    assert r3.model_id == "meta-llama/llama-3.3-70b-instruct"
    assert r3.tokens_in_per_day == pytest.approx(20_000_000.0)
    assert r3.tokens_out_per_day == pytest.approx(5_000_000.0)

    r4 = rules.extract_workload_rules(
        "Batch inference on Qwen-2.5-72B-Instruct runs 1,000 legal briefs daily, "
        "3,000 input tokens and 500 output tokens."
    )
    assert r4.model_id == "qwen/qwen-2.5-72b-instruct"
    assert r4.tokens_in_per_day == pytest.approx(3_000_000.0)
    assert r4.tokens_out_per_day == pytest.approx(500_000.0)


def test_rules_compound_shifts_and_weekday_schedules() -> None:
    """Compound shifts ('two 6-hour shifts', 'three 8-hour shifts') and weekday spans parse cleanly."""
    r1 = rules.extract_workload_rules(
        "Service handles 2.5 queries per second over two 6-hour shifts Monday through Saturday "
        "on Mistral-7B-Instruct, 800 prompt tokens and a 120-token answer."
    )
    assert r1.model_id == "mistralai/mistral-7b-instruct"
    assert r1.raw_volume is not None
    assert r1.raw_volume["active_hours_per_day"] == pytest.approx(12.0)
    assert r1.raw_volume["active_days_per_week"] == pytest.approx(6.0)
    expected_req = 2.5 * 3600.0 * 12.0
    assert r1.tokens_in_per_day == pytest.approx(expected_req * 800.0)
    assert r1.tokens_out_per_day == pytest.approx(expected_req * 120.0)

    r2 = rules.extract_workload_rules(
        "Telemetry stream handles 1.5 alerts per second across three 8-hour shifts "
        "5 working days a week on Llama-3.1-8B-Instruct, 500 input tokens and 100 output tokens."
    )
    assert r2.raw_volume is not None
    assert r2.raw_volume["active_hours_per_day"] == pytest.approx(24.0)
    assert r2.raw_volume["active_days_per_week"] == pytest.approx(5.0)
    assert r2.tokens_in_per_day == pytest.approx(1.5 * 86400.0 * 500.0)
    assert r2.tokens_out_per_day == pytest.approx(1.5 * 86400.0 * 100.0)


def test_rules_open_class_nouns_and_people_filtering() -> None:
    """Arbitrary countable request nouns parse properly while headcount numbers are ignored."""
    r1 = rules.extract_workload_rules(
        "Operations team of 25 analysts handles 1,800 lookups per hour over an 8-hour window "
        "on Llama-3.1-8B-Instruct, 500 input tokens and 150 completion tokens."
    )
    assert r1.raw_volume is not None
    assert r1.raw_volume["requests"] == pytest.approx(1800.0)
    assert r1.tokens_in_per_day == pytest.approx(1800.0 * 8.0 * 500.0)
    assert r1.tokens_out_per_day == pytest.approx(1800.0 * 8.0 * 150.0)

    r2 = rules.extract_workload_rules(
        "Automated monitoring generates 96k incident logs per month, averaging 700 context tokens "
        "and 90 drafted tokens on Mistral-7B-Instruct."
    )
    assert r2.tokens_in_per_day == pytest.approx((96_000.0 / 30.0) * 700.0)
    assert r2.tokens_out_per_day == pytest.approx((96_000.0 / 30.0) * 90.0)

    r3 = rules.extract_workload_rules(
        "Hospital workflow runs 14,000 patient summaries per week (Monday through Friday), "
        "1,100 input tokens and a 220-token discharge plan on Llama-3.1-70B-Instruct."
    )
    # 14,000/week divided across 5 active working days/week = 2,800/active day
    assert r3.raw_volume is not None
    assert r3.raw_volume["active_days_per_week"] == pytest.approx(5.0)
    assert r3.tokens_in_per_day == pytest.approx(2800.0 * 1100.0)
    assert r3.tokens_out_per_day == pytest.approx(2800.0 * 220.0)


def test_rules_shared_period_precision_latency_and_target_vs_peak() -> None:
    """Coordinated trailing/leading periods propagate to both sides; BF16, AWQ, ms latency, and target % work."""
    r1 = rules.extract_workload_rules(
        "Pipeline running Monday through Friday consumes 210 million context tokens "
        "and 42 million drafted tokens each month on Llama-3.1-70B-Instruct in AWQ."
    )
    assert r1.precision in {"awq", "int4"}
    assert r1.tokens_in_per_day == pytest.approx(210_000_000.0 / 30.0)
    assert r1.tokens_out_per_day == pytest.approx(42_000_000.0 / 30.0)

    r2 = rules.extract_workload_rules(
        "Every week, analytics pipeline handles 35M input tokens and 7M produced tokens "
        "on Qwen-2.5-72B-Instruct at BF16, 650 ms target latency, peak 90% burst with 55% average utilization."
    )
    assert r2.precision == "bf16"
    assert r2.target_latency_s == pytest.approx(0.65)
    assert r2.utilization == pytest.approx(0.55)
    assert r2.utilization_assumed is False
    assert r2.tokens_in_per_day == pytest.approx(35_000_000.0 / 7.0)
    assert r2.tokens_out_per_day == pytest.approx(7_000_000.0 / 7.0)


# ---------------------------------------------------------------------------
# 2. Schema, Validation, Partial Extraction & Model Rejection (REVIEW-2 #3)
# ---------------------------------------------------------------------------


def test_schema_allows_null_model_and_requires_numeric_requests_for_per_request() -> None:
    """WORKLOAD_JSON_SCHEMA allows nullable model_mention and forbids null requests in per_request."""
    model_prop = providers.WORKLOAD_JSON_SCHEMA["properties"]["model_mention"]
    assert "null" in model_prop["type"]

    branches = providers.WORKLOAD_JSON_SCHEMA["properties"]["volume"]["anyOf"]
    per_req_branch = next(b for b in branches if b["properties"]["kind"]["const"] == "per_request")
    req_schema = per_req_branch["properties"]["requests"]
    req_types = req_schema.get("type")
    if isinstance(req_types, str):
        req_types = [req_types]
    elif not req_types:
        req_types = [opt.get("type") for opt in req_schema.get("anyOf", [])]
    assert "null" not in req_types
    assert "number" in req_types
    assert per_req_branch["properties"]["requests_period"]["type"] == "string"


def test_partial_llm_extraction_preserves_prompt_tokens_without_fallback() -> None:
    """Valid requests + prompt tokens with null completion tokens must NOT trigger rules fallback."""
    payload = {
        "model_mention": "Llama-3.1-8B-Instruct",
        "precision": "int8",
        "utilization_percent": 60,
        "latency_s": 1.2,
        "volume": {
            "kind": "per_request",
            "requests": 3000,
            "requests_period": "day",
            "active_hours_per_day": None,
            "active_days_per_week": None,
            "prompt_tokens_per_request": 700,
            "completion_tokens_per_request": None,
        },
    }

    class FakeLocalProvider(providers.BaseLlmProvider):
        @property
        def name(self) -> str:
            return "local-llm"

        @property
        def model_name(self) -> str:
            return "qwen2.5-3b-instruct"

        def is_configured(self) -> bool:
            return True

        def complete(self, prompt: str, system: str | None = None, schema: dict | None = None):
            return json.dumps(payload), 0.12

    with patch("tokenwatt.ai.extractor.get_provider", return_value=FakeLocalProvider()):
        res = extractor.extract_workload(
            "Streaming job running 3,000 requests daily, 700 prompt tokens each on Llama-3.1-8B-Instruct at INT8, 60% util.",
            provider_name="local-llm",
        )

    assert res.extraction_method == "local-llm"
    assert res.model_id == "meta-llama/llama-3.1-8b-instruct"
    assert res.tokens_in_per_day == pytest.approx(2_100_000.0)
    assert res.tokens_out_per_day == pytest.approx(0.0)
    assert res.confidence == pytest.approx(0.50)
    assert "missing completion" in res.notes.lower()


def test_null_model_accepted_with_note_while_bogus_model_is_rejected() -> None:
    """Null model_mention preserves volumes with note; bogus non-empty model string fails validation."""
    null_model_payload = {
        "model_mention": None,
        "precision": "fp16",
        "utilization_percent": None,
        "latency_s": None,
        "volume": {
            "kind": "daily_totals",
            "prompt_tokens": 5_000_000,
            "completion_tokens": 1_000_000,
            "period": "day",
            "prompt_period": None,
            "completion_period": None,
            "active_hours_per_day": None,
            "active_days_per_week": None,
        },
    }
    ok, reason = extractor.validate_extracted_payload(null_model_payload)
    assert ok is True, reason
    norm = normalize.normalize_workload(null_model_payload, original_text="5M input and 1M output tokens daily.")
    assert norm.model_id is None
    assert norm.utilization == pytest.approx(0.50)
    assert norm.utilization_assumed is True
    assert "assumed 50%, not stated" in norm.notes.lower()
    assert "no model" in norm.notes.lower()

    bogus_model_payload = dict(null_model_payload)
    bogus_model_payload["model_mention"] = "hallucinated-nonexistent-xyz-999B"
    ok_bad, reason_bad = extractor.validate_extracted_payload(bogus_model_payload)
    assert ok_bad is False
    assert reason_bad is not None and "model" in reason_bad.lower()


def test_zero_zero_payload_still_rejected() -> None:
    """Zero+zero prompt and completion payloads remain rejected."""
    zero_payload = {
        "model_mention": "Mistral-7B-Instruct",
        "volume": {
            "kind": "daily_totals",
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "period": "day",
        },
    }
    ok, _ = extractor.validate_extracted_payload(zero_payload)
    assert ok is False


# ---------------------------------------------------------------------------
# 3. Utilization Assumption & CLI Integration (REVIEW-2 #6)
# ---------------------------------------------------------------------------


def test_utilization_assumed_on_both_rules_and_llm_paths(temp_seeded_db: str, capsys) -> None:
    """Both rules and LLM paths set utilization_assumed=True with note, and CLI displays it."""
    r = rules.extract_workload_rules(
        "Llama-3.1-8B-Instruct serving 4,000 requests daily, 500 input tokens and 100 output tokens."
    )
    assert r.utilization == pytest.approx(0.50)
    assert r.utilization_assumed is True
    assert "assumed 50%, not stated" in r.notes.lower()

    llm_norm = normalize.normalize_workload(
        {
            "model_mention": "Llama-3.1-8B-Instruct",
            "utilization_percent": 50,
            "volume": {"kind": "daily_totals", "prompt_tokens": 2_000_000, "completion_tokens": 400_000},
        },
        original_text="Llama-3.1-8B-Instruct serving 2M prompt and 400k completion tokens daily.",
    )
    assert llm_norm.utilization == pytest.approx(0.50)
    assert llm_norm.utilization_assumed is True
    assert "assumed 50%, not stated" in llm_norm.notes.lower()

    args = argparse.Namespace(
        prompt="Llama-3.1-8B-Instruct serving 4,000 requests daily, 500 input tokens and 100 output tokens.",
        provider="rules",
        gpu=None,
        gpus=None,
        tps=None,
        pue=1.25,
        w_in=0.10,
        db=temp_seeded_db,
    )
    ret = cli_ai.cmd_assist(args)
    assert ret == 0
    out = capsys.readouterr().out
    assert "assumed 50%, not stated" in out


def test_cli_assist_handles_partial_missing_completion_without_crashing(temp_seeded_db: str, capsys) -> None:
    """cmd_assist safely formats partial volumes with None completion tokens."""
    args = argparse.Namespace(
        prompt="Llama-3.1-8B-Instruct processing 1,200 queries per day with 800 prompt tokens each at 60% utilization.",
        provider="rules",
        gpu=None,
        gpus=None,
        tps=None,
        pue=1.25,
        w_in=0.10,
        db=temp_seeded_db,
    )
    ret = cli_ai.cmd_assist(args)
    assert ret == 0
    out = capsys.readouterr().out
    assert "Missing completion" in out


# ---------------------------------------------------------------------------
# 4. Executive Memo Numeric Slot & Verdict Verification (REVIEW-2 #4)
# ---------------------------------------------------------------------------


def test_memo_verification_catches_slot_swaps_and_verdict_inversions() -> None:
    """Swapped currency/energy slots fail verify_polished_memo_numbers; verdict flips fall back to template."""
    from tokenwatt.models import ComparisonResult

    res = ComparisonResult(
        api_cost_day=18.00,
        api_cost_month=540.00,
        api_cost_per_1m=3.60,
        p_eff=10.0,
        t_total=5_000_000.0,
        t_eq=1_400_000.0,
        required_vram_gb=19.2,
        feasible=True,
        node_capacity_day=15_000_000.0,
        nodes=1,
        self_cost_day=38.40,
        self_cost_month=1152.00,
        self_cost_per_1m=7.68,
        savings_day=-20.40,
        breakeven_volume_1node=20_000_000.0,
        breakeven_feasible_1node=False,
        load_factor=0.093,
        energy_kwh_day=10.80,
        co2_kg_day=4.20,
        cheaper="api",
    )
    template = memo.generate_memo(res, provider=None, model_name="meta-llama/llama-3.1-8b-instruct")
    assert memo.verify_polished_memo_numbers(template, template) is True
    assert memo.verify_polished_memo_verdict(template, template) is True

    # Swap two currency figures ($18.00 <-> $38.40)
    swapped_currency = (
        template.replace("$18.00", "__TMP__")
        .replace("$38.40", "$18.00")
        .replace("__TMP__", "$38.40")
    )
    assert memo.verify_polished_memo_numbers(swapped_currency, template) is False

    # Swap kWh and CO2 numbers (10.80 kWh <-> 4.20 kg CO2e)
    swapped_units = template.replace("10.80 kWh", "4.20 kWh").replace("4.20 kg CO2e", "10.80 kg CO2e")
    assert memo.verify_polished_memo_numbers(swapped_units, template) is False

    # Verdict inversion rejected by generate_memo -> falls back to template
    inverted = template.replace("MANAGED API RECOMMENDED", "SELF-HOSTING RECOMMENDED").replace(
        "managed OpenRouter API billing is more economical",
        "dedicated GPU self-hosting is cheaper",
    )
    assert memo.verify_polished_memo_verdict(inverted, template) is False

    class BadPolisherProvider(providers.BaseLlmProvider):
        @property
        def name(self) -> str:
            return "fake-polisher"

        @property
        def model_name(self) -> str:
            return "fake-model"

        def is_configured(self) -> bool:
            return True

        def complete(self, prompt: str, system: str | None = None, schema: dict | None = None):
            return inverted, 0.05

    final_memo = memo.generate_memo(
        res,
        provider=BadPolisherProvider(),
        model_name="meta-llama/llama-3.1-8b-instruct",
    )
    assert final_memo == template


# ---------------------------------------------------------------------------
# 5. Follow-up rules.py general grammar & versioned model matching tests
# ---------------------------------------------------------------------------


def test_rules_versioned_model_resolution_with_and_without_db(temp_seeded_db: str) -> None:
    """Version numbers must disambiguate Gemma 2 vs 3, Qwen 2.5 vs 3, Llama 3.1/3.2/3.3, Phi-4, Mistral."""
    cases = [
        ("Gemma 3 27B", "google/gemma-3-27b-it"),
        ("Gemma 2 27B", "google/gemma-2-27b-it"),
        ("Qwen 3 32B", "qwen/qwen3-32b"),
        ("Qwen 2.5 72B", "qwen/qwen-2.5-72b-instruct"),
        ("Qwen3 Coder", "qwen/qwen3-coder"),
        ("Llama 3.3 70B", "meta-llama/llama-3.3-70b-instruct"),
        ("Llama 3.1 70B", "meta-llama/llama-3.1-70b-instruct"),
        ("Llama 3.2 3B", "meta-llama/llama-3.2-3b-instruct"),
        ("Phi-4", "microsoft/phi-4"),
        ("Mistral Nemo", "mistralai/mistral-nemo"),
        ("Mixtral 8x22B", "mistralai/mixtral-8x22b-instruct"),
    ]
    conn = storage.init_db(temp_seeded_db)
    try:
        for mention, expected in cases:
            assert rules.extract_model_id(f"Evaluate {mention} for our deployment.", conn=None) == expected
            assert rules.extract_model_id(f"Evaluate {mention} for our deployment.", conn=conn) == expected
            assert rules.resolve_model_mention(mention, conn=conn) == expected
    finally:
        conn.close()


def test_rules_weekly_operating_day_denominators() -> None:
    """Weekly workloads with N-day business/operating/work week divide by exact active days."""
    r1 = rules.extract_workload_rules(
        "Running 100,000 requests per week over a 5-day business week, "
        "800 input tokens and 200 output tokens each."
    )
    assert r1.tokens_in_per_day == pytest.approx(16_000_000.0)
    assert r1.tokens_out_per_day == pytest.approx(4_000_000.0)

    r2 = rules.extract_workload_rules(
        "180M input tokens and 30M output tokens per week across a 6-day operating week."
    )
    assert r2.tokens_in_per_day == pytest.approx(30_000_000.0)
    assert r2.tokens_out_per_day == pytest.approx(5_000_000.0)

    r3 = rules.extract_workload_rules(
        "200,000 queries weekly on a five-day operating week, "
        "500 prompt tokens and 100 completion tokens per query."
    )
    assert r3.tokens_in_per_day == pytest.approx(20_000_000.0)
    assert r3.tokens_out_per_day == pytest.approx(4_000_000.0)

    r4 = rules.extract_workload_rules(
        "40,000 tickets each week for a 4-day work week, "
        "1,000 input tokens and 250 reply tokens per ticket."
    )
    assert r4.tokens_in_per_day == pytest.approx(10_000_000.0)
    assert r4.tokens_out_per_day == pytest.approx(2_500_000.0)


def test_rules_compound_shifts_with_modifiers_and_word_numbers() -> None:
    """Compound shifts with modifier words and spelled-out hours parse total daily active hours."""
    r1 = rules.extract_workload_rules(
        "5 requests per minute over two 6-hour processing shifts, "
        "1,000 prompt tokens and 250 completion tokens per request."
    )
    assert r1.raw_volume is not None
    assert r1.raw_volume["active_hours_per_day"] == pytest.approx(12.0)
    assert r1.tokens_in_per_day == pytest.approx(3_600_000.0)
    assert r1.tokens_out_per_day == pytest.approx(900_000.0)

    r2 = rules.extract_workload_rules(
        "10 tickets per hour across three 8-hour support shifts, "
        "600 prompt tokens and 150 completion tokens per ticket."
    )
    assert r2.raw_volume is not None
    assert r2.raw_volume["active_hours_per_day"] == pytest.approx(24.0)
    assert r2.tokens_in_per_day == pytest.approx(144_000.0)
    assert r2.tokens_out_per_day == pytest.approx(36_000.0)

    r3 = rules.extract_workload_rules(
        "20 lookups per minute during an eight-hour day shift, "
        "400 input tokens and 100 output tokens each."
    )
    assert r3.raw_volume is not None
    assert r3.raw_volume["active_hours_per_day"] == pytest.approx(8.0)
    assert r3.tokens_in_per_day == pytest.approx(3_840_000.0)
    assert r3.tokens_out_per_day == pytest.approx(960_000.0)

    r4 = rules.extract_workload_rules(
        "100 audits per hour operating ten hours daily, "
        "500 input tokens and 100 output tokens per audit."
    )
    assert r4.raw_volume is not None
    assert r4.raw_volume["active_hours_per_day"] == pytest.approx(10.0)
    assert r4.tokens_in_per_day == pytest.approx(500_000.0)
    assert r4.tokens_out_per_day == pytest.approx(100_000.0)


def test_rules_utilization_after_keyword_and_flexible_latency() -> None:
    """Utilization percentages after keywords and hyphenated/flexible latency phrasing must parse cleanly."""
    for phrase, expected_util in [
        ("Running 10M input tokens and 2M output tokens/day at utilization of 45%.", 0.45),
        ("Running 10M input tokens and 2M output tokens/day; utilization is 45%.", 0.45),
        ("Running 10M input tokens and 2M output tokens/day with duty cycle of 60%.", 0.60),
    ]:
        util, _ = rules.extract_utilization(phrase)
        assert util == pytest.approx(expected_util)
        res = rules.extract_workload_rules(phrase)
        assert res.utilization == pytest.approx(expected_util)
        assert res.utilization_assumed is False

    for phrase, expected_lat in [
        ("10M input tokens and 2M output tokens daily with 1.3-second target latency.", 1.3),
        ("10M input tokens and 2M output tokens daily under an 800-ms SLA.", 0.8),
        ("10M input tokens and 2M output tokens daily; latency budget is 0.9s.", 0.9),
        ("10M input tokens and 2M output tokens daily under 0.9s latency.", 0.9),
    ]:
        assert rules.extract_target_latency(phrase) == pytest.approx(expected_lat)
        res = rules.extract_workload_rules(phrase)
        assert res.target_latency_s == pytest.approx(expected_lat)
        assert res.tokens_in_per_day == pytest.approx(10_000_000.0)
        assert res.tokens_out_per_day == pytest.approx(2_000_000.0)


def test_rules_kv_and_tokens_of_role_volume_phrasings() -> None:
    """Key=value declarations and '<num> tokens of <role>' phrasings extract clean in/out volumes."""
    r1 = rules.extract_workload_rules("prompt tokens = 180M; completion tokens = 25M")
    assert r1.tokens_in_per_day == pytest.approx(180_000_000.0)
    assert r1.tokens_out_per_day == pytest.approx(25_000_000.0)

    r2 = rules.extract_workload_rules("Daily profile: prompt_tokens: 12M, completion_tokens: 3M")
    assert r2.tokens_in_per_day == pytest.approx(12_000_000.0)
    assert r2.tokens_out_per_day == pytest.approx(3_000_000.0)

    r3 = rules.extract_workload_rules(
        "Process 2M tokens of raw context and extract 500,000 tokens of incident flags per day."
    )
    assert r3.tokens_in_per_day == pytest.approx(2_000_000.0)
    assert r3.tokens_out_per_day == pytest.approx(500_000.0)

    r4 = rules.extract_workload_rules(
        "1.5M input tokens and 300,000 tokens of summary output daily."
    )
    assert r4.tokens_in_per_day == pytest.approx(1_500_000.0)
    assert r4.tokens_out_per_day == pytest.approx(300_000.0)
