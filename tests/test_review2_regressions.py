"""Regression tests for REVIEW-2 findings (codex123 independent review, round 2).

Tests findings 1, 6, and 8 using the reviewer's reproducing inputs.
All fixes have landed and all 4 tests pass as normal regression tests.
"""

from pathlib import Path
import sqlite3
import pytest

from tokenwatt.cli import main
from tokenwatt.engine.benchmarks import lookup as benchmark_lookup
from tokenwatt.storage import init_db, upsert_offers, find_feasible_offers
from tokenwatt.fetchers.vastai import parse_offers


@pytest.fixture
def clean_db(tmp_path):
    """Temporary SQLite database with initialized schema."""
    db_file = tmp_path / "review2_test.db"
    conn = init_db(db_file)
    ref_dir = Path(__file__).resolve().parent.parent / "data" / "reference"
    if ref_dir.exists():
        from tokenwatt.storage import load_reference_csvs
        load_reference_csvs(conn, ref_dir)
    conn.close()
    return str(db_file)


# -------------------------------------------------------------------------
# Finding 1: An incomplete benchmark row can earn "verified"
# -------------------------------------------------------------------------
def test_review2_finding_01_incomplete_benchmark_cannot_be_verified(tmp_path):
    """REVIEW-2 #1: Benchmark with only gpu_name and tokens_per_second must never be verified."""
    db_file = tmp_path / "incomplete_bench.db"
    conn = init_db(db_file)
    # Incomplete benchmark row: missing model_family, params_b, precision, metric_scope, source_url
    conn.execute(
        "INSERT INTO throughput_benchmarks (gpu_name, tokens_per_second) "
        "VALUES ('RTX 4090', 100.0)"
    )
    conn.commit()

    match = benchmark_lookup(
        conn,
        gpu_name="RTX 4090",
        params_b=7.0,
        num_gpus=1,
        precision="fp16",
        model_id="meta-llama/llama-2-7b-chat",
    )
    conn.close()

    assert match is not None
    # An incomplete row must never earn "verified"; it must be proxy or rejected
    assert match.label != "verified", (
        f"Incomplete benchmark row was erroneously marked '{match.label}'. "
        "All verification dimensions must be present and known on both target and benchmark row."
    )
    assert any(
        "unspecified" in d.lower() or "missing" in d.lower() or "unverified" in d.lower()
        for d in match.differences
    ), f"Expected differences noting missing evidence, got {match.differences}"


# -------------------------------------------------------------------------
# Finding 6: The AI tab and CLI crash on an intentional validation result
# -------------------------------------------------------------------------
def test_review2_finding_06_app_handles_validation_note_without_crash(clean_db, monkeypatch):
    """REVIEW-2 #6 (App part): 1% out-of-range utilization renders warning and does not crash."""
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("TOKENWATT_DB", clean_db)
    monkeypatch.setattr("tokenwatt.app.data.DB_PATH", Path(clean_db))

    app_path = Path(__file__).resolve().parent.parent / "src" / "tokenwatt" / "app" / "streamlit_app.py"
    at = AppTest.from_file(str(app_path), default_timeout=30)
    at.run()

    # Enter prompt with 1% utilization in the AI tab
    ta = next((t for t in at.text_area if t.key == "ai_text"), None)
    assert ta is not None, "Could not find 'ai_text' textarea widget in AI tab"
    ta.set_value("Llama 3.1 70B with 1M prompt tokens and 200k completion tokens per day and 1% utilization")
    at.run()

    btn = next((b for b in at.button if "Extract" in b.label), None)
    assert btn is not None, "Could not find 'Extract workload' button"
    btn.click()
    at.run()

    # Must not crash with unhandled exception (e.g. float(None))
    assert not at.exception, f"App threw unexpected exception on 1% utilization: {at.exception}"

    # Must display validation warning explaining that utilization is outside 5%-100%
    warning_texts = " ".join(w.value for w in at.warning)
    assert "utilization" in warning_texts.lower()
    assert "5%" in warning_texts or "needs correction" in warning_texts.lower()


def test_review2_finding_06_cli_assist_handles_none_utilization(clean_db, capsys):
    """REVIEW-2 #6 (CLI part): tokenwatt assist must not crash with TypeError on None utilization."""
    argv = [
        "assist",
        "Llama 3.1 70B with 1M prompt tokens and 200k completion tokens per day and 1% utilization",
        "--provider", "rules",
        "--db", clean_db,
    ]
    # Under fix: CLI should exit cleanly or return error, not crash with unhandled TypeError
    ret = main(argv)
    assert ret in (0, 1)
    captured = capsys.readouterr()
    assert "TypeError" not in captured.err


# -------------------------------------------------------------------------
# Finding 8: The offer result changes meaning with caller bytecode
# -------------------------------------------------------------------------
def test_review2_finding_08_offer_selection_plain_dataclass(clean_db):
    """REVIEW-2 #8: Offer selection must return a plain dataclass with explicit fields, not opcode inspection."""
    conn = init_db(clean_db)
    raw = [{"id": 101, "gpu_name": "RTX 4090", "num_gpus": 1, "gpu_ram": 24576, "dph_total": 0.50, "reliability": 0.99}]
    upsert_offers(conn, parse_offers({"offers": raw}))

    res = find_feasible_offers(conn, gpu_name="RTX 4090", min_vram_gb=10.0, num_gpus=1)
    conn.close()

    # The result must be a plain dataclass (or class) with named attributes
    # and must NOT change meaning based on inspecting caller frame opcode
    assert not isinstance(res, tuple), (
        "find_feasible_offers returned a tuple subclass with bytecode-dependent iter behavior. "
        "Expected a plain result dataclass (e.g. OfferSelection(offer, alternatives, rule_text))."
    )
    # Check for expected dataclass fields
    assert hasattr(res, "offer") or hasattr(res, "best")
    assert hasattr(res, "alternatives") or hasattr(res, "alts")
    assert hasattr(res, "rule_text") or hasattr(res, "rule")
