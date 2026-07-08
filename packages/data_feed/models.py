"""OHLCV bar model shared by feeds and backtest."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from noela_v2.liquidity import Candle


@dataclass(slots=True)
class OHLCV:
    ts: datetime  # open time UTC
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0
    close_ts: datetime | None = None

    def to_candle(self) -> Candle:
        return Candle(
            open=self.open,
            high=self.high,
            low=self.low,
            close=self.close,
            volume=self.volume,
        )

    @classmethod
    def from_binance_kline(cls, row: list) -> "OHLCV":
        # [open_time, o, h, l, c, vol, close_time, ...]
        return cls(
            ts=datetime.fromtimestamp(int(row[0]) / 1000, tz=timezone.utc),
            open=float(row[1]),
            high=float(row[2]),
            low=float(row[3]),
            close=float(row[4]),
            volume=float(row[5]),
            close_ts=datetime.fromtimestamp(int(row[6]) / 1000, tz=timezone.utc),
        )

    def to_row(self) -> dict:
        return {
            "ts": self.ts.isoformat(),
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "close_ts": self.close_ts.isoformat() if self.close_ts else None,
        }

    @classmethod
    def from_row(cls, row: dict) -> "OHLCV":
        ts = row["ts"]
        if isinstance(ts, str):
            ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        close_ts = row.get("close_ts")
        if isinstance(close_ts, str):
            close_ts = datetime.fromisoformat(close_ts.replace("Z", "+00:00"))
        return cls(
            ts=ts,
            open=float(row["open"]),
            high=float(row["high"]),
            low=float(row["low"]),
            close=float(row["close"]),
            volume=float(row.get("volume", 0)),
            close_ts=close_ts,
        )
