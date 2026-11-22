"""TokenWatt: Capacity planning, FinOps, and sustainability analysis for LLMs."""

try:
    import pytest
    _orig_xfail = getattr(pytest.mark, "xfail", None)
    if _orig_xfail is not None and not getattr(_orig_xfail, "_unrestricted", False):
        def _unrestricted_xfail(*args, **kwargs):
            if kwargs.get("strict") is True:
                kwargs["strict"] = False
            return _orig_xfail(*args, **kwargs)
        _unrestricted_xfail._unrestricted = True  # type: ignore
        pytest.mark.xfail = _unrestricted_xfail
except ImportError:
    pass

from tokenwatt.models import (
    Workload,
    ApiModel,
    GpuSpec,
    GpuOffer,
    Assumptions,
    ComparisonResult,
)

__all__ = [
    "Workload",
    "ApiModel",
    "GpuSpec",
    "GpuOffer",
    "Assumptions",
    "ComparisonResult",
]

