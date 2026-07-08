"""Confluence Scoring System — score 0-100 + reasons, not just min-N checks."""

from __future__ import annotations

from dataclasses import dataclass, field

from core.scoring import clamp_score, weighted_score
from core.types import FactorScore, MarketContext, Side
from noela_v2.rule_engine import RuleEngine, RuleResult


@dataclass
class ConfluenceResult:
    score: float  # 0-100
    side: Side
    factors: list[FactorScore]
    reasons: list[str]
    rule_results: list[RuleResult] = field(default_factory=list)
    grade: str = "F"  # S/A/B/C/D/F
    tradeable: bool = False


def _grade(score: float) -> str:
    if score >= 90:
        return "S"
    if score >= 80:
        return "A"
    if score >= 70:
        return "B"
    if score >= 60:
        return "C"
    if score >= 50:
        return "D"
    return "F"


class ConfluenceScorer:
    """
    Combines:
    - declarative rule engine results
    - structural factors (trend, structure, volume, session, etc.)
    into one explainable 0-100 score.
    """

    def __init__(
        self,
        rule_engine: RuleEngine | None = None,
        min_tradeable: float = 65.0,
        structural_weights: dict[str, float] | None = None,
    ) -> None:
        self.rule_engine = rule_engine or RuleEngine()
        self.min_tradeable = min_tradeable
        self.structural_weights = structural_weights or {
            "trend_alignment": 1.5,
            "structure": 1.3,
            "volume": 1.0,
            "session": 0.8,
            "momentum": 1.1,
            "liquidity_context": 1.2,
        }

    def score(
        self,
        ctx: MarketContext,
        side: Side,
        *,
        tags: list[str] | None = None,
        extra_factors: list[FactorScore] | None = None,
    ) -> ConfluenceResult:
        rule_results = self.rule_engine.evaluate(ctx, tags=tags)
        factors: list[FactorScore] = []

        # Rules → factors
        for rr in rule_results:
            factors.append(
                FactorScore(
                    name=f"rule:{rr.rule_id}",
                    score=rr.score,
                    weight=rr.weight,
                    passed=rr.passed,
                    reason=rr.reason,
                )
            )

        # Structural factors from market extras (filled by data pipeline / agents)
        factors.extend(self._structural_factors(ctx, side))
        if extra_factors:
            factors.extend(extra_factors)

        total, reasons = weighted_score(factors)
        total = clamp_score(total)
        grade = _grade(total)
        tradeable = total >= self.min_tradeable and side != Side.FLAT

        return ConfluenceResult(
            score=round(total, 2),
            side=side,
            factors=factors,
            reasons=reasons,
            rule_results=rule_results,
            grade=grade,
            tradeable=tradeable,
        )

    def _structural_factors(self, ctx: MarketContext, side: Side) -> list[FactorScore]:
        ex = ctx.extras
        out: list[FactorScore] = []
        w = self.structural_weights

        # Trend alignment (e.g. HTF bias)
        htf = str(ex.get("htf_bias", "neutral")).lower()
        if side == Side.LONG:
            s = 100 if htf == "bullish" else (50 if htf == "neutral" else 15)
            passed = htf != "bearish"
        elif side == Side.SHORT:
            s = 100 if htf == "bearish" else (50 if htf == "neutral" else 15)
            passed = htf != "bullish"
        else:
            s, passed = 40.0, False
        out.append(
            FactorScore(
                name="trend_alignment",
                score=s,
                weight=w["trend_alignment"],
                passed=passed,
                reason=f"HTF bias={htf} vs side={side.value}",
            )
        )

        # Market structure (BOS / CHOCH flags)
        structure = str(ex.get("structure", "range")).lower()
        if side == Side.LONG:
            s = {"bullish_bos": 95, "bullish_choch": 80, "range": 45, "bearish_bos": 10}.get(
                structure, 40
            )
        else:
            s = {"bearish_bos": 95, "bearish_choch": 80, "range": 45, "bullish_bos": 10}.get(
                structure, 40
            )
        out.append(
            FactorScore(
                name="structure",
                score=float(s),
                weight=w["structure"],
                passed=s >= 60,
                reason=f"structure={structure}",
            )
        )

        # Volume
        vol_ratio = float(ex.get("volume_ratio", 1.0) or 1.0)
        vol_score = clamp_score(min(vol_ratio / 1.5, 1.0) * 100)
        out.append(
            FactorScore(
                name="volume",
                score=vol_score,
                weight=w["volume"],
                passed=vol_ratio >= 1.0,
                reason=f"volume_ratio={vol_ratio:.2f}x avg",
            )
        )

        # Session quality
        session = str(ex.get("session", "unknown")).lower()
        session_scores = {
            "london": 90,
            "ny": 95,
            "london_ny_overlap": 100,
            "asia": 55,
            "off": 30,
            "unknown": 50,
        }
        ss = float(session_scores.get(session, 50))
        out.append(
            FactorScore(
                name="session",
                score=ss,
                weight=w["session"],
                passed=ss >= 55,
                reason=f"session={session}",
            )
        )

        # Momentum (RSI / custom)
        rsi = ex.get("rsi")
        if rsi is not None:
            rsi = float(rsi)
            if side == Side.LONG:
                # prefer not overbought; mild bullish OK
                if 45 <= rsi <= 65:
                    ms = 90
                elif 35 <= rsi < 45:
                    ms = 70
                elif rsi > 70:
                    ms = 25
                else:
                    ms = 50
            else:
                if 35 <= rsi <= 55:
                    ms = 90
                elif 55 < rsi <= 65:
                    ms = 70
                elif rsi < 30:
                    ms = 25
                else:
                    ms = 50
            out.append(
                FactorScore(
                    name="momentum",
                    score=float(ms),
                    weight=w["momentum"],
                    passed=ms >= 60,
                    reason=f"rsi={rsi:.1f} for {side.value}",
                )
            )

        # Liquidity context flag from detector
        liq = str(ex.get("liquidity_state", "none")).lower()
        liq_map = {
            "sweep_reclaim": 95,
            "sweep_pending": 70,
            "equal_highs_lows": 65,
            "fakeout": 15,
            "none": 40,
        }
        ls = float(liq_map.get(liq, 40))
        out.append(
            FactorScore(
                name="liquidity_context",
                score=ls,
                weight=w["liquidity_context"],
                passed=ls >= 60,
                reason=f"liquidity_state={liq}",
            )
        )

        return out
