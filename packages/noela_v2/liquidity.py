"""Liquidity Sweep Detector + fakeout heuristics."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Sequence

from core.types import Side


class SweepType(str, Enum):
    SWEEP_HIGH = "sweep_high"  # took buy-side liquidity above highs
    SWEEP_LOW = "sweep_low"  # took sell-side liquidity below lows
    NONE = "none"


class SweepQuality(str, Enum):
    CLEAN = "clean"  # sweep + reclaim = high quality
    WEAK = "weak"  # partial reclaim
    FAKEOUT = "fakeout"  # continuation through liquidity, not a reverse setup
    PENDING = "pending"  # swept, waiting for reclaim


@dataclass
class Candle:
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


@dataclass
class SweepEvent:
    sweep_type: SweepType
    quality: SweepQuality
    level: float
    extreme: float  # wick extreme beyond level
    reclaim_price: float | None
    side_bias: Side  # expected trade side after sweep
    confidence: float  # 0-100
    is_fakeout: bool
    reasons: list[str] = field(default_factory=list)
    liquidity_state: str = "none"  # for confluence extras


class LiquiditySweepDetector:
    """
    Detects liquidity grabs around swing highs/lows.

    Heuristics:
    - Swing high/low from lookback pivots
    - Wick pierces level, body closes back inside (reclaim) → clean sweep
    - Close continues beyond level with volume → fakeout / continuation
    - Equal highs/lows cluster → higher liquidity magnet
    """

    def __init__(
        self,
        pivot_left: int = 2,
        pivot_right: int = 2,
        wick_min_pct: float = 0.05,  # min pierce beyond level as % of price
        reclaim_body_ratio: float = 0.5,  # body must close meaningfully back
        volume_spike: float = 1.3,
    ) -> None:
        self.pivot_left = pivot_left
        self.pivot_right = pivot_right
        self.wick_min_pct = wick_min_pct
        self.reclaim_body_ratio = reclaim_body_ratio
        self.volume_spike = volume_spike

    def detect(self, candles: Sequence[Candle]) -> SweepEvent:
        if len(candles) < self.pivot_left + self.pivot_right + 3:
            return SweepEvent(
                sweep_type=SweepType.NONE,
                quality=SweepQuality.PENDING,
                level=0.0,
                extreme=0.0,
                reclaim_price=None,
                side_bias=Side.FLAT,
                confidence=0.0,
                is_fakeout=False,
                reasons=["insufficient candles"],
                liquidity_state="none",
            )

        swing_highs = self._swing_highs(candles)
        swing_lows = self._swing_lows(candles)
        last = candles[-1]
        prev = candles[-2]
        avg_vol = self._avg_volume(candles[:-1], n=20)

        # Prefer most recent nearby swing levels
        sh = swing_highs[-1] if swing_highs else max(c.high for c in candles[:-1])
        sl = swing_lows[-1] if swing_lows else min(c.low for c in candles[:-1])

        equal_h = self._equal_levels([c.high for c in candles[-15:]], sh)
        equal_l = self._equal_levels([c.low for c in candles[-15:]], sl)

        # Check high sweep
        high_event = self._eval_high_sweep(last, prev, sh, avg_vol, equal_h)
        low_event = self._eval_low_sweep(last, prev, sl, avg_vol, equal_l)

        # Pick stronger signal
        candidates = [e for e in (high_event, low_event) if e.sweep_type != SweepType.NONE]
        if not candidates:
            state = "equal_highs_lows" if (equal_h or equal_l) else "none"
            return SweepEvent(
                sweep_type=SweepType.NONE,
                quality=SweepQuality.PENDING,
                level=sh if equal_h else sl,
                extreme=last.high if equal_h else last.low,
                reclaim_price=None,
                side_bias=Side.FLAT,
                confidence=30.0 if (equal_h or equal_l) else 0.0,
                is_fakeout=False,
                reasons=["no active sweep; liquidity pool may still be present"],
                liquidity_state=state,
            )
        return max(candidates, key=lambda e: e.confidence)

    def _eval_high_sweep(
        self,
        last: Candle,
        prev: Candle,
        level: float,
        avg_vol: float,
        equal: bool,
    ) -> SweepEvent:
        pierce = last.high - level
        min_pierce = level * (self.wick_min_pct / 100) if self.wick_min_pct < 1 else level * self.wick_min_pct
        # wick_min_pct treated as percent of price if < 1? We use as % points: 0.05 = 0.05%
        min_pierce = level * (self.wick_min_pct / 100.0)
        reasons: list[str] = []
        if pierce < min_pierce:
            return self._empty()

        reasons.append(f"wick pierced swing high {level:.6g} to {last.high:.6g}")
        if equal:
            reasons.append("equal highs → denser buy-side liquidity")

        closed_back = last.close < level
        body = abs(last.close - last.open)
        range_ = max(last.high - last.low, 1e-12)
        body_ratio = body / range_
        vol_ok = last.volume >= avg_vol * self.volume_spike if avg_vol > 0 else False

        # Continuation / fakeout: close above level + strong body + volume
        if last.close > level and body_ratio >= 0.55 and (vol_ok or last.close > prev.high):
            reasons.append("close held above level with strong body → FAKEOUT / continuation up")
            return SweepEvent(
                sweep_type=SweepType.SWEEP_HIGH,
                quality=SweepQuality.FAKEOUT,
                level=level,
                extreme=last.high,
                reclaim_price=None,
                side_bias=Side.LONG,  # momentum continuation, not reverse short
                confidence=72.0 + (8.0 if equal else 0.0),
                is_fakeout=True,
                reasons=reasons,
                liquidity_state="fakeout",
            )

        if closed_back and body_ratio >= self.reclaim_body_ratio * 0.5:
            conf = 80.0
            quality = SweepQuality.CLEAN
            if vol_ok:
                conf += 8
                reasons.append("volume spike on sweep candle")
            if equal:
                conf += 5
            if last.close < last.open:  # bearish reclaim
                conf += 5
                reasons.append("bearish close back below liquidity → short bias")
            reasons.append("reclaimed below high → clean sell-side setup")
            return SweepEvent(
                sweep_type=SweepType.SWEEP_HIGH,
                quality=quality,
                level=level,
                extreme=last.high,
                reclaim_price=last.close,
                side_bias=Side.SHORT,
                confidence=min(conf, 98.0),
                is_fakeout=False,
                reasons=reasons,
                liquidity_state="sweep_reclaim",
            )

        if pierce >= min_pierce and not closed_back:
            reasons.append("swept high but no reclaim yet")
            return SweepEvent(
                sweep_type=SweepType.SWEEP_HIGH,
                quality=SweepQuality.PENDING,
                level=level,
                extreme=last.high,
                reclaim_price=None,
                side_bias=Side.SHORT,
                confidence=55.0,
                is_fakeout=False,
                reasons=reasons,
                liquidity_state="sweep_pending",
            )

        reasons.append("weak / incomplete high sweep")
        return SweepEvent(
            sweep_type=SweepType.SWEEP_HIGH,
            quality=SweepQuality.WEAK,
            level=level,
            extreme=last.high,
            reclaim_price=last.close if closed_back else None,
            side_bias=Side.SHORT if closed_back else Side.FLAT,
            confidence=40.0,
            is_fakeout=False,
            reasons=reasons,
            liquidity_state="sweep_pending",
        )

    def _eval_low_sweep(
        self,
        last: Candle,
        prev: Candle,
        level: float,
        avg_vol: float,
        equal: bool,
    ) -> SweepEvent:
        pierce = level - last.low
        min_pierce = level * (self.wick_min_pct / 100.0)
        reasons: list[str] = []
        if pierce < min_pierce:
            return self._empty()

        reasons.append(f"wick pierced swing low {level:.6g} to {last.low:.6g}")
        if equal:
            reasons.append("equal lows → denser sell-side liquidity")

        closed_back = last.close > level
        body = abs(last.close - last.open)
        range_ = max(last.high - last.low, 1e-12)
        body_ratio = body / range_
        vol_ok = last.volume >= avg_vol * self.volume_spike if avg_vol > 0 else False

        if last.close < level and body_ratio >= 0.55 and (vol_ok or last.close < prev.low):
            reasons.append("close held below level with strong body → FAKEOUT / continuation down")
            return SweepEvent(
                sweep_type=SweepType.SWEEP_LOW,
                quality=SweepQuality.FAKEOUT,
                level=level,
                extreme=last.low,
                reclaim_price=None,
                side_bias=Side.SHORT,
                confidence=72.0 + (8.0 if equal else 0.0),
                is_fakeout=True,
                reasons=reasons,
                liquidity_state="fakeout",
            )

        if closed_back and body_ratio >= self.reclaim_body_ratio * 0.5:
            conf = 80.0
            if vol_ok:
                conf += 8
                reasons.append("volume spike on sweep candle")
            if equal:
                conf += 5
            if last.close > last.open:
                conf += 5
                reasons.append("bullish close back above liquidity → long bias")
            reasons.append("reclaimed above low → clean buy-side setup")
            return SweepEvent(
                sweep_type=SweepType.SWEEP_LOW,
                quality=SweepQuality.CLEAN,
                level=level,
                extreme=last.low,
                reclaim_price=last.close,
                side_bias=Side.LONG,
                confidence=min(conf, 98.0),
                is_fakeout=False,
                reasons=reasons,
                liquidity_state="sweep_reclaim",
            )

        if pierce >= min_pierce and not closed_back:
            reasons.append("swept low but no reclaim yet")
            return SweepEvent(
                sweep_type=SweepType.SWEEP_LOW,
                quality=SweepQuality.PENDING,
                level=level,
                extreme=last.low,
                reclaim_price=None,
                side_bias=Side.LONG,
                confidence=55.0,
                is_fakeout=False,
                reasons=reasons,
                liquidity_state="sweep_pending",
            )

        return SweepEvent(
            sweep_type=SweepType.SWEEP_LOW,
            quality=SweepQuality.WEAK,
            level=level,
            extreme=last.low,
            reclaim_price=last.close if closed_back else None,
            side_bias=Side.LONG if closed_back else Side.FLAT,
            confidence=40.0,
            is_fakeout=False,
            reasons=reasons + ["weak / incomplete low sweep"],
            liquidity_state="sweep_pending",
        )

    def _empty(self) -> SweepEvent:
        return SweepEvent(
            sweep_type=SweepType.NONE,
            quality=SweepQuality.PENDING,
            level=0.0,
            extreme=0.0,
            reclaim_price=None,
            side_bias=Side.FLAT,
            confidence=0.0,
            is_fakeout=False,
            reasons=[],
            liquidity_state="none",
        )

    def _swing_highs(self, candles: Sequence[Candle]) -> list[float]:
        out: list[float] = []
        L, R = self.pivot_left, self.pivot_right
        for i in range(L, len(candles) - R - 1):  # exclude last forming
            h = candles[i].high
            if all(h >= candles[i - j].high for j in range(1, L + 1)) and all(
                h > candles[i + j].high for j in range(1, R + 1)
            ):
                out.append(h)
        return out

    def _swing_lows(self, candles: Sequence[Candle]) -> list[float]:
        out: list[float] = []
        L, R = self.pivot_left, self.pivot_right
        for i in range(L, len(candles) - R - 1):
            lo = candles[i].low
            if all(lo <= candles[i - j].low for j in range(1, L + 1)) and all(
                lo < candles[i + j].low for j in range(1, R + 1)
            ):
                out.append(lo)
        return out

    @staticmethod
    def _avg_volume(candles: Sequence[Candle], n: int = 20) -> float:
        window = list(candles)[-n:]
        if not window:
            return 0.0
        return sum(c.volume for c in window) / len(window)

    @staticmethod
    def _equal_levels(levels: list[float], target: float, tol_pct: float = 0.05) -> bool:
        if target <= 0:
            return False
        tol = target * (tol_pct / 100.0)
        hits = sum(1 for x in levels if abs(x - target) <= tol)
        return hits >= 3
