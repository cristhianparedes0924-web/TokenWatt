"""Tests for GenAI Sizing Assistant, Rule-Based Extractor, and Fallback Paths."""
from __future__ import annotations

import json
import sqlite3
from unittest.mock import MagicMock, patch

import pytest

from tokenwatt.ai.evaluate import evaluate_case
from tokenwatt.ai.extractor import extract_workload
from tokenwatt.ai.memo import generate_memo
from tokenwatt.ai.providers import BaseLlmProvider
from tokenwatt.ai.rules import (
    extract_model_id,
    extract_precision,
    extract_target_latency,
    extract_utilization,
    extract_workload_rules,
    parse_number_with_units,
)
from tokenwatt.ai.schemas import ExtractedWorkload
from tokenwatt.models import ComparisonResult
from tokenwatt.storage import init_db


def test_parse_number_with_units():
    assert parse_number_with_units("20M") == 20_000_000.0
    assert parse_number_with_units("500k") == 500_000.0
    assert parse_number_with_units("2.5 million") == 2_500_000.0
    assert parse_number_with_units("10,000") == 10_000.0
    assert parse_number_with_units("1.5B") == 1_500_000_000.0
    assert parse_number_with_units("invalid") is None


def test_extract_model_id():
    assert extract_model_id("Running on Llama 3.1 70B") == "meta-llama/llama-3.1-70b-instruct"
    assert extract_model_id("Using Llama-3.1-8B-Instruct") == "meta-llama/llama-3.1-8b-instruct"
    assert extract_model_id("Deploying Qwen-2.5-72B-Instruct") == "qwen/qwen-2.5-72b-instruct"
    assert extract_model_id("Testing Mistral-7B-Instruct") == "mistralai/mistral-7b-instruct"
    assert extract_model_id("Llama-3.1-405B cluster") == "meta-llama/llama-3.1-405b-instruct"


def test_extract_precision_and_utilization():
    assert extract_precision("INT8 quantized weights") == "int8"
    assert extract_precision("4-bit AWQ model") == "int4"
    assert extract_precision("Standard FP16 baseline") == "fp16"

    assert extract_utilization("Target 50% utilization") == (0.50, None)
    assert extract_utilization("at 80% sustained overnight") == (0.80, None)
    assert extract_utilization("40% daytime utilization") == (0.40, None)
    assert extract_utilization("no utilization mentioned") == (0.50, None)

    # Out-of-range checks (< 5% or > 100%)
    val_low, note_low = extract_utilization("1% utilization")
    assert val_low is None
    assert note_low is not None and "Out-of-range" in note_low

    val_high, note_high = extract_utilization("150% utilization")
    assert val_high is None
    assert note_high is not None and "Out-of-range" in note_high


def test_rule_based_extractor_independent_periods():
    text = "Llama 3.1 8B with 100 prompt tokens per hour and 1000 completion tokens per day"
    res = extract_workload_rules(text)
    assert res.tokens_in_per_day == 2400.0
    assert res.tokens_out_per_day == 1000.0
    assert res.model_id == "meta-llama/llama-3.1-8b-instruct"


def test_rule_based_extractor_no_model():
    text = "Processing 50k prompt tokens and 10k completion tokens daily at 60% utilization"
    res = extract_workload_rules(text)
    assert res.model_id is None
    assert res.tokens_in_per_day == 50_000.0
    assert res.tokens_out_per_day == 10_000.0
    assert res.utilization == 0.60
    assert "No model specified" in res.notes


def test_extract_target_latency():
    assert extract_target_latency("Need answers under 2 seconds") == 2.0
    assert extract_target_latency("Target latency 1.8s") == 1.8
    assert extract_target_latency("Response latency of 3.5s") == 3.5
    assert extract_target_latency("Latency requirement: 1.2s") == 1.2
    assert extract_target_latency("No SLA specified") is None


def test_rule_based_extractor_conversations_multiplier():
    text = (
        "We are running a customer support chatbot handling 10,000 conversations a day. "
        "Each conversation averages 400 prompt tokens and 100 completion tokens on Llama-3.1-8B-Instruct. "
        "We expect 50% peak utilization and need responsive answers under 2 seconds."
    )
    res = extract_workload_rules(text)
    assert res.model_id == "meta-llama/llama-3.1-8b-instruct"
    assert res.tokens_in_per_day == 4_000_000.0
    assert res.tokens_out_per_day == 1_000_000.0
    assert res.total_tokens == 5_000_000.0
    assert res.utilization == 0.50
    assert res.target_latency_s == 2.0
    assert res.precision == "fp16"
    assert res.tier == "small"


def test_rule_based_extractor_direct_daily_volume():
    text = (
        "High-throughput financial compliance log parsing cluster. We ingest 200M input tokens "
        "of transaction audit logs and output 50M tokens of anomaly summaries daily on "
        "Llama-3.1-70B-Instruct INT8 at 50% utilization, 2.0s latency."
    )
    res = extract_workload_rules(text)
    assert res.model_id == "meta-llama/llama-3.1-70b-instruct"
    assert res.tokens_in_per_day == 200_000_000.0
    assert res.tokens_out_per_day == 50_000_000.0
    assert res.total_tokens == 250_000_000.0
    assert res.precision == "int8"
    assert res.tier == "large"


def test_rule_based_extractor_time_conversions():
    # Per hour: 100k prompt and 20k output per hour -> * 24 = 2.4M and 480k
    text = "We process 100k prompt tokens and 20k output tokens per hour on Llama-3.1-8B"
    res = extract_workload_rules(text)
    assert res.tokens_in_per_day == 2_400_000.0
    assert res.tokens_out_per_day == 480_000.0

    # Monthly: 30M prompt and 6M output per month -> / 30 = 1M and 200k
    text2 = "We process 30M prompt tokens and 6M completion tokens monthly on Llama-3.1-8B"
    res2 = extract_workload_rules(text2)
    assert res2.tokens_in_per_day == 1_000_000.0
    assert res2.tokens_out_per_day == 200_000.0

    # Weekly: 14M prompt and 2.1M completion per week -> / 7 = 2M and 300k
    text3 = "Academic grading assistant on llama 3.1 70b int8. 14 million prompt tokens per week and 2.1 million completion tokens per week."
    res3 = extract_workload_rules(text3)
    assert res3.tokens_in_per_day == 2_000_000.0
    assert res3.tokens_out_per_day == 300_000.0


def test_rule_based_extractor_rate_window_and_verb_tokens():
    # 50 requests per second across 10 peak hours daily: 50 * 3600 * 10 = 1.8M requests
    # sends 80 tokens, produces 20 tokens -> 144M in, 36M out
    text = "50 requests per second across 10 peak hours daily. Each request sends 80 tokens and produces 20 tokens using mistral-7b."
    res = extract_workload_rules(text)
    assert res.model_id == "mistralai/mistral-7b-instruct"
    assert res.tokens_in_per_day == 144_000_000.0
    assert res.tokens_out_per_day == 36_000_000.0
    assert res.tier == "large"

    # Shift hours: 1,200 calls per hour over an 8-hour shift = 9,600 calls
    text_shift = "1,200 incoming customer calls per hour over an 8-hour shift, each call transcript averaging 2,500 prompt tokens with an output memo of 250 completion tokens on llama-3.1-8b."
    res_shift = extract_workload_rules(text_shift)
    assert res_shift.tokens_in_per_day == 24_000_000.0
    assert res_shift.tokens_out_per_day == 2_400_000.0


def test_llm_extractor_fallback_on_garbage(tmp_path):
    """When LLM provider returns invalid non-JSON output, fallback to rules must occur seamlessly."""
    db_file = tmp_path / "test_ai.db"
    conn = init_db(db_file)

    class MockGarbageProvider(BaseLlmProvider):
        @property
        def name(self) -> str:
            return "mock_garbage"

        @property
        def model_name(self) -> str:
            return "garbage-model-1"

        def is_configured(self) -> bool:
            return True

        def complete(self, prompt: str) -> tuple[str | None, float]:
            return "I am sorry, but I cannot assist with this request. Blah blah.", 0.25

    prompt_text = "We process 20M prompt and 5M completion tokens daily on Llama-3.1-70B-Instruct INT8."

    with patch("tokenwatt.ai.extractor.get_provider", return_value=MockGarbageProvider()):
        extracted = extract_workload(prompt_text, provider_name="mock", conn=conn)

    # Should have fallen back to rule-based extractor
    assert extracted.extraction_method == "rules"
    assert extracted.tokens_in_per_day == 20_000_000.0
    assert extracted.tokens_out_per_day == 5_000_000.0
    assert extracted.precision == "int8"

    # Verify audit log in ai_log (Finding 7: record attempted provider and fallback)
    cur = conn.cursor()
    cur.execute("SELECT prompt, model_used, is_fallback, raw_response FROM ai_log")
    row = cur.fetchone()
    assert row is not None
    assert row[0] == prompt_text
    assert "mock_garbage" in row[1] and "rules" in row[1]
    assert row[2] == 1  # is_fallback = 1
    assert "Blah blah" in row[3]


def test_llm_extractor_invalid_payload_fallback(tmp_path):
    """When LLM returns non-finite, negative, or out-of-range quantities, fallback must trigger (Finding 3)."""
    db_file = tmp_path / "test_ai_invalid.db"
    conn = init_db(db_file)

    class MockInvalidProvider(BaseLlmProvider):
        @property
        def name(self) -> str:
            return "mock_invalid"

        @property
        def model_name(self) -> str:
            return "invalid-model-v1"

        def is_configured(self) -> bool:
            return True

        def complete(self, prompt: str) -> tuple[str | None, float]:
            payload = {
                "tokens_in_per_day": -10,
                "tokens_out_per_day": "NaN",
                "utilization": 1.5,
                "precision": "bogus",
            }
            return json.dumps(payload), 0.10

    prompt_text = "50,000 queries daily on Llama-3.1-8B at 50% utilization with 500 prompt and 100 output tokens"

    with patch("tokenwatt.ai.extractor.get_provider", return_value=MockInvalidProvider()):
        extracted = extract_workload(prompt_text, provider_name="mock_invalid", conn=conn)

    # Must fall back to rules because payload failed validation
    assert extracted.extraction_method == "rules"
    assert extracted.tokens_in_per_day == 25_000_000.0
    assert extracted.tokens_out_per_day == 5_000_000.0
    assert extracted.utilization == 0.50

    cur = conn.cursor()
    cur.execute("SELECT model_used, is_fallback FROM ai_log")
    row = cur.fetchone()
    assert row is not None
    assert row[1] == 1  # is_fallback = 1
    assert "mock_invalid" in row[0] and "rules" in row[0]


def test_memo_number_verification_rejects_hallucinations():
    """Memo numbers come only from the engine; hallucinated numbers in polished LLM text must be rejected (Finding 4)."""
    res = ComparisonResult(
        api_cost_day=18.0,
        api_cost_month=540.0,
        api_cost_per_1m=0.72,
        p_eff=0.00000072,
        t_total=25_000_000.0,
        t_eq=7_000_000.0,
        required_vram_gb=84.0,
        feasible=True,
        node_capacity_day=25_056_000.0,
        nodes=1,
        self_cost_day=38.47,
        self_cost_month=1154.10,
        self_cost_per_1m=1.5388,
        savings_day=-20.47,
        breakeven_volume_1node=53_432_099.0,
        breakeven_feasible_1node=True,
        load_factor=0.65,
        energy_kwh_day=12.0,
        co2_kg_day=4.18,
        cheaper="api",
        infeasible_reason=None,
    )

    class MockHallucinatingProvider(BaseLlmProvider):
        @property
        def name(self) -> str:
            return "mock_hallucinating"

        @property
        def model_name(self) -> str:
            return "hallucinating-model-v1"

        def is_configured(self) -> bool:
            return True

        def complete(self, prompt: str) -> tuple[str | None, float]:
            return "The assumed total daily price is $999999; procure eighty nodes immediately under this plan.", 0.20

    memo = generate_memo(res, provider=MockHallucinatingProvider(), model_name="Llama-3.1-70B")
    # Must reject $999999 and return deterministic template
    assert "$999999" not in memo
    assert "MANAGED API RECOMMENDED" in memo
    assert "$18.00/day" in memo


def test_unconfigured_provider_fails_evaluation():
    """Evaluating with an unconfigured provider must fail fast rather than silently logging rules (Finding 7)."""
    with patch.dict("os.environ", {"GEMINI_API_KEY": ""}, clear=True):
        with pytest.raises(ValueError, match="is not configured"):
            from tokenwatt.ai.evaluate import run_evaluation
            run_evaluation(dataset_path="docs/eval/workloads.json", provider="gemini")


def test_llm_extractor_success_path(tmp_path):
    """When LLM returns valid JSON, it is parsed and recorded as non-fallback."""
    db_file = tmp_path / "test_ai_success.db"
    conn = init_db(db_file)

    valid_payload = {
        "model_id": "meta-llama/llama-3.1-70b-instruct",
        "tokens_in_per_day": 15000000.0,
        "tokens_out_per_day": 3000000.0,
        "utilization": 0.50,
        "precision": "int8",
        "target_latency_s": 2.5,
    }

    class MockSuccessProvider(BaseLlmProvider):
        @property
        def name(self) -> str:
            return "mock_success"

        @property
        def model_name(self) -> str:
            return "success-model-v1"

        def is_configured(self) -> bool:
            return True

        def complete(self, prompt: str) -> tuple[str | None, float]:
            return json.dumps(valid_payload), 0.15

    prompt_text = "15,000 queries daily on 70B INT8"

    with patch("tokenwatt.ai.extractor.get_provider", return_value=MockSuccessProvider()):
        extracted = extract_workload(prompt_text, provider_name="mock", conn=conn)

    assert extracted.extraction_method == "mock_success"
    assert extracted.tokens_in_per_day == 15_000_000.0
    assert extracted.tokens_out_per_day == 3_000_000.0
    assert extracted.utilization == 0.50

    cur = conn.cursor()
    cur.execute("SELECT is_fallback, model_used FROM ai_log")
    row = cur.fetchone()
    assert row is not None
    assert row[0] == 0  # is_fallback = 0
    assert row[1] == "mock_success:success-model-v1"


def test_generate_memo_api_cheaper():
    res = ComparisonResult(
        api_cost_day=18.0,
        api_cost_month=540.0,
        api_cost_per_1m=0.72,
        p_eff=0.00000072,
        t_total=25_000_000.0,
        t_eq=7_000_000.0,
        required_vram_gb=84.0,
        feasible=True,
        node_capacity_day=25_056_000.0,
        nodes=1,
        self_cost_day=38.40,
        self_cost_month=1152.0,
        self_cost_per_1m=1.536,
        savings_day=-20.40,
        breakeven_volume_1node=53_333_333.0,
        breakeven_feasible_1node=True,
        load_factor=0.65,
        energy_kwh_day=15.60,
        co2_kg_day=5.43,
        cheaper="api",
    )
    memo = generate_memo(res, model_name="Llama-3.1-70B")
    assert "MANAGED API RECOMMENDED" in memo
    assert "$18.00/day" in memo
    assert "$38.40/day" in memo
    assert "53,333,333" in memo


def test_generate_memo_self_host_cheaper():
    res = ComparisonResult(
        api_cost_day=180.0,
        api_cost_month=5400.0,
        api_cost_per_1m=0.72,
        p_eff=0.00000072,
        t_total=250_000_000.0,
        t_eq=70_000_000.0,
        required_vram_gb=84.0,
        feasible=True,
        node_capacity_day=25_056_000.0,
        nodes=3,
        self_cost_day=115.20,
        self_cost_month=3456.0,
        self_cost_per_1m=0.4608,
        savings_day=64.80,
        breakeven_volume_1node=53_333_333.0,
        breakeven_feasible_1node=True,
        load_factor=0.65,
        energy_kwh_day=46.80,
        co2_kg_day=16.29,
        cheaper="self-host",
    )
    memo = generate_memo(res, model_name="Llama-3.1-70B")
    assert "SELF-HOSTING RECOMMENDED" in memo
    assert "$64.80/day" in memo
    assert "3 dedicated GPU node(s)" in memo


def test_generate_memo_infeasible():
    res = ComparisonResult(
        api_cost_day=18.0,
        api_cost_month=540.0,
        api_cost_per_1m=0.72,
        p_eff=0.00000072,
        t_total=25_000_000.0,
        t_eq=7_000_000.0,
        required_vram_gb=84.0,
        feasible=False,
        node_capacity_day=25_056_000.0,
        nodes=0,
        self_cost_day=None,
        self_cost_month=None,
        self_cost_per_1m=None,
        savings_day=None,
        breakeven_volume_1node=53_333_333.0,
        breakeven_feasible_1node=False,
        load_factor=0.65,
        energy_kwh_day=0.0,
        co2_kg_day=0.0,
        cheaper="api",
        infeasible_reason="not feasible: needs 84.00 GB, node has 24.00 GB",
    )
    memo = generate_memo(res)
    assert "HARDWARE INFEASIBLE" in memo
    assert "84.00 GB" in memo


def test_evaluate_case_tolerances():
    workload = {
        "id": "test-case",
        "description": "test",
        "expected": {
            "model_id": "meta-llama/llama-3.1-70b-instruct",
            "tokens_in_per_day": 10_000_000,
            "tokens_out_per_day": 2_000_000,
            "utilization": 0.50,
        },
    }
    # Within 5% tolerance
    good_extracted = ExtractedWorkload(
        model_id="meta-llama/llama-3.1-70b-instruct",
        tokens_in_per_day=10_400_000,  # +4%
        tokens_out_per_day=1_950_000,  # -2.5%
        utilization=0.52,  # +0.02
    )
    res = evaluate_case(workload, good_extracted)
    assert res["passed"] is True

    # Beyond 5% tolerance
    bad_extracted = ExtractedWorkload(
        model_id="meta-llama/llama-3.1-70b-instruct",
        tokens_in_per_day=11_000_000,  # +10%
        tokens_out_per_day=2_000_000,
        utilization=0.50,
    )
    res_bad = evaluate_case(workload, bad_extracted)
    assert res_bad["passed"] is False
