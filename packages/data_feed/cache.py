"""Disk cache for OHLCV (CSV) — offline backtests without re-hitting API."""

from __future__ import annotations

import csv
from pathlib import Path

from data_feed.models import OHLCV


class CandleCache:
    def __init__(self, root: str | Path = "data/cache") -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def path_for(self, symbol: str, interval: str) -> Path:
        safe = symbol.upper().replace("/", "")
        return self.root / f"{safe}_{interval}.csv"

    def save(self, symbol: str, interval: str, bars: list[OHLCV]) -> Path:
        path = self.path_for(symbol, interval)
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(
                f,
                fieldnames=["ts", "open", "high", "low", "close", "volume", "close_ts"],
            )
            w.writeheader()
            for b in bars:
                w.writerow(b.to_row())
        return path

    def load(self, symbol: str, interval: str) -> list[OHLCV] | None:
        path = self.path_for(symbol, interval)
        if not path.exists():
            return None
        out: list[OHLCV] = []
        with path.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                out.append(OHLCV.from_row(row))
        return out

    def load_or_none(self, symbol: str, interval: str) -> list[OHLCV] | None:
        return self.load(symbol, interval)
