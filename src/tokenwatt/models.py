"""Data models for TokenWatt.

Plain Python dataclasses designed for business analytics clarity and explainability.
"""

from __future__ import annotations
from dataclasses import dataclass


@dataclass
class Workload:
    """Daily token workload input.

    Attributes:
        tokens_in_per_day: Prompt / input tokens processed per 24-hour day.
        tokens_out_per_day: Completion / output tokens generated per 24-hour day.
    """

    tokens_in_per_day: float
    tokens_out_per_day: float

    @property
    def total_tokens(self) -> float:
        """Total daily tokens (input + output)."""
        return self.tokens_in_per_day + self.tokens_out_per_day


@dataclass
class ApiModel:
    """Commercial API model specification and pricing from OpenRouter.

    Attributes:
        id: Canonical model identifier slug (e.g. 'meta-llama/llama-3.1-70b-instruct').
        name: Human-readable model display name.
        price_prompt: Price in USD per individual prompt token.
        price_completion: Price in USD per individual completion token.
        context_length: Maximum supported context window in tokens.
        params_b: Model uncompressed parameter count in billions.
    """

    id: str
    name: str
    price_prompt: float
    price_completion: float
    context_length: int | None = None
    params_b: float | None = None


@dataclass
class GpuSpec:
    """Hardware technical specification for a GPU model.

    Attributes:
        gpu_name: Canonical model name (e.g. 'RTX 4090', 'A100 SXM4').
        vram_gb: Dedicated VRAM per physical GPU card in GB.
        tdp_watts: Thermal Design Power rating in Watts.
    """

    gpu_name: str
    vram_gb: float
    tdp_watts: float


@dataclass
class GpuOffer:
    """Host machine rental offer from Vast.ai marketplace.

    Attributes:
        id: Unique contract or machine ID from Vast.ai.
        gpu_name: GPU model name.
        num_gpus: Count of GPUs in the host machine bundle.
        gpu_ram_gb: Dedicated VRAM per individual GPU card in GB.
        total_vram_gb: Total aggregate VRAM across all bundled GPUs in GB.
        dph_total: Total hourly rental rate in USD per hour.
        reliability: Host uptime reliability score [0.0 - 1.0].
        geolocation: Country or region of the host machine.
    """

    id: int
    gpu_name: str
    num_gpus: int
    gpu_ram_gb: float
    total_vram_gb: float
    dph_total: float
    reliability: float | None = None
    geolocation: str | None = None


@dataclass
class Assumptions:
    """Configurable operational, serving, and environmental assumptions.

    Attributes:
        utilization: Target serving capacity utilization fraction [0.05, 1.00] (default 0.50).
        w_in: Compute weight of 1 input prompt token relative to 1 output token (default 0.10).
        vram_headroom: Safety multiplier for KV-cache and CUDA context buffer (default 1.20).
        pue: Power Usage Effectiveness facility cooling and power multiplier (default 1.25).
        grid_kg_per_kwh: Regional grid carbon intensity in kg CO2e per kWh (default 0.348).
        idle_fraction: Base fraction of TDP drawn by an idle machine (default 0.30).
    """

    utilization: float = 0.5
    w_in: float = 0.1
    vram_headroom: float = 1.2
    pue: float = 1.25
    grid_kg_per_kwh: float = 0.348
    idle_fraction: float = 0.30


@dataclass
class ComparisonResult:
    """Financial, sizing, and sustainability comparison between API and Self-Hosting.

    Contains all metrics required by SPEC Section 3.6 test tables.
    """

    api_cost_day: float
    api_cost_month: float
    api_cost_per_1m: float
    p_eff: float
    t_total: float
    t_eq: float
    required_vram_gb: float
    feasible: bool
    node_capacity_day: float
    nodes: int
    self_cost_day: float | None
    self_cost_month: float | None
    self_cost_per_1m: float | None
    savings_day: float | None
    breakeven_volume_1node: float
    breakeven_feasible_1node: bool
    load_factor: float
    energy_kwh_day: float
    co2_kg_day: float
    cheaper: str  # "api" | "self-host"
    infeasible_reason: str | None = None
