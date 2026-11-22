"""Unit tests for Build Step 9 improvements in AI extraction and evaluation.

Tests:
1. Latency: magnitude + unit (ms -> /1000, s, seconds) in both word orders.
2. Precision: BF16 distinctly preserved as 'bf16'.
3. Missing utilization labelled default: 'assumed 50%, not stated' with utilization_assumed=True.
4. Role-tagged volume parsing:
   - 'per second' / 'each second' continuous for 24 hours
   - 'each month' / 'monthly'
   - 'N-token answer/reply/response'
   - 'generated' / 'output' / 'completion' synonyms
   - weekly volumes with N working days
   - validation note when quantity is missing or ambiguous (never silently 0)
5. Evaluator DB logging: evaluation calls populate ai_log table.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from tokenwatt.ai.evaluate import evaluate_case, run_evaluation
from tokenwatt.ai.extractor import extract_workload
from tokenwatt.ai.rules import (
    extract_precision,
    extract_target_latency,
    extract_workload_rules,
)
from tokenwatt.ai.schemas import ExtractedWorkload
from tokenwatt.storage import init_db


def test_latency_parsing_both_word_orders_and_ms():
    """Verify latency parsing handles ms -> /1000 and s in both word orders."""
    # Word order 1: Number + unit before keyword
    assert extract_target_latency("A real-time assistant requiring 650ms latency allowance") == 0.65
    assert extract_target_latency("A low-latency agent with 2.2s target response time") == 2.2
    assert extract_target_latency("Strict 500 milliseconds SLA target") == 0.50
    assert extract_target_latency("Interactive pipeline requiring 1.5 seconds response time") == 1.5

    # Word order 2: Keyword before number + unit
    assert extract_target_latency("Target latency: 800 ms for online search") == 0.80
    assert extract_target_latency("Target response time 650 milliseconds on average") == 0.65
    assert extract_target_latency("Latency requirement of 3.0s under peak load") == 3.0
    assert extract_target_latency("SLA of 400 ms per query") == 0.40

    # Comparison phrases
    assert extract_target_latency("Must respond in under 2 seconds") == 2.0
    assert extract_target_latency("Must finish within 250ms") == 0.25

    # Parenthesized
    assert extract_target_latency("Real-time summarizer (300 ms)") == 0.30
    assert extract_target_latency("Interactive coding agent (1.8s)") == 1.8


def test_precision_preserves_bf16():
    """Verify BF16 stays BF16 and is distinctly preserved, not aliased to FP16."""
    text_bf16 = "Serving Meta Llama 3.1 70B in native BF16 format with 50% utilization"
    assert extract_precision(text_bf16) == "bf16"

    workload = extract_workload_rules(
        "Chatbot processing 1,000 queries daily with 500 prompt tokens and 100 completion tokens on Llama 3.1 70B in BF16"
    )
    assert workload.precision == "bf16"


def test_missing_utilization_labelled_default():
    """Missing utilization must be flagged as assumed 50% in notes and schema."""
    text_no_util = (
        "Customer service assistant handling 5,000 conversations daily with 300 input tokens "
        "and 150-token answer on Llama-3.1-8B-Instruct."
    )
    workload = extract_workload_rules(text_no_util)
    assert workload.utilization == 0.50
    assert workload.utilization_assumed is True
    assert "assumed 50%, not stated" in (workload.notes or "")

    # When utilization is explicitly stated, utilization_assumed should be False
    text_with_util = (
        "Customer service assistant handling 5,000 conversations daily with 300 input tokens "
        "and 150-token answer on Llama-3.1-8B-Instruct at 60% daytime utilization."
    )
    workload_stated = extract_workload_rules(text_with_util)
    assert workload_stated.utilization == 0.60
    assert workload_stated.utilization_assumed is False
    assert "assumed 50%, not stated" not in (workload_stated.notes or "")


def test_rate_each_second_continuous_24h():
    """Verify 'each second' continuous for 24 hours computes correct daily totals."""
    text = (
        "Telecommunications fraud detection engine scoring 3.2 requests each second, "
        "continuously for 24 hours. Each fraud check takes 350 input tokens and produces "
        "a 50-token answer using Mistral-7B-Instruct."
    )
    workload = extract_workload_rules(text)
    # 3.2 req/s * 3600 s/h * 24 h = 276,480 req/day
    expected_reqs = 3.2 * 3600 * 24
    assert workload.tokens_in_per_day == pytest.approx(expected_reqs * 350, rel=1e-3)
    assert workload.tokens_out_per_day == pytest.approx(expected_reqs * 50, rel=1e-3)
    assert workload.model_id == "mistralai/mistral-7b-instruct"
    assert workload.raw_volume["kind"] == "per_request"
    assert workload.raw_volume["requests_period"] == "second"


def test_rate_each_month_and_monthly():
    """Verify 'each month' / 'monthly' computes correct daily totals (divided by 30)."""
    text = (
        "Automated financial report generator handling 60 thousand requests each month. "
        "Each report averages 1,500 prompt tokens and generates a 300-token summary on "
        "Llama 3.1 70B."
    )
    workload = extract_workload_rules(text)
    # 60,000 req/month / 30 = 2,000 req/day
    assert workload.tokens_in_per_day == pytest.approx(2000.0 * 1500, rel=1e-3)
    assert workload.tokens_out_per_day == pytest.approx(2000.0 * 300, rel=1e-3)
    assert workload.raw_volume["kind"] == "per_request"
    assert workload.raw_volume["requests_period"] == "month"


def test_hyphenated_token_answer_reply_response():
    """Verify 'N-token answer/reply/response' synonyms are captured."""
    # 150-token answer
    w1 = extract_workload_rules(
        "Legal clause analyzer processing 20,000 clauses daily on Llama 3.1 8B. 800 input tokens each with 150-token answer."
    )
    assert w1.tokens_out_per_day == pytest.approx(20000 * 150, rel=1e-3)

    # 250-token reply
    w2 = extract_workload_rules(
        "Email responder triaging 4,000 tickets daily on Mistral 7B. 600 prompt tokens with 250-token reply."
    )
    assert w2.tokens_out_per_day == pytest.approx(4000 * 250, rel=1e-3)

    # 100-token response
    w3 = extract_workload_rules(
        "Internal Slack bot servicing 10,000 queries daily on Llama 3.1 8B. 400 prompt tokens with 100-token response."
    )
    assert w3.tokens_out_per_day == pytest.approx(10000 * 100, rel=1e-3)


def test_generated_output_completion_synonyms():
    """Verify 'generated' / 'output' / 'completion' synonyms are captured accurately."""
    # 'generating 300 completion tokens'
    w1 = extract_workload_rules(
        "Code assistant processing 5,000 snippets daily on Llama 3.1 70B. 1,000 prompt tokens, generating 300 completion tokens."
    )
    assert w1.tokens_out_per_day == pytest.approx(5000 * 300, rel=1e-3)

    # 'producing 200 output tokens'
    w2 = extract_workload_rules(
        "Document classifier handling 8,000 articles daily on Mistral 7B. 900 input tokens, producing 200 output tokens."
    )
    assert w2.tokens_out_per_day == pytest.approx(8000 * 200, rel=1e-3)

    # 'yielding 150 generated tokens'
    w3 = extract_workload_rules(
        "Customer triage agent handling 12,000 tickets daily on Llama 3.1 8B. 500 prompt tokens, yielding 150 generated tokens."
    )
    assert w3.tokens_out_per_day == pytest.approx(12000 * 150, rel=1e-3)


def test_weekly_volume_with_working_days():
    """Verify weekly volumes with N working days uses N as divisor instead of 7."""
    text = (
        "Enterprise document indexing pipeline processing 42,000 documents weekly "
        "over 6 working days. Average document requires 1,000 prompt tokens and "
        "yields 200 output tokens on Llama 3.1 70B."
    )
    workload = extract_workload_rules(text)
    # 42,000 / 6 = 7,000 req/day (NOT 42,000 / 7 = 6,000)
    assert workload.tokens_in_per_day == pytest.approx(7000.0 * 1000, rel=1e-3)
    assert workload.tokens_out_per_day == pytest.approx(7000.0 * 200, rel=1e-3)
    assert workload.raw_volume["active_days_per_week"] == 6.0


def test_missing_quantity_returns_validation_note():
    """Missing or ambiguous quantity must return a validation note, never silently 0."""
    # Missing completion size
    text_missing_out = (
        "Document indexing job analyzing 10,000 documents daily on Llama 3.1 8B. "
        "Each document has 800 prompt tokens. Target latency 2.5s."
    )
    w_out = extract_workload_rules(text_missing_out)
    assert w_out.tokens_out_per_day == 0.0
    assert w_out.confidence < 0.90
    assert "Missing completion token volume" in (w_out.notes or "")

    # Missing model
    text_missing_model = (
        "Chatbot servicing 5,000 queries daily with 400 prompt tokens and 100 completion tokens."
    )
    w_model = extract_workload_rules(text_missing_model)
    assert w_model.model_id is None
    assert "No model specified in text" in (w_model.notes or "")


def test_evaluator_passes_db_conn_and_logs(tmp_path: Path):
    """Verify evaluator passes DB connection and evaluation calls reach ai_log audit table."""
    db_file = tmp_path / "test_eval_audit.db"
    conn = init_db(db_file)

    # Run evaluation using rules on a mini dataset
    mini_dataset = tmp_path / "mini_workloads.json"
    mini_dataset.write_text(
        """[
            {
                "id": "test-case-01",
                "description": "Customer support bot with 1,000 queries daily, 400 prompt tokens and 100 completion tokens on Llama-3.1-8B-Instruct.",
                "expected": {
                    "model_id": "meta-llama/llama-3.1-8b-instruct",
                    "tokens_in_per_day": 400000,
                    "tokens_out_per_day": 100000,
                    "utilization": 0.50
                }
            }
        ]""",
        encoding="utf-8",
    )

    acc, results, report_path = run_evaluation(
        dataset_path=mini_dataset,
        provider="rules",
        output_dir=tmp_path,
        conn=conn,
    )
    assert acc == 100.0
    assert len(results) == 1

    # Check ai_log in DB
    rows = conn.execute("SELECT prompt, model_used FROM ai_log").fetchall()
    assert len(rows) == 1
    assert rows[0][1] == "rules"
    assert "Customer support bot" in rows[0][0]


def test_evaluate_case_null_expected_fields():
    """Verify evaluate_case handles null expected fields without TypeError and enforces validation notes."""
    # Case 1: tokens_out_per_day is null in expected (missing completion size in text)
    desc_missing_out = (
        "Document indexing job analyzing 10,000 documents daily on Llama 3.1 8B. "
        "Each document averages 800 prompt tokens. Target latency 2.5s."
    )
    workload_case_out = {
        "id": "synthetic-null-out",
        "description": desc_missing_out,
        "expected": {
            "model_id": "meta-llama/llama-3.1-8b-instruct",
            "tokens_in_per_day": 8000000,
            "tokens_out_per_day": None,  # Not stated in text
            "target_latency_s": 2.5,
            "utilization": 0.50,
        },
    }
    ext_out = extract_workload_rules(desc_missing_out)
    res_out = evaluate_case(workload_case_out, ext_out)
    assert res_out["passed"] is True
    assert res_out["out_ok"] is True
    assert res_out["in_ok"] is True
    assert res_out["model_ok"] is True

    # If an extractor invented completion tokens when expected is null, it must fail
    invented_out = ExtractedWorkload(
        model_id="meta-llama/llama-3.1-8b-instruct",
        tokens_in_per_day=8000000.0,
        tokens_out_per_day=500000.0,  # Invented!
        utilization=0.50,
        target_latency_s=2.5,
        notes="No note",
    )
    res_invented = evaluate_case(workload_case_out, invented_out)
    assert res_invented["passed"] is False
    assert res_invented["out_ok"] is False

    # If an extractor returned 0 completion tokens but without a validation note, it must fail
    zero_no_note = ExtractedWorkload(
        model_id="meta-llama/llama-3.1-8b-instruct",
        tokens_in_per_day=8000000.0,
        tokens_out_per_day=0.0,
        utilization=0.50,
        target_latency_s=2.5,
        notes="Audit: 8,000,000 tokens/day",  # Pure audit formula, no validation note!
    )
    res_no_note = evaluate_case(workload_case_out, zero_no_note)
    assert res_no_note["passed"] is False
    assert res_no_note["out_ok"] is False

    # Case 2: model_id is null in expected (missing model in text)
    desc_missing_model = (
        "Internal chatbot processing 5,000 queries daily with 400 prompt tokens and 100 completion tokens."
    )
    workload_case_model = {
        "id": "synthetic-null-model",
        "description": desc_missing_model,
        "expected": {
            "model_id": None,  # Not stated in text
            "tokens_in_per_day": 2000000,
            "tokens_out_per_day": 500000,
            "utilization": 0.50,
        },
    }
    ext_model = extract_workload_rules(desc_missing_model)
    res_model = evaluate_case(workload_case_model, ext_model)
    assert res_model["passed"] is True
    assert res_model["model_ok"] is True

    # If an extractor invented a model when expected is null, it must fail
    invented_model = ExtractedWorkload(
        model_id="meta-llama/llama-3.1-70b-instruct",  # Invented!
        tokens_in_per_day=2000000.0,
        tokens_out_per_day=500000.0,
        utilization=0.50,
        notes="No model specified in text",
    )
    res_inv_model = evaluate_case(workload_case_model, invented_model)
    assert res_inv_model["passed"] is False
    assert res_inv_model["model_ok"] is False
