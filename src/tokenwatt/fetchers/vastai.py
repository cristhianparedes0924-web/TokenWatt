"""Vast.ai Bundles & Offers API client and response parser."""

from __future__ import annotations
import math
import time
from typing import Any
import requests

from tokenwatt.models import GpuOffer
from tokenwatt.fetchers import FetchError

VASTAI_BUNDLES_URL = "https://console.vast.ai/api/v0/bundles/?q={}"


def parse_offers(payload: dict[str, Any]) -> list[GpuOffer]:
    """Parse raw Vast.ai JSON response into structured GpuOffer instances.

    Converts GPU VRAM from megabytes (MB) to gigabytes (GB) via division by 1024.
    Rejects malformed, missing, non-positive, or non-finite dph_total and gpu_ram.

    Args:
        payload: Decoded JSON dictionary from Vast.ai bundles API.

    Returns:
        List of parsed GpuOffer instances.
    """
    if not isinstance(payload, dict):
        return []
    raw_offers = payload.get("offers")
    if not isinstance(raw_offers, list):
        return []

    offers: list[GpuOffer] = []
    for item in raw_offers:
        if not isinstance(item, dict):
            continue
        offer_id = item.get("id")
        if offer_id is None:
            continue
        try:
            offer_id_int = int(offer_id)
        except (ValueError, TypeError):
            continue

        gpu_name = str(item.get("gpu_name") or "").strip()
        if not gpu_name:
            continue

        try:
            num_gpus = int(item.get("num_gpus") or 1)
            if num_gpus <= 0:
                continue
        except (ValueError, TypeError):
            continue

        # Check dph_total (must be positive finite number)
        dph_raw = item.get("dph_total")
        if dph_raw is None:
            continue
        try:
            dph_total = float(dph_raw)
        except (ValueError, TypeError):
            continue
        if not math.isfinite(dph_total) or dph_total <= 0:
            continue

        # Check gpu_ram (in MB, must be positive finite number)
        ram_raw = item.get("gpu_ram")
        if ram_raw is None:
            continue
        try:
            gpu_ram_mb = float(ram_raw)
        except (ValueError, TypeError):
            continue
        if not math.isfinite(gpu_ram_mb) or gpu_ram_mb <= 0:
            continue
        # SPEC Section 3.2: whole-card rounding M_gpu = round(gpu_ram_mb / 1024), M_node = num_gpus * M_gpu
        gpu_ram_gb = float(round(gpu_ram_mb / 1024.0))
        total_vram_gb = float(num_gpus * gpu_ram_gb)

        rel = item.get("reliability")
        try:
            reliability = float(rel) if rel is not None else None
            if reliability is not None and not math.isfinite(reliability):
                reliability = None
        except (ValueError, TypeError):
            reliability = None

        geo = item.get("geolocation")
        geolocation = str(geo).strip() if geo is not None else None

        offers.append(
            GpuOffer(
                id=offer_id_int,
                gpu_name=gpu_name,
                num_gpus=num_gpus,
                gpu_ram_gb=gpu_ram_gb,
                total_vram_gb=total_vram_gb,
                dph_total=dph_total,
                reliability=reliability,
                geolocation=geolocation,
            )
        )
    return offers


def fetch_offers(timeout: int = 20, retries: int = 3) -> dict[str, Any]:
    """Fetch live GPU offers from Vast.ai bundles API with exponential retries.

    Args:
        timeout: Request timeout in seconds (default 20).
        retries: Maximum number of attempts (default 3).

    Returns:
        Raw JSON dictionary response.

    Raises:
        FetchError: If all retries fail or status code is non-200.
    """
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json",
    }
    last_error: Exception | None = None

    for attempt in range(retries):
        t_start = time.time()
        try:
            resp = requests.get(VASTAI_BUNDLES_URL, headers=headers, timeout=timeout)
            if resp.status_code == 200:
                data = resp.json()
                if not isinstance(data, dict) or "offers" not in data or not isinstance(data["offers"], list):
                    err = FetchError("Invalid Vast.ai response envelope: expected dict with 'offers' list")
                    err.status_code = 200  # type: ignore
                    err.latency_sec = time.time() - t_start  # type: ignore
                    raise err
                return data
            elif resp.status_code == 429:
                retry_after = resp.headers.get("Retry-After")
                wait_sec = 0.05 * (2**attempt)
                if retry_after:
                    try:
                        wait_sec = max(wait_sec, float(retry_after))
                    except (ValueError, TypeError):
                        pass
                err = FetchError(f"Vast.ai rate limit HTTP 429 (Retry-After: {retry_after})")
                err.status_code = 429  # type: ignore
                err.latency_sec = time.time() - t_start  # type: ignore
                last_error = err
                if attempt < retries - 1:
                    time.sleep(min(wait_sec, 5.0))
                continue
            else:
                err = FetchError(f"Vast.ai returned HTTP {resp.status_code}: {resp.text[:200]}")
                err.status_code = resp.status_code  # type: ignore
                err.latency_sec = time.time() - t_start  # type: ignore
                last_error = err
                if attempt < retries - 1:
                    time.sleep(0.05 * (2**attempt))
                continue
        except requests.RequestException as e:
            err = FetchError(f"Vast.ai network request failed: {e}")
            err.status_code = getattr(getattr(e, "response", None), "status_code", 500)  # type: ignore
            err.latency_sec = time.time() - t_start  # type: ignore
            last_error = err
            if attempt < retries - 1:
                time.sleep(0.05 * (2**attempt))
            continue

    raise FetchError(
        f"Failed to fetch offers from Vast.ai after {retries} retries: {last_error}"
    )

