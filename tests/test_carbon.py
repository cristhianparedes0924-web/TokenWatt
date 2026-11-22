import pytest

from tokenwatt.engine.carbon import (
    load_factor,
    energy_kwh_per_day,
    co2_kg_per_day,
)


class TestLoadFactor:
    """Tests for load_factor: idle_fraction + (1 - idle_fraction) * utilization."""

    def test_default_idle_fraction_at_50_percent_util(self):
        # 0.30 + 0.70 * 0.50 = 0.65 (SPEC 3.5 & 3.6 Examples 1-3)
        lf = load_factor(0.50)
        assert lf == pytest.approx(0.65, abs=1e-4)

    def test_idle_cluster_zero_utilization(self):
        # When U=0, cluster still draws idle power = idle_fraction
        lf = load_factor(0.0)
        assert lf == pytest.approx(0.30, abs=1e-4)

    def test_full_cluster_utilization(self):
        # When U=1.0, LF = 1.0
        lf = load_factor(1.0)
        assert lf == pytest.approx(1.00, abs=1e-4)

    def test_custom_idle_fraction(self):
        lf = load_factor(0.50, idle_fraction=0.20)
        assert lf == pytest.approx(0.20 + 0.80 * 0.50, abs=1e-4)


class TestEnergyKwhPerDay:
    """Tests for energy_kwh_per_day: N * N_gpu * (TDP/1000) * LF * 24 * PUE."""

    def test_example_1_rtx_4090_single_node(self):
        # 1 node, 1 GPU, 450W TDP, U=0.5 (LF=0.65), PUE=1.25, idle=0.30
        # 1 * 1 * 0.450 * 0.65 * 24 * 1.25 = 8.7750 kWh/day (SPEC 3.6 Example 1)
        kwh = energy_kwh_per_day(
            nodes=1,
            num_gpus=1,
            tdp_watts=450.0,
            utilization=0.50,
            pue=1.25,
            idle_fraction=0.30,
        )
        assert kwh == pytest.approx(8.7750, rel=1e-3)

    def test_example_2_2x_a100_single_node(self):
        # 1 node, 2 GPUs, 400W TDP, U=0.5 (LF=0.65), PUE=1.25, idle=0.30
        # 1 * 2 * 0.400 * 0.65 * 24 * 1.25 = 15.6000 kWh/day (SPEC 3.6 Example 2)
        kwh = energy_kwh_per_day(
            nodes=1,
            num_gpus=2,
            tdp_watts=400.0,
            utilization=0.50,
            pue=1.25,
            idle_fraction=0.30,
        )
        assert kwh == pytest.approx(15.6000, rel=1e-3)

    def test_example_3_2x_a100_three_nodes(self):
        # 3 nodes, 2 GPUs, 400W TDP, U=0.5, PUE=1.25, idle=0.30
        # 3 * 2 * 0.400 * 0.65 * 24 * 1.25 = 46.8000 kWh/day (SPEC 3.6 Example 3)
        kwh = energy_kwh_per_day(
            nodes=3,
            num_gpus=2,
            tdp_watts=400.0,
            utilization=0.50,
            pue=1.25,
            idle_fraction=0.30,
        )
        assert kwh == pytest.approx(46.8000, rel=1e-3)

    def test_default_pue_and_idle_fraction(self):
        # Omission of default args should yield identical result
        kwh = energy_kwh_per_day(
            nodes=1,
            num_gpus=2,
            tdp_watts=400.0,
            utilization=0.50,
        )
        assert kwh == pytest.approx(15.6000, rel=1e-3)

    def test_zero_nodes_draws_zero_energy(self):
        kwh = energy_kwh_per_day(
            nodes=0,
            num_gpus=2,
            tdp_watts=400.0,
            utilization=0.50,
        )
        assert kwh == pytest.approx(0.0)


class TestCo2KgPerDay:
    """Tests for co2_kg_per_day: kwh_per_day * grid_kg_per_kwh."""

    def test_example_1_emissions(self):
        # 8.7750 kWh * 0.3480 kg/kWh = 3.0537 kg CO2e/day (SPEC 3.6 Example 1)
        co2 = co2_kg_per_day(8.7750, grid_kg_per_kwh=0.3480)
        assert co2 == pytest.approx(3.0537, rel=1e-3)

    def test_example_2_emissions(self):
        # 15.6000 kWh * 0.3480 kg/kWh = 5.4288 kg CO2e/day (SPEC 3.6 Example 2)
        co2 = co2_kg_per_day(15.6000, grid_kg_per_kwh=0.3480)
        assert co2 == pytest.approx(5.4288, rel=1e-3)

    def test_example_3_emissions(self):
        # 46.8000 kWh * 0.3480 kg/kWh = 16.2864 kg CO2e/day (SPEC 3.6 Example 3)
        co2 = co2_kg_per_day(46.8000, grid_kg_per_kwh=0.3480)
        assert co2 == pytest.approx(16.2864, rel=1e-3)

    def test_default_grid_intensity(self):
        # Default grid_kg_per_kwh in contract is 0.348
        co2 = co2_kg_per_day(15.6000)
        assert co2 == pytest.approx(5.4288, rel=1e-3)

    def test_zero_energy_produces_zero_emissions(self):
        assert co2_kg_per_day(0.0) == pytest.approx(0.0)
