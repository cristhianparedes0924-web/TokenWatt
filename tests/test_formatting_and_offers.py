"""Tests for monetary formatting and hardware offer selection algorithms."""

import pytest

from tokenwatt.cli import fmt_money, main
from tokenwatt.storage import init_db, upsert_offers, find_feasible_offers
from tokenwatt.models import GpuOffer


class TestMoneyFormatting:
    """Tests for accounting-standard money formatting."""

    def test_positive_amounts(self):
        assert fmt_money(18.0) == "$18.00"
        assert fmt_money(0.275, decimals=2) == "$0.28"
        assert fmt_money(0.00000072, decimals=4) == "$0.0000"

    def test_negative_amounts_format_minus_before_dollar(self):
        # Accounting standard: -$20.47, never $-20.47
        assert fmt_money(-20.4711) == "-$20.47"
        assert fmt_money(-8.125) == "-$8.12"
        assert fmt_money(-0.01) == "-$0.01"

    def test_none_formats_na(self):
        assert fmt_money(None) == "N/A"

    def test_zero_amount(self):
        assert fmt_money(0.0) == "$0.00"
        assert fmt_money(0.0, decimals=4) == "$0.0000"


class TestOfferSelection:
    """Tests for find_feasible_offers selection and ranking."""

    @pytest.fixture
    def test_conn(self, tmp_path):
        db_path = tmp_path / "test_offers.db"
        conn = init_db(db_path)
        # Insert 3 offers for RTX 4090: one cheap but low reliability, one expensive high rel, one moderate
        offers = [
            GpuOffer(id=1, gpu_name="RTX 4090", num_gpus=1, gpu_ram_gb=24.0, total_vram_gb=24.0, dph_total=0.20, reliability=0.85, geolocation="US"),
            GpuOffer(id=2, gpu_name="RTX 4090", num_gpus=1, gpu_ram_gb=24.0, total_vram_gb=24.0, dph_total=0.35, reliability=0.98, geolocation="US"),
            GpuOffer(id=3, gpu_name="RTX 4090", num_gpus=1, gpu_ram_gb=24.0, total_vram_gb=24.0, dph_total=0.50, reliability=0.99, geolocation="US"),
            # Infeasible VRAM offer (16 GB)
            GpuOffer(id=4, gpu_name="RTX 4090", num_gpus=1, gpu_ram_gb=16.0, total_vram_gb=16.0, dph_total=0.15, reliability=0.99, geolocation="US"),
        ]
        upsert_offers(conn, offers)
        return conn

    def test_find_feasible_offers_filters_by_vram_and_reliability(self, test_conn):
        # Min VRAM 19.2 GB, min reliability 0.95
        best, alts, rule = find_feasible_offers(
            conn=test_conn,
            min_vram_gb=19.20,
            gpu_name="RTX 4090",
            num_gpus=1,
            min_reliability=0.95,
        )

        assert best is not None
        # Best should be offer 2 ($0.35, rel 0.98), NOT offer 1 ($0.20, rel 0.85 < 0.95)
        assert best.id == 2
        assert best.dph_total == pytest.approx(0.35)
        # Offer 3 should be in alternatives
        assert len(alts) == 1
        assert alts[0].id == 3
        assert "reliability >= 0.95" in rule

    def test_cli_show_offers_option(self, temp_db_path, capsys):
        main(["sync", "--offline", "--db", temp_db_path])
        argv = [
            "compare",
            "--model", "meta-llama/llama-3.1-70b-instruct",
            "--tokens-in", "20M",
            "--tokens-out", "5M",
            "--tps", "580",
            "--show-offers", "3",
            "--db", temp_db_path,
        ]
        ret = main(argv)
        assert ret in (0, None)
        captured = capsys.readouterr()
        out = captured.out.lower()
        assert "alternative feasible gpu offers" in out or "alternatives" in out
