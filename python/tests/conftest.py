# SPDX-License-Identifier: MIT
from __future__ import annotations

import importlib.util
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

import pytest

HAS_SCIPY = importlib.util.find_spec("scipy") is not None
needs_scipy = pytest.mark.skipif(not HAS_SCIPY, reason="SciPy not installed (pip install sixitem[full])")


def half_up(x: Fraction, places: int = 2) -> str:
    """Round an exact fraction half up, the paper's display convention."""
    d = Decimal(x.numerator) / Decimal(x.denominator)
    return str(d.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


try:
    from hypothesis import settings

    settings.register_profile("sixitem", deadline=None)
    settings.load_profile("sixitem")
except ImportError:  # pragma: no cover
    pass
