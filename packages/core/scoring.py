"""Scoring helpers used by confluence + safety engines."""

from __future__ import annotations

from core.types import FactorScore


def clamp_score(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, value))


def weighted_score(factors: list[FactorScore]) -> tuple[float, list[str]]:
    """Return (0-100 score, human-readable reasons)."""
    if not factors:
        return 0.0, ["no factors provided"]

    total_w = sum(f.weight for f in factors)
    if total_w <= 0:
        return 0.0, ["all factor weights are zero"]

    raw = sum(f.score * f.weight for f in factors) / total_w
    reasons = [f"{f.name}: {f.score:.0f}/100 — {f.reason}" for f in factors]
    return clamp_score(raw), reasons


def pass_rate(factors: list[FactorScore]) -> float:
    if not factors:
        return 0.0
    return sum(1 for f in factors if f.passed) / len(factors)
