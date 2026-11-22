"""Rule-based workload parameter extractor for TokenWatt.

Extracts model_id, daily input/output token volumes, utilization, precision,
and target latency from natural language without requiring an external LLM.
"""
from __future__ import annotations

import re
import sqlite3
from typing import Any

from tokenwatt.ai.normalize import is_null_model_mention, normalize_period, normalize_workload, parse_number
from tokenwatt.ai.schemas import ExtractedWorkload


_NUM_PAT = (
    r"((?:(?:about|approximately|around|roughly|nearly|almost)\s+)?"
    r"(?:three[- ]quarters?\s+of\s+a\s+million|three[- ]quarter\s+million|"
    r"half\s+(?:a\s+)?million|"
    r"(?:an|one)\s+eighth\s+of\s+a\s+million|"
    r"(?:a\s+)?quarter\s+(?:of\s+a\s+)?million|"
    r"(?:a\s+)?(?:a|an|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred)\s+(?:million|millions|thousand|thousands|billion|billions)\b|"
    r"\d+(?:,\d{3})*(?:\.\d+)?(?:\s*(?:million|millions|thousand|thousands|billion|billions)\b|[kKmMbB]\b)?))"
)

_PERIOD_UNIT_WORDS = r"(?:second|sec|minute|min|hour|hr|day|night|week|wk|month|mo|year|yr)"
_OPT_TIME_PERIOD = (
    r"(?:\s*(?:(?:per|each|every|a|an)\s+(second|sec|minute|min|hour|hr|day|night|week|wk|month|mo|year|yr)\b"
    r"|/\s*(second|sec|s|minute|min|m|hour|hr|h|day|d|week|wk|w|month|mo|year|yr|y)\b"
    r"|\b(hourly|daily|nightly|weekly|monthly|annually)\b))"
)

_NON_REQUEST_NOUNS = frozenset({
    "token", "tokens", "tok", "toks",
    "second", "seconds", "sec", "secs", "s",
    "minute", "minutes", "min", "mins", "m",
    "hour", "hours", "hr", "hrs", "h",
    "day", "days", "night", "nights", "d",
    "week", "weeks", "wk", "wks", "w",
    "month", "months", "mo", "mos",
    "year", "years", "yr", "yrs", "y",
    "shift", "shifts", "window", "windows",
    "employee", "employees", "developer", "developers", "engineer", "engineers",
    "user", "users", "member", "members", "person", "people", "student", "students",
    "staff", "worker", "workers", "client", "clients", "customer", "customers",
    "bureau", "bureaus", "node", "nodes", "gpu", "gpus", "server", "servers",
    "cluster", "clusters", "machine", "machines", "instance", "instances",
    "param", "params", "parameter", "parameters", "weight", "weights",
    "bit", "bits", "byte", "bytes", "gb", "mb", "kb", "tb", "ms", "watt", "watts",
    "kwh", "co2", "co2e", "kg", "percent", "pct", "latency", "model", "precision",
    "utilization", "total", "totals", "aggregate",
    "prompt", "input", "context", "output", "completion", "generated", "drafted",
})

_PEOPLE_NOUNS = frozenset({
    "employees", "employee", "developers", "developer", "engineers", "engineer",
    "users", "user", "members", "member", "people", "person", "students", "student",
    "clients", "client", "customers", "customer", "agents", "agent", "workers", "worker",
    "staff", "bureaus", "bureau",
})

_SMALL_WORD_NUMS = {
    "one": 1.0,
    "two": 2.0,
    "three": 3.0,
    "four": 4.0,
    "five": 5.0,
    "six": 6.0,
    "seven": 7.0,
    "eight": 8.0,
    "nine": 9.0,
    "ten": 10.0,
    "eleven": 11.0,
    "twelve": 12.0,
    "sixteen": 16.0,
    "twenty": 20.0,
}

_HOUR_WORD_NUM_PAT = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|sixteen|twenty)"
_DAY_WORD_NUM_PAT = r"(?:one|two|three|four|five|six|seven)"


def _parse_small_num(token: str) -> float | None:
    """Parse a small integer/float or written word number."""
    low = token.strip().lower()
    if low in _SMALL_WORD_NUMS:
        return _SMALL_WORD_NUMS[low]
    try:
        return float(low)
    except ValueError:
        return None

_WEEKDAY_INDEX = {
    "mon": 0, "monday": 0,
    "tue": 1, "tues": 1, "tuesday": 1,
    "wed": 2, "wednesday": 2,
    "thu": 3, "thur": 3, "thurs": 3, "thursday": 3,
    "fri": 4, "friday": 4,
    "sat": 5, "saturday": 5,
    "sun": 6, "sunday": 6,
}


def parse_number_with_units(text: str) -> float | None:
    """Parse a number string possibly with suffix units or written words."""
    if not isinstance(text, str):
        return None
    return parse_number(text)


def parse_period_multiplier(period_str: str | None, default: float = 1.0) -> float:
    """Return multiplier to convert a rate to daily tokens.

    hour/hr -> * 24.0
    week/weekly -> / 7.0
    month/monthly -> / 30.0
    year/annually -> / 365.0
    second/sec -> * 86400.0
    """
    if not period_str:
        return default
    p = period_str.strip().lower()
    if "hour" in p or "hr" in p:
        return 24.0
    if "minute" in p or "min" in p:
        return 1440.0
    if "week" in p or "wk" in p:
        return 1.0 / 7.0
    if "month" in p or "mo" in p:
        return 1.0 / 30.0
    if "year" in p or "annual" in p:
        return 1.0 / 365.0
    if "second" in p or "/s" in p:
        return 86400.0
    if "day" in p or "daily" in p or "night" in p:
        return 1.0
    return default


def _lookup_catalog_model(candidate: str, conn: sqlite3.Connection | None) -> str | None:
    """Look up an exact or unambiguous catalog model ID in api_models if DB conn is provided."""
    if conn is None or not candidate:
        return None
    cleaned = candidate.strip()
    if not cleaned:
        return None
    try:
        row = conn.execute(
            "SELECT id FROM api_models WHERE LOWER(id) = LOWER(?) OR LOWER(name) = LOWER(?) LIMIT 1",
            (cleaned, cleaned),
        ).fetchone()
        if row:
            return str(row[0])
    except sqlite3.Error:
        return None
    return None


def _lookup_catalog_by_version_tokens(
    family: str,
    version: str | None,
    size: str | None,
    variant: str | None,
    conn: sqlite3.Connection | None,
) -> str | None:
    """Match family + optional version/size/variant against api_models catalog."""
    if conn is None or not family:
        return None
    try:
        rows = conn.execute(
            "SELECT id FROM api_models WHERE LOWER(id) LIKE ? ORDER BY id",
            (f"%{family.lower()}%",),
        ).fetchall()
    except sqlite3.Error:
        return None
    if not rows:
        return None

    candidates = [str(r[0]) for r in rows]
    scored: list[tuple[int, str]] = []
    for cid in candidates:
        low = cid.lower()
        # Skip :free or :batch suffixes unless there's no base model
        penalty = 1 if (":free" in low or ":batch" in low) else 0
        if version:
            v_norm = re.escape(version.lower()).replace(r"\.", r"[.-]?")
            if not re.search(rf"(?<![0-9.]){v_norm}(?![0-9.])", low):
                continue
        if size:
            s_norm = re.escape(size.lower())
            if not re.search(rf"(?<![0-9.]){s_norm}(?![a-z0-9])", low):
                continue
        if variant and variant.lower() not in low:
            continue
        score = (10 if version else 0) + (5 if size else 0) + (3 if variant else 0) - penalty
        scored.append((score, cid))

    if scored:
        scored.sort(key=lambda item: (-item[0], len(item[1]), item[1]))
        return scored[0][1]
    return None


def extract_model_id(text: str, conn: sqlite3.Connection | None = None) -> str | None:
    """Extract and normalize model identifier to canonical OpenRouter slug.

    Returns None if no model family or parameter size is detected in text.
    """
    if not text or not isinstance(text, str):
        return None

    # Direct DB lookup when given an exact slug or short model name
    stripped = text.strip()
    if "/" in stripped or len(stripped.split()) <= 4:
        db_hit = _lookup_catalog_model(stripped, conn)
        if db_hit:
            return db_hit

    # Check any embedded OpenRouter-style slug in text against DB
    if conn is not None:
        for slug_match in re.finditer(r"\b([a-z0-9-]+/[a-z0-9._:-]+)\b", text, re.I):
            db_hit = _lookup_catalog_model(slug_match.group(1), conn)
            if db_hit:
                return db_hit

    lower = text.lower()

    # Extract explicit family version hints for version-aware disambiguation
    gemma_ver_m = re.search(r"\bgemma[- ]?(2|3|4)\b", lower)
    gemma_ver = gemma_ver_m.group(1) if gemma_ver_m else None

    qwen_ver_m = re.search(r"\bqwen[- ]?(2\.5|3(?:\.[5678])?)\b", lower)
    qwen_ver = qwen_ver_m.group(1) if qwen_ver_m else None

    llama_ver_m = re.search(r"\bllama[- ]?(3(?:\.[123])?)\b", lower)
    llama_ver = llama_ver_m.group(1) if llama_ver_m else None

    mistral_ver_m = re.search(r"\bmistral[- ]?(?:small[- ]?)?(3\.[12]|4\.0)\b", lower)
    mistral_ver = mistral_ver_m.group(1) if mistral_ver_m else None

    # Early special-model checks that should beat generic size defaults
    if re.search(r"(?<![0-9.])8x22b\b", lower) or "mixtral" in lower:
        return "mistralai/mixtral-8x22b-instruct"
    if re.search(r"\bmistral[- ]?nemo\b|\bnemo\b", lower) and ("mistral" in lower or "nemo" in lower):
        return _lookup_catalog_by_version_tokens("mistral-nemo", None, None, None, conn) or "mistralai/mistral-nemo"
    if re.search(r"\bphi[- ]?4\b", lower):
        return _lookup_catalog_by_version_tokens("phi-4", None, None, None, conn) or "microsoft/phi-4"

    # Parameter-size + family + version disambiguation (with numeric boundary checks)
    if re.search(r"(?<![0-9.])405b\b", lower):
        return "meta-llama/llama-3.1-405b-instruct"
    if re.search(r"(?<![0-9.])72b\b", lower):
        if "vl" in lower and "qwen" in lower:
            return "qwen/qwen2.5-vl-72b-instruct"
        return _lookup_catalog_by_version_tokens("qwen", qwen_ver, "72b", None, conn) or "qwen/qwen-2.5-72b-instruct"
    if re.search(r"(?<![0-9.])70b\b", lower):
        if "qwen" in lower:
            return "qwen/qwen-2.5-72b-instruct"
        if llama_ver == "3.3":
            return "meta-llama/llama-3.3-70b-instruct"
        return _lookup_catalog_by_version_tokens("llama", llama_ver, "70b", None, conn) or "meta-llama/llama-3.1-70b-instruct"
    if re.search(r"(?<![0-9.])32b\b", lower):
        if "qwen" in lower:
            if qwen_ver == "3" and "coder" not in lower:
                return _lookup_catalog_by_version_tokens("qwen", "3", "32b", None, conn) or "qwen/qwen3-32b"
            if "coder" in lower:
                return "qwen/qwen-2.5-coder-32b-instruct"
            if qwen_ver and qwen_ver.startswith("2"):
                return "qwen/qwen-2.5-coder-32b-instruct"
            return _lookup_catalog_by_version_tokens("qwen", qwen_ver, "32b", None, conn) or "qwen/qwen-2.5-coder-32b-instruct"
    if re.search(r"(?<![0-9.])31b\b", lower) and "gemma" in lower:
        return _lookup_catalog_by_version_tokens("gemma", gemma_ver or "4", "31b", None, conn) or "google/gemma-4-31b-it"
    if re.search(r"(?<![0-9.])27b\b", lower):
        if "gemma" in lower:
            target_ver = gemma_ver or "2"
            db_hit = _lookup_catalog_by_version_tokens("gemma", target_ver, "27b", None, conn)
            if db_hit:
                return db_hit
            return "google/gemma-3-27b-it" if target_ver == "3" else "google/gemma-2-27b-it"
        if "qwen" in lower:
            return _lookup_catalog_by_version_tokens("qwen", qwen_ver or "3.5", "27b", None, conn) or "qwen/qwen3.5-27b"
    if re.search(r"(?<![0-9.])26b\b", lower) and "gemma" in lower:
        return _lookup_catalog_by_version_tokens("gemma", gemma_ver or "4", "26b", None, conn) or "google/gemma-4-26b-a4b-it"
    if re.search(r"(?<![0-9.])24b\b", lower) and "mistral" in lower:
        db_hit = _lookup_catalog_by_version_tokens("mistral", mistral_ver, "24b", None, conn)
        if db_hit:
            return db_hit
        if mistral_ver == "3.2":
            return "mistralai/mistral-small-3.2-24b-instruct"
        if mistral_ver == "3.1":
            return "mistralai/mistral-small-3.1-24b-instruct"
        return "mistralai/mistral-small-24b-instruct-2501"
    if re.search(r"(?<![0-9.])14b\b", lower):
        if "ministral" in lower:
            return "mistralai/ministral-14b-2512"
        if "qwen" in lower:
            return _lookup_catalog_by_version_tokens("qwen", qwen_ver or "3", "14b", None, conn) or "qwen/qwen3-14b"
    if re.search(r"(?<![0-9.])12b\b", lower) and "gemma" in lower:
        return _lookup_catalog_by_version_tokens("gemma", gemma_ver or "3", "12b", None, conn) or "google/gemma-3-12b-it"
    if re.search(r"(?<![0-9.])8b\b", lower):
        if "ministral" in lower:
            return "mistralai/ministral-8b-2512"
        if "qwen" in lower:
            return _lookup_catalog_by_version_tokens("qwen", qwen_ver or "3", "8b", None, conn) or "qwen/qwen3-vl-8b-instruct"
        return _lookup_catalog_by_version_tokens("llama", llama_ver or "3.1", "8b", None, conn) or "meta-llama/llama-3.1-8b-instruct"
    if re.search(r"(?<![0-9.])7b\b", lower):
        if "qwen" in lower:
            return _lookup_catalog_by_version_tokens("qwen", qwen_ver, "7b", None, conn) or "qwen/qwen-2.5-7b-instruct"
        if "cohere" in lower or "command" in lower:
            return "cohere/command-r7b-12-2024"
        return "mistralai/mistral-7b-instruct"
    if re.search(r"(?<![0-9.])4b\b", lower) and "gemma" in lower:
        return _lookup_catalog_by_version_tokens("gemma", gemma_ver or "3", "4b", None, conn) or "google/gemma-3-4b-it"
    if re.search(r"(?<![0-9.])3b\b", lower):
        if "ministral" in lower:
            return "mistralai/ministral-3b-2512"
        if "llama" in lower:
            return "meta-llama/llama-3.2-3b-instruct"
    if re.search(r"(?<![0-9.])1b\b", lower) and "llama" in lower:
        return "meta-llama/llama-3.2-1b-instruct"

    # Family checks without explicit parameter count
    if re.search(r"\bgemma(?:[- ]?[\d.]|\b)", lower):
        db_hit = _lookup_catalog_by_version_tokens("gemma", gemma_ver, None, None, conn)
        if db_hit:
            return db_hit
        if gemma_ver == "4":
            return "google/gemma-4-31b-it"
        if gemma_ver == "3":
            return "google/gemma-3-27b-it"
        return "google/gemma-2-27b-it"
    if re.search(r"\bmistral\b", lower):
        if "large" in lower:
            return "mistralai/mistral-large-2407"
        if "nemo" in lower:
            return "mistralai/mistral-nemo"
        return "mistralai/mistral-7b-instruct"
    if re.search(r"\bllama(?:[- ]?[\d.]|\b)", lower):
        if llama_ver == "3.3":
            return "meta-llama/llama-3.3-70b-instruct"
        if llama_ver == "3.2":
            return "meta-llama/llama-3.2-3b-instruct"
        return _lookup_catalog_by_version_tokens("llama", llama_ver, None, None, conn) or "meta-llama/llama-3.1-70b-instruct"
    if re.search(r"\bqwen(?:[- ]?[\d.]|\b)", lower):
        if qwen_ver and qwen_ver.startswith("3"):
            if "coder" in lower:
                return "qwen/qwen3-coder"
            return _lookup_catalog_by_version_tokens("qwen", qwen_ver, None, None, conn) or "qwen/qwen3-32b"
        if "coder" in lower:
            return "qwen/qwen-2.5-coder-32b-instruct"
        return "qwen/qwen-2.5-72b-instruct"
    if re.search(r"\bdeepseek\b", lower):
        if "r1" in lower:
            return "deepseek/deepseek-r1-0528"
        return "deepseek/deepseek-chat"
    if re.search(r"\bphi[- ]?4\b", lower):
        return "microsoft/phi-4"
    if re.search(r"\bgpt[- ]?4o[- ]?mini\b", lower):
        return "openai/gpt-4o-mini"
    if re.search(r"\bgpt[- ]?4o\b", lower):
        return "openai/gpt-4o"
    if re.search(r"\bgpt[- ]?4\.1[- ]?mini\b", lower):
        return "openai/gpt-4.1-mini"
    if re.search(r"\bgpt[- ]?4\.1[- ]?nano\b", lower):
        return "openai/gpt-4.1-nano"
    if re.search(r"\bgpt[- ]?4\.1\b", lower):
        return "openai/gpt-4.1"

    return None


def resolve_model_mention(mention: Any, conn: sqlite3.Connection | None = None) -> str | None:
    """Resolve an LLM-provided model mention string to a valid catalog/family slug or None.

    Returns None for null-like placeholders AND for bogus/unrecognized strings.
    """
    if is_null_model_mention(mention) or not isinstance(mention, str):
        return None
    resolved = extract_model_id(mention, conn=conn)
    if resolved is not None:
        return resolved
    # Fallback partial catalog match only when DB conn is present and mention is non-trivial
    cleaned = mention.strip().lower()
    if conn is not None and len(cleaned) >= 4:
        try:
            escaped = cleaned.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            rows = conn.execute(
                "SELECT id FROM api_models WHERE LOWER(id) LIKE ? ESCAPE '\\' OR LOWER(name) LIKE ? ESCAPE '\\' LIMIT 2",
                (f"%{escaped}%", f"%{escaped}%"),
            ).fetchall()
            if len(rows) == 1:
                return str(rows[0][0])
        except sqlite3.Error:
            pass
    return None


def extract_precision(text: str) -> str:
    """Extract quantization precision from text (fp16, int8, int4, fp8, bf16)."""
    lower = text.lower()
    if re.search(r"\b(?:bf16|bfloat16)\b", lower):
        return "bf16"
    if re.search(r"\b(?:int4|4[- ]bit|awq|gptq)\b", lower):
        return "int4"
    if re.search(r"\b(?:int8|8[- ]bit)\b", lower):
        return "int8"
    if re.search(r"\bfp[- ]?8\b", lower):
        return "fp8"
    if re.search(r"\b(?:fp16|16[- ]bit)\b", lower):
        return "fp16"
    return "fp16"


def _extract_utilization_with_flag(text: str) -> tuple[float | None, str | None, bool]:
    """Extract target utilization fraction, optional warning note, and whether it was stated."""
    explicit_candidates: list[tuple[int, float, str]] = []

    # 1. Explicit utilization/duty-cycle percentages (num before or after keyword)
    for m in re.finditer(
        r"(\d+(?:\.\d+)?)\s*%\s*(?:[a-zA-Z-]+\s+){0,3}?(?:utilization|duty\s*cycle)\b",
        text,
        re.IGNORECASE,
    ):
        pct = float(m.group(1))
        explicit_candidates.append((m.start(), pct / 100.0, text[max(0, m.start() - 25):m.end() + 25].lower()))

    for m in re.finditer(
        r"\b(?:utilization|duty\s*cycle)(?:\s+(?:rate|target|factor|level|assumption))?\s*"
        r"(?:(?:of|is|are|at|stays?|runs?|averages?|targets?|set\s+to|around|about|roughly|approximately|near|[:=])\s*){0,3}"
        r"(\d+(?:\.\d+)?)\s*%",
        text,
        re.IGNORECASE,
    ):
        pct = float(m.group(1))
        explicit_candidates.append((m.start(), pct / 100.0, text[max(0, m.start() - 25):m.end() + 25].lower()))

    # 2. Explicit decimal utilization (both word orders)
    for m in re.finditer(
        r"\b(?:utilization|duty\s*cycle)(?:\s+(?:rate|target|factor|level|assumption))?\s*"
        r"(?:(?:of|is|are|at|stays?|runs?|averages?|targets?|set\s+to|around|about|roughly|approximately|near|[:=])\s*){0,3}"
        r"(0\.\d+|1\.0+)\b",
        text,
        re.IGNORECASE,
    ):
        val = float(m.group(1))
        explicit_candidates.append((m.start(), val, text[max(0, m.start() - 25):m.end() + 25].lower()))

    for m in re.finditer(
        r"\b(0\.\d+|1\.0+)\s*(?:[a-zA-Z-]+\s+){0,2}?(?:utilization|duty\s*cycle)\b",
        text,
        re.IGNORECASE,
    ):
        val = float(m.group(1))
        explicit_candidates.append((m.start(), val, text[max(0, m.start() - 25):m.end() + 25].lower()))

    if explicit_candidates:
        # Prefer target/average/sustained/expected over burst/peak if multiple utilization figures exist
        chosen = explicit_candidates[0]
        if len(explicit_candidates) > 1:
            preferred = [
                c for c in explicit_candidates
                if any(k in c[2] for k in ("target", "average", "avg", "sustained", "expected", "baseline"))
                and "peak" not in c[2]
                and "burst" not in c[2]
            ]
            if preferred:
                chosen = preferred[0]
        val = chosen[1]
        if 0.05 <= val <= 1.00:
            return val, None, True
        return None, f"Out-of-range utilization: {val * 100:.1f}% (must be within [5%, 100%])", True

    # 3. Fallback generic percentage (e.g. "at 80% sustained overnight")
    generic_pcts = list(re.finditer(r"(\d+(?:\.\d+)?)\s*%", text, re.IGNORECASE))
    if generic_pcts:
        non_util_ctx = ("accuracy", "uptime", "reliability", "confidence", "error", "growth", "sla", "availability")
        filtered = [
            m for m in generic_pcts
            if not any(w in text[max(0, m.start() - 10):m.end() + 25].lower() for w in non_util_ctx)
        ]
        m = filtered[0] if filtered else generic_pcts[0]
        pct = float(m.group(1))
        val = pct / 100.0
        if 0.05 <= val <= 1.00:
            return val, None, True
        return None, f"Out-of-range utilization: {pct:.1f}% (must be within [5%, 100%])", True

    return 0.50, None, False


def extract_utilization(text: str) -> tuple[float | None, str | None]:
    """Extract cluster target utilization fraction and validate domain [0.05, 1.00].

    Returns (utilization_value, warning_note). If out-of-range, value is None.
    """
    val, note, _ = _extract_utilization_with_flag(text)
    return val, note


def extract_target_latency(text: str) -> float | None:
    """Extract target latency requirement in seconds if stated.

    Handles:
    - Magnitude + unit in either word order:
      - "2.2s target response time" / "650 ms response time" / "target latency 1.8s" / "SLA of 500 ms"
    - Parenthesized: "(0.8s)", "(650 ms)"
    - Comparison phrases: "under 2 seconds", "within 650ms", "below 900 ms"
    - Converts ms / milliseconds to seconds (/ 1000.0).
    """
    unit_pat = r"(ms|millisecond(?:s)?|s|sec|second(?:s)?)\b(?!\s*/)"
    kw_pat = (
        r"(?:(?:target|max|maximum|p95|p99|avg|average|end-to-end)?\s*"
        r"(?:latency|response\s+time|response\s+latency|response\s+requirement|turnaround(?:\s+time)?|ttft|sla(?:\s+target)?)"
        r"(?:\s+(?:allowance|requirement|budget|sla|target|limit))?)"
    )

    # 1. Number + unit before latency/SLA keyword (handles "1.3-second target latency", "800-ms SLA")
    m_num_first = re.search(
        r"(\d+(?:\.\d+)?)[\s-]*" + unit_pat + r"\s*(?:[a-zA-Z-]+\s+){0,2}?" + kw_pat,
        text,
        re.IGNORECASE,
    )
    if m_num_first:
        try:
            val = float(m_num_first.group(1))
            unit = m_num_first.group(2).lower()
            return val / 1000.0 if "ms" in unit or "milli" in unit else val
        except (ValueError, TypeError):
            pass

    # 2. Keyword before number (+ optional unit), e.g. "latency budget is 0.9s"
    m_kw_first = re.search(
        kw_pat + r"\s*[:=]?\s*(?:(?:of|is|are|set\s+to|capped\s+at|stays?|under|within|below|less\s+than|up\s+to|at\s+most|at|around|about|roughly|approximately|<=|<)\s+){0,2}(\d+(?:\.\d+)?)[\s-]*" + unit_pat + r"?",
        text,
        re.IGNORECASE,
    )
    if m_kw_first:
        try:
            val = float(m_kw_first.group(1))
            unit = (m_kw_first.group(2) or "").lower()
            if "ms" in unit or "milli" in unit:
                return val / 1000.0
            if not unit and val >= 50.0:
                return val / 1000.0
            return val
        except (ValueError, TypeError):
            pass

    # 3. Parenthesized latency: "(0.8s)" or "(650 ms)" or "(800-ms)" or "(2.2 sec)"
    m_paren = re.search(r"\(([\d.]*\d)[\s-]*" + unit_pat + r"\s*\)", text, re.IGNORECASE)
    if m_paren:
        try:
            val = float(m_paren.group(1))
            unit = m_paren.group(2).lower()
            return val / 1000.0 if "ms" in unit or "milli" in unit else val
        except (ValueError, TypeError):
            pass

    # 4. Comparison phrases: "under 2 seconds", "within 650ms", "under 0.9s", "max 800-ms"
    m_under = re.search(
        r"(?:under|within|below|less\s+than|up\s+to|at\s+most|max(?:imum)?|<=|<)\s*(\d+(?:\.\d+)?)[\s-]*"
        + unit_pat + r"(?:\s+(?:response|latency|sla|turnaround))?",
        text,
        re.IGNORECASE,
    )
    if m_under:
        try:
            val = float(m_under.group(1))
            unit = m_under.group(2).lower()
            return val / 1000.0 if "ms" in unit or "milli" in unit else val
        except (ValueError, TypeError):
            pass

    return None


def _mask_non_volume_spans(text: str) -> str:
    """Mask model names/sizes, precision labels, percentages, and latency spans.

    Prevents model parameter sizes (e.g. '7B', '70B', '8B', '3.1'), precision tags
    ('8-bit', '4-bit'), and latency figures ('650 ms', '2.2s') from colliding with
    request or token quantities.
    """
    masked = text

    # 1. OpenRouter slugs (e.g. meta-llama/llama-3.1-70b-instruct)
    masked = re.sub(r"\b[a-z0-9-]+/[a-z0-9._:-]+\b", " MODEL ", masked, flags=re.I)

    # 2. Named model families with versions/sizes/suffixes
    masked = re.sub(
        r"\b(?:meta[- ]?)?(?:llama|qwen|mistral|mixtral|ministral|codestral|devstral|gemma|deepseek|phi|command[- ]?r|gpt)"
        r"(?:[- ]?(?:v?\d+(?:\.\d+)?|coder|vl|nemo|large|small|medium|mini|flash|pro|plus|max|turbo|r1|chat|instruct|it|terminus|exp|4o))*"
        r"(?:[- ]?(?:\d+(?:\.\d+)?x)?\d+(?:\.\d+)?[bBmM])?"
        r"(?:[- ]?(?:instruct|chat|it|base|hf|preview))*\b",
        " MODEL ",
        masked,
        flags=re.I,
    )

    # 3. Standalone parameter counts (e.g. "7B", "70B", "72B", "8B", "405B") not attached to tokens/requests
    masked = re.sub(
        r"\b(?:\d+(?:\.\d+)?x)?\d+(?:\.\d+)?[bB]\b(?!\s*(?:tokens?|toks?|tok|prompt|input|output|completion|requests?|req|queries?|calls?))(?:\s*(?:parameters?|params?|models?|weights?))?",
        " MODEL ",
        masked,
    )

    # 4. Precision labels
    masked = re.sub(r"\b(?:bf16|bfloat16|fp16|fp8|fp-8|int8|int4|16[- ]bit|8[- ]bit|4[- ]bit|awq|gptq)\b", " PRECISION ", masked, flags=re.I)

    # 5. Utilization decimals & percentages
    masked = re.sub(
        r"\b(?:utilization|duty\s*cycle)(?:\s+(?:rate|target|factor|level|assumption))?\s*"
        r"(?:(?:of|is|are|at|stays?|runs?|averages?|targets?|set\s+to|around|about|roughly|approximately|near|[:=])\s*){0,3}"
        r"(?:0\.\d+|1\.0+)\b",
        " UTIL ",
        masked,
        flags=re.I,
    )
    masked = re.sub(r"\b(?:0\.\d+|1\.0+)\s*(?:[a-zA-Z-]+\s+){0,2}?(?:utilization|duty\s*cycle)\b", " UTIL ", masked, flags=re.I)
    masked = re.sub(r"\b\d+(?:\.\d+)?\s*%", " PCT ", masked)

    # 6. Millisecond values (always latency, never token/request rate)
    masked = re.sub(r"\b\d+(?:\.\d+)?[\s-]*(?:ms|millisecond(?:s)?)\b", " LATENCY ", masked, flags=re.I)

    # 7. Explicit latency phrases in seconds
    kw_pat = (
        r"(?:(?:target|max|maximum|p95|p99|avg|average|end-to-end)?\s*"
        r"(?:latency|response\s+time|response\s+latency|response\s+requirement|turnaround(?:\s+time)?|ttft|sla(?:\s+target)?)"
        r"(?:\s+(?:allowance|requirement|budget|sla|target|limit))?)"
    )
    masked = re.sub(
        r"\b\d+(?:\.\d+)?[\s-]*(?:s|sec|second(?:s)?)\b(?!\s*/)\s*(?:[a-zA-Z-]+\s+){0,2}?" + kw_pat,
        " LATENCY ",
        masked,
        flags=re.I,
    )
    masked = re.sub(
        kw_pat + r"\s*[:=]?\s*(?:(?:of|is|are|set\s+to|capped\s+at|stays?|under|within|below|less\s+than|up\s+to|at\s+most|at|around|about|roughly|approximately|<=|<)\s+){0,2}\d+(?:\.\d+)?[\s-]*(?:s|sec|second(?:s)?)?\b(?!\s*/)",
        " LATENCY ",
        masked,
        flags=re.I,
    )
    masked = re.sub(
        r"\b(?:under|within|below|less\s+than|up\s+to|at\s+most|<=|<)\s*\d+(?:\.\d+)?[\s-]*(?:s|sec|second(?:s)?)\b(?!\s*/)(?:\s+(?:response|latency|sla|turnaround))?",
        " LATENCY ",
        masked,
        flags=re.I,
    )
    masked = re.sub(r"\(\s*[\d.]*\d[\s-]*(?:s|sec|second(?:s)?)\b(?!\s*/)\s*\)", " LATENCY ", masked, flags=re.I)

    return masked


def _extract_schedule(vol_text: str) -> tuple[float | None, float | None, str]:
    """Extract active_hours_per_day and active_days_per_week and strip schedule spans."""
    active_hours: float | None = None
    active_days: float | None = None
    cleaned = vol_text

    # --- Active Hours ---
    m_24 = re.search(
        r"(?:continuously\s+(?:for\s+)?24\s*(?:hours?|hrs?|h)|24\s*(?:hours?|hrs?|h)\s+continuously|"
        r"24\s*/\s*7|24\s*(?:hours?|hrs?)\s*(?:a|per|each)\s*day|around\s+the\s+clock|non[- ]?stop)",
        cleaned,
        re.I,
    )
    if m_24:
        active_hours = 24.0
        cleaned = cleaned[:m_24.start()] + " " + cleaned[m_24.end():]
    else:
        # Compound shifts: "two 6-hour processing shifts", "three 8-hour support shifts", "2 6h shifts"
        m_comp = re.search(
            rf"\b({_HOUR_WORD_NUM_PAT}|\d+)\s+({_HOUR_WORD_NUM_PAT}|\d+(?:\.\d+)?)[- ]?(?:hours?|hrs?|h)\s+(?:[a-zA-Z-]+\s+){{0,2}}?shifts?\b",
            cleaned,
            re.I,
        )
        if m_comp:
            cnt = _parse_small_num(m_comp.group(1))
            hrs = _parse_small_num(m_comp.group(2))
            if cnt is not None and hrs is not None:
                total_h = cnt * hrs
                if 0 < total_h <= 24.0:
                    active_hours = total_h
                    cleaned = cleaned[:m_comp.start()] + " " + cleaned[m_comp.end():]

    if active_hours is None:
        # Explicit total or daily hours: "12 hours total", "ten hours a day", "12h/day"
        m_tot_h = re.search(
            rf"\b({_HOUR_WORD_NUM_PAT}|\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)\s*(?:total|per\s+day|a\s+day|each\s+day|daily|/\s*day|continuously)\b",
            cleaned,
            re.I,
        )
        if m_tot_h:
            val = _parse_small_num(m_tot_h.group(1))
            if val is not None and 0 < val <= 24.0:
                active_hours = val
                cleaned = cleaned[:m_tot_h.start()] + " " + cleaned[m_tot_h.end():]

    if active_hours is None:
        # Preposition/verb + N-hour window/shift: "over an eight-hour processing shift", "for 10 hours a day"
        m_shift = re.search(
            rf"(?:over|across|for|during|in|operating|active|running)\s+(?:an?\s+)?"
            rf"({_HOUR_WORD_NUM_PAT}|\d+(?:\.\d+)?)[- ]?(?:(?:daily|peak|operating|active|day|night|business|working|processing|support|production)\s+)*"
            r"(?:hours?|hrs?|h)(?:\s+(?:[a-zA-Z-]+\s+){0,2}?(?:shifts?|windows?)|\s+(?:daily|a\s+day|each\s+day|per\s+day|total|operation))?(?!\s*(?:a|per|each)\s*week)",
            cleaned,
            re.I,
        )
        if m_shift:
            val = _parse_small_num(m_shift.group(1))
            if val is not None and 0 < val <= 24.0:
                active_hours = val
                cleaned = cleaned[:m_shift.start()] + " " + cleaned[m_shift.end():]

    if active_hours is None:
        # Bare hyphenated shift/window: "14-hour daily peak window", "eight-hour day shift"
        m_hyphen_h = re.search(
            rf"\b({_HOUR_WORD_NUM_PAT}|\d+(?:\.\d+)?)-(?:hour|hr)\s+(?:[a-zA-Z-]+\s+){{0,2}}?(?:shifts?|windows?|operations?|schedule)\b",
            cleaned,
            re.I,
        )
        if m_hyphen_h:
            val = _parse_small_num(m_hyphen_h.group(1))
            if val is not None and 0 < val <= 24.0:
                active_hours = val
                cleaned = cleaned[:m_hyphen_h.start()] + " " + cleaned[m_hyphen_h.end():]

    # --- Active Days per Week ---
    # 1. Explicit numeric or word days per week or working/operating/business days
    m_days_num = re.search(
        rf"(?:over|across|for|during|operating|running|active)?\s*(?:a\s+)?({_DAY_WORD_NUM_PAT}|\d+(?:\.\d+)?)\s*"
        r"(?:working|business|operating|active|production|support)?\s*days?\s*(?:a|per|each|/)\s*week\b",
        cleaned,
        re.I,
    )
    if not m_days_num:
        m_days_num = re.search(
            rf"(?:over|across|for|during|operating|running|active)\s*(?:a\s+)?({_DAY_WORD_NUM_PAT}|\d+(?:\.\d+)?)\s*"
            r"(?:working|business|operating|active)\s*days?\b",
            cleaned,
            re.I,
        )
    if not m_days_num:
        m_days_num = re.search(
            rf"\b({_DAY_WORD_NUM_PAT}|\d+(?:\.\d+)?)[- ]day\s+(?:[a-zA-Z-]+\s+){{0,2}}?(?:work\s*week|workweek|week|schedule|operation)\b",
            cleaned,
            re.I,
        )
    if m_days_num:
        d_val = _parse_small_num(m_days_num.group(1))
        if d_val is not None and 1.0 <= d_val <= 7.0:
            active_days = d_val
            cleaned = cleaned[:m_days_num.start()] + " " + cleaned[m_days_num.end():]

    # 2. Weekday spans: "Monday through Friday", "Mon-Sat", "Monday to Saturday"
    day_names = r"(?:mon(?:day)?|tue(?:s(?:day)?)?|wed(?:nesday)?|thu(?:rs(?:day)?)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?)"
    m_span = re.search(
        rf"\b({day_names})\s*(?:through|thru|to|-|–|—)\s*({day_names})\b",
        cleaned,
        re.I,
    )
    if m_span:
        d1 = _WEEKDAY_INDEX.get(m_span.group(1).lower())
        d2 = _WEEKDAY_INDEX.get(m_span.group(2).lower())
        if d1 is not None and d2 is not None:
            span_days = float(((d2 - d1) % 7) + 1)
            if active_days is None:
                active_days = span_days
            cleaned = cleaned[:m_span.start()] + " " + cleaned[m_span.end():]

    if active_days is None and re.search(r"\b(?:business\s+days|weekdays(?:\s+only)?|work\s*days)\b", cleaned, re.I):
        active_days = 5.0

    # Clean empty parentheses left by stripping "(6 operating days per week)"
    cleaned = re.sub(r"\(\s*\)", " ", cleaned)
    return active_hours, active_days, cleaned


def _split_sentences(text: str) -> list[tuple[int, int, str]]:
    """Split text into sentences returning (start, end, sentence_str) spans."""
    spans: list[tuple[int, int, str]] = []
    start = 0
    for m in re.finditer(r"(?<!\d)\.(?!\d)(?:\s+|$)|[;\n]+", text):
        end = m.start()
        if end > start:
            spans.append((start, end, text[start:end]))
        start = m.end()
    if start < len(text):
        spans.append((start, len(text), text[start:]))
    return spans or [(0, len(text), text)]


def _sentence_index(pos: int, sentences: list[tuple[int, int, str]]) -> int:
    for idx, (s, e, _) in enumerate(sentences):
        if s <= pos <= e:
            return idx
    return 0


def _is_valid_request_noun_phrase(phrase: str, allow_people: bool = False) -> bool:
    """Validate that a matched noun phrase represents countable requests/events, not tokens/time/infra."""
    p_low = phrase.strip().lower()
    if not p_low:
        return False
    words = [w.strip(",.:;()[]{}") for w in p_low.split() if w.strip(",.:;()[]{}")]
    if not words:
        return False
    if any(w in {"token", "tokens", "tok", "toks", "total", "totals", "aggregate", "pct", "model", "precision", "latency", "util"} for w in words):
        return False
    if any("token" in w for w in words):
        return False
    head = words[-1]
    if head in _NON_REQUEST_NOUNS:
        return False
    if not allow_people and head in _PEOPLE_NOUNS:
        return False
    # Reject verbs/prepositions/conjunctions masquerading as nouns
    if head in {"and", "or", "with", "of", "for", "on", "in", "at", "to", "from", "by", "as", "is", "are", "was", "were", "have", "has", "each", "every", "per"}:
        return False
    return True


def _extract_requests(sched_text: str, sentences: list[tuple[int, int, str]]) -> tuple[float | None, str, int | None]:
    """Extract (request_count, request_period, sentence_index) using open-class noun grammar."""
    # A. Users x Sessions per day (e.g. "500 active users, each running 10 sessions")
    user_sess_match = re.search(
        r"([\d,]+)\s*(?:active\s+)?(?:users?|employees?|members?|people|clients?|customers?|agents?|developers?|engineers?)"
        r"(?:,\s*|\s+)each\s*(?:having|running|with|doing|averaging|submitting|making|sending)?\s*"
        r"([\d,]+)\s*(?:sessions?|queries|requests?|chats?|runs?|calls?|prompts?)",
        sched_text,
        re.I,
    )
    if user_sess_match:
        try:
            users_val = float(user_sess_match.group(1).replace(",", ""))
            sess_val = float(user_sess_match.group(2).replace(",", ""))
            return users_val * sess_val, "day", _sentence_index(user_sess_match.start(), sentences)
        except (ValueError, TypeError):
            pass

    # B. Number + open-class noun phrase + explicit period ("3.2 requests each second", "60k lookups/min", "25,000 patient summaries weekly")
    for m in re.finditer(
        _NUM_PAT + r"\s+([a-zA-Z][a-zA-Z_-]*(?:\s+[a-zA-Z][a-zA-Z_-]*){0,3})" + _OPT_TIME_PERIOD,
        sched_text,
        re.I,
    ):
        phrase = m.group(2)
        if not _is_valid_request_noun_phrase(phrase):
            continue
        cnt = parse_number(m.group(1))
        period_str = m.group(3) or m.group(4) or m.group(5)
        if cnt is not None and period_str:
            return cnt, normalize_period(period_str, default="day"), _sentence_index(m.start(), sentences)

    # C1. Prefix period load/volume + noun ("Daily load of 25,000 clauses", "Monthly batch of 60k alerts")
    for m in re.finditer(
        r"\b(daily|weekly|monthly|hourly|nightly)\s+(?:load|volume|throughput|intake|traffic|batch|count)\s+(?:of\s+)?"
        + _NUM_PAT + r"\s+([a-zA-Z][a-zA-Z_-]*(?:\s+[a-zA-Z][a-zA-Z_-]*){0,3})",
        sched_text,
        re.I,
    ):
        phrase = m.group(3)
        if not _is_valid_request_noun_phrase(phrase):
            continue
        cnt = parse_number(m.group(2))
        if cnt is not None:
            return cnt, normalize_period(m.group(1), default="day"), _sentence_index(m.start(), sentences)

    # C2. Number + period adjective + noun ("60,000 monthly lookups", "5,000 daily reviews")
    for m in re.finditer(
        _NUM_PAT + r"\s+(daily|weekly|monthly|hourly|nightly)\s+([a-zA-Z][a-zA-Z_-]*(?:\s+[a-zA-Z][a-zA-Z_-]*){0,2})",
        sched_text,
        re.I,
    ):
        phrase = m.group(3)
        if not _is_valid_request_noun_phrase(phrase):
            continue
        cnt = parse_number(m.group(1))
        if cnt is not None:
            return cnt, normalize_period(m.group(2), default="day"), _sentence_index(m.start(), sentences)

    # D. Countable item noun without period directly attached ("handling 25,000 vendor reviews", "translating 1,000 user manuals")
    action_verbs = (
        r"(?:processing|processes?|handling|handles?|translating|translates?|triaging|triages?|"
        r"serving|serves?|evaluating|evaluates?|analyzing|analyzes?|running|runs?|scoring|scores?|"
        r"indexing|indexes?|reviewing|reviews?|checking|checks?|scanning|scans?|parsing|parses?|"
        r"moderating|moderates?|summarizing|summarizes?|routing|routes?|classifying|classifies?|"
        r"answering|answers?|generating|generates?|from|across)\s+"
    )
    for m in re.finditer(
        action_verbs + _NUM_PAT + r"\s+([a-zA-Z][a-zA-Z_-]*(?:\s+[a-zA-Z][a-zA-Z_-]*){0,2})",
        sched_text,
        re.I,
    ):
        phrase = m.group(2)
        if not _is_valid_request_noun_phrase(phrase, allow_people=False):
            continue
        cnt = parse_number(m.group(1))
        if cnt is not None:
            s_idx = _sentence_index(m.start(), sentences)
            sent_text = sentences[s_idx][2].lower()
            p_m = re.search(_OPT_TIME_PERIOD, sent_text, re.I)
            p_str = (p_m.group(1) or p_m.group(2) or p_m.group(3)) if p_m else "day"
            return cnt, normalize_period(p_str, default="day"), s_idx

    return None, "day", None


def _extract_token_clauses(
    sched_text: str,
    sentences: list[tuple[int, int, str]],
) -> tuple[tuple[float | None, str | None, int | None, int, int], tuple[float | None, str | None, int | None, int, int], bool]:
    """Extract prompt and completion token quantities with clause positions and periods.

    Returns:
        ((in_val, in_period, in_sent_idx, in_start, in_end),
         (out_val, out_period, out_sent_idx, out_start, out_end),
         is_split_total)
    """
    t_in_val: float | None = None
    in_period_str: str | None = None
    in_sent_idx: int | None = None
    in_span: tuple[int, int] = (-1, -1)

    t_out_val: float | None = None
    out_period_str: str | None = None
    out_sent_idx: int | None = None
    out_span: tuple[int, int] = (-1, -1)

    # 0. Total split check: "split into 20M prompt and 5M completion"
    total_split_match = re.search(
        r"split\s+into\s+" + _NUM_PAT + r"\s*(?:prompt|input|context)?\s*(?:tokens?)?\s*and\s*"
        + _NUM_PAT + r"\s*(?:completion|output|generated|drafted)?\s*(?:tokens?)?",
        sched_text,
        re.I,
    )
    if total_split_match:
        s_idx = _sentence_index(total_split_match.start(), sentences)
        sent_text = sentences[s_idx][2]
        p_m = re.search(_OPT_TIME_PERIOD, sent_text, re.I)
        shared_p = (p_m.group(1) or p_m.group(2) or p_m.group(3)) if p_m else None
        t_in = parse_number(total_split_match.group(1))
        t_out = parse_number(total_split_match.group(2))
        return (
            (t_in, shared_p, s_idx, total_split_match.start(), total_split_match.end()),
            (t_out, shared_p, s_idx, total_split_match.start(), total_split_match.end()),
            True,
        )

    def _set_in(val: float | None, p: str | None, m: re.Match[str]) -> None:
        nonlocal t_in_val, in_period_str, in_sent_idx, in_span
        if val is not None:
            t_in_val = val
            in_period_str = p
            in_sent_idx = _sentence_index(m.start(), sentences)
            in_span = (m.start(), m.end())

    def _set_out(val: float | None, p: str | None, m: re.Match[str]) -> None:
        nonlocal t_out_val, out_period_str, out_sent_idx, out_span
        if val is not None:
            t_out_val = val
            out_period_str = p
            out_sent_idx = _sentence_index(m.start(), sentences)
            out_span = (m.start(), m.end())

    # --- 1. Prompt / Input Token Extraction ---
    # 1A. "N prompt/input/context tokens [of ...]" (+ optional period)
    m_in = re.search(
        _NUM_PAT + r"\s+(?:(?:[a-zA-Z-]+\s+){0,3})?(?:prompt|input|context)\s*tokens?"
        r"(?:\s+of\s+(?:[a-zA-Z-]+\s+){1,3})?" + _OPT_TIME_PERIOD + r"?",
        sched_text,
        re.I,
    )
    if m_in:
        _set_in(parse_number(m_in.group(1)), m_in.group(2) or m_in.group(3) or m_in.group(4), m_in)

    # 1A2. Post-modifier input: "N tokens of [adj] prompt/input/context"
    if t_in_val is None:
        m_in_post = re.search(
            _NUM_PAT + r"\s+tokens?\s+(?:of\s+)?(?:[a-zA-Z-]+\s+){0,3}?(?:prompt|input|inputs|context|diff)\b"
            + _OPT_TIME_PERIOD + r"?",
            sched_text,
            re.I,
        )
        if m_in_post and not any(
            w in m_in_post.group(0).lower()
            for w in ("output", "completion", "generated", "drafted", "reply", "answer", "response")
        ):
            _set_in(
                parse_number(m_in_post.group(1)),
                m_in_post.group(2) or m_in_post.group(3) or m_in_post.group(4),
                m_in_post,
            )

    # 1B. Hyphenated input: "800-token prompt/input/context"
    if t_in_val is None:
        m_in_hyph = re.search(
            _NUM_PAT + r"[- ]tokens?\s+(?:[a-zA-Z-]+\s+){0,2}?(?:prompt|input|context)\b",
            sched_text,
            re.I,
        )
        if m_in_hyph:
            _set_in(parse_number(m_in_hyph.group(1)), None, m_in_hyph)

    # 1C. "Prompt length is N tokens", "prompt tokens = 180M", "prompt_tokens: 180M"
    if t_in_val is None:
        m_in_kv = re.search(
            r"\b(?:prompt|input|context)[-_ ]+(?:tokens?(?:[-_ ]+per[-_ ]+request)?|length|size|volume|count)"
            r"\s*(?:[:=]|(?:\s+(?:of|is|are|averages?|around|about)))\s*"
            + _NUM_PAT + r"(?:\s*tokens?)?" + _OPT_TIME_PERIOD + r"?",
            sched_text,
            re.I,
        )
        if m_in_kv:
            _set_in(parse_number(m_in_kv.group(1)), m_in_kv.group(2) or m_in_kv.group(3) or m_in_kv.group(4), m_in_kv)

    if t_in_val is None:
        m_in_len = re.search(
            r"\b(?:prompt|input|context)\s*(?:length|size|volume|count)?\s*(?:of|is|averages?|around|about|:|=)\s*"
            + _NUM_PAT + r"\s*tokens?" + _OPT_TIME_PERIOD + r"?",
            sched_text,
            re.I,
        )
        if m_in_len:
            _set_in(parse_number(m_in_len.group(1)), m_in_len.group(2) or m_in_len.group(3) or m_in_len.group(4), m_in_len)

    # 1D. Verb + tokens ("sends 80 tokens", "ingests 50M tokens") excluding total/completion roles
    if t_in_val is None:
        for m_in_verb in re.finditer(
            r"\b(?:sends?|inputs?|submits?|ingests?|streams?|reads?|takes?|receives?|processes?|consumes?)\s+"
            + _NUM_PAT + r"\s+(?:[a-zA-Z-]+\s+){0,2}?tokens?\b"
            + r"(?:\s+of\s+(?:[a-zA-Z-]+\s+){1,3})?" + _OPT_TIME_PERIOD + r"?",
            sched_text,
            re.I,
        ):
            txt = m_in_verb.group(0).lower()
            if not any(
                bad in txt
                for bad in (
                    "total", "combined", "aggregate", "overall",
                    "completion", "output", "generated", "drafted", "produced", "emitted", "returned",
                    "reply", "answer", "response", "flag", "flags", "summary", "summaries",
                    "report", "reports", "analysis", "reasoning", "remediation", "json",
                    "translation", "translations", "draft", "plan", "assessment", "verdict",
                )
            ):
                _set_in(parse_number(m_in_verb.group(1)), m_in_verb.group(2) or m_in_verb.group(3) or m_in_verb.group(4), m_in_verb)
                break

    # 1E. Bare fallback without "tokens": "20M prompt and ..."
    if t_in_val is None:
        m_in_bare = re.search(
            _NUM_PAT + r"\s+(?:[a-zA-Z-]+\s+){0,2}?(?:prompt|input|context|diff)\b" + _OPT_TIME_PERIOD + r"?",
            sched_text,
            re.I,
        )
        if m_in_bare:
            _set_in(parse_number(m_in_bare.group(1)), m_in_bare.group(2) or m_in_bare.group(3) or m_in_bare.group(4), m_in_bare)

    # --- 2. Completion / Output Token Extraction ---
    _COMPLETION_NOUNS = (
        r"(?:answer|answers|reply|replies|response|responses|output|outputs|"
        r"completion|completions|summary|summaries|plan|plans|assessment|assessments|"
        r"explanation|explanations|verdict|verdicts|report|reports|memo|memos|"
        r"translation|translations|draft|drafts|classification|tag|tags|json|code|"
        r"snippet|snippets|review|reviews|recommendation|recommendations|alert|alerts|"
        r"remediation|reasoning|note|notes|abstract|analysis)"
    )
    _COMPLETION_ADJS = (
        r"(?:completion|completions|output|outputs|generated|generation|drafted|"
        r"produced|emitted|returned|written|decoded|predicted|synthesized|"
        r"reply|replies|response|responses|answer|answers|reasoning|remediation|"
        r"summary|summaries|structured\s+output|incident\s+flags|assistant)"
    )

    # 2A. Hyphenated / spaced N-token completion noun: "180-token answer", "200-token discharge plan", "200 token drafted reply"
    m_hyphen = re.search(
        _NUM_PAT + r"[- ]tokens?\s+(?:[a-zA-Z-]+\s+){0,3}?" + _COMPLETION_NOUNS + r"\b",
        sched_text,
        re.I,
    )
    if m_hyphen and not any(w in m_hyphen.group(0).lower() for w in ("prompt", "input", "context")):
        _set_out(parse_number(m_hyphen.group(1)), None, m_hyphen)

    # 2A2. Verb + N-token <any non-input noun>: "generates a 200-token critique"
    if t_out_val is None:
        m_v_hyph = re.search(
            r"\b(?:generates?|generating|generate|produces?|producing|produce|outputs?|outputting|output|"
            r"returns?|returning|return|yields?|yielding|yield|drafts?|drafting|draft|writes?|writing|emits?|emitting)\s+"
            r"(?:an?\s+|up\s+to\s+)?" + _NUM_PAT + r"[- ]tokens?\s+(?:[a-zA-Z-]+\s+){0,2}[a-zA-Z]+\b",
            sched_text,
            re.I,
        )
        if m_v_hyph and not any(w in m_v_hyph.group(0).lower() for w in ("prompt", "input", "context")):
            _set_out(parse_number(m_v_hyph.group(1)), None, m_v_hyph)

    # 2B. Noun pattern: "36 million drafted tokens", "100 generated tokens", "300 summary tokens"
    if t_out_val is None:
        m_out_noun = re.search(
            _NUM_PAT + r"\s+(?:[a-zA-Z-]+\s+){0,3}?" + _COMPLETION_ADJS + r"\s*tokens?"
            + r"(?:\s+of\s+(?:[a-zA-Z-]+\s+){1,3})?" + _OPT_TIME_PERIOD + r"?",
            sched_text,
            re.I,
        )
        if m_out_noun and not any(w in m_out_noun.group(0).lower() for w in ("prompt", "input", "context")):
            _set_out(parse_number(m_out_noun.group(1)), m_out_noun.group(2) or m_out_noun.group(3) or m_out_noun.group(4), m_out_noun)

    # 2C. Action verb + N tokens: "outputs 250 tokens", "output 50M tokens of anomaly summaries daily"
    if t_out_val is None:
        for m_verb in re.finditer(
            r"\b(?:outputs?|outputting|generating|generates?|generate|drafting|drafts?|draft|"
            r"producing|produces?|produce|returning|returns?|return|yields?|yielding|yield|"
            r"emitting|emits?|emit|writes?|writing)\s+(?:an?\s+)?"
            + _NUM_PAT + r"\s+(?:[a-zA-Z-]+\s+){0,3}?tokens?\b"
            + r"(?:\s+of\s+(?:[a-zA-Z-]+\s+){1,3})?" + _OPT_TIME_PERIOD + r"?",
            sched_text,
            re.I,
        ):
            matched_v = m_verb.group(0).lower()
            if not any(bad in matched_v for bad in ("prompt", "input", "context", "total", "combined", "aggregate", "overall")):
                _set_out(parse_number(m_verb.group(1)), m_verb.group(2) or m_verb.group(3) or m_verb.group(4), m_verb)
                break

    # 2D. Post-modifier: "N tokens of output", "N tokens of incident flags", "N tokens of summary output", "N tokens generated"
    if t_out_val is None:
        _OUT_POST_ROLE = (
            r"(?:output|outputs|completion|completions|generated|drafted|returned|produced|emitted|"
            r"summary|summaries|reply|replies|answer|answers|response|responses|"
            r"flag|flags|reasoning|remediation|report|reports|analysis|json|"
            r"translation|translations|draft|drafts|plan|plans|assessment|assessments)"
        )
        m_post = re.search(
            _NUM_PAT + r"\s+tokens?\s+(?:of\s+)?(?:[a-zA-Z-]+\s+){0,3}?" + _OUT_POST_ROLE + r"\b"
            + _OPT_TIME_PERIOD + r"?",
            sched_text,
            re.I,
        )
        if m_post and not any(w in m_post.group(0).lower() for w in ("prompt", "input", "context")):
            _set_out(parse_number(m_post.group(1)), m_post.group(2) or m_post.group(3) or m_post.group(4), m_post)

    # 2E. "completion/output length is N tokens", "completion tokens = 25M", "completion_tokens: 25M"
    if t_out_val is None:
        m_out_kv = re.search(
            r"\b(?:completion|output|generated|drafted|reply|answer|response)[-_ ]+(?:tokens?(?:[-_ ]+per[-_ ]+request)?|length|size|volume|count)"
            r"\s*(?:[:=]|(?:\s+(?:of|is|are|averages?|around|about)))\s*"
            + _NUM_PAT + r"(?:\s*tokens?)?" + _OPT_TIME_PERIOD + r"?",
            sched_text,
            re.I,
        )
        if m_out_kv:
            _set_out(parse_number(m_out_kv.group(1)), m_out_kv.group(2) or m_out_kv.group(3) or m_out_kv.group(4), m_out_kv)

    if t_out_val is None:
        m_out_len = re.search(
            r"\b(?:completion|output|reply|answer|response)\s*(?:length|size|volume|count)?\s*(?:of|is|averages?|around|about|:|=)\s*"
            + _NUM_PAT + r"\s*tokens?" + _OPT_TIME_PERIOD + r"?",
            sched_text,
            re.I,
        )
        if m_out_len:
            _set_out(parse_number(m_out_len.group(1)), m_out_len.group(2) or m_out_len.group(3) or m_out_len.group(4), m_out_len)

    # 2F. Bare without "tokens": "720 thousand generated", "5M completion" (must not precede a countable request noun)
    if t_out_val is None:
        m_gen_bare = re.search(
            _NUM_PAT + r"\s+(?:completion|output|generated|drafted|returned|produced|emitted)\b"
            r"(?=\s*(?:tokens?|per\b|each\b|every\b|a\b|an\b|/|daily\b|weekly\b|monthly\b|hourly\b|nightly\b|annually\b|and\b|or\b|at\b|with\b|on\b|using\b|over\b|across\b|for\b|in\b|under\b|[,.;:)]|$))"
            + _OPT_TIME_PERIOD + r"?",
            sched_text,
            re.I,
        )
        if m_gen_bare:
            _set_out(parse_number(m_gen_bare.group(1)), m_gen_bare.group(2) or m_gen_bare.group(3) or m_gen_bare.group(4), m_gen_bare)

    # 2G. Secondary coordinated fallback: if prompt found and completion missing in same sentence ("X prompt tokens and Y <adj> tokens")
    if t_in_val is not None and t_out_val is None and in_sent_idx is not None:
        s_start, s_end, sent_str = sentences[in_sent_idx]
        rel_after_in = max(0, in_span[1] - s_start)
        tail = sent_str[rel_after_in:]
        m_coord = re.search(
            r"(?:\band\b|,|\bwith\b)\s*" + _NUM_PAT + r"\s+(?:[a-zA-Z-]+\s+){1,3}?tokens?" + _OPT_TIME_PERIOD + r"?",
            tail,
            re.I,
        )
        if m_coord and not any(bad in m_coord.group(0).lower() for bad in ("prompt", "input", "context", "total", "combined", "aggregate")):
            val = parse_number(m_coord.group(1))
            if val is not None:
                t_out_val = val
                out_period_str = m_coord.group(2) or m_coord.group(3) or m_coord.group(4)
                out_sent_idx = in_sent_idx
                out_span = (s_start + rel_after_in + m_coord.start(), s_start + rel_after_in + m_coord.end())

    return (
        (t_in_val, in_period_str, in_sent_idx, in_span[0], in_span[1]),
        (t_out_val, out_period_str, out_sent_idx, out_span[0], out_span[1]),
        False,
    )


def extract_workload_rules(text: str, conn: sqlite3.Connection | None = None) -> ExtractedWorkload:
    """Extract structured workload parameters using role-tagged quantity parsing.

    Feeds the same intermediate schema as the LLM:
    - model_mention: OpenRouter slug or None
    - precision: 'fp16', 'int8', 'int4', 'fp8', 'bf16'
    - utilization_percent: float if stated, else None
    - latency_s: float SLA in seconds if stated, else None
    - volume: per_request or daily_totals
    - validation_notes: list of warnings/missing fields
    """
    model_id = extract_model_id(text, conn)
    precision = extract_precision(text)
    utilization, util_note, is_util_stated = _extract_utilization_with_flag(text)
    latency_s = extract_target_latency(text)

    validation_notes: list[str] = []
    if model_id is None:
        validation_notes.append("No model specified in text")
    if util_note:
        validation_notes.append(util_note)

    # Mask non-volume entities before schedule & quantity parsing
    vol_text = _mask_non_volume_spans(text)
    active_hours, active_days, sched_text = _extract_schedule(vol_text)
    sentences = _split_sentences(sched_text)

    request_count, req_period, req_sent_idx = _extract_requests(sched_text, sentences)
    (t_in_val, in_period_str, in_sent_idx, in_start, in_end), (
        t_out_val, out_period_str, out_sent_idx, out_start, out_end
    ), is_split_total = _extract_token_clauses(sched_text, sentences)

    # Clause-level shared period propagation within the same sentence
    # 1. Leading sentence period (e.g. "Each week, we process X prompt tokens and Y output tokens")
    for idx, tok_p, set_fn in [
        (in_sent_idx, in_period_str, "in"),
        (out_sent_idx, out_period_str, "out"),
    ]:
        if idx is not None and tok_p is None:
            sent_str = sentences[idx][2].strip()
            lead_m = re.match(
                r"^(?:each|every|per)\s+(second|sec|minute|min|hour|hr|day|night|week|wk|month|mo|year|yr)\b|^(hourly|daily|nightly|weekly|monthly|annually)\b",
                sent_str,
                re.I,
            )
            if lead_m and (request_count is None or req_sent_idx != idx):
                p_lead = lead_m.group(1) or lead_m.group(2)
                if set_fn == "in":
                    in_period_str = p_lead
                else:
                    out_period_str = p_lead

    # 2. Trailing shared period in coordinated "X prompt tokens and Y output tokens <period>"
    if in_sent_idx is not None and out_sent_idx is not None and in_sent_idx == out_sent_idx:
        if in_period_str is None and out_period_str is not None and in_start < out_start:
            in_period_str = out_period_str
        elif out_period_str is None and in_period_str is not None and out_start < in_start:
            # Propagate trailing period only if completion came after prompt? No: if prompt came after completion and prompt had the trailing period!
            out_period_str = in_period_str
        elif in_period_str is None and out_period_str is None:
            # Check for a trailing period at the end of the token sentence when no request count is in that sentence
            sent_str = sentences[in_sent_idx][2]
            last_end = max(in_end, out_end) - sentences[in_sent_idx][0]
            tail_after = sent_str[max(0, last_end):]
            m_tail = re.search(_OPT_TIME_PERIOD, tail_after, re.I)
            if m_tail and (request_count is None or req_sent_idx != in_sent_idx):
                shared_tail = m_tail.group(1) or m_tail.group(2) or m_tail.group(3)
                in_period_str = shared_tail
                out_period_str = shared_tail

    # 5. Determine Schema Kind (per_request vs daily_totals)
    has_explicit_daily_tokens = bool(
        is_split_total
        or re.search(
            r"\b(?:aggregate|overall|combined|total)\s+(?:daily|weekly|monthly|hourly)?\s*(?:prompt\s+|input\s+|output\s+|completion\s+)?tokens?\b"
            r"|\b(?:daily|weekly|monthly|hourly)\s+(?:aggregate\s+)?(?:token\s+)?(?:count|counts|volume|volumes|throughput|intake)\b",
            sched_text,
            re.I,
        )
        or (in_period_str is not None)
        or (out_period_str is not None)
    )

    per_req_pattern = (
        r"(?:\beach\b(?!\s+" + _PERIOD_UNIT_WORDS + r"\b)"
        r"|\bevery\b(?!\s+" + _PERIOD_UNIT_WORDS + r"\b)"
        r"|\baverages?\b|\baveraging\b|\btypical\b"
        r"|\bper\s+(?!" + _PERIOD_UNIT_WORDS + r"\b|1m\b|million\b)[a-zA-Z_-]+"
        r"|[- ]tokens?\s+(?:[a-zA-Z-]+\s+){0,2}?(?:answer|reply|response|output|completion|summary|plan|assessment|draft|memo|verdict|code)\b"
        r"|\b(?:length|size)\s+(?:is|of|averages?)\b"
        r"|\beach\s+with\b"
        r"|\b(?:with|at|using|sending|sends?|taking|takes?|has|having|contains?|containing)\s+" + _NUM_PAT + r"\s*(?:[a-zA-Z-]+\s+){0,2}?(?:prompt|input|context|tokens?)\b"
        r"|\b(?:generating|generates?|producing|produces?|yielding|yields?|drafting|drafts?|returning|returns?|emitting|emits?)\s+(?:an?\s+)?" + _NUM_PAT + r")"
    )
    has_per_request_indicator = bool(re.search(per_req_pattern, sched_text, re.IGNORECASE))

    # Same-sentence pairing: request count and token counts share the same sentence without aggregate markers
    same_sentence_as_req = (
        request_count is not None
        and req_sent_idx is not None
        and ((in_sent_idx == req_sent_idx) or (out_sent_idx == req_sent_idx))
    )

    if request_count is not None and (has_per_request_indicator or same_sentence_as_req) and not has_explicit_daily_tokens:
        # Kind: per_request
        if t_in_val is None or t_in_val <= 0:
            validation_notes.append("Missing prompt token volume per request (e.g. input tokens, prompt length)")
        if t_out_val is None or t_out_val <= 0:
            validation_notes.append("Missing completion token volume per request (e.g. completion tokens, generated reply length)")

        volume_payload = {
            "kind": "per_request",
            "requests": request_count,
            "requests_period": req_period,
            "active_hours_per_day": active_hours,
            "active_days_per_week": active_days,
            "prompt_tokens_per_request": t_in_val or 0.0,
            "completion_tokens_per_request": t_out_val or 0.0,
        }
    else:
        # Kind: daily_totals
        global_period = "day"
        m_global_p = re.search(_OPT_TIME_PERIOD, sched_text, re.I)
        if m_global_p:
            gp_raw = m_global_p.group(1) or m_global_p.group(2) or m_global_p.group(3)
            global_period = normalize_period(gp_raw, default="day")

        p_in = normalize_period(in_period_str, default=global_period)
        p_out = normalize_period(out_period_str, default=global_period)

        if (t_in_val is None or t_in_val <= 0) and (t_out_val is None or t_out_val <= 0):
            validation_notes.append("Missing workload volume (no request count or daily token totals found)")
        elif t_out_val is None or t_out_val <= 0:
            validation_notes.append("Missing completion token volume")
        elif t_in_val is None or t_in_val <= 0:
            validation_notes.append("Missing prompt token volume")

        volume_payload = {
            "kind": "daily_totals",
            "prompt_tokens": t_in_val or 0.0,
            "completion_tokens": t_out_val or 0.0,
            "prompt_period": p_in,
            "completion_period": p_out,
            "period": p_in or p_out or global_period,
            "active_hours_per_day": active_hours,
            "active_days_per_week": active_days,
        }

    raw_intermediate = {
        "model_mention": model_id,
        "precision": precision,
        "utilization_percent": (utilization * 100.0) if (is_util_stated and utilization is not None) else None,
        "utilization": utilization if is_util_stated else None,
        "utilization_invalid": bool(util_note),
        "latency_s": latency_s,
        "volume": volume_payload,
        "validation_notes": validation_notes,
    }

    return normalize_workload(raw_intermediate, original_text=text, extraction_method="rules", conn=conn)
