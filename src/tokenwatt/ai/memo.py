"""Executive memo generator explaining ComparisonResult."""
from __future__ import annotations

import math
import re

from tokenwatt.ai.providers import BaseLlmProvider
from tokenwatt.models import ComparisonResult


def _approx_equal(a: float, b: float, tol: float = 1e-3) -> bool:
    return abs(a - b) <= tol or (b != 0 and abs(a - b) / abs(b) <= tol)


def _extract_float_tokens(matches: list[str]) -> list[float]:
    vals: list[float] = []
    for tok in matches:
        try:
            vals.append(float(tok.replace(",", "")))
        except ValueError:
            pass
    return vals


def _lists_match(a: list[float], b: list[float]) -> bool:
    return len(a) == len(b) and all(_approx_equal(x, y) for x, y in zip(a, b))


def verify_polished_memo_numbers(polished: str, template: str) -> bool:
    """Verify that numbers and typed metric slots in polished memo match the template (Finding 4).

    Checks:
    1. Every number appearing in polished exists in template (no hallucinated numbers).
    2. Key currency ($), energy (kWh), carbon (CO2), daily token, and node count figures
       preserve exact counts and unit bindings (currency figures also preserve order so API,
       savings, and self-hosting amounts cannot be swapped across slots).
    """
    template_tokens = re.findall(r"\b\d+(?:,\d{3})*(?:\.\d+)?\b", template)
    polished_tokens = re.findall(r"\b\d+(?:,\d{3})*(?:\.\d+)?\b", polished)

    template_nums = _extract_float_tokens(template_tokens)
    polished_nums = _extract_float_tokens(polished_tokens)

    for p_val in polished_nums:
        if not any(_approx_equal(p_val, t_val) for t_val in template_nums):
            return False

    # Typed slot checks: currency ($...) must match in exact sequence (catches API <-> Self-Host swaps)
    t_dollars = _extract_float_tokens(re.findall(r"\$([\d,]+(?:\.\d+)?)", template))
    p_dollars = _extract_float_tokens(re.findall(r"\$([\d,]+(?:\.\d+)?)", polished))
    if not _lists_match(t_dollars, p_dollars):
        return False

    # Unit-bound environmental, throughput, and node metrics (catches kWh <-> CO2 swaps or omissions)
    unit_patterns = [
        r"([\d,]+(?:\.\d+)?)\s*kwh\b",
        r"([\d,]+(?:\.\d+)?)\s*kg\s*co2e?\b",
        r"([\d,]+(?:\.\d+)?)\s*(?:output-equivalent\s+)?tokens/day\b",
        r"\b(\d+)\s+dedicated\s+gpu\s+node\(s\)",
    ]
    for pat in unit_patterns:
        t_unit = sorted(_extract_float_tokens(re.findall(pat, template, re.I)))
        p_unit = sorted(_extract_float_tokens(re.findall(pat, polished, re.I)))
        if t_unit and not _lists_match(t_unit, p_unit):
            return False

    return True


def verify_polished_memo_verdict(polished: str, template: str) -> bool:
    """Verify that a polished memo preserves the template's core recommendation verdict."""
    t_up = template.upper()
    p_up = polished.upper()

    if "HARDWARE INFEASIBLE" in t_up:
        if not ("INFEASIBLE" in p_up or "INSUFFICIENT" in p_up):
            return False
        forbidden = ("MANAGED API RECOMMENDED", "SELF-HOSTING RECOMMENDED", "COST PARITY")
        return not any(f in p_up for f in forbidden)

    if "COST PARITY" in t_up:
        if not ("PARITY" in p_up or "IDENTICAL DAILY COSTS" in p_up or "ARE EQUAL" in p_up):
            return False
        forbidden = (
            "MANAGED API RECOMMENDED",
            "SELF-HOSTING RECOMMENDED",
            "HARDWARE INFEASIBLE",
            "BEGIN STAGING DEDICATED GPU",
            "SELF-HOSTING IS CHEAPER",
            "API IS CHEAPER",
        )
        return not any(f in p_up for f in forbidden)

    if "SELF-HOSTING RECOMMENDED" in t_up:
        has_verdict = (
            "SELF-HOSTING RECOMMENDED" in p_up
            or ("SELF-HOST" in p_up and any(w in p_up for w in ("RECOMMEND", "CHEAPER", "SAVING", "ADVANTAGE", "STAGING")))
        )
        if not has_verdict:
            return False
        forbidden = (
            "MANAGED API RECOMMENDED",
            "COST PARITY",
            "HARDWARE INFEASIBLE",
            "REMAIN ON MANAGED API",
            "RETAIN MANAGED API",
            "RETAIN API ENDPOINTS",
            "API IS CHEAPER",
            "API IS MORE ECONOMICAL",
            "API BILLING IS MORE ECONOMICAL",
        )
        return not any(f in p_up for f in forbidden)

    if "MANAGED API RECOMMENDED" in t_up:
        has_verdict = (
            "MANAGED API RECOMMENDED" in p_up
            or ("API" in p_up and any(w in p_up for w in ("RECOMMEND", "CHEAPER", "MORE ECONOMICAL", "REMAIN ON", "RETAIN")))
        )
        if not has_verdict:
            return False
        forbidden = (
            "SELF-HOSTING RECOMMENDED",
            "COST PARITY",
            "HARDWARE INFEASIBLE",
            "BEGIN STAGING DEDICATED GPU",
            "SELF-HOSTING IS CHEAPER",
            "SELF-HOSTING IS MORE ECONOMICAL",
            "SELF-HOSTING ADVANTAGE",
        )
        return not any(f in p_up for f in forbidden)

    return True


def generate_memo(
    result: ComparisonResult,
    provider: BaseLlmProvider | None = None,
    model_name: str | None = None,
) -> str:
    """Generate a concise plain-English executive memo explaining comparison results.

    Uses a deterministic template by default. If an LLM provider is provided and configured,
    it may polish the prose, but all numbers originate solely from the Python engine result.
    If an LLM rephrases, every number in its text must match engine numbers, otherwise
    the deterministic template is returned.

    Args:
        result: Evaluated ComparisonResult instance.
        provider: Optional configured BaseLlmProvider for polishing.
        model_name: Optional display name or model identifier.

    Returns:
        Formatted executive memo string.
    """
    model_label = f" for {model_name}" if model_name else ""

    if not result.feasible:
        memo = (
            f"EXECUTIVE INFRASTRUCTURE MEMO{model_label.upper()}\n"
            f"--------------------------------------------------------------------------------\n"
            f"Status: HARDWARE INFEASIBLE\n"
            f"Details: {result.infeasible_reason or 'Node VRAM is insufficient for model weights.'}\n"
            f"Financial Baseline: OpenRouter API daily cost is ${result.api_cost_day:.2f}/day "
            f"(${result.api_cost_month:.2f}/month, ${result.api_cost_per_1m:.4f}/1M tokens).\n"
            f"Recommendation: Retain managed API token billing until larger memory nodes (e.g., 80GB SXM) "
            f"are provisioned."
        )
        return memo

    savings = result.savings_day or 0.0
    self_day = result.self_cost_day or 0.0
    self_month = result.self_cost_month or 0.0
    self_1m = result.self_cost_per_1m or 0.0

    # Break-even threshold description
    if result.api_cost_day == 0.0 or not math.isfinite(result.breakeven_volume_1node):
        be_text = "Break-Even Threshold: No finite break-even volume exists (API is free)."
    elif result.t_total == 0 or result.t_eq == 0:
        be_text = "Break-Even Threshold: Break-even analysis is unavailable for zero compute load."
    else:
        be_feasible_note = (
            "Physically achievable on 1 node"
            if result.breakeven_feasible_1node
            else "Single node saturates before break-even; multi-node scaling required"
        )
        be_text = f"Break-Even Threshold: Dedicated self-hosting only reaches financial parity at {result.breakeven_volume_1node:,.0f} tokens/day ({be_feasible_note})."

    # Verdict handling
    is_parity = (result.cheaper == "parity") or (abs(savings) < 1e-4)

    if is_parity:
        memo = (
            f"EXECUTIVE INFRASTRUCTURE MEMO{model_label.upper()}\n"
            f"--------------------------------------------------------------------------------\n"
            f"Conclusion: COST PARITY (API and Dedicated Self-Hosting are Equal)\n\n"
            f"At a daily volume of {result.t_total:,.0f} tokens/day ({result.t_eq:,.0f} output-equivalent tokens/day), "
            f"managed OpenRouter API billing and dedicated GPU self-hosting have identical daily costs at ${self_day:.2f}/day (${self_month:.2f}/month).\n\n"
            f"Unit Economics: Both options operate at ${self_1m:.4f}/1M tokens.\n"
            f"{be_text}\n"
            f"Environmental Footprint: Dedicated cluster power draw is {result.energy_kwh_day:.2f} kWh/day, "
            f"generating {result.co2_kg_day:.2f} kg CO2e/day in Scope 2 emissions under the configured grid emission factor.\n\n"
            f"Action: Retain API endpoints for elasticity unless dedicated isolation is required."
        )
    elif result.cheaper == "self-host":
        memo = (
            f"EXECUTIVE INFRASTRUCTURE MEMO{model_label.upper()}\n"
            f"--------------------------------------------------------------------------------\n"
            f"Conclusion: SELF-HOSTING RECOMMENDED (Cost Advantage)\n\n"
            f"At a daily volume of {result.t_total:,.0f} tokens/day ({result.t_eq:,.0f} output-equivalent tokens/day), "
            f"provisioning {result.nodes} dedicated GPU node(s) on Vast.ai costs ${self_day:.2f}/day (${self_month:.2f}/month), "
            f"saving ${savings:.2f}/day (${savings * 30:.2f}/month) compared to OpenRouter API token billing "
            f"(${result.api_cost_day:.2f}/day, ${result.api_cost_month:.2f}/month).\n\n"
            f"Unit Economics: Self-hosting reduces unit costs from ${result.api_cost_per_1m:.4f}/1M tokens to ${self_1m:.4f}/1M tokens.\n"
            f"Environmental Footprint: Dedicated cluster power draw is {result.energy_kwh_day:.2f} kWh/day, "
            f"generating {result.co2_kg_day:.2f} kg CO2e/day in Scope 2 emissions under the configured grid emission factor.\n\n"
            f"Action: Begin staging dedicated GPU reservations for this model workload."
        )
    else:
        diff_day = abs(savings)
        diff_month = diff_day * 30.0
        memo = (
            f"EXECUTIVE INFRASTRUCTURE MEMO{model_label.upper()}\n"
            f"--------------------------------------------------------------------------------\n"
            f"Conclusion: MANAGED API RECOMMENDED (Below Break-Even Volume)\n\n"
            f"At a daily volume of {result.t_total:,.0f} tokens/day ({result.t_eq:,.0f} output-equivalent tokens/day), "
            f"managed OpenRouter API billing is more economical at ${result.api_cost_day:.2f}/day (${result.api_cost_month:.2f}/month), "
            f"saving ${diff_day:.2f}/day (${diff_month:.2f}/month) compared to renting dedicated GPU instances "
            f"(${self_day:.2f}/day, ${self_month:.2f}/month).\n\n"
            f"{be_text}\n"
            f"Environmental Footprint: Self-hosting would draw {result.energy_kwh_day:.2f} kWh/day ({result.co2_kg_day:.2f} kg CO2e/day) under the configured grid emission factor.\n\n"
            f"Action: Remain on managed API endpoints until token throughput approaches break-even volume."
        )

    # Optional LLM polish if provider is configured
    if provider is not None and provider.is_configured():
        prompt = (
            "Rewrite the following technical capacity memo in polished executive language for a CFO/CTO. "
            "CRITICAL: Keep the exact Conclusion verdict, every dollar amount, kWh/day, kg CO2e/day, "
            "token count, and node count EXACTLY as written in the same roles and order. Do not change, "
            "round, swap, or omit any numbers or flip the recommendation.\n\n"
            f"{memo}"
        )
        try:
            polished, _ = provider.complete(prompt)
            if polished and len(polished.strip()) > 50:
                cleaned = polished.strip()
                if verify_polished_memo_numbers(cleaned, memo) and verify_polished_memo_verdict(cleaned, memo):
                    return cleaned
        except Exception:
            pass

    return memo
