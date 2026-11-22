"""Tests for infeasible hardware node handling (Build Step 4 & 5 fixes).

When candidate node VRAM is insufficient, the system must set self-host costs and savings
to None, report an explicit infeasible_reason, and recommend API.
"""

import pytest

from tokenwatt.models import Workload, ApiModel, GpuOffer, Assumptions
from tokenwatt.engine.cost import compare
from tokenwatt.cli import main


class TestInfeasibleHardwareHandling:
    """Tests that infeasible nodes produce None costs and explicit reasons."""

    @pytest.fixture
    def llama_70b_fp16_workload(self):
        # 70B at FP16 requires 70 * 2.0 * 1.2 = 168.0 GB VRAM
        workload = Workload(tokens_in_per_day=4_000_000, tokens_out_per_day=1_000_000)
        api = ApiModel(
            id="meta-llama/llama-3.1-70b-instruct",
            name="Meta: Llama 3.1 70B Instruct",
            price_prompt=0.00000072,
            price_completion=0.00000072,
            context_length=131072,
            params_b=70.0,
        )
        # Offer has only 24 GB (RTX 4090)
        offer = GpuOffer(
            id=101,
            gpu_name="RTX 4090",
            num_gpus=1,
            gpu_ram_gb=24.0,
            total_vram_gb=24.0,
            dph_total=0.35,
            reliability=0.99,
            geolocation="US",
        )
        return workload, api, offer

    def test_compare_infeasible_node_returns_none_costs_and_reason(self, llama_70b_fp16_workload):
        workload, api, offer = llama_70b_fp16_workload
        res = compare(
            workload=workload,
            api=api,
            offer=offer,
            params_b=70.0,
            precision="fp16",
            tokens_per_second=100.0,
            tdp_watts=450.0,
            a=Assumptions(),
        )

        assert res.feasible is False
        assert res.nodes == 0
        assert res.self_cost_day is None
        assert res.self_cost_month is None
        assert res.self_cost_per_1m is None
        assert res.savings_day is None
        assert res.cheaper == "api"
        assert res.infeasible_reason is not None
        assert "not feasible: needs" in res.infeasible_reason
        assert "168.00 GB" in res.infeasible_reason
        assert "24.00 GB" in res.infeasible_reason

    def test_cli_compare_infeasible_node_output(self, temp_db_path, capsys):
        main(["sync", "--offline", "--db", temp_db_path])
        # Run compare for 70B model on 1x RTX 4090 (24GB VRAM) in FP16
        argv = [
            "compare",
            "--model", "meta-llama/llama-3.1-70b-instruct",
            "--tokens-in", "4M",
            "--tokens-out", "1M",
            "--gpu", "RTX 4090",
            "--gpus", "1",
            "--precision", "fp16",
            "--tps", "100",
            "--db", temp_db_path,
        ]
        ret = main(argv)
        assert ret in (0, None)
        captured = capsys.readouterr()
        out = captured.out.lower()
        assert "not feasible" in out
        assert "hardware infeasible" in out or "infeasible" in out
