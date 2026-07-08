"""Feature engineering: RSI, ATR, volume ratio, HTF bias, session, structure."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Sequence

from core.types import MarketContext, Timeframe
from data_feed.models import OHLCV
from noela_v2.liquidity import Candle

TF_MAP = {
    "1m": Timeframe.M1,
    "5m": Timeframe.M5,
    "15m": Timeframe.M15,
    "1h": Timeframe.H1,
    "4h": Timeframe.H4,
    "1d": Timeframe.D1,
}


@dataclass
class FeatureSnapshot:
    price: float
    atr: float
    rsi: float
    volume_ratio: float
    htf_bias: str
    structure: str
    session: str
    extras: dict


class FeatureEngine:
    def __init__(
        self,
        atr_period: int = 14,
        rsi_period: int = 14,
        vol_period: int = 20,
        structure_lookback: int = 20,
    ) -> None:
        self.atr_period = atr_period
        self.rsi_period = rsi_period
        self.vol_period = vol_period
        self.structure_lookback = structure_lookback

    def compute(self, bars: Sequence[OHLCV]) -> FeatureSnapshot:
        if len(bars) < max(self.atr_period, self.rsi_period, 5) + 1:
            last = bars[-1] if bars else None
            price = last.close if last else 0.0
            return FeatureSnapshot(
                price=price,
                atr=price * 0.005 if price else 0.0,
                rsi=50.0,
                volume_ratio=1.0,
                htf_bias="neutral",
                structure="range",
                session=self.session_from_ts(last.ts) if last else "unknown",
                extras={},
            )

        closes = [b.close for b in bars]
        atr = self.atr(bars, self.atr_period)
        rsi = self.rsi(closes, self.rsi_period)
        vol_ratio = self.volume_ratio(bars, self.vol_period)
        htf = self.htf_bias(closes)
        structure = self.structure(closes, self.structure_lookback)
        session = self.session_from_ts(bars[-1].ts)
        price = bars[-1].close

        return FeatureSnapshot(
            price=price,
            atr=atr,
            rsi=rsi,
            volume_ratio=vol_ratio,
            htf_bias=htf,
            structure=structure,
            session=session,
            extras={
                "atr": atr,
                "rsi": rsi,
                "volume_ratio": vol_ratio,
                "htf_bias": htf,
                "structure": structure,
                "session": session,
            },
        )

    def to_context(
        self,
        symbol: str,
        interval: str,
        bars: Sequence[OHLCV],
        extra_extras: dict | None = None,
    ) -> MarketContext:
        feat = self.compute(bars)
        extras = dict(feat.extras)
        if extra_extras:
            extras.update(extra_extras)
        tf = TF_MAP.get(interval, Timeframe.M5)
        return MarketContext(
            symbol=symbol.upper(),
            timeframe=tf,
            price=feat.price,
            atr=feat.atr,
            high=bars[-1].high,
            low=bars[-1].low,
            open=bars[-1].open,
            volume=bars[-1].volume,
            timestamp=bars[-1].ts,
            extras=extras,
        )

    def to_candles(self, bars: Sequence[OHLCV]) -> list[Candle]:
        return [b.to_candle() for b in bars]

    @staticmethod
    def atr(bars: Sequence[OHLCV], period: int = 14) -> float:
        if len(bars) < 2:
            return 0.0
        trs: list[float] = []
        for i in range(1, len(bars)):
            h, l, pc = bars[i].high, bars[i].low, bars[i - 1].close
            tr = max(h - l, abs(h - pc), abs(l - pc))
            trs.append(tr)
        window = trs[-period:]
        return sum(window) / len(window) if window else 0.0

    @staticmethod
    def rsi(closes: Sequence[float], period: int = 14) -> float:
        if len(closes) < period + 1:
            return 50.0
        gains = 0.0
        losses = 0.0
        for i in range(-period, 0):
            diff = closes[i] - closes[i - 1]
            if diff >= 0:
                gains += diff
            else:
                losses -= diff
        avg_gain = gains / period
        avg_loss = losses / period
        if avg_loss == 0:
            return 100.0 if avg_gain > 0 else 50.0
        rs = avg_gain / avg_loss
        return 100.0 - (100.0 / (1.0 + rs))

    @staticmethod
    def volume_ratio(bars: Sequence[OHLCV], period: int = 20) -> float:
        if not bars:
            return 1.0
        window = list(bars)[-period - 1 : -1] or list(bars)[:-1]
        if not window:
            return 1.0
        avg = sum(b.volume for b in window) / len(window)
        if avg <= 0:
            return 1.0
        return bars[-1].volume / avg

    @staticmethod
    def htf_bias(closes: Sequence[float], fast: int = 10, slow: int = 30) -> str:
        if len(closes) < slow:
            if len(closes) < 5:
                return "neutral"
            ret = closes[-1] / closes[0] - 1
            if ret > 0.01:
                return "bullish"
            if ret < -0.01:
                return "bearish"
            return "neutral"
        sma_f = sum(closes[-fast:]) / fast
        sma_s = sum(closes[-slow:]) / slow
        if sma_f > sma_s * 1.001:
            return "bullish"
        if sma_f < sma_s * 0.999:
            return "bearish"
        return "neutral"

    @staticmethod
    def structure(closes: Sequence[float], lookback: int = 20) -> str:
        window = list(closes)[-lookback:]
        if len(window) < 5:
            return "range"
        ret = window[-1] / window[0] - 1
        # simple HH/HL vs LL/LH via thirds
        mid = len(window) // 2
        first_max, first_min = max(window[:mid]), min(window[:mid])
        second_max, second_min = max(window[mid:]), min(window[mid:])
        if second_max > first_max and second_min > first_min and ret > 0.005:
            return "bullish_bos"
        if second_max < first_max and second_min < first_min and ret < -0.005:
            return "bearish_bos"
        if ret > 0.01:
            return "bullish_choch"
        if ret < -0.01:
            return "bearish_choch"
        return "range"

    @staticmethod
    def session_from_ts(ts: datetime) -> str:
        hour = ts.utctimetuple().tm_hour
        if 0 <= hour < 7:
            return "asia"
        if 7 <= hour < 12:
            return "london"
        if 12 <= hour < 16:
            return "london_ny_overlap"
        if 16 <= hour < 21:
            return "ny"
        return "off"
