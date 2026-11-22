import pytest

from tokenwatt.engine.sizing import (
    bytes_per_param,
    required_vram_gb,
    is_feasible,
    output_equivalent_tokens,
    node_capacity_per_day,
    nodes_needed,
)


class TestBytesPerParam:
    """Tests for bytes_per_param mapping precision strings to bytes/param."""

    @pytest.mark.parametrize(
        "precision,expected",
        [
            ("fp16", 2.0),
            ("bf16", 2.0),
            ("fp8", 1.0),
            ("int8", 1.0),
            ("int4", 0.5),
            ("awq", 0.5),
            ("FP16", 2.0),
            ("BF16", 2.0),
            ("INT8", 1.0),
            ("INT4", 0.5),
            ("AWQ", 0.5),
        ],
    )
    def test_valid_precisions(self, precision, expected):
        assert bytes_per_param(precision) == pytest.approx(expected)

    @pytest.mark.parametrize(
        "invalid_precision",
        ["fp32", "int16", "float64", "unknown", "", "q4_0"],
    )
    def test_invalid_precisions_raise_value_error(self, invalid_precision):
        with pytest.raises(ValueError):
            bytes_per_param(invalid_precision)


class TestRequiredVramGb:
    """Tests for required_vram_gb formula: params_b * bytes_per_param * headroom."""

    def test_example_1_llama_8b_fp16(self):
        # 8B * 2 bytes * 1.2 = 19.20 GB (SPEC 3.6 Example 1)
        vram = required_vram_gb(8.0, "fp16", headroom=1.2)
        assert vram == pytest.approx(19.20, abs=1e-3)

    def test_example_2_llama_70b_int8(self):
        # 70B * 1 byte * 1.2 = 84.00 GB (SPEC 3.6 Example 2)
        vram = required_vram_gb(70.0, "int8", headroom=1.2)
        assert vram == pytest.approx(84.00, abs=1e-3)

    def test_default_headroom(self):
        # Default headroom in contract is 1.2
        vram = required_vram_gb(70.0, "int8")
        assert vram == pytest.approx(84.00, abs=1e-3)

    def test_custom_headroom(self):
        vram = required_vram_gb(8.0, "fp16", headroom=1.0)
        assert vram == pytest.approx(16.00, abs=1e-3)

    def test_int4_precision(self):
        # 70B * 0.5 byte * 1.2 = 42.00 GB
        vram = required_vram_gb(70.0, "int4", headroom=1.2)
        assert vram == pytest.approx(42.00, abs=1e-3)


class TestIsFeasible:
    """Tests for is_feasible: node_vram_gb >= required_gb."""

    def test_feasible_example_1(self):
        # RTX 4090 (24GB) >= 19.20 GB
        assert is_feasible(24.0, 19.20) is True

    def test_feasible_example_2(self):
        # 2x A100 (160GB) >= 84.00 GB
        assert is_feasible(160.0, 84.00) is True

    def test_infeasible_insufficient_vram(self):
        # 16 GB < 19.20 GB
        assert is_feasible(16.0, 19.20) is False

    def test_exact_boundary_feasibility(self):
        assert is_feasible(84.00, 84.00) is True
        assert is_feasible(83.99, 84.00) is False


class TestOutputEquivalentTokens:
    """Tests for output_equivalent_tokens: T_out + (w_in * T_in)."""

    def test_example_1_workload(self):
        # Tin = 4M, Tout = 1M, w_in = 0.1 -> 1.4M (SPEC 3.6 Example 1)
        t_eq = output_equivalent_tokens(4_000_000, 1_000_000, w_in=0.1)
        assert t_eq == pytest.approx(1_400_000.0)

    def test_example_2_workload(self):
        # Tin = 20M, Tout = 5M, w_in = 0.1 -> 7.0M (SPEC 3.6 Example 2)
        t_eq = output_equivalent_tokens(20_000_000, 5_000_000, w_in=0.1)
        assert t_eq == pytest.approx(7_000_000.0)

    def test_example_3_workload(self):
        # Tin = 200M, Tout = 50M, w_in = 0.1 -> 70.0M (SPEC 3.6 Example 3)
        t_eq = output_equivalent_tokens(200_000_000, 50_000_000, w_in=0.1)
        assert t_eq == pytest.approx(70_000_000.0)

    def test_default_w_in(self):
        # Default w_in should be 0.1
        t_eq = output_equivalent_tokens(20_000_000, 5_000_000)
        assert t_eq == pytest.approx(7_000_000.0)

    def test_custom_w_in(self):
        t_eq = output_equivalent_tokens(10_000_000, 2_000_000, w_in=0.25)
        assert t_eq == pytest.approx(2_000_000 + 0.25 * 10_000_000)

    def test_zero_tokens(self):
        assert output_equivalent_tokens(0, 0) == pytest.approx(0.0)


class TestNodeCapacityPerDay:
    """Tests for node_capacity_per_day: tokens_per_second * 86400 * utilization."""

    def test_example_1_capacity(self):
        # tau = 100 tok/s, U = 0.5 -> 4,320,000 eq-tok/day (SPEC 3.6 Example 1)
        cap = node_capacity_per_day(100.0, 0.5)
        assert cap == pytest.approx(4_320_000.0)

    def test_example_2_capacity(self):
        # tau = 580 tok/s, U = 0.5 -> 25,056,000 eq-tok/day (SPEC 3.6 Example 2)
        cap = node_capacity_per_day(580.0, 0.5)
        assert cap == pytest.approx(25_056_000.0)

    def test_utilization_valid_boundaries(self):
        # Boundary utilization values [0.05, 1.00]
        cap_min = node_capacity_per_day(100.0, 0.05)
        assert cap_min == pytest.approx(100.0 * 86400 * 0.05)
        cap_max = node_capacity_per_day(100.0, 1.00)
        assert cap_max == pytest.approx(100.0 * 86400 * 1.00)

    @pytest.mark.parametrize("invalid_u", [0.049, 1.001, -0.1, 0.0, 1.5])
    def test_utilization_out_of_range_raises_value_error(self, invalid_u):
        with pytest.raises(ValueError):
            node_capacity_per_day(100.0, invalid_u)


class TestNodesNeeded:
    """Tests for nodes_needed: ceil(t_eq / capacity_per_day)."""

    def test_example_1_nodes(self):
        # 1.4M / 4.32M = 0.3241 -> 1 node (SPEC 3.6 Example 1)
        assert nodes_needed(1_400_000, 4_320_000) == 1

    def test_example_2_nodes(self):
        # 7.0M / 25.056M = 0.2794 -> 1 node (SPEC 3.6 Example 2)
        assert nodes_needed(7_000_000, 25_056_000) == 1

    def test_example_3_nodes(self):
        # 70.0M / 25.056M = 2.7937 -> 3 nodes (SPEC 3.6 Example 3)
        assert nodes_needed(70_000_000, 25_056_000) == 3

    def test_exact_multiples_ceil(self):
        # Exact integer multiples should not round up an extra node
        assert nodes_needed(25_056_000, 25_056_000) == 1
        assert nodes_needed(50_112_000, 25_056_000) == 2
        assert nodes_needed(50_112_001, 25_056_000) == 3

    def test_rounding_epsilon_avoids_floating_point_overshoot(self):
        cap = 25_056_000.0
        # Infinitesimal floating-point overshoot (< 1e-9) does not trigger extra node
        assert nodes_needed(cap * (1.0 + 1e-10), cap) == 1
        # Genuine fractional increase (> 1e-9) properly provisions next node
        assert nodes_needed(cap * (1.0 + 1e-8), cap) == 2

    def test_zero_tokens_returns_zero_nodes(self):
        assert nodes_needed(0, 25_056_000) == 0

    @pytest.mark.parametrize("invalid_cap", [0, -100, -1.0])
    def test_invalid_capacity_raises_value_error(self, invalid_cap):
        with pytest.raises(ValueError):
            nodes_needed(1_000_000, invalid_cap)
