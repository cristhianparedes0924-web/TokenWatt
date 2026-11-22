import pytest

from tokenwatt.models import (
    Workload,
    ApiModel,
    GpuOffer,
    Assumptions,
    ComparisonResult,
)
from tokenwatt.engine.cost import (
    api_cost_per_day,
    self_host_cost_per_day,
    cost_per_million,
    effective_price,
    breakeven_volume_1node,
    compare,
    volume_table,
)


class TestCostUnitFunctions:
    """Tests for discrete cost calculation functions."""

    def test_api_cost_per_day_example_1(self):
        # 4M * 0.055/1M + 1M * 0.055/1M = $0.2750 (SPEC 3.6 Example 1)
        cost = api_cost_per_day(4_000_000, 1_000_000, 0.055 / 1e6, 0.055 / 1e6)
        assert cost == pytest.approx(0.2750, abs=1e-4)

    def test_api_cost_per_day_example_2(self):
        # 20M * 0.72/1M + 5M * 0.72/1M = $18.0000 (SPEC 3.6 Example 2)
        cost = api_cost_per_day(20_000_000, 5_000_000, 0.72 / 1e6, 0.72 / 1e6)
        assert cost == pytest.approx(18.0000, abs=1e-4)

    def test_api_cost_per_day_example_3(self):
        # 200M * 0.72/1M + 50M * 0.72/1M = $180.0000 (SPEC 3.6 Example 3)
        cost = api_cost_per_day(200_000_000, 50_000_000, 0.72 / 1e6, 0.72 / 1e6)
        assert cost == pytest.approx(180.0000, abs=1e-4)

    def test_self_host_cost_per_day(self):
        # 1 node * $0.35/hr * 24hr = $8.40 (Example 1)
        assert self_host_cost_per_day(1, 0.35) == pytest.approx(8.4000, abs=1e-4)
        # 1 node * $1.60/hr * 24hr = $38.40 (Example 2)
        assert self_host_cost_per_day(1, 1.60) == pytest.approx(38.4000, abs=1e-4)
        # 3 nodes * $1.60/hr * 24hr = $115.20 (Example 3)
        assert self_host_cost_per_day(3, 1.60) == pytest.approx(115.2000, abs=1e-4)
        # 0 nodes
        assert self_host_cost_per_day(0, 1.60) == pytest.approx(0.0)

    def test_cost_per_million(self):
        # Example 1 API: $0.2750 / (5M / 1M) = $0.055/1M
        assert cost_per_million(0.2750, 5_000_000) == pytest.approx(0.0550, abs=1e-4)
        # Example 1 Self: $8.40 / (5M / 1M) = $1.68/1M
        assert cost_per_million(8.4000, 5_000_000) == pytest.approx(1.6800, abs=1e-4)
        # Example 2 Self: $38.40 / (25M / 1M) = $1.536/1M
        assert cost_per_million(38.4000, 25_000_000) == pytest.approx(1.5360, abs=1e-4)
        # Example 3 Self: $115.20 / (250M / 1M) = $0.4608/1M
        assert cost_per_million(115.2000, 250_000_000) == pytest.approx(0.4608, abs=1e-4)

    def test_cost_per_million_zero_tokens_raises_value_error(self):
        with pytest.raises(ValueError):
            cost_per_million(10.0, 0)

    def test_effective_price(self):
        # Example 1: $0.2750 / 5M = $0.0000000550 / token
        assert effective_price(0.2750, 5_000_000) == pytest.approx(0.0000000550, abs=1e-12)
        # Example 2: $18.00 / 25M = $0.0000007200 / token
        assert effective_price(18.0000, 25_000_000) == pytest.approx(0.0000007200, abs=1e-12)

    def test_breakeven_volume_1node(self):
        # Example 1: (0.35 * 24) / 0.0000000550 = 152,727,272.727... ~ 152,727,273
        be1 = breakeven_volume_1node(0.35, 0.0000000550)
        assert be1 == pytest.approx(152_727_273, abs=2)

        # Example 2: (1.60 * 24) / 0.0000007200 = 53,333,333.333... ~ 53,333,333
        be2 = breakeven_volume_1node(1.60, 0.0000007200)
        assert be2 == pytest.approx(53_333_333, abs=2)


class TestCompareCanonicalExamples:
    """Full end-to-end tests for compare() against SPEC 3.6 Examples 1, 2, and 3."""

    def test_example_1_small_workload_llama_8b(self):
        workload = Workload(tokens_in_per_day=4_000_000, tokens_out_per_day=1_000_000)
        api = ApiModel(
            id="meta-llama/llama-3.1-8b-instruct",
            name="Meta: Llama 3.1 8B Instruct",
            price_prompt=0.0000000550,
            price_completion=0.0000000550,
            context_length=131072,
            params_b=8.0,
        )
        offer = GpuOffer(
            id=1,
            gpu_name="RTX 4090",
            num_gpus=1,
            gpu_ram_gb=24.0,
            total_vram_gb=24.0,
            dph_total=0.3500,
            reliability=0.99,
            geolocation="US",
        )
        res = compare(
            workload=workload,
            api=api,
            offer=offer,
            params_b=8.0,
            precision="fp16",
            tokens_per_second=100.0,
            tdp_watts=450.0,
            a=Assumptions(
                utilization=0.50,
                w_in=0.10,
                vram_headroom=1.20,
                pue=1.25,
                grid_kg_per_kwh=0.3480,
                idle_fraction=0.30,
            ),
        )

        assert isinstance(res, ComparisonResult)
        assert res.api_cost_day == pytest.approx(0.2750, abs=1e-4)
        assert res.api_cost_month == pytest.approx(8.25, abs=1e-2)
        assert res.api_cost_per_1m == pytest.approx(0.0550, abs=1e-4)
        assert res.p_eff == pytest.approx(0.0000000550, abs=1e-12)
        assert res.t_total == pytest.approx(5_000_000)
        assert res.t_eq == pytest.approx(1_400_000)
        assert res.required_vram_gb == pytest.approx(19.20, abs=1e-2)
        assert res.feasible is True
        assert res.node_capacity_day == pytest.approx(4_320_000)
        assert res.nodes == 1
        assert res.self_cost_day == pytest.approx(8.4000, abs=1e-4)
        assert res.self_cost_month == pytest.approx(252.00, abs=1e-2)
        assert res.self_cost_per_1m == pytest.approx(1.6800, abs=1e-4)
        assert res.savings_day == pytest.approx(-8.1250, abs=1e-4)
        assert res.breakeven_volume_1node == pytest.approx(152_727_273, abs=2)
        assert res.breakeven_feasible_1node is False
        assert res.load_factor == pytest.approx(0.65, abs=1e-4)
        assert res.energy_kwh_day == pytest.approx(8.7750, rel=1e-3)
        assert res.co2_kg_day == pytest.approx(3.0537, rel=1e-3)
        assert res.cheaper == "api"

    def test_example_2_medium_workload_llama_70b(self):
        workload = Workload(tokens_in_per_day=20_000_000, tokens_out_per_day=5_000_000)
        api = ApiModel(
            id="meta-llama/llama-3.1-70b-instruct",
            name="Meta: Llama 3.1 70B Instruct",
            price_prompt=0.0000007200,
            price_completion=0.0000007200,
            context_length=131072,
            params_b=70.0,
        )
        offer = GpuOffer(
            id=2,
            gpu_name="A100 SXM4",
            num_gpus=2,
            gpu_ram_gb=80.0,
            total_vram_gb=160.0,
            dph_total=1.6000,
            reliability=0.995,
            geolocation="US",
        )
        res = compare(
            workload=workload,
            api=api,
            offer=offer,
            params_b=70.0,
            precision="int8",
            tokens_per_second=580.0,
            tdp_watts=400.0,
            a=Assumptions(
                utilization=0.50,
                w_in=0.10,
                vram_headroom=1.20,
                pue=1.25,
                grid_kg_per_kwh=0.3480,
                idle_fraction=0.30,
            ),
        )

        assert isinstance(res, ComparisonResult)
        assert res.api_cost_day == pytest.approx(18.0000, abs=1e-4)
        assert res.api_cost_month == pytest.approx(540.00, abs=1e-2)
        assert res.api_cost_per_1m == pytest.approx(0.7200, abs=1e-4)
        assert res.p_eff == pytest.approx(0.0000007200, abs=1e-12)
        assert res.t_total == pytest.approx(25_000_000)
        assert res.t_eq == pytest.approx(7_000_000)
        assert res.required_vram_gb == pytest.approx(84.00, abs=1e-2)
        assert res.feasible is True
        assert res.node_capacity_day == pytest.approx(25_056_000)
        assert res.nodes == 1
        assert res.self_cost_day == pytest.approx(38.4000, abs=1e-4)
        assert res.self_cost_month == pytest.approx(1152.00, abs=1e-2)
        assert res.self_cost_per_1m == pytest.approx(1.5360, abs=1e-4)
        assert res.savings_day == pytest.approx(-20.4000, abs=1e-4)
        assert res.breakeven_volume_1node == pytest.approx(53_333_333, abs=2)
        assert res.breakeven_feasible_1node is True
        assert res.load_factor == pytest.approx(0.65, abs=1e-4)
        assert res.energy_kwh_day == pytest.approx(15.6000, rel=1e-3)
        assert res.co2_kg_day == pytest.approx(5.4288, rel=1e-3)
        assert res.cheaper == "api"

    def test_example_3_large_workload_llama_70b_250m(self):
        workload = Workload(tokens_in_per_day=200_000_000, tokens_out_per_day=50_000_000)
        api = ApiModel(
            id="meta-llama/llama-3.1-70b-instruct",
            name="Meta: Llama 3.1 70B Instruct",
            price_prompt=0.0000007200,
            price_completion=0.0000007200,
            context_length=131072,
            params_b=70.0,
        )
        offer = GpuOffer(
            id=2,
            gpu_name="A100 SXM4",
            num_gpus=2,
            gpu_ram_gb=80.0,
            total_vram_gb=160.0,
            dph_total=1.6000,
            reliability=0.995,
            geolocation="US",
        )
        res = compare(
            workload=workload,
            api=api,
            offer=offer,
            params_b=70.0,
            precision="int8",
            tokens_per_second=580.0,
            tdp_watts=400.0,
            a=Assumptions(
                utilization=0.50,
                w_in=0.10,
                vram_headroom=1.20,
                pue=1.25,
                grid_kg_per_kwh=0.3480,
                idle_fraction=0.30,
            ),
        )

        assert isinstance(res, ComparisonResult)
        assert res.api_cost_day == pytest.approx(180.0000, abs=1e-4)
        assert res.api_cost_month == pytest.approx(5400.00, abs=1e-2)
        assert res.api_cost_per_1m == pytest.approx(0.7200, abs=1e-4)
        assert res.p_eff == pytest.approx(0.0000007200, abs=1e-12)
        assert res.t_total == pytest.approx(250_000_000)
        assert res.t_eq == pytest.approx(70_000_000)
        assert res.required_vram_gb == pytest.approx(84.00, abs=1e-2)
        assert res.feasible is True
        assert res.node_capacity_day == pytest.approx(25_056_000)
        assert res.nodes == 3
        assert res.self_cost_day == pytest.approx(115.2000, abs=1e-4)
        assert res.self_cost_month == pytest.approx(3456.00, abs=1e-2)
        assert res.self_cost_per_1m == pytest.approx(0.4608, abs=1e-4)
        assert res.savings_day == pytest.approx(64.8000, abs=1e-4)
        assert res.breakeven_volume_1node == pytest.approx(53_333_333, abs=2)
        assert res.breakeven_feasible_1node is True
        assert res.load_factor == pytest.approx(0.65, abs=1e-4)
        assert res.energy_kwh_day == pytest.approx(46.8000, rel=1e-3)
        assert res.co2_kg_day == pytest.approx(16.2864, rel=1e-3)
        assert res.cheaper == "self-host"

    def test_infeasible_vram_marks_feasible_false(self):
        # 70B in FP16 requires 70 * 2 * 1.2 = 168 GB VRAM.
        # Rented machine has only 24 GB.
        workload = Workload(tokens_in_per_day=4_000_000, tokens_out_per_day=1_000_000)
        api = ApiModel(
            id="meta-llama/llama-3.1-70b-instruct",
            name="Meta: Llama 3.1 70B",
            price_prompt=0.00000072,
            price_completion=0.00000072,
            context_length=131072,
            params_b=70.0,
        )
        offer = GpuOffer(
            id=1,
            gpu_name="RTX 4090",
            num_gpus=1,
            gpu_ram_gb=24.0,
            total_vram_gb=24.0,
            dph_total=0.35,
            reliability=0.99,
            geolocation="US",
        )
        res = compare(
            workload=workload,
            api=api,
            offer=offer,
            params_b=70.0,
            precision="fp16",
            tokens_per_second=100.0,
            tdp_watts=450.0,
        )
        assert res.feasible is False


class TestVolumeTable:
    """Tests for volume_table generation matching SPEC 6.4."""

    def test_volume_table_spec_rows(self):
        api = ApiModel(
            id="meta-llama/llama-3.1-70b-instruct",
            name="Llama 3.1 70B",
            price_prompt=0.00000072,
            price_completion=0.00000072,
            context_length=131072,
            params_b=70.0,
        )
        offer = GpuOffer(
            id=2,
            gpu_name="A100 SXM4",
            num_gpus=2,
            gpu_ram_gb=80.0,
            total_vram_gb=160.0,
            dph_total=1.60,
            reliability=0.99,
            geolocation="US",
        )
        volumes = [
            10_000_000,
            25_000_000,
            50_000_000,
            53_333_333,
            75_000_000,
            100_000_000,
            150_000_000,
            200_000_000,
            250_000_000,
        ]
        table = volume_table(
            api=api,
            offer=offer,
            tokens_per_second=580.0,
            input_share=0.80,
            volumes=volumes,
            a=Assumptions(),
        )

        assert len(table) == len(volumes)
        # Verify first row: 10M tokens -> API cost $7.20, T_eq 2.8M, Nodes 1, Self $38.40
        row_10m = table[0]
        assert row_10m["volume"] == 10_000_000
        assert row_10m["api_cost_day"] == pytest.approx(7.20, abs=1e-2)
        assert row_10m["t_eq"] == pytest.approx(2_800_000)
        assert row_10m["nodes"] == 1
        assert row_10m["self_cost_day"] == pytest.approx(38.40, abs=1e-2)
        assert "api" in row_10m["cheaper"].lower()

        # Verify last row: 250M tokens -> API cost $180, T_eq 70M, Nodes 3, Self $115.20
        row_250m = table[-1]
        assert row_250m["volume"] == 250_000_000
        assert row_250m["api_cost_day"] == pytest.approx(180.00, abs=1e-2)
        assert row_250m["t_eq"] == pytest.approx(70_000_000)
        assert row_250m["nodes"] == 3
        assert row_250m["self_cost_day"] == pytest.approx(115.20, abs=1e-2)
        assert "self" in row_250m["cheaper"].lower()
