"""Financial cost calculations, break-even analysis, and comparative evaluation.

Every formula cites its corresponding section from docs/SPEC.md.
"""

from __future__ import annotations
import math
from typing import Any

from tokenwatt.models import (
    Workload,
    ApiModel,
    GpuOffer,
    Assumptions,
    ComparisonResult,
)
from tokenwatt.engine.sizing import (
    required_vram_gb,
    is_feasible,
    output_equivalent_tokens,
    node_capacity_per_day,
    nodes_needed,
)
from tokenwatt.engine.carbon import (
    load_factor,
    energy_kwh_per_day,
    co2_kg_per_day,
)


def api_cost_per_day(
    tokens_in: float, tokens_out: float, price_in: float, price_out: float
) -> float:
    """SPEC Section 3.1: Calculate daily commercial API cost.

    Formula:
        Cost_API/day = (tokens_in * price_in) + (tokens_out * price_out)

    Args:
        tokens_in: Prompt input tokens per day.
        tokens_out: Completion output tokens per day.
        price_in: Unit price in USD per input prompt token.
        price_out: Unit price in USD per output completion token.

    Returns:
        Total commercial API cost per day in USD.
    """
    return float((tokens_in * price_in) + (tokens_out * price_out))


def self_host_cost_per_day(nodes: int, dph_total: float) -> float:
    """SPEC Section 3.3: Calculate daily self-hosted GPU instance rental cost.

    Formula:
        Cost_Self/day = nodes * dph_total * 24

    Args:
        nodes: Count of discrete GPU nodes rented.
        dph_total: Total hourly rental rate per machine from Vast.ai ($/hour).

    Returns:
        Total self-hosting rental cost per day in USD.
    """
    if nodes <= 0 or dph_total <= 0:
        return 0.0
    return float(nodes * dph_total * 24.0)


def cost_per_million(cost_per_day: float, tokens_per_day: float) -> float:
    """SPEC Section 3.1 & 3.3: Normalize daily cost to unit rate per 1M tokens.

    Formula:
        Cost_1M = cost_per_day / (tokens_per_day / 1,000,000)

    Args:
        cost_per_day: Daily cost in USD.
        tokens_per_day: Daily token volume.

    Returns:
        Cost in USD per 1,000,000 tokens ($/1M tokens).

    Raises:
        ValueError: If tokens_per_day <= 0.
    """
    if tokens_per_day <= 0:
        raise ValueError(
            f"tokens_per_day must be strictly positive (> 0), got {tokens_per_day}"
        )
    return float(cost_per_day / (tokens_per_day / 1_000_000.0))


def effective_price(api_cost_day: float, tokens_total: float) -> float:
    """SPEC Section 3.1: Calculate volume-weighted effective API price per token.

    Formula:
        P_eff = Cost_API/day / tokens_total

    Args:
        api_cost_day: Total API daily cost in USD.
        tokens_total: Total daily tokens (input + output).

    Returns:
        Effective price in USD per individual token.
    """
    if tokens_total <= 0:
        return 0.0
    return float(api_cost_day / tokens_total)


def breakeven_volume_1node(dph_total: float, p_eff: float) -> float:
    """SPEC Section 3.4: Compute daily token volume where 1 rented node matches API cost.

    Formula:
        V_be, 1-node = (1 * dph_total * 24) / P_eff

    Args:
        dph_total: Total hourly rental price per node in USD/hour.
        p_eff: Volume-weighted effective API price per token in USD/token.

    Returns:
        1-node financial break-even volume in total tokens per day.
    """
    if p_eff <= 0:
        return float("inf")
    return float((1.0 * dph_total * 24.0) / p_eff)


def compare(
    workload: Workload,
    api: ApiModel,
    offer: GpuOffer,
    params_b: float,
    precision: str,
    tokens_per_second: float,
    tdp_watts: float,
    a: Assumptions = Assumptions(),
) -> ComparisonResult:
    """SPEC Section 3.6: Perform comprehensive financial, sizing, and carbon evaluation.

    Args:
        workload: Daily workload with tokens_in_per_day and tokens_out_per_day.
        api: Commercial API model pricing and specs.
        offer: Candidate GPU rental offer from Vast.ai.
        params_b: Model parameter size in billions.
        precision: Quantization precision string (e.g. 'int8', 'fp16').
        tokens_per_second: Benchmark serving generation throughput (output tokens/s).
        tdp_watts: Thermal Design Power per individual GPU in Watts.
        a: Operational, serving, and environmental assumptions.

    Returns:
        ComparisonResult containing all intermediate metrics from SPEC Section 3.6.
    """
    t_in = workload.tokens_in_per_day
    t_out = workload.tokens_out_per_day
    t_total = t_in + t_out

    # Domain validation at engine boundary
    if not math.isfinite(tokens_per_second) or tokens_per_second <= 0:
        raise ValueError(f"tokens_per_second must be a strictly positive finite number, got {tokens_per_second}")
    if not math.isfinite(tdp_watts) or tdp_watts < 0:
        raise ValueError(f"tdp_watts must be non-negative, got {tdp_watts}")
    if not math.isfinite(params_b) or params_b <= 0:
        raise ValueError(f"params_b must be strictly positive, got {params_b}")
    if not math.isfinite(t_in) or t_in < 0:
        raise ValueError(f"tokens_in_per_day must be non-negative, got {t_in}")
    if not math.isfinite(t_out) or t_out < 0:
        raise ValueError(f"tokens_out_per_day must be non-negative, got {t_out}")

    # 1. API Financial Costs
    api_day = api_cost_per_day(t_in, t_out, api.price_prompt, api.price_completion)
    api_month = api_day * 30.0
    api_1m = cost_per_million(api_day, t_total) if t_total > 0 else None
    p_eff = effective_price(api_day, t_total)

    # 2. Computational Load & Hardware Sizing
    t_eq = output_equivalent_tokens(t_in, t_out, w_in=a.w_in)
    req_vram = required_vram_gb(params_b, precision, headroom=a.vram_headroom)
    feasible = is_feasible(offer.total_vram_gb, req_vram)
    node_cap = node_capacity_per_day(tokens_per_second, a.utilization)

    # 4. Break-Even Analysis (1-Node)
    be_vol_1node = breakeven_volume_1node(offer.dph_total, p_eff)
    if t_total > 0:
        r_in = t_in / t_total
        r_out = t_out / t_total
        alpha_mix = r_out + (a.w_in * r_in)
    else:
        alpha_mix = 0.0
    t_eq_be = alpha_mix * be_vol_1node

    if not feasible:
        nodes = 0
        self_day = None
        self_month = None
        self_1m = None
        savings = None
        cheaper = "api"
        be_feasible_1node = False
        lf = load_factor(a.utilization, idle_fraction=a.idle_fraction)
        energy_kwh = 0.0
        co2_kg = 0.0
        infeasible_reason = (
            f"not feasible: needs {req_vram:.2f} GB, node has {offer.total_vram_gb:.2f} GB"
        )
    else:
        nodes = nodes_needed(t_eq, node_cap)
        self_day = self_host_cost_per_day(nodes, offer.dph_total)
        self_month = self_day * 30.0
        self_1m = cost_per_million(self_day, t_total) if t_total > 0 else None
        savings = api_day - self_day

        # Unified parity verdict matching volume_table (REVIEW-2 Finding 13)
        if abs(savings) < 0.005:
            cheaper = "parity"
        elif savings > 0:
            cheaper = "self-host"
        else:
            cheaper = "api"

        # Break-even unavailable for zero equivalent load (REVIEW-2 Finding 11)
        if t_eq <= 0 or alpha_mix <= 0 or p_eff <= 0 or not math.isfinite(be_vol_1node):
            be_vol_1node = float("inf")
            be_feasible_1node = False
        else:
            be_feasible_1node = bool(t_eq_be <= node_cap)

        lf = load_factor(a.utilization, idle_fraction=a.idle_fraction)
        energy_kwh = energy_kwh_per_day(
            nodes=nodes,
            num_gpus=offer.num_gpus,
            tdp_watts=tdp_watts,
            utilization=a.utilization,
            pue=a.pue,
            idle_fraction=a.idle_fraction,
        )
        co2_kg = co2_kg_per_day(energy_kwh, grid_kg_per_kwh=a.grid_kg_per_kwh)
        infeasible_reason = None

    return ComparisonResult(
        api_cost_day=api_day,
        api_cost_month=api_month,
        api_cost_per_1m=api_1m,
        p_eff=p_eff,
        t_total=t_total,
        t_eq=t_eq,
        required_vram_gb=req_vram,
        feasible=feasible,
        node_capacity_day=node_cap,
        nodes=nodes,
        self_cost_day=self_day,
        self_cost_month=self_month,
        self_cost_per_1m=self_1m,
        savings_day=savings,
        breakeven_volume_1node=be_vol_1node,
        breakeven_feasible_1node=be_feasible_1node,
        load_factor=lf,
        energy_kwh_day=energy_kwh,
        co2_kg_day=co2_kg,
        cheaper=cheaper,
        infeasible_reason=infeasible_reason,
    )


def volume_table(
    api: ApiModel,
    offer: GpuOffer,
    tokens_per_second: float,
    input_share: float,
    volumes: list[float],
    a: Assumptions = Assumptions(),
) -> list[dict[str, Any]]:
    """SPEC Section 3.4 & 6.4: Generate step-function volume comparison table.

    Args:
        api: Commercial API model pricing.
        offer: Candidate GPU rental offer.
        tokens_per_second: Generation throughput per node (tokens/s).
        input_share: Prompt token fraction r_in (e.g. 0.80 for 80% prompt).
        volumes: List of daily token volumes to evaluate.
        a: Operational and serving assumptions.

    Returns:
        List of dictionaries detailing costs and optimal choices across volumes.
    """
    rows: list[dict[str, Any]] = []
    node_cap = node_capacity_per_day(tokens_per_second, a.utilization)

    for vol in volumes:
        v = float(vol)
        if not math.isfinite(v):
            continue
        t_in = v * input_share
        t_out = v * (1.0 - input_share)
        t_eq = output_equivalent_tokens(t_in, t_out, w_in=a.w_in)
        nodes = nodes_needed(t_eq, node_cap)
        api_cost = api_cost_per_day(t_in, t_out, api.price_prompt, api.price_completion)
        self_cost = self_host_cost_per_day(nodes, offer.dph_total)
        savings = api_cost - self_cost

        if api.price_prompt == 0.0 and api.price_completion == 0.0:
            cheaper = "api"
            opt_choice = "API (free)"
        elif abs(savings) < 0.005:
            cheaper = "parity"
            opt_choice = "Parity"
        elif savings > 0:
            cheaper = "self-host"
            opt_choice = f"Self-Host (${savings:.2f} savings)"
        else:
            cheaper = "api"
            opt_choice = "API (cheaper)"

        rows.append(
            {
                "volume": v,
                "api_cost_day": api_cost,
                "t_eq": t_eq,
                "nodes": nodes,
                "self_cost_day": self_cost,
                "savings_day": savings,
                "cheaper": cheaper,
                "optimal_choice": opt_choice,
            }
        )

    return rows
