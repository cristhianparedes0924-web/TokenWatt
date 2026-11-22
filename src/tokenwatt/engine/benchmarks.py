"""TokenWatt serving throughput benchmark lookup engine.

Provides lookup functionality matching hardware and models to verified
or proxy throughput measurements with auditable provenance and difference tracking.
"""

from __future__ import annotations
from dataclasses import dataclass, field
import math
import re
import sqlite3
from typing import Any


@dataclass
class BenchmarkMatch:
    """Benchmark throughput match result with auditable provenance.

    Attributes:
        tokens_per_second: Serving generation throughput in tokens/second.
        label: Match classification ('verified', 'proxy', or 'user assumption').
        differences: List of dimensional differences between target workload and benchmark
            (e.g. ['model: Llama 2 vs Llama 3.1', 'precision: FP8 vs INT8']).
        metric_scope: Scope of the quoted measurement (e.g. 'Aggregate output tokens/s').
        source_label: Human-readable short citation for layout stability.
        source_url: Canonical web citation or repository URL.
        quote: Direct quote from primary research literature or benchmark log.
        batch_note: Concurrency and batching conditions.
        model_family: Primary model family from benchmark row.
        params_b: Parameter count from benchmark row in billions.
        gpu_name: Physical GPU name from benchmark row.
        num_gpus: GPU count evaluated for target workload.
        precision: Quantization precision string from benchmark row.
        is_conservative_lower_bound: True if single-stream batch=1 measurement.
        source_gpu_name: Physical GPU name in reference benchmark row.
        source_num_gpus: GPU count in reference benchmark row.
        target_num_gpus: GPU count requested for target workload.
    """

    tokens_per_second: float
    label: str  # "verified" | "proxy" | "user assumption"
    differences: list[str]
    metric_scope: str
    source_label: str
    source_url: str
    quote: str
    batch_note: str = ""
    model_family: str = ""
    params_b: float = 0.0
    gpu_name: str = ""
    num_gpus: int = 1
    precision: str = ""
    is_conservative_lower_bound: bool = False
    source_gpu_name: str = ""
    source_num_gpus: int = 1
    target_num_gpus: int = 1

    @property
    def match_type(self) -> str:
        """Alias for label to support legacy storage callers."""
        return self.label

    @property
    def note(self) -> str:
        """Summary explanation of differences for legacy callers."""
        if self.differences:
            return f"proxy (differs: {', '.join(self.differences)})"
        return "exact verified benchmark"


def extract_model_family(model_id: str | None) -> str:
    """Extract canonical model family and version from model identifier slug.

    Uses explicit word/boundary patterns to ensure versions like '3.10'
    do not erroneously prefix-match '3.1'.

    Examples:
        'meta-llama/llama-3.1-70b-instruct' -> 'Llama 3.1'
        'meta-llama/llama-3.10-70b'         -> 'Llama 3.10'
        'meta-llama/llama-3.3-70b-instruct' -> 'Llama 3.3'
        'meta-llama/llama-2-70b-chat'       -> 'Llama 2'
        'facebook/opt-30b'                  -> 'OPT'
    """
    if not model_id:
        return "Unknown"
    slug = model_id.lower().replace("_", "-").replace("/", " ")

    m_llama = re.search(r"\bllama[-\s]*(\d+(?:\.\d+)?)\b", slug)
    if m_llama:
        ver = m_llama.group(1)
        return f"Llama {ver}"
    if "llama" in slug:
        return "Llama"
    if "opt" in slug:
        return "OPT"
    if "mistral" in slug:
        return "Mistral"
    m_qwen = re.search(r"\bqwen[-\s]*(\d+(?:\.\d+)?)\b", slug)
    if m_qwen:
        return f"Qwen {m_qwen.group(1)}"
    if "qwen" in slug:
        return "Qwen"
    return model_id.split("/")[-1].split("-")[0].capitalize()


def is_same_family(bench_family: str, target_family: str) -> bool:
    """Check if benchmark model family matches target model family exactly."""
    return bench_family.strip().lower() == target_family.strip().lower()


def is_same_precision(bench_prec: str, target_prec: str) -> bool:
    """Check if benchmark precision matches target precision.
    
    Preserves strict distinction between BF16 and FP16 (BF16 != FP16).
    """
    bp = bench_prec.strip().lower()
    tp = target_prec.strip().lower()
    if bp == tp:
        return True
    if "fp8" in tp and "fp8" in bp:
        return True
    if "bf16" in tp:
        return "bf16" in bp  # BF16 != FP16
    if "fp16" in tp:
        return "fp16" in bp and "bf16" not in bp  # FP16 != BF16
    if "int8" in tp and "int8" in bp:
        return True
    if "int4" in tp and "int4" in bp:
        return True
    return False


def are_compatible_gpus(r_gpu: str, target_gpu: str) -> bool:
    """Check if two GPU models belong to the same hardware architecture family for proxy benchmarking."""
    rg = r_gpu.strip().lower()
    tg = target_gpu.strip().lower()
    if rg == tg:
        return True
    if tg in rg or rg in tg:
        return True
    # Architecture families
    hopper = {"h100", "h100 sxm", "h100 nvl", "h200", "dgx h200", "dgx h100"}
    ampere = {"a100", "a100 sxm4", "a100 pcie", "rtx 3090", "a10g", "a30"}
    ada = {"rtx 4090", "rtx 4090d", "l4", "l40", "l40s"}
    for fam in (hopper, ampere, ada):
        if any(g in rg for g in fam) and any(g in tg for g in fam):
            return True
    return False


def make_source_label(r: dict | sqlite3.Row) -> str:
    """Format short, clean human-readable source label for CLI and UI layout stability."""
    batch_note = str(r["batch_concurrency_note"] or "")
    source_file = str(r["source_file"] or "")
    source_url = str(r["source_url"] or "")
    gpu_name = str(r["gpu_name"] or "")
    num_gpus = r["num_gpus"]

    if "mlperf" in source_file.lower() or "mlperf" in batch_note.lower():
        return f"MLPerf Inference v4.0 (NVIDIA, {num_gpus}x {gpu_name})"
    elif "nvidia" in source_file.lower() or "nvidia" in source_url.lower():
        return f"NVIDIA Technical Blog ({num_gpus}x {gpu_name})"
    elif "arxiv" in source_file.lower() or "arxiv" in source_url.lower():
        return f"arXiv:2410.04466 Survey ({num_gpus}x {gpu_name})"
    elif source_file:
        return f"{source_file} ({num_gpus}x {gpu_name})"
    return f"Reference Benchmark ({num_gpus}x {gpu_name})"


def lookup(
    conn: sqlite3.Connection,
    arg1: Any = None,
    arg2: Any = None,
    arg3: Any = None,
    arg4: Any = None,
    arg5: Any = None,
    *,
    gpu_name: str | None = None,
    params_b: float | None = None,
    num_gpus: int | None = None,
    precision: str | None = None,
    model_id: str | None = None,
    model_family: str | None = None,
    **kwargs: Any,
) -> BenchmarkMatch | None:
    """Look up serving throughput benchmark with auditable provenance and difference tracking.

    Supports flexible positional and keyword invocations from CLI, UI, and test suites:
        lookup(conn, gpu_name, params_b, num_gpus, precision, model_id)
        lookup(conn, model_id, params_b, gpu_name, num_gpus, precision)
        lookup(conn, gpu_name="...", params_b=..., num_gpus=..., precision="...", model_id="...")

    Classification Rules:
        - "verified": Exact match on model family/version, parameter size (within 0.1B),
          quantization precision, GPU model name, and GPU count.
        - "proxy": Closest match within +/- 15% parameters on compatible hardware.
          The `differences` attribute explicitly details each dimension of divergence.
        - None: No published benchmark available in catalog for the requested configuration.

    Args:
        conn: SQLite database connection.
        arg1, arg2, arg3, arg4, arg5: Optional positional arguments for compatibility.
        gpu_name: Target GPU hardware model name.
        params_b: Target model uncompressed parameter count in billions.
        num_gpus: Target GPU count in server node bundle.
        precision: Quantization precision string (e.g. 'int8', 'fp16', 'fp8').
        model_id: Target canonical model slug (e.g. 'meta-llama/llama-3.1-70b-instruct').
        model_family: Optional explicit model family name override.

    Returns:
        BenchmarkMatch dataclass or None if no benchmark is found.
    """
    # 1. Resolve flexible positional arguments
    if arg1 is not None:
        if isinstance(arg1, str) and ("/" in arg1 or "llama" in arg1.lower() or "opt" in arg1.lower() or "mistral" in arg1.lower()):
            if model_id is None:
                model_id = arg1
            if params_b is None and isinstance(arg2, (int, float)):
                params_b = float(arg2)
            if gpu_name is None and isinstance(arg3, str):
                gpu_name = arg3
            if num_gpus is None and isinstance(arg4, int):
                num_gpus = arg4
            if precision is None and isinstance(arg5, str):
                precision = arg5
        else:
            if gpu_name is None and isinstance(arg1, str):
                gpu_name = arg1
            if params_b is None and isinstance(arg2, (int, float)):
                params_b = float(arg2)
            if num_gpus is None and isinstance(arg3, int):
                num_gpus = arg3
            if precision is None and isinstance(arg4, str):
                precision = arg4
            if model_id is None and isinstance(arg5, str):
                model_id = arg5

    target_gpu = (gpu_name or kwargs.get("gpu") or "").strip()
    target_num = num_gpus or kwargs.get("n_gpus") or 1
    target_params = params_b
    target_prec = (precision or "").strip()
    if not target_prec and target_params is not None:
        target_prec = "int8" if target_params >= 30.0 else "fp16"
    target_family = model_family or (extract_model_family(model_id) if model_id else None)

    # 2. Query benchmark catalog
    query = "SELECT * FROM throughput_benchmarks WHERE tokens_per_second IS NOT NULL"
    rows = conn.execute(query).fetchall()
    if not rows:
        return None

    candidates: list[tuple[float, BenchmarkMatch]] = []

    for r in rows:
        # Validate rates: must be positive and finite
        try:
            base_tps = float(r["tokens_per_second"])
            if not math.isfinite(base_tps) or base_tps <= 0:
                continue
        except (ValueError, TypeError):
            continue

        r_gpu = (r["gpu_name"] or "").strip()
        # Hardware matching
        if target_gpu:
            if not are_compatible_gpus(r_gpu, target_gpu):
                continue

        r_params = float(r["params_b"]) if r["params_b"] is not None else None
        # Parameter class matching (+/- 15%)
        if target_params is not None and r_params is not None:
            if not (0.85 * target_params <= r_params <= 1.15 * target_params):
                continue

        r_num = int(r["num_gpus"]) if r["num_gpus"] is not None else 1
        scope_str = str(r["metric_scope"] or "").strip()
        source_url = str(r["source_url"] or "").strip()
        source_file = str(r["source_file"] or "").strip()
        r_family = str(r["model_family"] or "").strip()
        r_prec = str(r["precision"] or "").strip()

        is_per_gpu = "per gpu" in scope_str.lower() or "per-gpu" in scope_str.lower()
        is_aggregate = "aggregate" in scope_str.lower()

        # Multi-GPU scaling validation:
        # No linear GPU-count scaling unless the row is explicitly a per-GPU aggregate benchmark!
        if r_num != target_num:
            if not (is_per_gpu and is_aggregate) or r_num <= 0:
                continue

        # 3. Track differences & check evidence completeness on BOTH sides
        diffs: list[str] = []

        # Target completeness check
        if not target_family or target_family == "Unknown":
            diffs.append("model identity: unverified / unspecified")
        if target_params is None or target_params <= 0:
            diffs.append("parameters: unverified / unspecified")
        if not target_prec:
            diffs.append("precision: unverified / unspecified")
        if not target_gpu:
            diffs.append("GPU: unverified / unspecified")

        # Reference benchmark row completeness check (REVIEW-2 Finding 1)
        if not r_family:
            diffs.append("benchmark model family: unspecified / missing")
        if r_params is None or r_params <= 0:
            diffs.append("benchmark parameter count: unspecified / missing")
        if not r_prec:
            diffs.append("benchmark precision: unspecified / missing")
        if not r_gpu:
            diffs.append("benchmark GPU: unspecified / missing")
        if not scope_str:
            diffs.append("benchmark metric scope: unspecified / missing")
        if not source_url and not source_file:
            diffs.append("benchmark source citation: unspecified / missing")

        # Dimensional comparison when values are present on both sides
        if target_family and r_family and target_family != "Unknown":
            if not is_same_family(r_family, target_family):
                diffs.append(f"model: {r_family} vs {target_family}")

        if target_prec and r_prec:
            if not is_same_precision(r_prec, target_prec):
                diffs.append(f"precision: {r_prec} vs {target_prec.upper()}")

        # Exact parameter identity (REVIEW-2 Finding 1: 70.05B vs 70.0B must not verify)
        if target_params is not None and r_params is not None:
            if abs(r_params - target_params) > 1e-4:
                diffs.append(f"parameters: {r_params:g}B vs {target_params:g}B")

        if target_gpu and r_gpu and r_gpu.lower() != target_gpu.lower():
            diffs.append(f"GPU: {r_gpu} vs {target_gpu}")

        # 4. Throughput calculation
        if is_per_gpu and is_aggregate and target_num != r_num:
            scaled_tps = base_tps * (target_num / r_num)
            scaled_scope = f"{scope_str} (scaled to {target_num} GPUs)"
            diffs.append(f"GPU count: {r_num} vs {target_num} (scaled linearly)")
        else:
            scaled_tps = base_tps
            scaled_scope = scope_str

        # "verified" requires complete evidence on BOTH sides, exact hardware count, and 0 differences
        is_row_complete = bool(
            r_family
            and r_params
            and r_params > 0
            and r_prec
            and r_gpu
            and scope_str
            and (source_url or source_file)
        )
        is_target_complete = bool(
            target_family
            and target_family != "Unknown"
            and target_params
            and target_params > 0
            and target_prec
            and target_gpu
        )
        label = "verified" if (is_row_complete and is_target_complete and len(diffs) == 0 and r_num == target_num) else "proxy"

        is_bound = "batch size=1" in scope_str.lower() or "single-stream" in scope_str.lower()
        source_lbl = make_source_label(r)
        quote_text = str(r["quote"] or "")

        match_obj = BenchmarkMatch(
            tokens_per_second=scaled_tps,
            label=label,
            differences=diffs,
            metric_scope=scaled_scope,
            source_label=source_lbl,
            source_url=source_url,
            quote=quote_text,
            batch_note=str(r["batch_concurrency_note"] or ""),
            model_family=r_family,
            params_b=r_params or 0.0,
            gpu_name=r_gpu,
            num_gpus=target_num,
            precision=r_prec,
            is_conservative_lower_bound=is_bound,
            source_gpu_name=r_gpu,
            source_num_gpus=r_num,
            target_num_gpus=target_num,
        )

        # Score candidate for optimal ranking
        score = 0.0
        if label == "verified":
            score += 1000.0
        score -= len(diffs) * 100.0
        if target_gpu and r_gpu.lower() == target_gpu.lower():
            score += 50.0
        if "aggregate" in scope_str.lower():
            score += 25.0
        if target_prec and is_same_precision(r_prec, target_prec):
            score += 15.0
        if r_num == target_num:
            score += 10.0
        if target_params is not None and r_params is not None:
            score -= abs(r_params - target_params)
        if "speculative" not in scope_str.lower():
            score += 5.0

        candidates.append((score, match_obj))

    if not candidates:
        return None

    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1]
