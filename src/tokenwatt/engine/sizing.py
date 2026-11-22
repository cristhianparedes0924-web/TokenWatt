"""Hardware sizing, VRAM feasibility, and output-equivalent capacity engine.

Every formula cites its corresponding section from docs/SPEC.md.
"""

from __future__ import annotations
import math


def bytes_per_param(precision: str) -> float:
    """SPEC Section 3.2: Map quantization precision string to bytes per parameter.

    Mappings:
        - fp16 / bf16: 2.0 bytes/param
        - fp8 / int8: 1.0 byte/param
        - int4 / awq: 0.5 bytes/param

    Args:
        precision: Case-insensitive quantization string (e.g. 'fp16', 'INT8', 'awq').

    Returns:
        Bytes per parameter as a float.

    Raises:
        ValueError: If precision is unknown or unsupported.
    """
    clean = precision.strip().lower()
    if clean in {"fp16", "bf16"}:
        return 2.0
    elif clean in {"fp8", "int8"}:
        return 1.0
    elif clean in {"int4", "awq", "int4 awq", "awq int4", "int4/awq"}:
        return 0.5
    else:
        raise ValueError(
            f"Unsupported precision '{precision}'. Valid options: fp16, bf16, fp8, int8, int4, awq."
        )


def required_vram_gb(
    params_b: float, precision: str, headroom: float = 1.2
) -> float:
    """SPEC Section 3.2: Compute minimum VRAM in GB required to serve model weights and context.

    Formula:
        M_req = params_b * bytes_per_param(precision) * headroom

    Args:
        params_b: Model uncompressed parameter count in billions (e.g. 70.0 for 70B).
        precision: Quantization precision string.
        headroom: Safety multiplier for KV-cache and CUDA context buffer (default 1.20).

    Returns:
        Required VRAM in Gigabytes.
    """
    b = bytes_per_param(precision)
    return float(params_b * b * headroom)


def is_feasible(node_vram_gb: float, required_gb: float) -> bool:
    """SPEC Section 3.2: Check whether candidate node VRAM is sufficient for model requirements.

    Formula:
        node_vram_gb >= required_gb

    Args:
        node_vram_gb: Total aggregate VRAM on candidate node in GB.
        required_gb: Required VRAM in GB.

    Returns:
        True if the candidate node satisfies VRAM requirements, False otherwise.
    """
    return bool(node_vram_gb >= required_gb)


def output_equivalent_tokens(
    tokens_in: float, tokens_out: float, w_in: float = 0.1
) -> float:
    """SPEC Section 3.2: Standardize prompt and completion tokens into output-equivalent tokens.

    Autoregressive decoding of output tokens is memory-bandwidth bound and substantially
    slower than parallel matrix multiplication during prompt prefill.

    Formula:
        T_eq = tokens_out + (w_in * tokens_in)

    Args:
        tokens_in: Prompt input tokens per day.
        tokens_out: Completion output tokens per day.
        w_in: Compute weight of 1 input token relative to 1 output token (default 0.10).

    Returns:
        Standardized output-equivalent tokens per day.
    """
    return float(tokens_out + (w_in * tokens_in))


def node_capacity_per_day(tokens_per_second: float, utilization: float) -> float:
    """SPEC Section 3.2: Compute effective daily output-equivalent capacity of one node.

    Formula:
        C_node = tokens_per_second * 86,400 * utilization

    Args:
        tokens_per_second: Benchmark serving generation throughput (output tokens/s).
        utilization: Target serving capacity utilization fraction [0.05, 1.00].

    Returns:
        Effective daily capacity in output-equivalent tokens.

    Raises:
        ValueError: If utilization is not within [0.05, 1.00].
    """
    if not math.isfinite(tokens_per_second) or tokens_per_second <= 0:
        raise ValueError(
            f"tokens_per_second must be a strictly positive finite number, got {tokens_per_second}"
        )
    if not (0.05 <= utilization <= 1.00):
        raise ValueError(
            f"Target utilization must be in range [0.05, 1.00], got {utilization}"
        )
    return float(tokens_per_second * 86400.0 * utilization)


def nodes_needed(t_eq: float, capacity_per_day: float) -> int:
    """SPEC Section 3.2: Calculate discrete integer node count required to serve workload.

    Formula:
        N = ceil(t_eq / capacity_per_day)

    Uses an excess-token threshold (< 0.01 tokens) to distinguish genuine floating-point
    representation noise from authentic single-token boundary crossings (e.g. 10,000,000,001).

    Args:
        t_eq: Total daily output-equivalent tokens to serve.
        capacity_per_day: Effective daily capacity per node.

    Returns:
        Integer count of active discrete GPU machines needed. 0 if t_eq == 0.

    Raises:
        ValueError: If capacity_per_day <= 0.
    """
    if capacity_per_day <= 0:
        raise ValueError(
            f"capacity_per_day must be strictly positive (> 0), got {capacity_per_day}"
        )
    if t_eq <= 0:
        return 0
    raw_div = t_eq / capacity_per_day
    floor_nodes = math.floor(raw_div)
    excess_tokens = t_eq - (floor_nodes * capacity_per_day)
    if excess_tokens < 0.01:
        return max(1, floor_nodes)
    return floor_nodes + 1
