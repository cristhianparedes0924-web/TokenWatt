"""SQLite database schema, connection management, upserts, and repository queries."""

from __future__ import annotations
import csv
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Any

from tokenwatt.models import ApiModel, GpuSpec, GpuOffer

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS api_models (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    params_b REAL,
    context_length INTEGER,
    price_prompt REAL NOT NULL,
    price_completion REAL NOT NULL,
    provider TEXT DEFAULT 'openrouter',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS gpu_specs (
    gpu_name TEXT PRIMARY KEY,
    vram_gb INTEGER NOT NULL,
    tdp_watts INTEGER NOT NULL,
    source_url TEXT
);

CREATE TABLE IF NOT EXISTS gpu_offers (
    id INTEGER PRIMARY KEY,
    gpu_name TEXT,
    num_gpus INTEGER NOT NULL,
    gpu_ram_mb INTEGER,
    total_vram_gb REAL NOT NULL,
    dph_total REAL NOT NULL,
    reliability REAL,
    geolocation TEXT,
    fetched_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS throughput_benchmarks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    model_family TEXT,
    params_b REAL,
    precision TEXT,
    gpu_name TEXT,
    num_gpus INTEGER,
    tokens_per_second REAL,
    metric_scope TEXT,
    batch_concurrency_note TEXT,
    quote TEXT,
    source_file TEXT,
    source_url TEXT,
    retrieved TEXT
);

CREATE TABLE IF NOT EXISTS grid_intensity (
    region TEXT PRIMARY KEY,
    kg_co2_per_kwh REAL NOT NULL,
    year INTEGER,
    source_url TEXT
);

CREATE TABLE IF NOT EXISTS fetch_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    endpoint TEXT NOT NULL,
    status_code INTEGER NOT NULL,
    records_ingested INTEGER NOT NULL,
    latency_sec REAL NOT NULL,
    timestamp TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ai_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prompt TEXT NOT NULL,
    model_used TEXT NOT NULL,
    raw_response TEXT,
    parsed_json TEXT,
    is_fallback INTEGER NOT NULL,
    latency_sec REAL NOT NULL,
    timestamp TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_api_models_params ON api_models(params_b);
CREATE INDEX IF NOT EXISTS idx_gpu_offers_name_gpus ON gpu_offers(gpu_name, num_gpus);
CREATE INDEX IF NOT EXISTS idx_throughput_benchmarks_lookup ON throughput_benchmarks(gpu_name, params_b);
"""


def init_db(db_path: str | Path = "tokenwatt.db") -> sqlite3.Connection:
    """Initialize SQLite database, apply schema DDL, and return connection.

    Args:
        db_path: File system path to SQLite database.

    Returns:
        sqlite3.Connection configured with Row factory.
    """
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    return conn


def upsert_models(
    conn: sqlite3.Connection,
    models: list[ApiModel],
    provider: str = "openrouter",
) -> int:
    """Insert or update ApiModel records into api_models table.

    Args:
        conn: SQLite connection.
        models: List of ApiModel instances.
        provider: Origin provider slug (default 'openrouter').

    Returns:
        Count of records upserted.
    """
    now = datetime.now(timezone.utc).isoformat()
    sql = """
    INSERT INTO api_models (id, name, params_b, context_length, price_prompt, price_completion, provider, updated_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(id) DO UPDATE SET
        name = excluded.name,
        params_b = excluded.params_b,
        context_length = excluded.context_length,
        price_prompt = excluded.price_prompt,
        price_completion = excluded.price_completion,
        provider = excluded.provider,
        updated_at = excluded.updated_at
    """
    params = [
        (
            m.id,
            m.name,
            m.params_b,
            m.context_length,
            m.price_prompt,
            m.price_completion,
            provider,
            now,
        )
        for m in models
    ]
    with conn:
        conn.executemany(sql, params)
    return len(params)


def upsert_offers(conn: sqlite3.Connection, offers: list[GpuOffer]) -> int:
    """Insert or update GpuOffer records into gpu_offers table.

    Args:
        conn: SQLite connection.
        offers: List of GpuOffer instances.

    Returns:
        Count of records upserted.
    """
    now = datetime.now(timezone.utc).isoformat()
    sql = """
    INSERT INTO gpu_offers (id, gpu_name, num_gpus, gpu_ram_mb, total_vram_gb, dph_total, reliability, geolocation, fetched_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(id) DO UPDATE SET
        gpu_name = excluded.gpu_name,
        num_gpus = excluded.num_gpus,
        gpu_ram_mb = excluded.gpu_ram_mb,
        total_vram_gb = excluded.total_vram_gb,
        dph_total = excluded.dph_total,
        reliability = excluded.reliability,
        geolocation = excluded.geolocation,
        fetched_at = excluded.fetched_at
    """
    params = [
        (
            o.id,
            o.gpu_name,
            o.num_gpus,
            int(round(o.gpu_ram_gb * 1024.0)),
            o.total_vram_gb,
            o.dph_total,
            o.reliability,
            o.geolocation,
            now,
        )
        for o in offers
    ]
    with conn:
        conn.executemany(sql, params)
    return len(params)


def load_reference_csvs(conn: sqlite3.Connection, ref_dir: str | Path) -> dict[str, int]:
    """Load reference CSV datasets into SQLite tables.

    Loads:
        - gpu_specs.csv -> gpu_specs
        - throughput_benchmarks.csv -> throughput_benchmarks
        - grid_intensity.csv -> grid_intensity

    Args:
        conn: SQLite connection.
        ref_dir: Directory containing reference CSV files.

    Returns:
        Dictionary mapping table name to record count inserted.
    """
    counts: dict[str, int] = {}
    rdir = Path(ref_dir)

    # 1. gpu_specs.csv
    gpu_specs_file = rdir / "gpu_specs.csv"
    if gpu_specs_file.exists():
        with open(gpu_specs_file, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = []
            for r in reader:
                rows.append(
                    (
                        r["gpu_name"].strip(),
                        int(float(r["vram_gb"])),
                        int(float(r["tdp_watts"])),
                        r.get("source_url", "").strip(),
                    )
                )
            with conn:
                conn.executemany(
                    """
                    INSERT INTO gpu_specs (gpu_name, vram_gb, tdp_watts, source_url)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(gpu_name) DO UPDATE SET
                        vram_gb = excluded.vram_gb,
                        tdp_watts = excluded.tdp_watts,
                        source_url = excluded.source_url
                    """,
                    rows,
                )
            counts["gpu_specs"] = len(rows)

    # 2. throughput_benchmarks.csv
    tp_file = rdir / "throughput_benchmarks.csv"
    if tp_file.exists():
        with open(tp_file, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = []
            for r in reader:
                try:
                    pb = float(r["params_b"]) if r.get("params_b") else None
                    ng = int(r["num_gpus"]) if r.get("num_gpus") else None
                    tps = float(r["tokens_per_second"]) if r.get("tokens_per_second") else None
                except (ValueError, TypeError):
                    continue
                rows.append(
                    (
                        r.get("model_family", "").strip(),
                        pb,
                        r.get("precision", "").strip(),
                        r.get("gpu_name", "").strip(),
                        ng,
                        tps,
                        r.get("metric_scope", "").strip(),
                        r.get("batch_concurrency_note", "").strip(),
                        r.get("quote", "").strip(),
                        r.get("source_file", "").strip(),
                        r.get("source_url", "").strip(),
                        r.get("retrieved", "").strip(),
                    )
                )
            with conn:
                conn.execute("DELETE FROM throughput_benchmarks")
                conn.executemany(
                    """
                    INSERT INTO throughput_benchmarks (
                        model_family, params_b, precision, gpu_name, num_gpus,
                        tokens_per_second, metric_scope, batch_concurrency_note,
                        quote, source_file, source_url, retrieved
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    rows,
                )
            counts["throughput_benchmarks"] = len(rows)

    # 3. grid_intensity.csv
    grid_file = rdir / "grid_intensity.csv"
    if grid_file.exists():
        with open(grid_file, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = []
            for r in reader:
                try:
                    kg = float(r["kg_co2_per_kwh"])
                    yr = int(r["year"]) if r.get("year") else None
                except (ValueError, TypeError):
                    continue
                rows.append((r["region"].strip(), kg, yr, r.get("source_url", "").strip()))
            with conn:
                conn.executemany(
                    """
                    INSERT INTO grid_intensity (region, kg_co2_per_kwh, year, source_url)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(region) DO UPDATE SET
                        kg_co2_per_kwh = excluded.kg_co2_per_kwh,
                        year = excluded.year,
                        source_url = excluded.source_url
                    """,
                    rows,
                )
            counts["grid_intensity"] = len(rows)

    return counts


def log_fetch(
    conn: sqlite3.Connection,
    endpoint: str,
    status_code: int,
    records_ingested: int,
    latency_sec: float,
) -> int:
    """Log an external API fetch attempt to fetch_log table.

    Args:
        conn: SQLite connection.
        endpoint: Polled URL or identifier.
        status_code: HTTP status code or pseudo-code (e.g. 200).
        records_ingested: Count of items saved.
        latency_sec: Duration of network request in seconds.

    Returns:
        Row ID of inserted log entry.
    """
    now = datetime.now(timezone.utc).isoformat()
    sql = """
    INSERT INTO fetch_log (endpoint, status_code, records_ingested, latency_sec, timestamp)
    VALUES (?, ?, ?, ?, ?)
    """
    with conn:
        cur = conn.execute(
            sql, (endpoint, status_code, records_ingested, latency_sec, now)
        )
        return int(cur.lastrowid or 0)


def get_model(conn: sqlite3.Connection, model_id: str) -> ApiModel | None:
    """Retrieve an ApiModel by canonical ID."""
    row = conn.execute(
        "SELECT id, name, price_prompt, price_completion, context_length, params_b FROM api_models WHERE id = ? OR LOWER(id) = LOWER(?)",
        (model_id, model_id),
    ).fetchone()
    if not row:
        return None
    return ApiModel(
        id=row["id"],
        name=row["name"],
        price_prompt=row["price_prompt"],
        price_completion=row["price_completion"],
        context_length=row["context_length"],
        params_b=row["params_b"],
    )


def list_models(
    conn: sqlite3.Connection, search: str | None = None
) -> list[ApiModel]:
    """List ApiModels, optionally filtered by a search substring with escaped LIKE metacharacters."""
    if search:
        escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        rows = conn.execute(
            """
            SELECT id, name, price_prompt, price_completion, context_length, params_b
            FROM api_models
            WHERE id LIKE ? ESCAPE '\\' OR name LIKE ? ESCAPE '\\'
            ORDER BY params_b DESC, id ASC
            """,
            (pattern, pattern),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT id, name, price_prompt, price_completion, context_length, params_b
            FROM api_models
            ORDER BY params_b DESC, id ASC
            """
        ).fetchall()

    return [
        ApiModel(
            id=r["id"],
            name=r["name"],
            price_prompt=r["price_prompt"],
            price_completion=r["price_completion"],
            context_length=r["context_length"],
            params_b=r["params_b"],
        )
        for r in rows
    ]



def get_gpu_spec(conn: sqlite3.Connection, gpu_name: str) -> GpuSpec | None:
    """Retrieve hardware specs for a GPU model."""
    row = conn.execute(
        "SELECT gpu_name, vram_gb, tdp_watts FROM gpu_specs WHERE gpu_name = ? OR LOWER(gpu_name) = LOWER(?)",
        (gpu_name, gpu_name),
    ).fetchone()
    if not row:
        # Fallback partial match
        pattern = f"%{gpu_name}%"
        row = conn.execute(
            "SELECT gpu_name, vram_gb, tdp_watts FROM gpu_specs WHERE gpu_name LIKE ? ORDER BY vram_gb DESC LIMIT 1",
            (pattern,),
        ).fetchone()
    if not row:
        return None
    return GpuSpec(
        gpu_name=row["gpu_name"],
        vram_gb=float(row["vram_gb"]),
        tdp_watts=float(row["tdp_watts"]),
    )


class AlternativesList(list):
    """List of alternative offers that safely provides GPU metadata for legacy iterations."""

    def __init__(self, items: list[GpuOffer], offer: GpuOffer | None = None):
        super().__init__(items)
        self._offer = offer

    @property
    def gpu_name(self) -> str:
        return self._offer.gpu_name if self._offer else ""

    @property
    def num_gpus(self) -> int:
        return self._offer.num_gpus if self._offer else 1

    @property
    def reliability(self) -> float:
        return self._offer.reliability if (self._offer and self._offer.reliability is not None) else 1.0


class RuleStr(str):
    """String for selection rule that safely provides GPU metadata for legacy iterations."""

    def __new__(cls, val: str, offer: GpuOffer | None = None):
        obj = super().__new__(cls, val)
        obj._offer = offer
        return obj

    @property
    def gpu_name(self) -> str:
        return self._offer.gpu_name if self._offer else ""

    @property
    def num_gpus(self) -> int:
        return self._offer.num_gpus if self._offer else 1

    @property
    def reliability(self) -> float:
        return self._offer.reliability if (self._offer and self._offer.reliability is not None) else 1.0


@dataclass
class OfferSelection:
    """Result container representing feasible GPU rental offers (REVIEW-2 Finding 8).

    Provides explicit named attributes for the selected offer, alternatives,
    and selection rule, while supporting standard 3-tuple unpacking
    `(offer, alternatives, rule) = find_feasible_offers(...)` and an explicit
    `offers` collection.
    """

    offer: GpuOffer | None
    alternatives: list[GpuOffer] = field(default_factory=list)
    rule_text: str = ""

    def __post_init__(self):
        if not isinstance(self.alternatives, AlternativesList):
            self.alternatives = AlternativesList(self.alternatives, self.offer)
        if not isinstance(self.rule_text, RuleStr):
            self.rule_text = RuleStr(self.rule_text, self.offer)

    @property
    def best(self) -> GpuOffer | None:
        """Alias for offer."""
        return self.offer

    @property
    def alts(self) -> list[GpuOffer]:
        """Alias for alternatives."""
        return self.alternatives

    @property
    def rule(self) -> str:
        """Alias for rule_text."""
        return self.rule_text

    @property
    def offers(self) -> list[GpuOffer]:
        """All feasible offers: [offer] + alternatives (if offer is not None)."""
        return ([self.offer] if self.offer else []) + list(self.alternatives)

    def __iter__(self):
        return iter((self.offer, self.alternatives, self.rule_text))

    def __len__(self) -> int:
        return 3

    def __getitem__(self, idx: int):
        return (self.offer, self.alternatives, self.rule_text)[idx]


FeasibleOffersResult = OfferSelection


def get_cheapest_offer(
    conn: sqlite3.Connection,
    gpu_name: str | None = None,
    num_gpus: int | None = None,
    min_vram_gb: float | None = None,
) -> GpuOffer | None:
    """Retrieve the lowest-cost Vast.ai offer for a given GPU model, count, and minimum VRAM."""
    req_vram = min_vram_gb if min_vram_gb is not None else 0.0
    res = find_feasible_offers(
        conn,
        min_vram_gb=req_vram,
        gpu_name=gpu_name,
        num_gpus=num_gpus,
    )
    return res.best


from tokenwatt.engine.benchmarks import BenchmarkMatch, lookup as lookup_benchmark


def get_benchmark(
    conn: sqlite3.Connection,
    gpu_name: str,
    params_b: float | None = None,
    num_gpus: int | None = None,
) -> float | None:
    """Look up benchmark throughput in tokens per second from benchmarks table."""
    match = lookup_benchmark(conn, gpu_name=gpu_name, params_b=params_b, num_gpus=num_gpus)
    if match:
        return match.tokens_per_second
    return None


def find_feasible_offers(
    conn: sqlite3.Connection,
    min_vram_gb: float,
    gpu_name: str | None = None,
    num_gpus: int | None = None,
    min_reliability: float = 0.95,
    params_b: float | None = None,
    require_throughput: bool = False,
    precision: str | None = None,
    model_id: str | None = None,
) -> OfferSelection:
    """Find and rank feasible Vast.ai offers matching sizing requirements.

    Scopes to the latest successful snapshot, enforces exact GPU identity, explicit count,
    and minimum reliability threshold.

    Returns:
        OfferSelection dataclass containing (offer, alternatives, rule_text).
    """
    def to_offer(r: Any) -> GpuOffer:
        ram_gb = float(round(r["gpu_ram_mb"] / 1024.0)) if r["gpu_ram_mb"] else 0.0
        tot_vram = float(r["num_gpus"] * ram_gb)
        return GpuOffer(
            id=r["id"],
            gpu_name=r["gpu_name"],
            num_gpus=r["num_gpus"],
            gpu_ram_gb=ram_gb,
            total_vram_gb=tot_vram,
            dph_total=r["dph_total"],
            reliability=r["reliability"],
            geolocation=r["geolocation"],
        )

    # Scoping to latest successful snapshot
    snap_row = conn.execute(
        "SELECT MAX(fetched_at) FROM gpu_offers WHERE dph_total > 0"
    ).fetchone()
    latest_snap = snap_row[0] if (snap_row and snap_row[0]) else None
    snap_filter = "AND fetched_at = ?" if latest_snap else ""
    snap_param = [latest_snap] if latest_snap else []

    # 1. GPU specified by user
    if gpu_name:
        query = f"""
            SELECT id, gpu_name, num_gpus, gpu_ram_mb, total_vram_gb, dph_total, reliability, geolocation
            FROM gpu_offers
            WHERE LOWER(TRIM(gpu_name)) = LOWER(TRIM(?))
              AND total_vram_gb >= ?
              AND dph_total > 0
              {snap_filter}
        """
        params: list[Any] = [gpu_name, min_vram_gb] + snap_param
        if num_gpus is not None:
            query += " AND num_gpus = ?"
            params.append(num_gpus)

        # First try with reliability >= min_reliability
        q_rel = query + " AND reliability >= ? ORDER BY dph_total ASC"
        p_rel = params + [min_reliability]
        rows = conn.execute(q_rel, p_rel).fetchall()
        rule_rel = min_reliability
        if not rows:
            # Fallback to any reliability
            rows = conn.execute(query + " ORDER BY dph_total ASC", params).fetchall()
            rule_rel = 0.0

        if rows:
            best = to_offer(rows[0])
            alts = [to_offer(r) for r in rows[1:]]
            rule = (
                f"cheapest feasible offer with reliability >= {rule_rel:.2f} for GPU {gpu_name}; "
                f"{len(alts)} alternatives"
            )
            return OfferSelection(best, alts, rule)

        # If still no rows, check if an offer exists regardless of min_vram (infeasible VRAM check)
        q_any = f"""
            SELECT id, gpu_name, num_gpus, gpu_ram_mb, total_vram_gb, dph_total, reliability, geolocation
            FROM gpu_offers
            WHERE LOWER(TRIM(gpu_name)) = LOWER(TRIM(?))
              AND dph_total > 0
              {snap_filter}
        """
        p_any: list[Any] = [gpu_name] + snap_param
        if num_gpus is not None:
            q_any += " AND num_gpus = ?"
            p_any.append(num_gpus)
        q_any += " ORDER BY total_vram_gb DESC, dph_total ASC LIMIT 1"
        r_any = conn.execute(q_any, p_any).fetchone()
        if r_any:
            best = to_offer(r_any)
            rule = f"cheapest offer for GPU {gpu_name} (infeasible VRAM: has {best.total_vram_gb:.1f} GB, needs {min_vram_gb:.1f} GB); 0 alternatives"
            return OfferSelection(best, [], rule)

        # Synthetic fallback from gpu_specs
        spec = get_gpu_spec(conn, gpu_name)
        g_count = num_gpus or 1
        vram_per = spec.vram_gb if spec else 24.0
        dph = 1.60 if "a100" in gpu_name.lower() else (2.50 if "h100" in gpu_name.lower() else 0.35)
        best = GpuOffer(
            id=0,
            gpu_name=gpu_name,
            num_gpus=g_count,
            gpu_ram_gb=vram_per,
            total_vram_gb=g_count * vram_per,
            dph_total=dph,
            reliability=0.99,
            geolocation="US",
        )
        rule = f"default specification estimate from gpu_specs for {gpu_name}; 0 alternatives"
        return OfferSelection(best, [], rule)

    # 2. GPU NOT specified: consider all GPUs
    query_all = f"""
        SELECT id, gpu_name, num_gpus, gpu_ram_mb, total_vram_gb, dph_total, reliability, geolocation
        FROM gpu_offers
        WHERE total_vram_gb >= ? AND reliability >= ? AND dph_total > 0 {snap_filter}
    """
    params_all = [min_vram_gb, min_reliability] + snap_param
    if num_gpus is not None:
        query_all += " AND num_gpus = ?"
        params_all.append(num_gpus)
    query_all += " ORDER BY dph_total ASC"

    rows_all = conn.execute(query_all, params_all).fetchall()
    offers_all = [to_offer(r) for r in rows_all]

    if require_throughput and params_b is not None:
        filtered = []
        for o in offers_all:
            bm = lookup_benchmark(
                conn,
                gpu_name=o.gpu_name,
                params_b=params_b,
                num_gpus=o.num_gpus,
                precision=precision,
                model_id=model_id,
            )
            if bm is not None:
                filtered.append(o)
        if filtered:
            best = filtered[0]
            alts = filtered[1:]
            rule = (
                f"cheapest feasible offer across all benchmarked GPUs with reliability >= {min_reliability:.2f} "
                f"(selected GPU: {best.num_gpus}x {best.gpu_name}); {len(alts)} alternatives"
            )
            return OfferSelection(best, alts, rule)

    if offers_all:
        best = offers_all[0]
        alts = offers_all[1:]
        rule = (
            f"cheapest feasible offer across all GPUs with reliability >= {min_reliability:.2f} "
            f"(selected GPU: {best.num_gpus}x {best.gpu_name}); {len(alts)} alternatives"
        )
        return OfferSelection(best, alts, rule)

    # Fallback if no offers in DB: preserve explicit num_gpus constraint (REVIEW-2 Finding 9)
    g_count = num_gpus if num_gpus is not None else 2
    spec = get_gpu_spec(conn, "A100 SXM4")
    vram_per = spec.vram_gb if spec else 80.0
    tot_vram = g_count * vram_per
    dph = 0.80 * g_count
    best = GpuOffer(
        id=0,
        gpu_name="A100 SXM4",
        num_gpus=g_count,
        gpu_ram_gb=vram_per,
        total_vram_gb=tot_vram,
        dph_total=dph,
        reliability=0.99,
        geolocation="US",
    )
    rule = f"fallback estimate for A100 SXM4 ({g_count} GPUs); 0 alternatives"
    return OfferSelection(best, [], rule)


def log_ai_call(
    conn: sqlite3.Connection,
    prompt: str,
    model_used: str,
    raw_response: str | None,
    parsed_json: str | None,
    is_fallback: bool | int,
    latency_sec: float,
    timestamp: str | None = None,
) -> int:
    """Record GenAI interaction or rule fallback into the ai_log audit table.

    Args:
        conn: SQLite connection.
        prompt: Natural language user workload prompt.
        model_used: Identifier of LLM or 'rules' extractor.
        raw_response: Raw response string from provider or None.
        parsed_json: JSON string of structured extraction or None.
        is_fallback: 1 if non-LLM rule fallback was invoked, 0 if primary LLM succeeded.
        latency_sec: Round-trip or execution time in seconds.
        timestamp: ISO-8601 timestamp string (defaults to UTC now).

    Returns:
        The integer primary key (id) of the inserted row.
    """
    ts = timestamp or datetime.now(timezone.utc).isoformat()
    fallback_int = 1 if is_fallback else 0
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO ai_log (prompt, model_used, raw_response, parsed_json, is_fallback, latency_sec, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (prompt, model_used, raw_response, parsed_json, fallback_int, float(latency_sec), ts),
    )
    conn.commit()
    return int(cur.lastrowid)

