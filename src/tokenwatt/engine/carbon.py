"""Energy consumption and Scope 2 carbon emissions modeling.

Every formula cites its corresponding section from docs/SPEC.md.
"""

from __future__ import annotations


def load_factor(utilization: float, idle_fraction: float = 0.30) -> float:
    """SPEC Section 3.5: Calculate dynamic server power load factor.

    Accounts for idle baseline power plus dynamic draw scaled by utilization.

    Formula:
        LF = idle_fraction + (1.0 - idle_fraction) * utilization

    Args:
        utilization: Serving cluster utilization fraction [0.0, 1.0].
        idle_fraction: Base fraction of TDP drawn when idle (default 0.30).

    Returns:
        Dimensionless power scaling load factor.
    """
    return float(idle_fraction + (1.0 - idle_fraction) * utilization)


def energy_kwh_per_day(
    nodes: int,
    num_gpus: int,
    tdp_watts: float,
    utilization: float,
    pue: float = 1.25,
    idle_fraction: float = 0.30,
) -> float:
    """SPEC Section 3.5: Calculate daily electrical energy consumed by the self-hosted cluster.

    Formula:
        E_daily = nodes * num_gpus * (tdp_watts / 1000) * LF * 24 * PUE

    Args:
        nodes: Count of discrete GPU nodes rented.
        num_gpus: Count of GPUs per node machine.
        tdp_watts: Thermal Design Power per individual GPU card in Watts.
        utilization: Cluster utilization fraction.
        pue: Power Usage Effectiveness facility overhead multiplier (default 1.25).
        idle_fraction: Base idle fraction for load factor (default 0.30).

    Returns:
        Total electrical energy consumed per day in kilowatt-hours (kWh/day).
    """
    if nodes <= 0 or num_gpus <= 0 or tdp_watts <= 0:
        return 0.0
    lf = load_factor(utilization, idle_fraction=idle_fraction)
    kw_per_gpu = tdp_watts / 1000.0
    return float(nodes * num_gpus * kw_per_gpu * lf * 24.0 * pue)


def co2_kg_per_day(kwh_per_day: float, grid_kg_per_kwh: float = 0.348) -> float:
    """SPEC Section 3.5: Calculate Scope 2 greenhouse gas emissions from electricity draw.

    Formula:
        CO2_daily = kwh_per_day * grid_kg_per_kwh

    Args:
        kwh_per_day: Daily electricity consumed in kilowatt-hours.
        grid_kg_per_kwh: Regional grid emissions factor in kg CO2e per kWh (default 0.348 for US average).

    Returns:
        Scope 2 carbon emissions per day in kilograms of CO2 equivalent (kg CO2e/day).
    """
    if kwh_per_day <= 0:
        return 0.0
    return float(kwh_per_day * grid_kg_per_kwh)
