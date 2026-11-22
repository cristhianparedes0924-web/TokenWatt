"""Rows for the "Show the math" table: every intermediate number with formula, values and SPEC section."""

from __future__ import annotations

from tokenwatt.app.fmt import money, per_1m, tokens
from tokenwatt.models import ApiModel, Assumptions, ComparisonResult, GpuOffer, Workload


def alpha_mix(w: Workload, a: Assumptions) -> float:
    """SPEC 3.4: r_out + w_in * r_in."""
    if w.total_tokens <= 0:
        return 1.0
    return w.tokens_out_per_day / w.total_tokens + a.w_in * w.tokens_in_per_day / w.total_tokens


def math_rows(
    w: Workload, api: ApiModel, offer: GpuOffer, res: ComparisonResult, a: Assumptions,
    params_b: float, precision: str, tps: float, tdp: float,
) -> list[dict[str, str]]:
    pi, po = api.price_prompt, api.price_completion
    r_in = w.tokens_in_per_day / w.total_tokens
    alpha = alpha_mix(w, a)
    t_eq_be = alpha * res.breakeven_volume_1node
    be = res.breakeven_volume_1node
    infeasible = not res.feasible
    na = "n/a (VRAM infeasible)"

    def row(section: str, name: str, formula: str, value: str) -> dict[str, str]:
        return {"SPEC": section, "Quantity": name, "Formula with your numbers": formula, "Value": value}

    rows = [
        row("3.1", "API cost / day", f"{tokens(w.tokens_in_per_day)} x ${pi * 1e6:.4f}/1M + {tokens(w.tokens_out_per_day)} x ${po * 1e6:.4f}/1M",
            money(res.api_cost_day)),
        row("3.1", "API cost / month", f"{money(res.api_cost_day)} x 30", money(res.api_cost_month)),
        row("3.1", "API cost per 1M tokens", f"{money(res.api_cost_day)} / ({tokens(res.t_total)} / 1,000,000)", per_1m(res.api_cost_per_1m)),
        row("3.1", "Effective API price P_eff", f"{money(res.api_cost_day)} / {tokens(res.t_total)}", f"${res.p_eff:.10f} / token"),
        row("3.2", "Output-equivalent load T_eq", f"{tokens(w.tokens_out_per_day)} + {a.w_in:g} x {tokens(w.tokens_in_per_day)}", f"{tokens(res.t_eq)} eq-tok/day"),
        row("3.2", "Required VRAM M_req", f"{params_b:g}B params x bytes/param ({precision}) x {a.vram_headroom:g} headroom", f"{res.required_vram_gb:,.2f} GB"),
        row("3.2", "Node VRAM M_node", f"{offer.num_gpus} GPU x {offer.gpu_ram_gb:,.1f} GB (offer total {offer.total_vram_gb:,.2f} GB)", f"{offer.total_vram_gb:,.2f} GB"),
        row("3.2", "Feasible?", f"{offer.total_vram_gb:,.2f} >= {res.required_vram_gb:,.2f}", "Yes" if res.feasible else "No"),
        row("3.2", "Node capacity C_node", f"{tps:g} tok/s x 86,400 s x U={a.utilization:g}", f"{tokens(res.node_capacity_day)} eq-tok/day"),
        row("3.2", "Nodes N", f"ceil({tokens(res.t_eq)} / {tokens(res.node_capacity_day)}) = ceil({res.t_eq / res.node_capacity_day:.4f})",
            na if infeasible else str(res.nodes)),
        row("3.3", "Self-host cost / day", f"{res.nodes} node x ${offer.dph_total:.4f}/hr x 24", na if infeasible else money(res.self_cost_day)),
        row("3.3", "Self-host cost / month", f"{money(res.self_cost_day)} x 30", na if infeasible else money(res.self_cost_month)),
        row("3.3", "Self-host per 1M tokens", f"{money(res.self_cost_day)} / ({tokens(res.t_total)} / 1,000,000)", na if infeasible else per_1m(res.self_cost_per_1m)),
        row("3.3", "Daily savings from self-hosting", f"{money(res.api_cost_day)} - {money(res.self_cost_day)}", na if infeasible else money(res.savings_day)),
        row("3.4", "Input share r_in", f"{tokens(w.tokens_in_per_day)} / {tokens(res.t_total)}", f"{r_in:.4f}"),
        row("3.4", "Workload factor alpha_mix", f"r_out + w_in x r_in = {1 - r_in:.4f} + {a.w_in:g} x {r_in:.4f}", f"{alpha:.4f} eq-tok/token"),
        row("3.4", "1-node break-even volume", f"(1 x ${offer.dph_total:.4f} x 24) / ${res.p_eff:.10f}", "never (API is free)" if be == float("inf") else f"{tokens(be)} tok/day"),
        row("3.4", "Load at break-even T_eq,be", f"alpha_mix x V_be = {alpha:.4f} x {tokens(be) if be != float('inf') else 'inf'}", "n/a" if be == float("inf") else f"{tokens(t_eq_be)} eq-tok/day"),
        row("3.4", "1 node can physically serve break-even?", f"{tokens(t_eq_be) if be != float('inf') else 'inf'} <= {tokens(res.node_capacity_day)}", na if infeasible else ("Yes" if res.breakeven_feasible_1node else "No (node saturates first)")),
        row("3.5", "Load factor LF", f"0.30 + 0.70 x U = 0.30 + 0.70 x {a.utilization:g}", f"{res.load_factor:.4f}"),
        row("3.5", "Electricity E_daily", f"{res.nodes} x {offer.num_gpus} GPU x {tdp / 1000:.3f} kW x {res.load_factor:.4f} x 24 x PUE {a.pue:g}", na if infeasible else f"{res.energy_kwh_day:,.2f} kWh/day"),
        row("3.5", "CO2e / day (informational)", f"{res.energy_kwh_day:,.2f} kWh x {a.grid_kg_per_kwh:g} kg/kWh", na if infeasible else f"{res.co2_kg_day:,.2f} kg"),
    ]
    return rows
