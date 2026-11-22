"""Regression tests for REVIEW-3 findings and Phase A contracts.

Covers:
1. Memo verification & verdict preservation (REVIEW-2 #4 / REVIEW-3):
   polishing that mutates numbers or swaps API vs Self-Host / Parity verdicts
   must fall back to the deterministic template.
2. Extractor payload validation & null model_mention handling (REVIEW-2 #3 / REVIEW-3):
   validate_extracted_payload and extract_workload accept legitimate null
   model_mention cleanly while rejecting bogus or negative numeric payloads.
3. Unstated utilization handling (REVIEW-2 #6 / REVIEW-3):
   omitted utilization sets utilization=0.50 and utilization_assumed=True with
   an explicit assumption note, while explicit utilization sets utilization_assumed=False.
4. Dashboard offer selection delegation (data.pick_offer -> storage.find_feasible_offers):
   latest-snapshot scoping, VRAM feasibility filtering/shortfall return, and
   reliability >= 0.95 preference with documented fallback note.
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any

import pytest

from tokenwatt import storage
from tokenwatt.ai import extractor, memo, normalize
from tokenwatt.ai.providers import BaseLlmProvider
from tokenwatt.app import data
from tokenwatt.models import ComparisonResult


class _MockPolishProvider(BaseLlmProvider):
    """Test double simulating an LLM memo-polishing provider."""

    def __init__(self, response_text: str | None) -> None:
        self._response_text = response_text

    @property
    def name(self) -> str:
        return "mock-polish"

    @property
    def model_name(self) -> str:
        return "mock-model-1"

    def is_configured(self) -> bool:
        return True

    def complete(
        self,
        prompt: str,
        system: str | None = None,
        schema: dict[str, Any] | None = None,
    ) -> tuple[str | None, float]:
        return self._response_text, 0.05


class _MockExtractProvider(BaseLlmProvider):
    """Test double returning pre-canned JSON text from extract()."""

    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload

    @property
    def name(self) -> str:
        return "local-llm"

    @property
    def model_name(self) -> str:
        return "mock-qwen"

    def is_configured(self) -> bool:
        return True

    def complete(
        self,
        prompt: str,
        system: str | None = None,
        schema: dict[str, Any] | None = None,
    ) -> tuple[str | None, float]:
        return json.dumps(self._payload), 0.04


def _make_result(
    *,
    cheaper: str,
    api_cost_day: float,
    self_cost_day: float,
    nodes: int = 1,
) -> ComparisonResult:
    """Build a valid ComparisonResult fixture for memo tests."""
    savings_day = api_cost_day - self_cost_day
    t_total = 25_000_000.0
    t_eq = 7_000_000.0
    return ComparisonResult(
        api_cost_day=api_cost_day,
        api_cost_month=api_cost_day * 30.0,
        api_cost_per_1m=(api_cost_day / t_total) * 1_000_000.0,
        p_eff=api_cost_day / t_total,
        t_total=t_total,
        t_eq=t_eq,
        required_vram_gb=84.0,
        feasible=True,
        node_capacity_day=239_305_104.0,
        nodes=nodes,
        self_cost_day=self_cost_day,
        self_cost_month=self_cost_day * 30.0,
        self_cost_per_1m=(self_cost_day / t_total) * 1_000_000.0,
        savings_day=savings_day,
        breakeven_volume_1node=53_333_333.0,
        breakeven_feasible_1node=True,
        load_factor=0.65,
        energy_kwh_day=15.60 * nodes,
        co2_kg_day=5.43 * nodes,
        cheaper=cheaper,
    )


def _insert_offer(
    conn: sqlite3.Connection,
    *,
    offer_id: int,
    gpu_name: str,
    num_gpus: int,
    gpu_ram_mb: int,
    dph_total: float,
    reliability: float,
    fetched_at: str,
) -> None:
    """Insert a synthetic gpu_offers row at an explicit snapshot timestamp."""
    total_vram_gb = float(num_gpus * round(gpu_ram_mb / 1024.0))
    conn.execute(
        """
        INSERT INTO gpu_offers (
            id, gpu_name, num_gpus, gpu_ram_mb, total_vram_gb,
            dph_total, reliability, geolocation, fetched_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (offer_id, gpu_name, num_gpus, gpu_ram_mb, total_vram_gb, dph_total, reliability, "US", fetched_at),
    )
    conn.commit()


# -------------------------------------------------------------------------
# 1. Memo number verification & verdict consistency
# -------------------------------------------------------------------------


def test_memo_verify_polished_memo_numbers_rejects_mutated_figures():
    """verify_polished_memo_numbers accepts exact template figures and rejects invented ones."""
    res = _make_result(cheaper="api", api_cost_day=18.00, self_cost_day=38.40)
    template = memo.generate_memo(res, provider=None, model_name="Llama 3.1 70B")

    assert memo.verify_polished_memo_numbers(template, template) is True

    mutated = template.replace("$18.00/day", "$99.00/day")
    assert memo.verify_polished_memo_numbers(mutated, template) is False

    extra_num = template + " We also expect 42 additional standby nodes."
    assert memo.verify_polished_memo_numbers(extra_num, template) is False


def test_memo_generate_memo_falls_back_when_polish_mutates_numbers():
    """generate_memo falls back to deterministic template if LLM alters any number."""
    res = _make_result(cheaper="api", api_cost_day=18.00, self_cost_day=38.40)
    template = memo.generate_memo(res, provider=None, model_name="Llama 3.1 70B")
    bad_polish = template.replace("$18.00/day", "$999.00/day")

    out = memo.generate_memo(res, provider=_MockPolishProvider(bad_polish), model_name="Llama 3.1 70B")

    assert out == template
    assert "$999.00/day" not in out
    assert "MANAGED API RECOMMENDED" in out


def test_memo_generate_memo_preserves_api_verdict_when_numbers_unchanged():
    """Polishing that preserves all numbers but swaps API -> Self-Host verdict must fall back."""
    res = _make_result(cheaper="api", api_cost_day=18.00, self_cost_day=38.40)
    template = memo.generate_memo(res, provider=None, model_name="Llama 3.1 70B")

    swapped = template.replace(
        "Conclusion: MANAGED API RECOMMENDED (Below Break-Even Volume)",
        "Conclusion: SELF-HOSTING RECOMMENDED (Cost Advantage)",
    ).replace(
        "Remain on managed API endpoints until token throughput approaches break-even volume.",
        "Begin staging dedicated GPU reservations for this model workload.",
    )
    assert memo.verify_polished_memo_numbers(swapped, template) is True

    out = memo.generate_memo(res, provider=_MockPolishProvider(swapped), model_name="Llama 3.1 70B")

    assert "MANAGED API RECOMMENDED" in out
    assert "SELF-HOSTING RECOMMENDED" not in out


def test_memo_generate_memo_preserves_selfhost_verdict_when_numbers_unchanged():
    """Polishing that preserves all numbers but swaps Self-Host -> API verdict must fall back."""
    res = _make_result(cheaper="self-host", api_cost_day=180.00, self_cost_day=115.20, nodes=3)
    template = memo.generate_memo(res, provider=None, model_name="Llama 3.1 70B")

    swapped = template.replace(
        "Conclusion: SELF-HOSTING RECOMMENDED (Cost Advantage)",
        "Conclusion: MANAGED API RECOMMENDED (Below Break-Even Volume)",
    ).replace(
        "Begin staging dedicated GPU reservations for this model workload.",
        "Remain on managed API endpoints until token throughput approaches break-even volume.",
    )
    assert memo.verify_polished_memo_numbers(swapped, template) is True

    out = memo.generate_memo(res, provider=_MockPolishProvider(swapped), model_name="Llama 3.1 70B")

    assert "SELF-HOSTING RECOMMENDED" in out
    assert "MANAGED API RECOMMENDED" not in out


def test_memo_generate_memo_preserves_parity_verdict_when_numbers_unchanged():
    """Polishing that preserves all numbers but swaps Parity -> Self-Host verdict must fall back."""
    res = _make_result(cheaper="parity", api_cost_day=38.40, self_cost_day=38.40)
    template = memo.generate_memo(res, provider=None, model_name="Llama 3.1 70B")

    swapped = template.replace(
        "Conclusion: COST PARITY (API and Dedicated Self-Hosting are Equal)",
        "Conclusion: SELF-HOSTING RECOMMENDED (Cost Advantage)",
    )
    assert memo.verify_polished_memo_numbers(swapped, template) is True

    out = memo.generate_memo(res, provider=_MockPolishProvider(swapped), model_name="Llama 3.1 70B")

    assert "COST PARITY" in out
    assert "SELF-HOSTING RECOMMENDED" not in out


# -------------------------------------------------------------------------
# 2. Extractor null model_mention vs bogus/negative numbers
# -------------------------------------------------------------------------


def test_validate_extracted_payload_accepts_null_model_mention():
    """validate_extracted_payload accepts null model_mention when volume and metadata are valid."""
    payload = {
        "model_mention": None,
        "precision": "fp8",
        "utilization_percent": 60,
        "latency_s": 0.9,
        "volume": {
            "kind": "daily_totals",
            "prompt_tokens": 12_000_000,
            "completion_tokens": 3_000_000,
            "period": "day",
        },
    }
    is_valid, reason = extractor.validate_extracted_payload(payload)
    assert is_valid is True
    assert reason is None


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"tokens_in_per_day": -10, "tokens_out_per_day": 1000},
        {"tokens_in_per_day": 1000, "tokens_out_per_day": float("nan")},
        {"tokens_in_per_day": float("inf"), "tokens_out_per_day": 1000},
        {"volume": {"kind": "daily_totals", "prompt_tokens": -500, "completion_tokens": 1000}},
        {"volume": {"kind": "daily_totals", "prompt_tokens": 0, "completion_tokens": 0}},
        {
            "volume": {
                "kind": "per_request",
                "requests": -5,
                "prompt_tokens_per_request": 400,
                "completion_tokens_per_request": 100,
            }
        },
        {
            "volume": {
                "kind": "per_request",
                "requests": 1000,
                "prompt_tokens_per_request": 400,
                "completion_tokens_per_request": -50,
            }
        },
        {
            "precision": "bogus_q2",
            "volume": {"kind": "daily_totals", "prompt_tokens": 1_000_000, "completion_tokens": 200_000},
        },
        {
            "latency_s": -0.5,
            "volume": {"kind": "daily_totals", "prompt_tokens": 1_000_000, "completion_tokens": 200_000},
        },
        {
            "latency_s": 0,
            "volume": {"kind": "daily_totals", "prompt_tokens": 1_000_000, "completion_tokens": 200_000},
        },
        {
            "utilization_percent": 150,
            "volume": {"kind": "daily_totals", "prompt_tokens": 1_000_000, "completion_tokens": 200_000},
        },
        {
            "utilization": -0.25,
            "volume": {"kind": "daily_totals", "prompt_tokens": 1_000_000, "completion_tokens": 200_000},
        },
    ],
)
def test_validate_extracted_payload_rejects_bogus_and_negative_numbers(bad_payload):
    """validate_extracted_payload rejects negative, non-finite, zero, or out-of-domain fields."""
    is_valid, reason = extractor.validate_extracted_payload(bad_payload)
    assert is_valid is False
    assert reason


def test_extract_workload_handles_null_model_mention_cleanly(tmp_path, monkeypatch):
    """Mocked LLM returning model_mention=null with valid volume succeeds cleanly without fallback."""
    db_file = tmp_path / "null_model_extract.db"
    conn = storage.init_db(db_file)
    try:
        mock_provider = _MockExtractProvider(
            {
                "model_mention": None,
                "precision": "bf16",
                "utilization_percent": 40,
                "latency_s": 0.95,
                "volume": {
                    "kind": "per_request",
                    "requests": 750,
                    "requests_period": "hour",
                    "active_hours_per_day": 8,
                    "prompt_tokens_per_request": 850,
                    "completion_tokens_per_request": 190,
                },
            }
        )
        monkeypatch.setattr(extractor, "get_provider", lambda _name=None: mock_provider)

        text = (
            "A workflow handles 750 notes per hour during an 8-hour shift in bf16 precision, "
            "averaging 850 prompt tokens and 190 completion tokens per note, 950 ms latency, 40% utilization."
        )
        res = extractor.extract_workload(text, provider_name="local-llm", conn=conn)

        assert res.extraction_method == "local-llm"
        assert res.model_id is None
        assert res.tokens_in_per_day == pytest.approx(5_100_000.0)
        assert res.tokens_out_per_day == pytest.approx(1_140_000.0)
        assert res.utilization == pytest.approx(0.40)
        assert res.utilization_assumed is False
        assert res.precision == "bf16"
        assert res.target_latency_s == pytest.approx(0.95)
        assert "no model" in (res.notes or "").lower()

        row = conn.execute("SELECT is_fallback FROM ai_log ORDER BY id DESC LIMIT 1").fetchone()
        assert row is not None and row[0] == 0
    finally:
        conn.close()


def test_extract_workload_falls_back_on_negative_llm_numbers(tmp_path, monkeypatch):
    """Mocked LLM returning negative/bogus numbers is rejected and falls back to rules."""
    db_file = tmp_path / "bad_llm_extract.db"
    conn = storage.init_db(db_file)
    try:
        bad_provider = _MockExtractProvider(
            {
                "model_mention": "Llama 3.1 70B",
                "precision": "bogus",
                "utilization_percent": 150,
                "volume": {
                    "kind": "daily_totals",
                    "prompt_tokens": -10_000_000,
                    "completion_tokens": 2_000_000,
                    "period": "day",
                },
            }
        )
        monkeypatch.setattr(extractor, "get_provider", lambda _name=None: bad_provider)

        text = "Llama 3.1 70B processing 10M prompt tokens and 2M completion tokens per day at 70% utilization."
        res = extractor.extract_workload(text, provider_name="local-llm", conn=conn)

        assert res.extraction_method == "rules"
        assert res.tokens_in_per_day == pytest.approx(10_000_000.0)
        assert res.tokens_out_per_day == pytest.approx(2_000_000.0)
        assert res.utilization == pytest.approx(0.70)

        row = conn.execute("SELECT is_fallback, model_used FROM ai_log ORDER BY id DESC LIMIT 1").fetchone()
        assert row is not None and row[0] == 1
        assert "rules" in row[1]
    finally:
        conn.close()


# -------------------------------------------------------------------------
# 3. utilization_assumed flag when utilization is omitted
# -------------------------------------------------------------------------


def test_normalize_workload_sets_utilization_assumed_when_omitted():
    """normalize_workload defaults omitted utilization to 0.50 with utilization_assumed=True."""
    res = normalize.normalize_workload(
        {
            "model_mention": "Llama 3.1 8B",
            "volume": {
                "kind": "daily_totals",
                "prompt_tokens": 6_000_000,
                "completion_tokens": 1_500_000,
                "period": "day",
            },
        },
        original_text="Llama 3.1 8B with 6M prompt tokens and 1.5M completion tokens per day.",
        extraction_method="rules",
    )
    assert res.utilization == pytest.approx(0.50)
    assert res.utilization_assumed is True
    assert "assumed" in (res.notes or "").lower()
    assert "50%" in (res.notes or "")


def test_normalize_workload_clears_utilization_assumed_when_explicit():
    """normalize_workload sets utilization_assumed=False when utilization is explicitly supplied."""
    res = normalize.normalize_workload(
        {
            "model_mention": "Llama 3.1 8B",
            "utilization_percent": 72,
            "volume": {
                "kind": "daily_totals",
                "prompt_tokens": 6_000_000,
                "completion_tokens": 1_500_000,
                "period": "day",
            },
        },
        original_text="Llama 3.1 8B with 6M prompt tokens and 1.5M completion tokens per day at 72% utilization.",
        extraction_method="rules",
    )
    assert res.utilization == pytest.approx(0.72)
    assert res.utilization_assumed is False


def test_extract_workload_omitted_utilization_in_plain_english_sets_flag():
    """Rules extraction on plain English omitting utilization marks utilization_assumed=True."""
    res = extractor.extract_workload(
        "Llama 3.1 8B handling 10M input tokens and 2M output tokens per day in fp8.",
        provider_name="rules",
    )
    assert res.utilization == pytest.approx(0.50)
    assert res.utilization_assumed is True
    assert "assumed" in (res.notes or "").lower()


def test_extract_workload_stated_utilization_in_plain_english_clears_flag():
    """Rules extraction on plain English stating utilization keeps utilization_assumed=False."""
    res = extractor.extract_workload(
        "Llama 3.1 8B handling 10M input tokens and 2M output tokens per day in fp8 at 65% utilization.",
        provider_name="rules",
    )
    assert res.utilization == pytest.approx(0.65)
    assert res.utilization_assumed is False


# -------------------------------------------------------------------------
# 4. data.pick_offer delegation to storage.find_feasible_offers
# -------------------------------------------------------------------------


def test_data_pick_offer_delegates_to_storage_and_uses_latest_snapshot(tmp_path, monkeypatch):
    """data.pick_offer must delegate to storage.find_feasible_offers and honor latest snapshot."""
    db_file = tmp_path / "pick_offer_delegate.db"
    conn = storage.init_db(db_file)
    conn.row_factory = sqlite3.Row
    try:
        # Older snapshot cheaper offer that should be retired by newer snapshot
        _insert_offer(
            conn,
            offer_id=1,
            gpu_name="RTX 4090",
            num_gpus=1,
            gpu_ram_mb=24576,
            dph_total=0.10,
            reliability=0.99,
            fetched_at="2026-11-01T00:00:00Z",
        )
        # Current latest snapshot offer
        _insert_offer(
            conn,
            offer_id=2,
            gpu_name="RTX 4090",
            num_gpus=1,
            gpu_ram_mb=24576,
            dph_total=0.55,
            reliability=0.99,
            fetched_at="2026-11-10T00:00:00Z",
        )

        calls = []
        real_find = storage.find_feasible_offers

        def spy_find(*args, **kwargs):
            calls.append((args, kwargs))
            return real_find(*args, **kwargs)

        monkeypatch.setattr(storage, "find_feasible_offers", spy_find)
        if hasattr(data, "find_feasible_offers"):
            monkeypatch.setattr(data, "find_feasible_offers", spy_find)

        offer, note = data.pick_offer(conn, "RTX 4090", 1, 16.0)

        assert offer is not None
        assert offer.id == 2
        assert offer.dph_total == pytest.approx(0.55)
        assert note == ""
        assert len(calls) == 1, "data.pick_offer must delegate to storage.find_feasible_offers"
    finally:
        conn.close()


def test_data_pick_offer_respects_vram_filter_and_shortfall_fallback(tmp_path):
    """data.pick_offer filters insufficient-VRAM rows when feasible ones exist and surfaces largest on shortfall."""
    db_file = tmp_path / "pick_offer_vram.db"
    conn = storage.init_db(db_file)
    conn.row_factory = sqlite3.Row
    try:
        _insert_offer(
            conn,
            offer_id=10,
            gpu_name="A100 PCIE",
            num_gpus=1,
            gpu_ram_mb=40960,  # 40 GB
            dph_total=0.90,
            reliability=0.99,
            fetched_at="2026-11-10T00:00:00Z",
        )
        _insert_offer(
            conn,
            offer_id=11,
            gpu_name="A100 PCIE",
            num_gpus=1,
            gpu_ram_mb=81920,  # 80 GB
            dph_total=1.50,
            reliability=0.99,
            fetched_at="2026-11-10T00:00:00Z",
        )

        offer_fit, note_fit = data.pick_offer(conn, "A100 PCIE", 1, 70.0)
        assert offer_fit is not None
        assert offer_fit.id == 11
        assert offer_fit.total_vram_gb >= 70.0
        assert note_fit == ""

        # Exceed all available VRAM -> returns largest-VRAM offer so UI can show shortfall
        offer_short, _ = data.pick_offer(conn, "A100 PCIE", 1, 100.0)
        assert offer_short is not None
        assert offer_short.id == 11
        assert offer_short.total_vram_gb == pytest.approx(80.0)
    finally:
        conn.close()


def test_data_pick_offer_respects_reliability_preference_and_fallback(tmp_path):
    """data.pick_offer prefers reliability >= 0.95 and emits fallback note when none meet threshold."""
    db_file = tmp_path / "pick_offer_rel.db"
    conn = storage.init_db(db_file)
    conn.row_factory = sqlite3.Row
    try:
        # Sub-threshold cheap offer vs reliable offer
        _insert_offer(
            conn,
            offer_id=20,
            gpu_name="RTX 4090",
            num_gpus=1,
            gpu_ram_mb=24576,
            dph_total=0.25,
            reliability=0.80,
            fetched_at="2026-11-10T00:00:00Z",
        )
        _insert_offer(
            conn,
            offer_id=21,
            gpu_name="RTX 4090",
            num_gpus=1,
            gpu_ram_mb=24576,
            dph_total=0.45,
            reliability=0.98,
            fetched_at="2026-11-10T00:00:00Z",
        )

        reliable_offer, reliable_note = data.pick_offer(conn, "RTX 4090", 1, 16.0)
        assert reliable_offer is not None
        assert reliable_offer.id == 21
        assert reliable_offer.dph_total == pytest.approx(0.45)
        assert reliable_note == ""

        # Remove reliable offer -> fallback to 0.80 reliability offer with note
        conn.execute("DELETE FROM gpu_offers WHERE id = 21")
        conn.commit()

        fallback_offer, fallback_note = data.pick_offer(conn, "RTX 4090", 1, 16.0)
        assert fallback_offer is not None
        assert fallback_offer.id == 20
        assert fallback_offer.dph_total == pytest.approx(0.25)
        assert "reliability" in fallback_note.lower()
        assert "0.95" in fallback_note
    finally:
        conn.close()
