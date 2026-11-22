"""Number formatting shared by the dashboard (same style as the CLI)."""

from __future__ import annotations


def money(x: float | None) -> str:
    """USD with 2 decimals, e.g. $1,152.00."""
    return "n/a" if x is None else f"${x:,.2f}"


def per_1m(x: float | None) -> str:
    """USD per 1M tokens with 4 decimals."""
    return "n/a" if x is None else f"${x:,.4f}"


def tokens(x: float | None) -> str:
    """Token count with thousands separators."""
    return "n/a" if x is None else f"{int(round(x)):,}"


def short_tokens(x: float) -> str:
    """Human shorthand: 20,000,000 -> 20M."""
    for div, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "k")):
        if abs(x) >= div:
            return f"{x / div:,.2f}".rstrip("0").rstrip(".") + suffix
    return f"{x:,.0f}"
