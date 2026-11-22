"""Streamlit UI test suite using AppTest (headless, no browser).

Verifies that the dashboard runs against offline test databases,
renders accurate financial metrics for canonical SPEC inputs,
and safely handles edge cases (infeasible nodes, zero-load charts, empty catalogs).
"""

from pathlib import Path
import json
import os
import pytest
from streamlit.testing.v1 import AppTest

from tokenwatt.app import data
from tokenwatt.models import GpuOffer
from tokenwatt.storage import init_db, load_reference_csvs, upsert_models, upsert_offers


@pytest.fixture
def seeded_db(tmp_path):
    """Seed an isolated temporary test database with reference CSVs and sample data."""
    db_file = tmp_path / "tokenwatt_test.db"
    conn = init_db(db_file)

    ref_dir = Path(__file__).resolve().parent.parent / "data" / "reference"
    if ref_dir.exists():
        load_reference_csvs(conn, ref_dir)

    samples_dir = Path(__file__).resolve().parent.parent / "data" / "samples"
    or_files = sorted(samples_dir.glob("openrouter*.json"))
    if or_files:
        from tokenwatt.fetchers.openrouter import parse_models
        with open(or_files[0], "r", encoding="utf-8") as f:
            upsert_models(conn, parse_models(json.load(f)))

    vast_files = sorted(samples_dir.glob("vastai*.json"))
    if vast_files:
        from tokenwatt.fetchers.vastai import parse_offers
        with open(vast_files[0], "r", encoding="utf-8") as f:
            upsert_offers(conn, parse_offers(json.load(f)))

    conn.close()
    return str(db_file)


def test_streamlit_app_smoke_spec_example_2(monkeypatch, seeded_db):
    """Smoke test: Streamlit app runs with default inputs (SPEC Example 2) against temporary DB."""
    monkeypatch.setenv("TOKENWATT_DB", seeded_db)
    monkeypatch.setattr("tokenwatt.app.data.DB_PATH", Path(seeded_db))
    app_path = Path(__file__).resolve().parent.parent / "src" / "tokenwatt" / "app" / "streamlit_app.py"
    at = AppTest.from_file(str(app_path), default_timeout=30)
    at.run()

    # 1. Verify no unhandled exceptions occurred
    assert not at.exception, f"App threw unexpected exceptions: {at.exception}"

    # 2. Check labelled metric value
    api_metric = next((m for m in at.metric if m.label == "API per day"), None)
    assert api_metric is not None, f"Could not find 'API per day' metric among: {[(m.label, m.value) for m in at.metric]}"
    assert api_metric.value == "$18.00", f"Expected '$18.00' API daily cost, got {api_metric.value}"

    # 3. Check provenance status
    md_texts = " ".join(m.value for m in at.markdown)
    assert "user assumption" in md_texts or "verified" in md_texts or "proxy" in md_texts


def test_streamlit_app_infeasible_hardware(monkeypatch, seeded_db):
    """Regression test (Finding 3): Selecting hardware that cannot hold model displays infeasible."""
    monkeypatch.setenv("TOKENWATT_DB", seeded_db)
    monkeypatch.setattr("tokenwatt.app.data.DB_PATH", Path(seeded_db))
    app_path = Path(__file__).resolve().parent.parent / "src" / "tokenwatt" / "app" / "streamlit_app.py"
    at = AppTest.from_file(str(app_path), default_timeout=30)
    at.run()

    # Select RTX 4090 and 1 GPU for 70B INT8 (needs 84 GB, node has 24 GB)
    for s in at.selectbox:
        if "GPU type" in s.label:
            s.select("RTX 4090")
        elif "GPUs per node" in s.label:
            s.select("1")
    at.run()

    assert not at.exception
    self_metric = next((m for m in at.metric if "Self-host per day" in m.label), None)
    assert self_metric is not None
    assert self_metric.value.lower() == "infeasible"
    err_texts = " ".join(e.value for e in at.error)
    assert "not feasible" in err_texts or "needs" in err_texts


def test_streamlit_app_zero_load_chart(monkeypatch, seeded_db):
    """Regression test (Finding 11): Zero output tokens with w_in=0 should not crash the chart."""
    monkeypatch.setenv("TOKENWATT_DB", seeded_db)
    monkeypatch.setattr("tokenwatt.app.data.DB_PATH", Path(seeded_db))
    app_path = Path(__file__).resolve().parent.parent / "src" / "tokenwatt" / "app" / "streamlit_app.py"
    at = AppTest.from_file(str(app_path), default_timeout=30)
    at.run()

    for ni in at.number_input:
        if "Completion" in ni.label:
            ni.set_value(0)
        elif "w_in" in ni.label:
            ni.set_value(0.0)
    at.run()

    assert not at.exception
    info_texts = " ".join(i.value for i in at.info)
    assert "compute load is zero" in info_texts.lower()


def test_streamlit_app_empty_database_handling(monkeypatch, tmp_path):
    """Regression test (Finding 6): Database without offers or models shows recovery message without crash."""
    empty_db = tmp_path / "empty.db"
    conn = init_db(empty_db)
    # Insert model with no offers or reference data
    conn.execute(
        "INSERT INTO api_models (id, name, price_prompt, price_completion, params_b, updated_at) "
        "VALUES ('dummy', 'dummy', 0.001, 0.001, 8.0, '2026-11-10')"
    )
    conn.commit()
    conn.close()

    monkeypatch.setenv("TOKENWATT_DB", str(empty_db))
    monkeypatch.setattr("tokenwatt.app.data.DB_PATH", Path(empty_db))
    app_path = Path(__file__).resolve().parent.parent / "src" / "tokenwatt" / "app" / "streamlit_app.py"
    at = AppTest.from_file(str(app_path), default_timeout=30)
    at.run()

    assert not at.exception
    err_texts = " ".join(e.value for e in at.error)
    assert "no gpu rental offers" in err_texts.lower() or "no models" in err_texts.lower()


def test_pick_offer_delegates_to_find_feasible_offers_and_handles_snapshot_reliability_vram(
    tmp_path, monkeypatch
):
    """data.pick_offer delegates to storage.find_feasible_offers for snapshots, reliability, and VRAM."""
    db_file = tmp_path / "offers.db"
    conn = init_db(db_file)

    # Snapshot 1: cheap RTX 4090 (will be retired by snapshot 2)
    upsert_offers(
        conn,
        [
            GpuOffer(
                id=1, gpu_name="RTX 4090", num_gpus=1, gpu_ram_gb=24.0,
                total_vram_gb=24.0, dph_total=0.10, reliability=0.99, geolocation="US",
            ),
        ],
    )
    # Snapshot 2: replaces snapshot 1; only low-reliability 1x RTX 4090 and 1x A100 40GB exist
    upsert_offers(
        conn,
        [
            GpuOffer(
                id=2, gpu_name="RTX 4090", num_gpus=1, gpu_ram_gb=24.0,
                total_vram_gb=24.0, dph_total=0.45, reliability=0.88, geolocation="US",
            ),
            GpuOffer(
                id=3, gpu_name="A100 PCIe", num_gpus=1, gpu_ram_gb=40.0,
                total_vram_gb=40.0, dph_total=1.10, reliability=0.98, geolocation="US",
            ),
        ],
    )

    calls = []
    orig_find = data.find_feasible_offers

    def spy_find(*args, **kwargs):
        calls.append(kwargs)
        return orig_find(*args, **kwargs)

    monkeypatch.setattr(data, "find_feasible_offers", spy_find)

    # 1. Reliability relaxation: picks latest snapshot offer (id=2, $0.45, NOT expired id=1) with note
    offer_rel, note_rel = data.pick_offer(conn, "RTX 4090", 1, 20.0)
    assert offer_rel is not None and offer_rel.id == 2
    assert "reliability >= 0.95" in note_rel
    assert "0.88" in note_rel

    # 2. Infeasible VRAM: returns real DB offer (id=3, 40 GB < 84 GB) with empty note
    offer_inf, note_inf = data.pick_offer(conn, "A100 PCIe", 1, 84.0)
    assert offer_inf is not None and offer_inf.id == 3
    assert offer_inf.total_vram_gb == 40.0
    assert note_inf == ""

    # 3. Missing GPU/count: find_feasible_offers synthetic id=0 fallback is mapped to (None, "")
    offer_none, note_none = data.pick_offer(conn, "H100 SXM", 8, 84.0)
    assert offer_none is None
    assert note_none == ""

    assert len(calls) == 3
    assert calls[0]["gpu_name"] == "RTX 4090"
    assert calls[0]["num_gpus"] == 1
    assert calls[0]["min_reliability"] == pytest.approx(0.95)
    conn.close()


def test_ai_tab_surfaces_utilization_assumed_when_no_problems(monkeypatch, seeded_db):
    """AI tab clearly surfaces utilization_assumed == True even when extraction has no problems."""
    from tokenwatt.ai import extractor as ai_extractor
    from tokenwatt.ai.schemas import ExtractedWorkload

    monkeypatch.setenv("TOKENWATT_DB", seeded_db)
    monkeypatch.setattr("tokenwatt.app.data.DB_PATH", Path(seeded_db))

    assumed_result = ExtractedWorkload(
        model_id="meta-llama/llama-3.1-70b-instruct",
        tokens_in_per_day=20_000_000.0,
        tokens_out_per_day=5_000_000.0,
        utilization=0.50,
        utilization_assumed=True,
        precision="fp16",
        extraction_method="rules",
        notes="assumed 50%, not stated",
    )
    monkeypatch.setattr(ai_extractor, "extract_workload", lambda *args, **kwargs: assumed_result)

    app_path = Path(__file__).resolve().parent.parent / "src" / "tokenwatt" / "app" / "streamlit_app.py"
    at = AppTest.from_file(str(app_path), default_timeout=30)
    at.run()

    ta = next(t for t in at.text_area if t.key == "ai_text")
    ta.set_value("Llama 3.1 70B with 20M prompt and 5M completion tokens per day")
    at.run()

    btn = next(b for b in at.button if "Extract" in b.label)
    btn.click()
    at.run()

    assert not at.exception
    # No error/correction warnings when only utilization was defaulted
    warn_texts = " ".join(w.value for w in at.warning)
    assert "needs correction" not in warn_texts.lower()

    # Assumed 50% indicator must still be clearly visible in info + captions
    info_texts = " ".join(i.value for i in at.info)
    caption_texts = " ".join(c.value for c in at.caption)
    assert "utilization assumed at 50%" in info_texts.lower()
    assert "utilization assumed at 50%" in caption_texts.lower()


def test_ai_tab_partial_volume_keeps_valid_prompt_tokens_and_flags_missing(monkeypatch, seeded_db):
    """Partial extraction (prompt > 0, completion == 0) keeps prompt tokens and flags completion."""
    from tokenwatt.ai import extractor as ai_extractor
    from tokenwatt.ai.schemas import ExtractedWorkload

    monkeypatch.setenv("TOKENWATT_DB", seeded_db)
    monkeypatch.setattr("tokenwatt.app.data.DB_PATH", Path(seeded_db))

    partial_result = ExtractedWorkload(
        model_id="meta-llama/llama-3.1-8b-instruct",
        tokens_in_per_day=8_000_000.0,
        tokens_out_per_day=0.0,
        utilization=0.60,
        utilization_assumed=False,
        precision="fp16",
        extraction_method="rules",
        notes="Missing completion token volume per request",
    )
    monkeypatch.setattr(ai_extractor, "extract_workload", lambda *args, **kwargs: partial_result)

    app_path = Path(__file__).resolve().parent.parent / "src" / "tokenwatt" / "app" / "streamlit_app.py"
    at = AppTest.from_file(str(app_path), default_timeout=30)
    at.run()

    ta = next(t for t in at.text_area if t.key == "ai_text")
    ta.set_value(
        "Batch document indexing analyzing 10,000 documents daily on Llama 3.1 8B. "
        "Each document averages 800 prompt tokens at 60% utilization."
    )
    at.run()

    btn = next(b for b in at.button if "Extract" in b.label)
    btn.click()
    at.run()

    assert not at.exception
    warn_texts = " ".join(w.value for w in at.warning).lower()
    assert "needs correction" in warn_texts
    assert "completion tokens per day" in warn_texts

    prompt_ni = next(ni for ni in at.number_input if ni.label == "Prompt tokens per day")
    comp_ni = next(ni for ni in at.number_input if ni.label == "Completion tokens per day")
    assert prompt_ni.value == 8_000_000
    assert comp_ni.value == 0


def test_ai_tab_local_llm_choice_uses_local_llm_provider_without_mutating_env(monkeypatch, seeded_db):
    """Selecting 'Local LLM' passes provider_name='local-llm' and does not mutate os.environ."""
    monkeypatch.setenv("TOKENWATT_DB", seeded_db)
    monkeypatch.delenv("TOKENWATT_LLM_BASE_URL", raising=False)
    monkeypatch.setattr("tokenwatt.app.data.DB_PATH", Path(seeded_db))

    import urllib.error
    import urllib.request

    checked_urls = []

    def fake_urlopen(url, timeout=0.7):
        checked_urls.append(url)
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)

    seen_providers = []
    from tokenwatt.ai import extractor as ai_extractor
    from tokenwatt.ai.schemas import ExtractedWorkload

    def spy_extract(text, provider_name=None, conn=None):
        seen_providers.append(provider_name)
        return ExtractedWorkload(
            model_id="meta-llama/llama-3.1-70b-instruct",
            tokens_in_per_day=20_000_000.0,
            tokens_out_per_day=5_000_000.0,
            utilization=0.50,
            utilization_assumed=False,
            precision="fp16",
            extraction_method="rules",
            notes="Audit: 20,000,000 prompt; 5,000,000 completion",
        )

    monkeypatch.setattr(ai_extractor, "extract_workload", spy_extract)

    app_path = Path(__file__).resolve().parent.parent / "src" / "tokenwatt" / "app" / "streamlit_app.py"
    at = AppTest.from_file(str(app_path), default_timeout=30)
    at.run()

    radio = next(r for r in at.radio if r.key == "ai_provider")
    radio.set_value("Local LLM")
    at.run()

    # Local server is unreachable -> shows warning mentioning scripts/run_local_llm.sh and default URL
    warn_texts = " ".join(w.value for w in at.warning)
    assert "run_local_llm.sh" in warn_texts
    assert "http://127.0.0.1:8765/v1" in warn_texts
    assert checked_urls and checked_urls[0] == "http://127.0.0.1:8765/v1/models"

    ta = next(t for t in at.text_area if t.key == "ai_text")
    ta.set_value("Llama 3.1 70B with 20M prompt and 5M completion tokens per day at 50% utilization")
    at.run()

    btn = next(b for b in at.button if "Extract" in b.label)
    btn.click()
    at.run()

    assert not at.exception
    assert seen_providers == ["local-llm"]
    assert "TOKENWATT_LLM_BASE_URL" not in os.environ
    warn_after = " ".join(w.value for w in at.warning).lower()
    assert "fallback" in warn_after


def test_ai_tab_local_llm_reachable_reads_env_and_omits_unreachable_warning(monkeypatch, seeded_db):
    """When TOKENWATT_LLM_BASE_URL responds with valid OpenAI /models JSON, no unreachable warning shows."""
    monkeypatch.setenv("TOKENWATT_DB", seeded_db)
    monkeypatch.setenv("TOKENWATT_LLM_BASE_URL", "http://127.0.0.1:9876/v1")
    monkeypatch.setattr("tokenwatt.app.data.DB_PATH", Path(seeded_db))

    import urllib.request

    class FakeResp:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, n=-1):
            return b'{"object": "list", "data": [{"id": "qwen2.5-3b-instruct"}]}'

    checked_urls = []

    def fake_urlopen(url, timeout=0.7):
        checked_urls.append(url)
        return FakeResp()

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)

    app_path = Path(__file__).resolve().parent.parent / "src" / "tokenwatt" / "app" / "streamlit_app.py"
    at = AppTest.from_file(str(app_path), default_timeout=30)
    at.run()

    radio = next(r for r in at.radio if r.key == "ai_provider")
    radio.set_value("Local LLM")
    at.run()

    assert not at.exception
    assert checked_urls and checked_urls[0] == "http://127.0.0.1:9876/v1/models"
    warn_texts = " ".join(w.value for w in at.warning)
    assert "run_local_llm.sh" not in warn_texts
    caption_texts = " ".join(c.value for c in at.caption)
    assert "http://127.0.0.1:9876/v1" in caption_texts


def test_ai_tab_missing_model_and_missing_prompt_keeps_completion_tokens(monkeypatch, seeded_db):
    """Partial extraction with missing model_id and None prompt tokens keeps completion tokens."""
    from tokenwatt.ai.schemas import ExtractedWorkload
    from tokenwatt.ai import extractor as ai_extractor

    monkeypatch.setenv("TOKENWATT_DB", seeded_db)
    monkeypatch.setattr("tokenwatt.app.data.DB_PATH", Path(seeded_db))

    partial = ExtractedWorkload(
        model_id=None,
        tokens_in_per_day=None,  # type: ignore[arg-type]
        tokens_out_per_day=2_500_000.0,
        utilization=0.60,
        utilization_assumed=False,
        precision="bf16",
        extraction_method="rules",
        notes="No model specified in text; Missing prompt token volume",
    )
    monkeypatch.setattr(ai_extractor, "extract_workload", lambda *args, **kwargs: partial)

    app_path = Path(__file__).resolve().parent.parent / "src" / "tokenwatt" / "app" / "streamlit_app.py"
    at = AppTest.from_file(str(app_path), default_timeout=30)
    at.run()

    ta = next(t for t in at.text_area if t.key == "ai_text")
    ta.set_value("Generate 2.5M completion tokens per day at 60% utilization")
    at.run()

    btn = next(b for b in at.button if "Extract" in b.label)
    btn.click()
    at.run()

    assert not at.exception
    warn_texts = " ".join(w.value for w in at.warning).lower()
    assert "needs correction" in warn_texts
    assert "prompt tokens per day" in warn_texts
    assert "no model was recognised" in warn_texts

    prompt_ni = next(ni for ni in at.number_input if ni.label == "Prompt tokens per day")
    comp_ni = next(ni for ni in at.number_input if ni.label == "Completion tokens per day")
    assert prompt_ni.value == 0
    assert comp_ni.value == 2_500_000
