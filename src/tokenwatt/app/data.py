"""Data access for the dashboard: DB connection, freshness, sync, offers, benchmarks."""

from __future__ import annotations

import json
import os
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

from tokenwatt.fetchers import FetchError  # noqa: F401  (re-exported for callers)
from tokenwatt.fetchers.openrouter import fetch_models, parse_models
from tokenwatt.fetchers.vastai import fetch_offers, parse_offers
from tokenwatt.models import GpuOffer
from tokenwatt.storage import (
    find_feasible_offers,
    init_db,
    load_reference_csvs,
    log_fetch,
    upsert_models,
    upsert_offers,
)

_PKG_ROOT = Path(__file__).resolve().parents[3]
ROOT = (
    _PKG_ROOT
    if (_PKG_ROOT / "data").exists()
    else (Path.cwd() if (Path.cwd() / "data").exists() else _PKG_ROOT)
)
_DEFAULT_DB_PATH = ROOT / "tokenwatt.db"
DB_PATH = Path(os.environ.get("TOKENWATT_DB", _DEFAULT_DB_PATH))
_IMPORT_DB_PATH = DB_PATH
REF_DIR = ROOT / "data" / "reference"
SAMPLES_DIR = ROOT / "data" / "samples"


def _resolve_db_path() -> Path:
    """Honor monkeypatched data.DB_PATH first, otherwise TOKENWATT_DB or default."""
    if DB_PATH != _IMPORT_DB_PATH:
        return DB_PATH
    return Path(os.environ.get("TOKENWATT_DB", _DEFAULT_DB_PATH))


def connect() -> sqlite3.Connection:
    """Open the DB (creating the schema) and seed it offline if it is empty."""
    conn = init_db(_resolve_db_path())
    conn.row_factory = sqlite3.Row
    n = conn.execute("SELECT COUNT(*) FROM api_models").fetchone()[0]
    if n == 0:
        sync_offline(conn)
    return conn


def sync_offline(conn: sqlite3.Connection) -> str:
    """Load reference CSVs and the saved sample JSON files (no network)."""
    if REF_DIR.exists():
        load_reference_csvs(conn, REF_DIR)
    parts = []
    for pattern, parse, upsert, label in (
        ("openrouter*.json", parse_models, lambda c, x: upsert_models(c, x, provider="openrouter-sample"), "models"),
        ("vastai*.json", parse_offers, upsert_offers, "GPU offers"),
    ):
        files = sorted(SAMPLES_DIR.glob(pattern))
        if files:
            payload = json.loads(files[-1].read_text(encoding="utf-8"))
            count = upsert(conn, parse(payload))
            log_fetch(conn, str(files[-1].relative_to(ROOT)), 200, count, 0.0)
            parts.append(f"{count} {label}")
    return "Loaded offline sample: " + ", ".join(parts) if parts else "No sample files found."


def sync_live(conn: sqlite3.Connection) -> tuple[bool, str]:
    """Sync both live APIs. On failure the cached rows stay untouched."""
    ok, msgs = True, []
    for name, fetch, parse, upsert, endpoint in (
        ("OpenRouter models", fetch_models, parse_models,
         lambda c, x: upsert_models(c, x, provider="openrouter"), "https://openrouter.ai/api/v1/models"),
        ("Vast.ai offers", fetch_offers, parse_offers, upsert_offers,
         "https://console.vast.ai/api/v0/bundles/?q={}"),
    ):
        t0 = time.time()
        try:
            count = upsert(conn, parse(fetch()))
            log_fetch(conn, endpoint, 200, count, time.time() - t0)
            msgs.append(f"{name}: {count} records")
        except Exception as exc:  # network down, HTTP error, bad payload
            ok = False
            msgs.append(f"{name}: failed ({type(exc).__name__}: {exc})")
    return ok, "; ".join(msgs)


@dataclass
class Freshness:
    last_sync: str | None
    source: str  # "live" | "offline sample" | "unknown"
    n_models: int
    n_offers: int


def freshness(conn: sqlite3.Connection) -> Freshness:
    row = conn.execute(
        "SELECT timestamp, endpoint FROM fetch_log ORDER BY id DESC LIMIT 1"
    ).fetchone()
    prov = conn.execute(
        "SELECT provider FROM api_models GROUP BY provider ORDER BY MAX(updated_at) DESC LIMIT 1"
    ).fetchone()
    if prov and prov[0] == "openrouter":
        source = "live"
    elif prov and "sample" in prov[0]:
        source = "offline sample"
    else:
        source = "unknown"
    return Freshness(
        last_sync=row["timestamp"] if row else None,
        source=source,
        n_models=conn.execute("SELECT COUNT(*) FROM api_models").fetchone()[0],
        n_offers=conn.execute("SELECT COUNT(*) FROM gpu_offers").fetchone()[0],
    )


def self_hostable_models(conn: sqlite3.Connection):
    """Models whose parameter count is known (needed for VRAM sizing)."""
    from tokenwatt.storage import list_models

    return [m for m in list_models(conn) if m.params_b]


def _latest_offer_snapshot(conn: sqlite3.Connection) -> str | None:
    row = conn.execute("SELECT MAX(fetched_at) FROM gpu_offers WHERE dph_total > 0").fetchone()
    return row[0] if (row and row[0] is not None) else None


def gpu_names(conn: sqlite3.Connection) -> list[str]:
    latest = _latest_offer_snapshot(conn)
    if latest is None:
        return []
    return [r[0] for r in conn.execute(
        "SELECT DISTINCT gpu_name FROM gpu_offers "
        "WHERE gpu_name IS NOT NULL AND dph_total > 0 AND fetched_at = ? ORDER BY gpu_name",
        (latest,),
    )]


def gpu_counts(conn: sqlite3.Connection, gpu: str) -> list[int]:
    latest = _latest_offer_snapshot(conn)
    if latest is None:
        return []
    return [r[0] for r in conn.execute(
        "SELECT DISTINCT num_gpus FROM gpu_offers "
        "WHERE gpu_name = ? AND dph_total > 0 AND fetched_at = ? ORDER BY num_gpus",
        (gpu, latest),
    )]


def tdp_watts(conn: sqlite3.Connection, gpu: str) -> tuple[float, bool]:
    """(TDP per GPU, found_in_table). Falls back to 400 W when the GPU is unknown."""
    row = conn.execute("SELECT tdp_watts FROM gpu_specs WHERE gpu_name = ?", (gpu,)).fetchone()
    return (float(row[0]), True) if row else (400.0, False)


def grid_regions(conn: sqlite3.Connection) -> list[tuple[str, float]]:
    return [(r[0], float(r[1])) for r in conn.execute(
        "SELECT region, kg_co2_per_kwh FROM grid_intensity ORDER BY region")]


MIN_RELIABILITY = 0.95


def pick_offer(conn: sqlite3.Connection, gpu: str, n_gpus: int, required_gb: float) -> tuple[GpuOffer | None, str]:
    """Cheapest offer for exactly this GPU name and GPU count; returns (offer, note).

    Delegates to ``storage.find_feasible_offers`` so the dashboard honors the latest
    successful fetch snapshot, reliability >= 0.95 (with relaxation fallback note),
    and infeasible-VRAM reporting while returning ``(None, "")`` when no matching
    offer exists in the database.
    """
    if not gpu or n_gpus is None or n_gpus <= 0:
        return None, ""

    selection = find_feasible_offers(
        conn,
        min_vram_gb=required_gb,
        gpu_name=gpu,
        num_gpus=n_gpus,
        min_reliability=MIN_RELIABILITY,
    )
    offer = selection.offer
    rule_lower = selection.rule_text.lower()

    # find_feasible_offers falls back to a synthetic id=0 estimate when no DB offer exists
    # for (gpu, n_gpus); the UI expects (None, "") so it can display a missing-offer error.
    if offer is None or (
        offer.id == 0
        and ("default specification estimate" in rule_lower or "fallback estimate" in rule_lower)
    ):
        return None, ""

    if "infeasible vram" in rule_lower or offer.total_vram_gb < required_gb:
        return offer, ""

    if "reliability >= 0.00" in rule_lower or (
        offer.reliability is None or offer.reliability < MIN_RELIABILITY
    ):
        rel_desc = f"{offer.reliability}" if offer.reliability is not None else "unknown"
        note = (
            f"No offer with reliability >= {MIN_RELIABILITY:.2f}; "
            f"using the cheapest that fits (reliability {rel_desc})."
        )
        return offer, note

    return offer, ""


@dataclass
class Throughput:
    tps: float | None
    label: str  # "verified" | "proxy" | "user assumption"
    detail: str
    source_url: str | None = None


def lookup_throughput(
    conn: sqlite3.Connection,
    gpu: str,
    params_b: float,
    n_gpus: int,
    model_id: str | None = None,
    precision: str | None = None,
) -> Throughput:
    """Look up benchmark throughput for the selection using engine.benchmarks."""
    from tokenwatt.engine.benchmarks import lookup as engine_lookup

    match = engine_lookup(
        conn,
        gpu_name=gpu,
        params_b=params_b,
        num_gpus=n_gpus,
        precision=precision,
        model_id=model_id,
    )
    if match:
        if match.differences:
            detail = f"Proxy match ({', '.join(match.differences)}): {match.source_label}"
        else:
            detail = f"{match.source_label} ({match.metric_scope})"
        return Throughput(match.tokens_per_second, match.label, detail, match.source_url)
    return Throughput(None, "user assumption", "No benchmark in the database for this model or GPU.")
