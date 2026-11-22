"""CLI subcommands for AI Workload Assistant and Evaluation harness."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from tokenwatt import storage
from tokenwatt.ai.evaluate import run_evaluation
from tokenwatt.ai.extractor import extract_workload
from tokenwatt.ai.memo import generate_memo
from tokenwatt.ai.providers import get_provider
from tokenwatt.cli import cmd_compare


def register_ai_subcommands(subparsers: argparse._SubParsersAction) -> None:
    """Register 'assist' and 'eval-ai' subcommands with the main CLI parser."""
    # 1. assist
    p_assist = subparsers.add_parser(
        "assist",
        help="Turn plain-English workload description into structured evaluation and executive memo",
    )
    p_assist.add_argument("prompt", help="Natural language description of AI workload")
    p_assist.add_argument(
        "--provider",
        choices=["rules", "local-llm", "gemini", "openai"],
        default=None,
        help="Extraction provider (defaults to local-llm if running, else rules)",
    )
    p_assist.add_argument("--gpu", default=None, help="Target GPU model (e.g. 'A100 SXM4', 'RTX 4090')")
    p_assist.add_argument("--gpus", type=int, default=None, help="GPU count in node bundle")
    p_assist.add_argument("--tps", type=float, default=None, help="Assumed cluster throughput (tokens/s) if no benchmark exists")
    p_assist.add_argument("--pue", type=float, default=1.25, help="Facility PUE factor (default 1.25)")
    p_assist.add_argument("--w-in", type=float, default=0.10, help="Prompt computational weight (default 0.10)")
    p_assist.add_argument("--db", default="tokenwatt.db", help="Path to SQLite database")

    # 2. eval-ai
    p_eval = subparsers.add_parser(
        "eval-ai",
        help="Run benchmark evaluation over docs/eval/workloads.json",
    )
    p_eval.add_argument(
        "--provider",
        choices=["rules", "local-llm", "gemini", "openai"],
        default="rules",
        help="Provider to evaluate",
    )
    p_eval.add_argument(
        "--dataset",
        default="docs/eval/workloads.json",
        help="Path to evaluation dataset JSON",
    )
    p_eval.add_argument(
        "--output-dir",
        default="docs/eval",
        help="Directory to save evaluation markdown report",
    )
    p_eval.add_argument(
        "--db",
        default="tokenwatt.db",
        help="Path to SQLite database for audit logging (default: tokenwatt.db)",
    )


def cmd_assist(args: argparse.Namespace) -> int:
    """Execute the AI sizing assistant subcommand."""
    console = Console()
    conn = storage.init_db(args.db)

    # 1. Extraction
    extracted = extract_workload(args.prompt, provider_name=args.provider, conn=conn)

    # Display Extracted Workload safely without crashing on null values (Finding 6)
    table = Table(title="AI Workload Sizing Assistant: Extracted Parameters", header_style="bold cyan")
    table.add_column("Parameter", style="bold")
    table.add_column("Extracted Value")
    table.add_column("Notes / Scope")

    model_display = extracted.model_id or "[italic yellow]None (missing)[/italic yellow]"
    table.add_row("Model Identifier", model_display, f"Extraction Method: {extracted.extraction_method}")

    # Show raw extracted quantities (Build Step 8)
    if extracted.raw_volume:
        vol = extracted.raw_volume
        if vol.get("kind") == "per_request":
            period_str = vol.get("period", "day")
            hours_str = f", {vol['active_hours_per_day']:g}h shift" if vol.get("active_hours_per_day") else ""
            days_str = f", {vol['active_days_per_week']:g}d/wk" if vol.get("active_days_per_week") else ""
            req_val = vol.get("requests")
            req_disp = (
                f"{req_val:g} req/{period_str}{hours_str}{days_str}"
                if req_val is not None
                else f"n/a req/{period_str}{hours_str}{days_str}"
            )
            p_req = vol.get("prompt_tokens_per_request")
            c_req = vol.get("completion_tokens_per_request")
            p_disp = f"{p_req:g} in-tok" if p_req is not None else "missing in-tok"
            c_disp = f"{c_req:g} out-tok" if c_req is not None else "missing out-tok"
            table.add_row(
                "Extracted Quantities",
                req_disp,
                f"{p_disp} / {c_disp}",
            )
        elif vol.get("kind") == "daily_totals":
            p_in_p = vol.get("prompt_period", "day")
            p_out_p = vol.get("completion_period", "day")
            p_raw = vol.get("prompt_tokens_raw")
            c_raw = vol.get("completion_tokens_raw")
            p_disp = f"{p_raw:,.0f} in ({p_in_p})" if p_raw is not None else f"missing in ({p_in_p})"
            c_disp = f"{c_raw:,.0f} out ({p_out_p})" if c_raw is not None else f"missing out ({p_out_p})"
            sched_parts = []
            if vol.get("active_hours_per_day"):
                sched_parts.append(f"{vol['active_hours_per_day']:g}h/day")
            if vol.get("active_days_per_week"):
                sched_parts.append(f"{vol['active_days_per_week']:g}d/wk")
            sched_note = f"Direct totals ({', '.join(sched_parts)})" if sched_parts else "Direct totals stated in text"
            table.add_row(
                "Extracted Quantities",
                f"{p_disp} / {c_disp}",
                sched_note,
            )

    table.add_row("Daily Prompt Tokens", f"{extracted.tokens_in_per_day:,.0f}", f"Tier: {extracted.tier or 'auto'}")
    table.add_row("Daily Completion Tokens", f"{extracted.tokens_out_per_day:,.0f}", f"Confidence: {extracted.confidence:.0%}")
    if extracted.audit_formula:
        table.add_row("Audit Computation", extracted.audit_formula, "Computed by Python (SPEC 7.1)")
    if extracted.utilization is not None:
        if getattr(extracted, "utilization_assumed", False):
            util_display = f"{extracted.utilization:.1%} (assumed 50%, not stated)"
            util_note = "Duty cycle (assumed 50%, not stated)"
        else:
            util_display = f"{extracted.utilization:.1%}"
            util_note = "Duty cycle assumption"
    else:
        util_display = "[italic yellow]None (out-of-range)[/italic yellow]"
        util_note = "Duty cycle assumption"
    table.add_row("Target Utilization", util_display, util_note)
    prec_display = (extracted.precision or "fp16").upper()
    table.add_row("Quantization Precision", prec_display, "VRAM weighting basis")
    if extracted.target_latency_s is not None:
        table.add_row("Target Latency SLA", f"{extracted.target_latency_s:.2f} s", "User SLA target")

    console.print()
    console.print(table)
    if extracted.notes and any(
        marker in extracted.notes.lower() for marker in ("missing", "unrecognized", "no model", "no token", "assumed")
    ):
        console.print(f"[yellow]Notes: {extracted.notes}[/yellow]")
    console.print()

    # Validation checks before invoking comparison (Finding 6)
    if extracted.model_id is None:
        console.print("[bold red]Error: No model identifier was detected in the input description.[/bold red]")
        console.print("[yellow]Correction required: Specify a supported open-weights model family (e.g. Llama 3.1 70B, Llama 3.1 8B, Mistral 7B).[/yellow]")
        return 1

    if extracted.utilization is None:
        console.print("[bold red]Error: Utilization is invalid or out-of-range (must be within [5%, 100%]).[/bold red]")
        console.print("[yellow]Correction required: Provide a target cluster utilization between 5% (0.05) and 100% (1.00).[/yellow]")
        return 1

    if extracted.tokens_in_per_day <= 0 and extracted.tokens_out_per_day <= 0:
        console.print("[bold red]Error: No daily token volume could be parsed from input description.[/bold red]")
        console.print("[yellow]Correction required: Specify daily, hourly, or monthly token volumes or request counts.[/yellow]")
        return 1

    # 2. Prepare compare arguments from extracted values
    compare_args = argparse.Namespace(
        model=extracted.model_id,
        tokens_in=extracted.tokens_in_per_day,
        tokens_out=extracted.tokens_out_per_day,
        gpu=args.gpu,
        gpus=args.gpus,
        precision=extracted.precision,
        utilization=extracted.utilization,
        tps=args.tps,
        pue=getattr(args, "pue", 1.25),
        w_in=getattr(args, "w_in", 0.10),
        show_offers=0,
        db=args.db,
    )

    # 3. Run comparison
    ret = cmd_compare(compare_args)

    # Stop immediately on comparison failure (Finding 2)
    if ret != 0:
        console.print("[bold red]Comparison could not be completed with verified benchmark evidence.[/bold red]")
        console.print("[yellow]Tip: Use --tps <tokens/s> to supply an assumed cluster serving throughput (e.g. --tps 580).[/yellow]")
        return ret

    # 4. Generate and display executive memo reusing the verified comparison inputs
    model_obj = storage.get_model(conn, extracted.model_id)
    if not model_obj or model_obj.params_b is None:
        return 0

    params_b = float(model_obj.params_b)
    from tokenwatt.engine.sizing import required_vram_gb

    headroom = 1.20
    req_vram = required_vram_gb(params_b, extracted.precision, headroom=headroom)
    res_offers = storage.find_feasible_offers(
        conn,
        min_vram_gb=req_vram,
        gpu_name=args.gpu,
        num_gpus=args.gpus,
        min_reliability=0.95,
        params_b=params_b,
        require_throughput=(args.tps is None and args.gpu is None),
        precision=extracted.precision,
        model_id=model_obj.id,
    )
    offer = res_offers.best
    if offer is None:
        return 0
    spec = storage.get_gpu_spec(conn, offer.gpu_name)
    tdp = spec.tdp_watts if spec else 400.0

    bm = storage.lookup_benchmark(conn, gpu_name=offer.gpu_name, params_b=params_b, num_gpus=offer.num_gpus, precision=extracted.precision)
    tps = args.tps if args.tps is not None else (bm.tokens_per_second if bm else None)
    if tps is None:
        return 0

    from tokenwatt.engine.cost import compare as engine_compare
    from tokenwatt.models import Assumptions, Workload

    comp_res = engine_compare(
        workload=Workload(tokens_in_per_day=extracted.tokens_in_per_day, tokens_out_per_day=extracted.tokens_out_per_day),
        api=model_obj,
        offer=offer,
        params_b=params_b,
        precision=extracted.precision,
        tokens_per_second=tps,
        tdp_watts=tdp,
        a=Assumptions(utilization=extracted.utilization, w_in=getattr(args, "w_in", 0.10), pue=getattr(args, "pue", 1.25)),
    )

    provider_obj = get_provider(args.provider)
    memo_text = generate_memo(comp_res, provider=provider_obj, model_name=extracted.model_id)

    console.print()
    console.print(Panel(memo_text, title="Generated Executive Infrastructure Memo", border_style="bold green"))
    console.print()

    return 0


def cmd_eval_ai(args: argparse.Namespace) -> int:
    """Execute the AI evaluation subcommand over benchmark workloads."""
    console = Console()
    console.print(f"[bold cyan]Running AI evaluation for provider '{args.provider}' on '{args.dataset}'...[/bold cyan]")

    conn = storage.init_db(getattr(args, "db", "tokenwatt.db"))
    try:
        accuracy, results, report_path = run_evaluation(
            dataset_path=args.dataset,
            provider=args.provider,
            output_dir=args.output_dir,
            conn=conn,
        )
    except ValueError as err:
        console.print(f"[bold red]Evaluation Aborted: {err}[/bold red]")
        return 1

    table = Table(title=f"Benchmark Evaluation: {args.provider.upper()} ({accuracy:.1f}% Accuracy)")
    table.add_column("Case ID", style="bold")
    table.add_column("Status")
    table.add_column("Model Match")
    table.add_column("In Error (%)")
    table.add_column("Out Error (%)")
    table.add_column("Util Error")
    table.add_column("Latency")
    table.add_column("Prec")
    table.add_column("Tier")

    for r in results:
        status_text = "[green]PASS[/green]" if r["passed"] else "[red]FAIL[/red]"
        m_text = "[green]Yes[/green]" if r["model_ok"] else "[red]No[/red]"
        lat_text = "[green]Yes[/green]" if r["lat_ok"] else "[red]No[/red]"
        prec_text = "[green]Yes[/green]" if r["prec_ok"] else "[red]No[/red]"
        tier_text = "[green]Yes[/green]" if r["tier_ok"] else "[red]No[/red]"
        table.add_row(
            r["id"],
            status_text,
            m_text,
            f"{r['in_err_pct']:.1f}%",
            f"{r['out_err_pct']:.1f}%",
            f"{r['u_err']:.2f}",
            lat_text,
            prec_text,
            tier_text,
        )

    console.print()
    console.print(table)
    console.print()
    console.print(f"[bold green]Evaluation report saved to: {report_path}[/bold green]")

    return 0 if accuracy >= 90.0 else 1


def dispatch_ai_command(args: argparse.Namespace) -> int | None:
    """Dispatch assist or eval-ai commands, or return None if not an AI command."""
    if args.command == "assist":
        return cmd_assist(args)
    if args.command == "eval-ai":
        return cmd_eval_ai(args)
    return None
