"""Synthetic OHLCV for offline tests (no network)."""

from __future__ import annotations

import math
import random
from datetime import datetime, timedelta, timezone

from data_feed.models import OHLCV


class SyntheticFeed:
    def __init__(self, seed: int = 42) -> None:
        self.seed = seed

    def fetch_ohlcv(
        self,
        symbol: str = "SYNTHUSDT",
        interval: str = "5m",
        *,
        limit: int = 500,
        start_ms: int | None = None,
        end_ms: int | None = None,
        start_price: float = 100.0,
    ) -> list[OHLCV]:
        rng = random.Random(self.seed + hash(symbol) % 10_000)
        minutes = {
            "1m": 1,
            "5m": 5,
            "15m": 15,
            "1h": 60,
            "4h": 240,
            "1d": 1440,
        }.get(interval, 5)

        start = datetime.now(timezone.utc) - timedelta(minutes=minutes * limit)
        if start_ms:
            start = datetime.fromtimestamp(start_ms / 1000, tz=timezone.utc)

        bars: list[OHLCV] = []
        price = start_price
        for i in range(limit):
            # mild trend + noise + occasional liquidity wicks
            drift = 0.0003 * math.sin(i / 25)
            shock = rng.gauss(0, 0.002)
            if i % 47 == 0:
                shock -= 0.012  # sweep low
            if i % 53 == 0:
                shock += 0.012  # sweep high
            o = price
            c = max(0.01, price * (1 + drift + shock))
            h = max(o, c) * (1 + abs(rng.gauss(0, 0.0015)))
            l = min(o, c) * (1 - abs(rng.gauss(0, 0.0015)))
            if i % 47 == 0:
                l = min(l, c * 0.985)
            if i % 53 == 0:
                h = max(h, c * 1.015)
            vol = 1000 + abs(rng.gauss(0, 200)) + (800 if i % 47 == 0 or i % 53 == 0 else 0)
            ts = start + timedelta(minutes=minutes * i)
            bars.append(
                OHLCV(
                    ts=ts,
                    open=o,
                    high=h,
                    low=l,
                    close=c,
                    volume=vol,
                    close_ts=ts + timedelta(minutes=minutes),
                )
            )
            price = c
        return bars
