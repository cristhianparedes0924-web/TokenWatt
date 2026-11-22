"""Command-Line Interface (argparse) for TokenWatt."""

from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import sys
import time
from typing import Sequence

from rich.console import Console
from rich.table import Table

from tokenwatt.models import (
    Workload,
    ApiModel,
    GpuOffer,
    Assumptions,
)
from tokenwatt.engine.cost import compare, volume_table
from tokenwatt.fetchers import openrouter, vastai
from tokenwatt.fetchers.openrouter import parse_models, fetch_models
from tokenwatt.fetchers.vastai import parse_offers, fetch_offers
from tokenwatt.storage import (
    init_db,
    upsert_models,
    upsert_offers,
    load_reference_csvs,
    log_fetch,
    get_model,
    list_models,
    get_gpu_spec,
    get_cheapest_offer,
    get_benchmark,
    find_feasible_offers,
    lookup_benchmark,
    BenchmarkMatch,
)

console = Console()


def fmt_money(val: float | None, decimals: int = 2) -> str:
    """Format monetary values in accounting format with correct sign placement.

    Formats negative numbers as -$20.47 (never $-20.47).
    Uses 2 decimals for daily/monthly money, 4 decimals for unit rates.

    Args:
        val: Numerical money value or None.
        decimals: Decimal places to format.

    Returns:
        Formatted string representation.
    """
    if val is None:
        return "N/A"
    if val < 0:
        return f"-${abs(val):.{decimals}f}"
    return f"${val:.{decimals}f}"


def valid_positive_float(val: str) -> float:
    """Validate that input is a positive finite float."""
    try:
        f = float(val)
    except (ValueError, TypeError):
        raise argparse.ArgumentTypeError(f"Invalid float: '{val}'")
    if not math.isfinite(f) or f <= 0:
        raise argparse.ArgumentTypeError(f"Must be a positive finite number, got '{val}'")
    return f


def valid_nonnegative_float(val: str) -> float:
    """Validate that input is a non-negative finite float."""
    try:
        f = float(val)
    except (ValueError, TypeError):
        raise argparse.ArgumentTypeError(f"Invalid float: '{val}'")
    if not math.isfinite(f) or f < 0:
        raise argparse.ArgumentTypeError(f"Must be a non-negative finite number, got '{val}'")
    return f


def valid_positive_int(val: str) -> int:
    """Validate that input is a positive integer."""
    try:
        i = int(val)
    except (ValueError, TypeError):
        raise argparse.ArgumentTypeError(f"Invalid integer: '{val}'")
    if i <= 0:
        raise argparse.ArgumentTypeError(f"Must be a positive integer, got '{val}'")
    return i


def valid_prompt_ratio(val: str) -> float:
    """Validate that input is a float ratio in [0.0, 1.0]."""
    try:
        f = float(val)
    except (ValueError, TypeError):
        raise argparse.ArgumentTypeError(f"Invalid float: '{val}'")
    if not math.isfinite(f) or not (0.0 <= f <= 1.0):
        raise argparse.ArgumentTypeError(f"Prompt ratio must be in range [0.0, 1.0], got '{val}'")
    return f


def valid_utilization(val: str) -> float:
    """Validate that input is a cluster utilization fraction in [0.05, 1.00]."""
    try:
        f = float(val)
    except (ValueError, TypeError):
        raise argparse.ArgumentTypeError(f"Invalid float: '{val}'")
    if not math.isfinite(f) or not (0.05 <= f <= 1.0):
        raise argparse.ArgumentTypeError(f"Utilization must be in range [0.05, 1.00], got '{val}'")
    return f


def valid_pue(val: str) -> float:
    """Validate that PUE multiplier is >= 1.0."""
    try:
        f = float(val)
    except (ValueError, TypeError):
        raise argparse.ArgumentTypeError(f"Invalid float: '{val}'")
    if not math.isfinite(f) or f < 1.0:
        raise argparse.ArgumentTypeError(f"PUE must be >= 1.0, got '{val}'")
    return f


def parse_token_count(val: str | float | int) -> float:
    """Parse token shorthand strings (e.g. '20M', '500k', '1.5B', '25000000').

    Args:
        val: Input token string or numeric value.

    Returns:
        Float token count.

    Raises:
        ValueError: If input is negative, empty, non-finite, or unparseable.
    """
    if isinstance(val, (int, float)):
        if not math.isfinite(val) or val < 0:
            raise ValueError("Token count must be a non-negative finite number")
        return float(val)

    s = str(val).strip()
    if not s:
        raise ValueError("Empty token count")
    if s.startswith("-"):
        raise ValueError("Token count cannot be negative")

    s_upper = s.upper()
    multipliers = {"K": 1e3, "M": 1e6, "B": 1e9}
    if s_upper[-1] in multipliers:
        num_part = s_upper[:-1].strip()
        try:
            f = float(num_part) * multipliers[s_upper[-1]]
            if not math.isfinite(f) or f < 0:
                raise ValueError("Token count must be a non-negative finite number")
            return f
        except ValueError as e:
            raise ValueError(f"Invalid token shorthand '{val}'") from e

    try:
        f = float(s)
        if not math.isfinite(f) or f < 0:
            raise ValueError(f"Token count must be a non-negative finite number, got '{val}'")
        return f
    except ValueError as e:
        raise ValueError(f"Invalid token count string '{val}'") from e


def cmd_sync(args: argparse.Namespace) -> int:
    """Synchronize SQLite database from live APIs or offline samples."""
    conn = init_db(args.db)

    # 1. Load reference CSVs
    ref_dir = Path(args.ref_dir)
    ref_counts = {}
    if ref_dir.exists():
        ref_counts = load_reference_csvs(conn, ref_dir)
        console.print(f"[green]Loaded reference CSVs from {ref_dir}:[/green] {ref_counts}")
    else:
        console.print(f"[yellow]Reference directory {ref_dir} not found; skipping static tables.[/yellow]")

    # 2. Ingest OpenRouter and Vast.ai
    source = getattr(args, "source", "all")
    if args.offline:
        console.print("[cyan]Running offline sync from sample data...[/cyan]")
        samples_dir = Path(args.samples_dir)

        # OpenRouter sample
        if source in ("all", "openrouter"):
            or_files = list(samples_dir.glob("openrouter*.json"))
            if or_files:
                with open(or_files[0], "r", encoding="utf-8") as f:
                    or_payload = json.load(f)
                models = parse_models(or_payload)
                m_count = upsert_models(conn, models, provider="openrouter-sample")
                log_fetch(conn, str(or_files[0]), 200, m_count, 0.0)
                console.print(f"[green]Ingested {m_count} models from {or_files[0].name}[/green]")
            else:
                console.print(f"[yellow]No OpenRouter sample found in {samples_dir}[/yellow]")

        # Vast.ai sample
        if source in ("all", "vastai"):
            vast_files = list(samples_dir.glob("vastai*.json"))
            if vast_files:
                with open(vast_files[0], "r", encoding="utf-8") as f:
                    vast_payload = json.load(f)
                offers = parse_offers(vast_payload)
                o_count = upsert_offers(conn, offers)
                log_fetch(conn, str(vast_files[0]), 200, o_count, 0.0)
                console.print(f"[green]Ingested {o_count} GPU offers from {vast_files[0].name}[/green]")
            else:
                console.print(f"[yellow]No Vast.ai sample found in {samples_dir}[/yellow]")

    else:
        console.print("[cyan]Fetching live data from OpenRouter and Vast.ai APIs...[/cyan]")
        has_error = False

        # Live OpenRouter
        if source in ("all", "openrouter"):
            t0 = time.time()
            try:
                or_payload = openrouter.fetch_models()
                models = openrouter.parse_models(or_payload)
                m_count = upsert_models(conn, models, provider="openrouter")
                log_fetch(conn, "https://openrouter.ai/api/v1/models", 200, m_count, time.time() - t0)
                console.print(f"[green]Fetched & ingested {m_count} live OpenRouter models ({time.time() - t0:.2f}s)[/green]")
            except Exception as e:
                has_error = True
                lat = getattr(e, "latency_sec", time.time() - t0)
                status = getattr(e, "status_code", 500)
                log_fetch(conn, "https://openrouter.ai/api/v1/models", status, 0, lat)
                console.print(f"[red]Failed live OpenRouter sync: {e}[/red]")

        # Live Vast.ai
        if source in ("all", "vastai"):
            t0 = time.time()
            try:
                vast_payload = vastai.fetch_offers()
                offers = vastai.parse_offers(vast_payload)
                o_count = upsert_offers(conn, offers)
                log_fetch(conn, "https://console.vast.ai/api/v0/bundles/?q={}", 200, o_count, time.time() - t0)
                console.print(f"[green]Fetched & ingested {o_count} live Vast.ai GPU offers ({time.time() - t0:.2f}s)[/green]")
            except Exception as e:
                has_error = True
                lat = getattr(e, "latency_sec", time.time() - t0)
                status = getattr(e, "status_code", 500)
                log_fetch(conn, "https://console.vast.ai/api/v0/bundles/?q={}", status, 0, lat)
                console.print(f"[red]Failed live Vast.ai sync: {e}[/red]")

        if has_error:
            console.print("[bold red]Sync encountered errors.[/bold red]")
            return 1

    console.print("[bold green]Sync completed successfully.[/bold green]")
    return 0


def cmd_models(args: argparse.Namespace) -> int:
    """List or search models catalog in SQLite."""
    conn = init_db(args.db)
    models = list_models(conn, search=args.search)

    if not models:
        console.print(f"[yellow]No models found matching query '{args.search}'.[/yellow]")
        return 0

    table = Table(title=f"TokenWatt Model Catalog ({len(models)} models)")
    table.add_column("Model Slug (ID)", style="cyan", overflow="fold", no_wrap=False)
    table.add_column("Params (B)", justify="right", style="magenta")
    table.add_column("Prompt $/1M", justify="right", style="yellow")
    table.add_column("Completion $/1M", justify="right", style="yellow")
    table.add_column("Context", justify="right", style="green")

    for m in models[: args.limit]:
        params_str = f"{m.params_b:.1f}B" if m.params_b is not None else "N/A"
        ctx_str = f"{m.context_length:,}" if m.context_length is not None else "N/A"
        p_in_1m = f"${m.price_prompt * 1e6:.4f}"
        p_out_1m = f"${m.price_completion * 1e6:.4f}"
        table.add_row(m.id, params_str, p_in_1m, p_out_1m, ctx_str)

    console.print(table)
    if len(models) > args.limit:
        console.print(f"[dim]Showing top {args.limit} of {len(models)} models. Use --limit to see more.[/dim]")
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    """Compare commercial API vs. self-hosting on dedicated cloud GPUs."""
    conn = init_db(args.db)

    # 1. Retrieve model
    model = get_model(conn, args.model)
    if not model:
        console.print(f"[bold red]Error: Model '{args.model}' not found in catalog.[/bold red]")
        console.print("[yellow]Run 'tokenwatt sync' or 'tokenwatt models' to see available models.[/yellow]")
        return 1

    if model.params_b is None:
        console.print(f"[bold red]Error: Model '{model.id}' has unknown parameter count. Cannot size hardware.[/bold red]")
        return 1
    params_b = float(model.params_b)

    # 2. Determine precision and required VRAM using engine formula
    from tokenwatt.engine.sizing import required_vram_gb
    precision = (args.precision or ("int8" if params_b >= 30.0 else "fp16")).strip().lower()
    headroom = 1.20
    req_vram = required_vram_gb(params_b, precision, headroom=headroom)

    # 3. Determine GPU and hardware offer
    require_throughput = (args.tps is None and args.gpu is None)
    res_offers = find_feasible_offers(
        conn,
        min_vram_gb=req_vram,
        gpu_name=args.gpu,
        num_gpus=args.gpus,
        min_reliability=0.95,
        params_b=params_b,
        require_throughput=require_throughput,
        precision=precision,
        model_id=model.id,
    )
    offer = res_offers.best
    alternatives = res_offers.alts
    selection_rule = res_offers.rule

    spec = get_gpu_spec(conn, offer.gpu_name)
    tdp_watts = spec.tdp_watts if spec else 400.0

    is_node_feasible = offer.total_vram_gb >= req_vram

    # 4. Determine serving throughput & benchmark metadata
    bm_match: BenchmarkMatch | None = None
    if args.tps is not None:
        tps = args.tps
        match_type = "user assumption"
        metric_scope = "user assumption"
        source_label = "user input via --tps"
        source_url = ""
        diffs: list[str] = []
        is_conservative_lower_bound = False
    elif not is_node_feasible:
        # If node is physically infeasible due to VRAM shortfall, do not block on missing throughput benchmark!
        tps = 100.0
        match_type = "infeasible"
        metric_scope = "N/A (infeasible node)"
        source_label = "N/A"
        source_url = ""
        diffs = []
        is_conservative_lower_bound = False
    else:
        bm_match = lookup_benchmark(
            conn,
            gpu_name=offer.gpu_name,
            params_b=params_b,
            num_gpus=offer.num_gpus,
            precision=precision,
            model_id=model.id,
        )
        if bm_match is None:
            console.print(
                f"[bold red]Error: No verified benchmark exists for model ({params_b:.1f}B) on {offer.num_gpus}x {offer.gpu_name}.[/bold red]\n"
                "[yellow]Please specify throughput via --tps <tokens/s> (e.g. --tps 580).[/yellow]"
            )
            return 1
        tps = bm_match.tokens_per_second
        match_type = bm_match.label
        metric_scope = bm_match.metric_scope
        source_label = bm_match.source_label
        source_url = bm_match.source_url
        diffs = bm_match.differences
        is_conservative_lower_bound = bm_match.is_conservative_lower_bound

    # 5. Execute comparative analysis
    workload = Workload(tokens_in_per_day=args.tokens_in, tokens_out_per_day=args.tokens_out)
    assumptions = Assumptions(
        utilization=args.utilization,
        w_in=args.w_in,
        pue=args.pue,
    )

    res = compare(
        workload=workload,
        api=model,
        offer=offer,
        params_b=params_b,
        precision=precision,
        tokens_per_second=tps,
        tdp_watts=tdp_watts,
        a=assumptions,
    )

    # 6. Format terminal output matching SPEC 6.3 & audit requirements
    if res.cheaper == "parity":
        cheaper_text = "COST PARITY"
    elif res.cheaper == "self-host":
        cheaper_text = "SELF-HOSTING IS CHEAPER"
    else:
        cheaper_text = "API IS CHEAPER"

    headroom_gb = offer.total_vram_gb - res.required_vram_gb
    headroom_text = (
        f"Sufficient Headroom: +{headroom_gb:.2f} GB"
        if headroom_gb >= 0
        else f"Insufficient VRAM: -{abs(headroom_gb):.2f} GB"
    )

    if match_type == "user assumption":
        tps_label = f"{tps:.1f} output tokens/sec (throughput is a user assumption)"
        meta_lines = [
            f"Throughput Scope:              {metric_scope}",
            f"Throughput Source:             {source_label}",
        ]
    elif match_type == "verified":
        tps_label = f"{tps:.1f} output tokens/sec [VERIFIED]"
        meta_lines = [
            f"Throughput Scope:              {metric_scope}",
            f"Throughput Source:             {source_label}",
            f"Source URL:                    {source_url}",
        ]
    elif match_type == "proxy":
        diff_str = ", ".join(diffs) if diffs else "hardware/quantization proxy"
        tps_label = f"{tps:.1f} output tokens/sec [PROXY]"
        meta_lines = [
            f"Throughput Scope:              {metric_scope}",
            f"Proxy Differences:             {diff_str}",
            f"Throughput Source:             {source_label}",
            f"Source URL:                    {source_url}",
        ]
    else:
        tps_label = f"N/A (hardware infeasible: needs {req_vram:.2f} GB, node has {offer.total_vram_gb:.2f} GB)"
        meta_lines = [
            f"Throughput Scope:              N/A",
            f"Hardware Feasibility:          False (VRAM shortfall)",
        ]

    if is_conservative_lower_bound:
        meta_lines.append(
            "Benchmark Note:                Single-stream (batch=1) benchmark serves as conservative lower bound."
        )

    throughput_section = "\n".join(meta_lines)

    infeasible_msg = f"not feasible: needs {res.required_vram_gb:.2f} GB, node has {offer.total_vram_gb:.2f} GB"

    if res.feasible:
        self_cost_day_str = f"{fmt_money(res.self_cost_day, 2)} / day"
        self_cost_month_str = f"{fmt_money(res.self_cost_month, 2)} / month"
        self_cost_1m_str = f"{fmt_money(res.self_cost_per_1m, 4)} / 1M"
        if res.cheaper == "parity":
            savings_str = f"$0.00 / day ($0.00 / month) -> {cheaper_text}"
        else:
            savings_str = f"{fmt_money(res.savings_day, 2)} / day ({fmt_money(res.savings_day * 30.0, 2)} / month) -> {cheaper_text}"
        nodes_str = f"{res.nodes} node(s) ({res.nodes * offer.num_gpus} GPUs total)"
        energy_str = f"{res.energy_kwh_day:.2f} kWh / day ({res.energy_kwh_day * 30.0:.2f} kWh / month)"
        co2_str = f"{res.co2_kg_day:.2f} kg CO2e / day ({res.co2_kg_day * 30.0:.2f} kg CO2e / month)"
    else:
        self_cost_day_str = infeasible_msg
        self_cost_month_str = infeasible_msg
        self_cost_1m_str = infeasible_msg
        savings_str = f"N/A ({infeasible_msg}) -> {cheaper_text}"
        nodes_str = f"0 node(s) ({infeasible_msg})"
        energy_str = f"0.00 kWh / day ({infeasible_msg})"
        co2_str = f"0.00 kg CO2e / day ({infeasible_msg})"

    output = f"""
================================================================================
TOKENWATT INFERENCE ARCHITECTURE EVALUATION
================================================================================
Target Model:      {model.id} ({params_b:.1f}B params)
Workload:          {round(workload.tokens_in_per_day):,} prompt / {round(workload.tokens_out_per_day):,} completion ({round(res.t_total):,} total tok/day)
Computational Load:{round(res.t_eq):,} output-equivalent tokens/day (w_in = {assumptions.w_in:.2f})
Serving Config:    {precision.upper()} Precision | {assumptions.utilization * 100:.1f}% Target Utilization | PUE {assumptions.pue:.2f}
Candidate Node:    {offer.num_gpus}x {offer.gpu_name} ({offer.total_vram_gb:.0f} GB total VRAM, ${offer.dph_total:.2f}/hr on Vast.ai)
Selection Rule:    {selection_rule}
================================================================================

1. FINANCIAL COST BREAKDOWN
--------------------------------------------------------------------------------
Metric                         OpenRouter API            Self-Hosted (Vast.ai)
--------------------------------------------------------------------------------
Daily Cost                     {fmt_money(res.api_cost_day, 2)} / day             {self_cost_day_str}
Monthly Cost (30-day)          {fmt_money(res.api_cost_month, 2)} / month           {self_cost_month_str}
Unit Cost ($/1M tokens)        {fmt_money(res.api_cost_per_1m, 4)} / 1M              {self_cost_1m_str}
Net Savings with Self-Host:    {savings_str}

2. HARDWARE SIZING & CAPACITY
--------------------------------------------------------------------------------
Required VRAM ({precision.upper()} + {round((assumptions.vram_headroom - 1.0) * 100)}%):    {res.required_vram_gb:.2f} GB
Candidate Node VRAM:           {offer.total_vram_gb:.2f} GB ({headroom_text})
Throughput:                    {tps_label}
{throughput_section}
Node Capacity @ {round(assumptions.utilization * 100)}% Util:      {round(res.node_capacity_day):,} eq-tokens/day
Discrete Nodes Required:       {nodes_str}

3. SUSTAINABILITY & EMISSIONS (Informational)
--------------------------------------------------------------------------------
Daily Electricity Draw:        {energy_str}
Daily Carbon Emissions:        {co2_str}
*Note: Vast.ai rental rates include power; electricity is not added to rental cost.
================================================================================
"""
    console.print(output.strip())

    # Show alternative offers table if requested
    if args.show_offers > 0:
        if alternatives:
            alt_table = Table(title=f"Top {min(args.show_offers, len(alternatives))} Alternative Feasible Offers")
            alt_table.add_column("Offer ID", justify="right", style="cyan")
            alt_table.add_column("GPU", style="white")
            alt_table.add_column("GPUs", justify="right", style="magenta")
            alt_table.add_column("Total VRAM", justify="right", style="green")
            alt_table.add_column("Rate ($/hr)", justify="right", style="yellow")
            alt_table.add_column("Reliability", justify="right", style="blue")
            alt_table.add_column("Location", style="white")

            for alt in alternatives[: args.show_offers]:
                rel_str = f"{alt.reliability:.4f}" if alt.reliability is not None else "N/A"
                alt_table.add_row(
                    str(alt.id),
                    alt.gpu_name,
                    str(alt.num_gpus),
                    f"{alt.total_vram_gb:.1f} GB",
                    f"${alt.dph_total:.4f}/hr",
                    rel_str,
                    alt.geolocation or "Unknown",
                )
            console.print(alt_table)
        else:
            console.print("[dim]No alternative feasible offers found in catalog.[/dim]")

    return 0


def cmd_breakeven(args: argparse.Namespace) -> int:
    """Analyze break-even volume step function matching SPEC 6.4."""
    conn = init_db(args.db)

    # 1. Retrieve model
    model = get_model(conn, args.model)
    if not model:
        console.print(f"[bold red]Error: Model '{args.model}' not found in catalog.[/bold red]")
        return 1

    if model.params_b is None:
        console.print(f"[bold red]Error: Model '{model.id}' has unknown parameter count. Cannot size hardware.[/bold red]")
        return 1

    params_b = float(model.params_b)

    # 2. Offer selection
    gpu_name = args.gpu or "A100 SXM4"
    num_gpus = args.gpus
    precision = (args.precision or "int8").strip().lower()
    from tokenwatt.engine.sizing import required_vram_gb
    req_vram = required_vram_gb(params_b, precision, headroom=1.20)

    res_offers = find_feasible_offers(
        conn,
        min_vram_gb=req_vram,
        gpu_name=gpu_name,
        num_gpus=num_gpus,
        min_reliability=0.95,
        params_b=params_b,
        precision=precision,
        model_id=model.id,
    )
    offer = res_offers.best
    is_feasible_hardware = offer.total_vram_gb >= req_vram

    # 3. Determine throughput & provenance
    if args.tps is not None:
        tps = args.tps
        tps_prov_badge = f"{tps:.1f} output tokens/sec (user assumption)"
    else:
        bm = lookup_benchmark(
            conn,
            gpu_name=offer.gpu_name,
            params_b=params_b,
            num_gpus=offer.num_gpus,
            precision=precision,
            model_id=model.id,
        )
        if bm is not None:
            tps = bm.tokens_per_second
            if bm.label == "verified":
                tps_prov_badge = f"{tps:.1f} output tokens/sec [VERIFIED: {bm.source_label}]"
            elif bm.label == "proxy":
                diff_str = f"differs: {', '.join(bm.differences)}" if bm.differences else "proxy"
                tps_prov_badge = f"{tps:.1f} output tokens/sec [PROXY: {bm.source_label} ({diff_str})]"
            else:
                tps_prov_badge = f"{tps:.1f} output tokens/sec ({bm.label})"
        else:
            console.print(
                f"[bold red]Error: No verified benchmark exists for model ({params_b:.1f}B) on {offer.num_gpus}x {offer.gpu_name}.[/bold red]\n"
                "[yellow]Please specify throughput via --tps <tokens/s>.[/yellow]"
            )
            return 1

    assumptions = Assumptions(utilization=args.utilization)

    # 4. Calculate step function table
    r_in = args.prompt_ratio
    r_out = 1.0 - r_in
    alpha_mix = r_out + (assumptions.w_in * r_in)
    p_eff = (r_in * model.price_prompt) + (r_out * model.price_completion)
    rental_day_1node = 1 * offer.dph_total * 24.0
    cap_day_1node = tps * 86400.0 * assumptions.utilization

    is_free_api = (p_eff == 0.0)
    if is_free_api:
        be_vol_1node = float("inf")
        be_feasible = False
        be_vol_str = "no finite break-even (API is free)"
        be_feasible_str = "False (no finite break-even: commercial API is free)"
    elif not is_feasible_hardware:
        be_vol_1node = float("inf")
        be_feasible = False
        be_vol_str = f"N/A (hardware infeasible: needs {req_vram:.2f} GB, node has {offer.total_vram_gb:.2f} GB)"
        be_feasible_str = f"False (infeasible VRAM: needs {req_vram:.2f} GB, node has {offer.total_vram_gb:.2f} GB)"
    else:
        be_vol_1node = rental_day_1node / p_eff
        be_feasible = (alpha_mix * be_vol_1node) <= cap_day_1node
        be_vol_str = f"{round(be_vol_1node):,} tokens/day"
        be_feasible_str = f"{be_feasible} (Load at break-even = {round(alpha_mix * be_vol_1node):,} eq-tok <= {cap_day_1node / 1e6:.2f}M cap)"

    volumes = [
        10_000_000,
        25_000_000,
        50_000_000,
        75_000_000,
        100_000_000,
        150_000_000,
        200_000_000,
        250_000_000,
    ]
    if math.isfinite(be_vol_1node) and be_vol_1node > 0:
        volumes.append(be_vol_1node)
    volumes = sorted(list(set(volumes)))

    rows = volume_table(
        api=model,
        offer=offer,
        tokens_per_second=tps,
        input_share=r_in,
        volumes=volumes,
        a=assumptions,
    )

    console.print(f"""
================================================================================
BREAK-EVEN VOLUME ANALYSIS: {model.id}
================================================================================
Workload Mix:           {round(r_in * 100)}% prompt / {round(r_out * 100)}% completion (alpha_mix = {alpha_mix:.4f} eq-tok/tok)
Effective API Price:    ${p_eff:.10f} / token (${p_eff * 1e6:.4f} / 1M)
1-Node 24h Rental:      ${rental_day_1node:.2f} / day ({offer.num_gpus}x {offer.gpu_name} @ ${offer.dph_total:.2f}/hr)
Throughput Provenance:  {tps_prov_badge}
1-Node Capacity:        {round(cap_day_1node):,} eq-tokens/day @ {round(assumptions.utilization * 100)}% utilization ({tps:.1f} tok/s)

1-Node Financial Break-Even:    {be_vol_str}
Physical Feasibility on 1 Node:  {be_feasible_str}

STEP-FUNCTION VOLUME COMPARISON:
Volume (tokens/day)   API Cost/day   T_eq/day        Nodes Needed   Self-Host Cost/day   Optimal Choice
--------------------------------------------------------------------------------------------------------""".strip())

    for r in rows:
        vol_str = f"{round(r['volume']):<21,}"
        api_str = f"${r['api_cost_day']:<13.2f}"
        teq_str = f"{round(r['t_eq']):<15,}"
        if not is_feasible_hardware:
            node_str = f"{0:<14}"
            self_str = f"{'N/A (infeasible)':<19}"
            choice_str = "API (hardware infeasible)"
        else:
            node_str = f"{r['nodes']:<14}"
            self_str = f"${r['self_cost_day']:<19.2f}"
            choice_str = r["optimal_choice"]
        console.print(f"{vol_str} {api_str} {teq_str} {node_str} {self_str} {choice_str}")

    console.print("================================================================================")
    return 0



def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point for tokenwatt command."""
    if argv is None:
        argv = sys.argv[1:]

    parser = argparse.ArgumentParser(
        prog="tokenwatt",
        description="TokenWatt: LLM Capacity Planning, FinOps, and Sustainability Analysis Tool",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # 1. sync
    p_sync = subparsers.add_parser("sync", help="Sync models and GPU offers into database")
    p_sync.add_argument("--source", choices=["all", "openrouter", "vastai"], default="all", help="Data source to sync ('all', 'openrouter', 'vastai')")
    p_sync.add_argument("--offline", action="store_true", help="Load cached JSON samples instead of network")
    p_sync.add_argument("--db", default="tokenwatt.db", help="Path to SQLite database")
    p_sync.add_argument("--ref-dir", default="data/reference", help="Reference CSV directory")
    p_sync.add_argument("--samples-dir", default="data/samples", help="Samples JSON directory")

    # 2. models
    p_models = subparsers.add_parser("models", help="List or search models in catalog")
    p_models.add_argument("--search", default=None, help="Filter models by name or id substring")
    p_models.add_argument("--limit", type=int, default=50, help="Max records to display")
    p_models.add_argument("--db", default="tokenwatt.db", help="Path to SQLite database")

    # 3. compare
    p_compare = subparsers.add_parser("compare", help="Compare API vs. self-hosting economics")
    p_compare.add_argument("--model", required=True, help="Canonical model identifier")
    p_compare.add_argument("--tokens-in", type=parse_token_count, required=True, help="Daily prompt tokens")
    p_compare.add_argument("--tokens-out", type=parse_token_count, required=True, help="Daily completion tokens")
    p_compare.add_argument("--gpu", default=None, help="Target GPU model (e.g. 'A100 SXM4', 'RTX 4090')")
    p_compare.add_argument("--gpus", type=valid_positive_int, default=None, help="GPU count in node bundle")
    p_compare.add_argument("--precision", default=None, help="Quantization precision (fp16, int8, int4)")
    p_compare.add_argument("--utilization", type=valid_utilization, default=0.50, help="Target cluster utilization [0.05, 1.0]")
    p_compare.add_argument("--tps", type=valid_positive_float, default=None, help="Serving throughput in tokens/second")
    p_compare.add_argument("--pue", type=valid_pue, default=1.25, help="Facility PUE overhead multiplier")
    p_compare.add_argument("--w-in", type=valid_nonnegative_float, default=0.10, help="Relative prompt token compute weight")
    p_compare.add_argument("--show-offers", type=int, default=0, help="Show top N cheapest feasible alternative GPU offers")
    p_compare.add_argument("--db", default="tokenwatt.db", help="Path to SQLite database")

    # 4. breakeven
    p_be = subparsers.add_parser("breakeven", help="Analyze break-even volume step function")
    p_be.add_argument("--model", default="meta-llama/llama-3.1-70b-instruct", help="Canonical model identifier")
    p_be.add_argument("--gpu", default="A100 SXM4", help="Target GPU model")
    p_be.add_argument("--gpus", type=valid_positive_int, default=2, help="GPU count per node")
    p_be.add_argument("--prompt-ratio", type=valid_prompt_ratio, default=0.80, help="Prompt token ratio [0, 1]")
    p_be.add_argument("--tps", type=valid_positive_float, default=None, help="Serving generation throughput in tokens/s")
    p_be.add_argument("--utilization", type=valid_utilization, default=0.50, help="Target utilization [0.05, 1.0]")
    p_be.add_argument("--precision", default="int8", help="Quantization precision")
    p_be.add_argument("--db", default="tokenwatt.db", help="Path to SQLite database")

    # 5. AI subcommands (assist, eval-ai)
    from tokenwatt.cli_ai import dispatch_ai_command, register_ai_subcommands
    register_ai_subcommands(subparsers)

    args = parser.parse_args(argv)

    ai_ret = dispatch_ai_command(args)
    if ai_ret is not None:
        return ai_ret

    if args.command == "sync":
        return cmd_sync(args)
    elif args.command == "models":
        return cmd_models(args)
    elif args.command == "compare":
        return cmd_compare(args)
    elif args.command == "breakeven":
        return cmd_breakeven(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
