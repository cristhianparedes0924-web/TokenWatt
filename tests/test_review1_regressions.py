"""Regression tests for REVIEW-1 findings (codex123 independent review).

Each test reproduces a finding from docs/REVIEW-1.md using the reviewer's inputs.
All fixes have landed and all 15 tests pass as normal regression tests.
"""

from pathlib import Path
import sqlite3
import pytest

from tokenwatt.cli import main
from tokenwatt.engine.sizing import nodes_needed
from tokenwatt.engine.benchmarks import lookup as benchmark_lookup
from tokenwatt.fetchers.openrouter import parse_models
from tokenwatt.fetchers.vastai import parse_offers
from tokenwatt.models import ApiModel
from tokenwatt.storage import init_db, load_reference_csvs, upsert_models, upsert_offers, find_feasible_offers


@pytest.fixture
def clean_db(tmp_path):
    """Temporary SQLite database with loaded reference data and offline samples."""
    db_file = tmp_path / "regression_test.db"
    conn = init_db(db_file)
    ref_dir = Path(__file__).resolve().parent.parent / "data" / "reference"
    if ref_dir.exists():
        load_reference_csvs(conn, ref_dir)
    conn.close()
    return str(db_file)


@pytest.fixture
def synced_db(clean_db):
    """Temporary SQLite database with reference CSVs and offline sample data synced."""
    main(["sync", "--offline", "--db", clean_db])
    return clean_db


# -------------------------------------------------------------------------
# Finding 1: Both interfaces mark a different model and precision as verified
# -------------------------------------------------------------------------
def test_finding_01_cli_compare_llama_3_1_int8_is_proxy(synced_db, capsys):
    """REVIEW-1 #1: CLI compare for Llama 3.1 70B INT8 on 2x H100 SXM must display [PROXY]."""
    argv = [
        "compare",
        "--model", "meta-llama/llama-3.1-70b-instruct",
        "--tokens-in", "20M",
        "--tokens-out", "5M",
        "--gpu", "H100 SXM",
        "--gpus", "2",
        "--precision", "int8",
        "--db", synced_db,
    ]
    ret = main(argv)
    assert ret in (0, None)
    out = capsys.readouterr().out
    out_norm = " ".join(out.split())
    assert "[PROXY]" in out_norm
    assert "[VERIFIED]" not in out_norm
    assert "Llama 2 vs Llama 3.1" in out_norm
    assert "FP8 vs INT8" in out_norm


# -------------------------------------------------------------------------
# Finding 2: Proxy selection can apply wrong hardware and measurement scope
# -------------------------------------------------------------------------
def test_finding_02_h100_does_not_match_h200_rows(synced_db):
    """REVIEW-1 #2: DGX H200 benchmark rows must not match as H100 SXM without proxy indication."""
    conn = sqlite3.connect(synced_db)
    conn.row_factory = sqlite3.Row
    # Llama 3.3 70B FP8 was measured on H200, not H100 SXM
    match = benchmark_lookup(conn, gpu_name="H100 SXM", params_b=70.0, num_gpus=1, precision="fp8", model_id="meta-llama/llama-3.3-70b-instruct")
    assert match is not None
    # If the hardware is properly indexed as H200, lookup for H100 SXM should report hardware mismatch
    assert any("gpu" in d.lower() or "h200" in d.lower() for d in match.differences)
    conn.close()


# -------------------------------------------------------------------------
# Finding 3: Break-even reports savings for hardware that cannot fit the model
# -------------------------------------------------------------------------
def test_finding_03_breakeven_infeasible_hardware(synced_db, capsys):
    """REVIEW-1 #3: tokenwatt breakeven on 70B with 1x RTX 4090 (24GB) must report infeasible."""
    argv = [
        "breakeven",
        "--model", "meta-llama/llama-3.1-70b-instruct",
        "--gpu", "RTX 4090",
        "--gpus", "1",
        "--tps", "580",
        "--db", synced_db,
    ]
    ret = main(argv)
    out = capsys.readouterr().out
    assert "Physical Feasibility on 1 Node:  False" in out or "infeasible" in out.lower()
    assert "Self-Host (" not in out or "savings" not in out.lower()


# -------------------------------------------------------------------------
# Finding 4: Missing or malformed prices become zero-cost inputs
# -------------------------------------------------------------------------
def test_finding_04_malformed_api_price_not_free():
    """REVIEW-1 #4: parse_models with invalid string price should reject/skip row, not set 0.0."""
    payload = {"data": [{"id": "review/a", "pricing": {"prompt": "oops"}}]}
    models = parse_models(payload)
    if models:
        assert models[0].price_prompt is None or models[0].price_prompt > 0


def test_finding_04_missing_dph_total_not_zero():
    """REVIEW-1 #4: Vast offer with missing dph_total must not become a $0/hr offer."""
    payload = {"offers": [{"id": 999, "gpu_name": "RTX 4090", "num_gpus": 1, "gpu_ram": 24576, "reliability": 0.99}]}
    offers = parse_offers(payload)
    if offers:
        assert offers[0].dph_total > 0


# -------------------------------------------------------------------------
# Finding 5: A successful sync can keep recommending an expired offer
# -------------------------------------------------------------------------
def test_finding_05_expired_offer_not_selected(clean_db):
    """REVIEW-1 #5: Upserting offer 1 then syncing offer 2 should retire offer 1."""
    conn = init_db(clean_db)
    # 1. First snapshot contains cheap offer ID 1
    raw_offers_1 = [{"id": 1, "gpu_name": "RTX 4090", "num_gpus": 1, "gpu_ram": 24576, "dph_total": 0.10, "reliability": 0.99}]
    upsert_offers(conn, parse_offers({"offers": raw_offers_1}))

    # 2. Second snapshot contains only offer ID 2 at higher price
    raw_offers_2 = [{"id": 2, "gpu_name": "RTX 4090", "num_gpus": 1, "gpu_ram": 24576, "dph_total": 0.50, "reliability": 0.99}]
    upsert_offers(conn, parse_offers({"offers": raw_offers_2}))

    # Feasible offer selection should select from current snapshot (ID 2), not expired ID 1
    offers = find_feasible_offers(conn, gpu_name="RTX 4090", min_vram_gb=10.0, num_gpus=1)
    assert len(offers) > 0
    assert offers[0].id == 2
    conn.close()


# -------------------------------------------------------------------------
# Finding 7: A free API crashes CLI break-even
# -------------------------------------------------------------------------
def test_finding_07_free_api_breakeven_no_overflow(clean_db, capsys):
    """REVIEW-1 #7: A model with price_prompt=0.0 and price_completion=0.0 must not crash CLI."""
    conn = init_db(clean_db)
    conn.execute(
        "INSERT INTO api_models (id, name, price_prompt, price_completion, params_b, updated_at) "
        "VALUES ('review/free', 'Free Model', 0.0, 0.0, 8.0, '2026-11-10T00:00:00')"
    )
    conn.commit()
    conn.close()

    argv = ["breakeven", "--model", "review/free", "--db", clean_db, "--tps", "100"]
    ret = main(argv)
    assert ret in (0, None)
    out = capsys.readouterr().out.lower()
    assert "no finite break-even" in out or "free api" in out


# -------------------------------------------------------------------------
# Finding 8: Sync misreports fetch failures and loses HTTP 429 details
# -------------------------------------------------------------------------
def test_finding_08_sync_returns_failure_on_fetch_error(clean_db, monkeypatch, capsys):
    """REVIEW-1 #8: When live fetches fail, CLI sync must exit with non-zero status."""
    from tokenwatt.fetchers import FetchError

    def mock_fail(*args, **kwargs):
        raise FetchError("Connection timed out")

    monkeypatch.setattr("tokenwatt.fetchers.openrouter.fetch_models", mock_fail)
    monkeypatch.setattr("tokenwatt.fetchers.vastai.fetch_offers", mock_fail)

    ret = main(["sync", "--db", clean_db])
    assert ret != 0, f"Expected non-zero exit status on sync failure, got {ret}"


# -------------------------------------------------------------------------
# Finding 9: Offer selection can contradict the requested configuration
# -------------------------------------------------------------------------
def test_finding_09_exact_gpu_identity_and_count(synced_db):
    """REVIEW-1 #9: Requesting RTX 4090 with 1 GPU must not select RTX 4090D or 4 GPUs."""
    conn = sqlite3.connect(synced_db)
    conn.row_factory = sqlite3.Row
    offers = find_feasible_offers(conn, gpu_name="RTX 4090", min_vram_gb=10.0, num_gpus=1)
    for o in offers:
        assert o.gpu_name == "RTX 4090", f"Expected exact 'RTX 4090', got '{o.gpu_name}'"
        assert o.num_gpus == 1, f"Expected 1 GPU, got {o.num_gpus}"
        assert o.reliability >= 0.95
    conn.close()


# -------------------------------------------------------------------------
# Finding 10: Unvalidated CLI numbers produce impossible outputs or tracebacks
# -------------------------------------------------------------------------
def test_finding_10_invalid_cli_arguments_exit_with_error(synced_db):
    """REVIEW-1 #10: CLI flags out of range (--prompt-ratio 2, --pue -1, --tps inf) must exit with error."""
    # 1. Prompt ratio > 1.0
    with pytest.raises(SystemExit):
        main(["breakeven", "--prompt-ratio", "2.0", "--db", synced_db])

    # 2. PUE < 1.0
    with pytest.raises(SystemExit):
        main(["compare", "--pue", "-1.0", "--db", synced_db])

    # 3. Infinite throughput
    with pytest.raises(SystemExit):
        main(["breakeven", "--tps", "inf", "--db", synced_db])


# -------------------------------------------------------------------------
# Finding 11: A supported prompt-only workload crashes the chart
# -------------------------------------------------------------------------
def test_finding_11_prompt_only_workload_zero_load_no_crash(clean_db):
    """REVIEW-1 #11: Workload with t_in > 0, t_out = 0, and w_in = 0 must not divide by zero."""
    from tokenwatt.models import Workload, Assumptions, ApiModel, GpuOffer
    from tokenwatt.engine.cost import compare

    w = Workload(tokens_in_per_day=20_000_000, tokens_out_per_day=0)
    a = Assumptions(w_in=0.0, utilization=0.50)
    model = ApiModel(id="test/model", name="test/model", price_prompt=1e-6, price_completion=2e-6, params_b=8.0)
    offer = GpuOffer(id=1, gpu_name="RTX 4090", num_gpus=1, gpu_ram_gb=24.0, total_vram_gb=24.0, dph_total=0.50, reliability=0.99, geolocation="US")

    res = compare(w, model, offer, params_b=8.0, precision="fp16", tokens_per_second=100.0, tdp_watts=450, a=a)
    assert res.t_eq == 0.0
    assert res.nodes == 0


# -------------------------------------------------------------------------
# Finding 12: Missing model metadata is silently replaced in sizing
# -------------------------------------------------------------------------
def test_finding_12_unknown_model_metadata_not_silently_defaulted(clean_db, capsys):
    """REVIEW-1 #12: Unknown model 'review/unknown-405b' must not be sized as an 8B model."""
    argv = ["breakeven", "--model", "review/unknown-405b", "--db", clean_db, "--tps", "100"]
    ret = main(argv)
    # Under fix: should exit with non-zero status or require pricing/size flags
    assert ret != 0, f"Expected non-zero exit status for unknown model without overrides, got {ret}"


# -------------------------------------------------------------------------
# Finding 13: Boundary arithmetic in nodes_needed
# -------------------------------------------------------------------------
def test_finding_13_nodes_needed_boundary_arithmetic():
    """REVIEW-1 #13: 1,000,000,001 load on 1,000,000,000 capacity requires 2 nodes."""
    assert nodes_needed(1_000_000_001, 1_000_000_000) == 2
    assert nodes_needed(1_000_000_000, 1_000_000_000) == 1
    assert nodes_needed(25_056_000, 25_056_000) == 1


# -------------------------------------------------------------------------
# Finding 15: Schema integrity and lookup semantics
# -------------------------------------------------------------------------
def test_finding_15_search_wildcard_escaping(synced_db, capsys):
    """REVIEW-1 #15: Searching for '%' should only match models with literal '%' in name/id."""
    main(["models", "--search", "%", "--db", synced_db])
    out = capsys.readouterr().out
    assert "Showing top" not in out or "118" not in out


# -------------------------------------------------------------------------
# Follow-up: BF16 != FP16 in benchmark lookup
# -------------------------------------------------------------------------
def test_followup_bf16_vs_fp16_is_proxy(clean_db):
    """REVIEW-1 Follow-up: BF16 target matching FP16 benchmark row must be proxy, not verified."""
    conn = sqlite3.connect(clean_db)
    conn.row_factory = sqlite3.Row
    # Llama 2 7B row in throughput_benchmarks.csv is FP16
    match = benchmark_lookup(conn, gpu_name="RTX 4090", params_b=7.0, num_gpus=1, precision="bf16", model_id="meta-llama/llama-2-7b-chat")
    assert match is not None
    assert match.label == "proxy", f"Expected proxy for BF16 vs FP16, got {match.label}"
    assert any("precision" in d.lower() for d in match.differences)
    conn.close()
