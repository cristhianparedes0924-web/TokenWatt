"""Data schemas for GenAI Workload Sizing Assistant."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class ExtractedWorkload:
    """Structured workload parameters extracted from plain English.

    Adheres to SPEC Section 7.
    """

    model_id: str | None = None
    tokens_in_per_day: float = 0.0
    tokens_out_per_day: float = 0.0
    utilization: float | None = 0.50
    utilization_assumed: bool = False
    precision: str = "fp16"
    target_latency_s: float | None = None
    tier: str | None = None
    confidence: float = 1.0
    extraction_method: str = "rules"
    notes: str | None = None
    audit_formula: str | None = None
    raw_volume: dict[str, Any] | None = None

    @property
    def total_tokens(self) -> float:
        """Total daily token volume (prompt + completion)."""
        return self.tokens_in_per_day + self.tokens_out_per_day

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        return asdict(self)

    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), indent=2)
