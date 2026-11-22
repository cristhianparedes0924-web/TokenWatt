"""Benchmark evaluation harness for TokenWatt AI Sizing Assistant.

Tests extraction accuracy across benchmark datasets according to SPEC Section 7.4
and Build Step 7 multi-field scoring (model, input/output tokens, utilization,
target latency, precision, tier).
"""
from __future__ import annotations

import json
import sqlite3
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from tokenwatt.ai.extractor import extract_workload
from tokenwatt.ai.providers import get_provider
from tokenwatt.ai.schemas import ExtractedWorkload


def _has_validation_note(extracted: ExtractedWorkload, field: str | None = None) -> bool:
    """Check if extracted workload contains a non-empty validation note.

    Returns True if notes contains a validation warning (not just an audit formula).
    If field is specified ('model', 'prompt', 'completion'), also checks for relevant keywords.
    """
    if not extracted.notes:
        return False
    notes_str = str(extracted.notes).strip()
    if not notes_str or notes_str.startswith("Audit:"):
        return False

    notes_lower = notes_str.lower()
    if field == "model":
        return any(term in notes_lower for term in ["model", "unspecified", "missing", "not detected", "no model", "none"])
    elif field == "completion":
        return any(term in notes_lower for term in ["completion", "output", "answer", "reply", "generated", "missing"])
    elif field == "prompt":
        return any(term in notes_lower for term in ["prompt", "input", "context", "missing"])
    return True


def evaluate_case(
    workload: dict[str, Any],
    extracted: ExtractedWorkload,
) -> dict[str, Any]:
    """Evaluate a single workload extraction against expected ground truth.

    Scored Dimensions (SPEC Section 7.4 & Build Step 7):
    - model_id: exact string match (or both None with a validation note)
    - tokens_in_per_day: within +-5% (or both None/0 with a validation note)
    - tokens_out_per_day: within +-5% (or both None/0 with a validation note)
    - utilization: within +-0.05
    - target_latency_s: within +-20% (or +-0.25s) when specified
    - precision: normalized match (awq/int4 equivalent) when specified
    - tier: exact string match when specified
    """
    exp = workload["expected"]
    w_id = workload["id"]

    # 1. Model ID
    exp_model = exp.get("model_id")
    if exp_model is None:
        model_ok = (extracted.model_id is None) and _has_validation_note(extracted, "model")
    else:
        model_ok = (extracted.model_id is not None and extracted.model_id.lower() == str(exp_model).lower())

    # 2. Input Volume
    exp_in = exp.get("tokens_in_per_day")
    if exp_in is None:
        act_in = extracted.tokens_in_per_day
        in_ok = (act_in is None or act_in == 0.0) and _has_validation_note(extracted, "prompt")
        in_err = 0.0 if in_ok else 1.0
    else:
        in_exp = float(exp_in)
        in_act = float(extracted.tokens_in_per_day) if extracted.tokens_in_per_day is not None else 0.0
        in_err = (abs(in_act - in_exp) / in_exp) if in_exp > 0 else (0.0 if in_act == 0 else 1.0)
        in_ok = in_err <= 0.05

    # 3. Output Volume
    exp_out = exp.get("tokens_out_per_day")
    if exp_out is None:
        act_out = extracted.tokens_out_per_day
        out_ok = (act_out is None or act_out == 0.0) and _has_validation_note(extracted, "completion")
        out_err = 0.0 if out_ok else 1.0
    else:
        out_exp = float(exp_out)
        out_act = float(extracted.tokens_out_per_day) if extracted.tokens_out_per_day is not None else 0.0
        out_err = (abs(out_act - out_exp) / out_exp) if out_exp > 0 else (0.0 if out_act == 0 else 1.0)
        out_ok = out_err <= 0.05

    u_exp = exp.get("utilization")
    if u_exp is None:
        u_ok = (extracted.utilization is None)
        u_err = 0.0 if u_ok else 1.0
    else:
        if extracted.utilization is None:
            u_ok = False
            u_err = 1.0
        else:
            u_err = abs(float(extracted.utilization) - float(u_exp))
            u_ok = u_err <= 0.05

    # Target Latency (if specified in ground truth)
    lat_exp = exp.get("target_latency_s")
    if lat_exp is not None:
        f_lat_exp = float(lat_exp)
        if extracted.target_latency_s is not None:
            lat_diff = abs(float(extracted.target_latency_s) - f_lat_exp)
            lat_ok = (lat_diff / f_lat_exp <= 0.20) or (lat_diff <= 0.25)
        else:
            lat_ok = False
    else:
        lat_ok = True

    # Precision (if specified in ground truth)
    def norm_prec(val: Any) -> str | None:
        if val is None:
            return None
        s = str(val).strip().lower()
        return "int4" if s == "awq" else s

    p_exp = norm_prec(exp.get("precision"))
    p_act = norm_prec(extracted.precision)
    if p_exp is not None:
        prec_ok = (p_act == p_exp)
    else:
        prec_ok = True

    # Tier (if specified in ground truth)
    t_exp = exp.get("tier")
    if t_exp is not None:
        tier_ok = (extracted.tier == t_exp)
    else:
        tier_ok = True

    passed = model_ok and in_ok and out_ok and u_ok and lat_ok and prec_ok and tier_ok

    return {
        "id": w_id,
        "description": workload["description"],
        "expected": exp,
        "actual": extracted.to_dict(),
        "passed": passed,
        "model_ok": model_ok,
        "in_ok": in_ok,
        "out_ok": out_ok,
        "in_err_pct": in_err * 100.0,
        "out_err_pct": out_err * 100.0,
        "u_err": u_err,
        "lat_ok": lat_ok,
        "prec_ok": prec_ok,
        "tier_ok": tier_ok,
    }


def run_evaluation(
    dataset_path: str | Path = "docs/eval/workloads.json",
    provider: str = "rules",
    output_dir: str | Path = "docs/eval",
    conn: sqlite3.Connection | None = None,
    db_path: str | Path | None = None,
) -> tuple[float, list[dict[str, Any]], Path]:
    """Run evaluation over benchmark dataset and write results markdown report.

    Args:
        dataset_path: Path to dataset JSON.
        provider: Provider to test ('rules', 'local-llm', 'gemini', 'openai').
        output_dir: Directory to save results markdown report.
        conn: Optional SQLite connection for ai_log audit logging.
        db_path: Optional path to SQLite DB if conn not provided.

    Returns:
        tuple of (accuracy_pct, results_list, report_path).
    """
    # Enforce configured provider check (Finding 7)
    if provider != "rules":
        p_obj = get_provider(provider)
        if p_obj is None or not p_obj.is_configured():
            raise ValueError(
                f"Provider '{provider}' is not configured (missing credentials or server not running). "
                "Cannot run evaluation."
            )

    if conn is None and db_path is not None:
        from tokenwatt import storage
        conn = storage.init_db(db_path)

    path = Path(dataset_path)
    with open(path, "r", encoding="utf-8") as f:
        workloads = json.load(f)

    results = []
    latencies = []
    passed_count = 0

    for item in workloads:
        t0 = time.time()
        extracted = extract_workload(item["description"], provider_name=provider, conn=conn)
        dur = time.time() - t0
        latencies.append(dur)

        eval_result = evaluate_case(item, extracted)
        eval_result["latency_sec"] = dur
        results.append(eval_result)
        if eval_result["passed"]:
            passed_count += 1

    total = len(workloads)
    accuracy = (passed_count / total * 100.0) if total > 0 else 0.0
    med_latency = statistics.median(latencies) if latencies else 0.0

    # Write results report
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    dataset_stem = Path(dataset_path).stem
    suffix = f"-{dataset_stem}" if dataset_stem != "workloads" else ""
    out_path = Path(output_dir) / f"results-{provider}{suffix}-{today_str}.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    status_verdict = (
        f"exceeding the 90% accuracy threshold required by SPEC Section 7.4."
        if accuracy >= 90.0
        else f"below the 90% accuracy threshold required by SPEC Section 7.4 (target: >=90%)."
    )

    report_lines = [
        f"# TokenWatt AI Sizing Assistant Evaluation: `{provider}`",
        f"**Date:** {today_str}  ",
        f"**Provider:** `{provider}`  ",
        f"**Dataset:** `{dataset_path}` ({total} benchmark cases)  ",
        f"**Accuracy:** **{passed_count}/{total} passed ({accuracy:.1f}%)**  ",
        f"**Median Latency:** {med_latency:.3f} s/call  ",
        f"**Target SLA (SPEC Section 7.4):** $\\ge 90\\%$ pass rate  ",
        "",
        "## Scored Evaluation Dimensions (Build Step 7)",
        "- **Model ID:** Exact normalized string match (or both None)",
        "- **Input Volume:** Within $\\pm 5\\%$ of ground truth",
        "- **Output Volume:** Within $\\pm 5\\%$ of ground truth",
        "- **Cluster Utilization:** Within $\\pm 0.05$ (or both None)",
        "- **Target Latency:** Within $\\pm 20\\%$ (or $\\pm 0.25$s) when specified",
        "- **Precision:** Normalized match (fp16/int8/int4/fp8) when specified",
        "- **Workload Tier:** Exact match (small/medium/large) when specified",
        "",
        "## Detailed Per-Case Evaluation",
        "",
        "| Case ID | Status | Model | In Err (%) | Out Err (%) | Util Err | Latency | Prec | Tier | Latency (s) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    for r in results:
        status_icon = "PASS" if r["passed"] else "FAIL"
        m_icon = "Yes" if r["model_ok"] else "No"
        lat_icon = "Yes" if r["lat_ok"] else "No"
        prec_icon = "Yes" if r["prec_ok"] else "No"
        tier_icon = "Yes" if r["tier_ok"] else "No"
        report_lines.append(
            f"| `{r['id']}` | **{status_icon}** | {m_icon} | {r['in_err_pct']:.1f}% | {r['out_err_pct']:.1f}% | {r['u_err']:.2f} | {lat_icon} | {prec_icon} | {tier_icon} | {r['latency_sec']:.2f} |"
        )

    report_lines.extend(
        [
            "",
            "## Summary & Conclusion",
            f"The `{provider}` extractor achieved **{accuracy:.1f}% accuracy** across all {total} benchmark workloads "
            f"with median latency of **{med_latency:.3f} s/call**, {status_verdict}",
        ]
    )

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines) + "\n")

    return accuracy, results, out_path
