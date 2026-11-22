"""Tests for serving throughput benchmark lookup engine (Build Step 5).

Verifies benchmark matching logic, difference auditing, and proxy vs verified labelling.
"""

from pathlib import Path
import pytest

from tokenwatt.storage import init_db, load_reference_csvs
from tokenwatt.engine.benchmarks import (
    lookup,
    extract_model_family,
    is_same_family,
    is_same_precision,
    BenchmarkMatch,
)


@pytest.fixture(scope="module")
def ref_conn():
    """In-memory database pre-loaded with reference throughput benchmarks."""
    conn = init_db(":memory:")
    ref_dir = Path(__file__).resolve().parent.parent / "data" / "reference"
    load_reference_csvs(conn, ref_dir)
    return conn


class TestBenchmarkLookup:
    """Tests for lookup() in engine/benchmarks.py."""

    def test_llama_3_1_70b_int8_on_2x_h100_is_proxy_not_verified(self, ref_conn):
        """Build Step 5 Bugfix verification:

        Llama 3.1 70B INT8 evaluated against the MLPerf Llama 2 70B FP8 row
        must be classified as 'proxy', NOT 'verified', and must list model and precision differences.
        """
        match = lookup(
            ref_conn,
            gpu_name="H100 SXM",
            params_b=70.0,
            num_gpus=2,
            precision="int8",
            model_id="meta-llama/llama-3.1-70b-instruct",
        )

        assert match is not None
        assert isinstance(match, BenchmarkMatch)
        assert match.tokens_per_second == pytest.approx(5539.47, abs=1e-2)

        # Must be proxy, NEVER verified
        assert match.label == "proxy"
        assert match.label != "verified"

        # Check explicit difference tracking
        diff_str = " ".join(match.differences)
        assert "model: Llama 2 vs Llama 3.1" in diff_str or "Llama 2" in diff_str
        assert "precision: FP8 vs INT8" in diff_str or "FP8" in diff_str

        # Check stable short source label
        assert match.source_label == "MLPerf Inference v4.0 (NVIDIA, 2x H100 SXM)"
        assert "mlcommons" in match.source_url.lower()

    def test_verified_benchmark_exact_match(self, ref_conn):
        """When family, parameters, precision, GPU, and GPU count match exactly, label must be 'verified'."""
        match = lookup(
            ref_conn,
            gpu_name="H100 SXM",
            params_b=70.0,
            num_gpus=2,
            precision="FP8",
            model_id="meta-llama/llama-2-70b-chat",
        )

        assert match is not None
        assert match.label == "verified"
        assert len(match.differences) == 0

    def test_extract_model_family(self):
        assert extract_model_family("meta-llama/llama-3.1-70b-instruct") == "Llama 3.1"
        assert extract_model_family("meta-llama/llama-3.3-70b-instruct") == "Llama 3.3"
        assert extract_model_family("meta-llama/llama-2-70b-chat") == "Llama 2"
        assert extract_model_family("mistralai/mistral-7b-instruct") == "Mistral"
        assert extract_model_family("qwen/qwen-2.5-72b-instruct") == "Qwen 2.5"
        assert extract_model_family(None) == "Unknown"

    def test_precision_compatibility(self):
        assert is_same_precision("fp16", "fp16") is True
        assert is_same_precision("int8", "INT8") is True
        assert is_same_precision("fp8", "int8") is False
        assert is_same_precision("fp16", "int4") is False

    def test_nonexistent_gpu_returns_none(self, ref_conn):
        match = lookup(
            ref_conn,
            gpu_name="NonExistentGpu9000",
            params_b=70.0,
            num_gpus=2,
            precision="int8",
        )
        assert match is None
