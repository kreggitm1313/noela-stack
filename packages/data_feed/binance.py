"""Binance public REST klines — no API key required."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Sequence

from data_feed.cache import CandleCache
from data_feed.models import OHLCV

# Spot public endpoints (fallback chain)
ENDPOINTS = (
    "https://api.binance.com",
    "https://data-api.binance.vision",
)

INTERVALS = {
    "1m",
    "3m",
    "5m",
    "15m",
    "30m",
    "1h",
    "2h",
    "4h",
    "6h",
    "8h",
    "12h",
    "1d",
    "3d",
    "1w",
    "1M",
}


class BinanceFeed:
    """Fetch OHLCV from Binance spot public API with optional disk cache."""

    def __init__(
        self,
        cache: CandleCache | None = None,
        use_cache: bool = True,
        timeout: float = 20.0,
        base_url: str | None = None,
    ) -> None:
        self.cache = cache or CandleCache()
        self.use_cache = use_cache
        self.timeout = timeout
        self.base_url = base_url

    def fetch_ohlcv(
        self,
        symbol: str,
        interval: str,
        *,
        limit: int = 500,
        start_ms: int | None = None,
        end_ms: int | None = None,
        force_refresh: bool = False,
    ) -> list[OHLCV]:
        symbol = symbol.upper().replace("/", "")
        if interval not in INTERVALS:
            raise ValueError(f"unsupported interval {interval}; use one of {sorted(INTERVALS)}")

        limit = max(1, min(int(limit), 1000))

        if self.use_cache and not force_refresh and start_ms is None and end_ms is None:
            cached = self.cache.load(symbol, interval)
            if cached and len(cached) >= min(limit, 50):
                return cached[-limit:]

        bars = self._fetch_paginated(symbol, interval, limit, start_ms, end_ms)

        if self.use_cache and bars and start_ms is None:
            self.cache.save(symbol, interval, bars)
        return bars

    def _fetch_paginated(
        self,
        symbol: str,
        interval: str,
        limit: int,
        start_ms: int | None,
        end_ms: int | None,
    ) -> list[OHLCV]:
        """Fetch up to `limit` bars; paginate if limit > 1000 already capped."""
        # Single request is enough for limit<=1000
        raw = self._request_klines(symbol, interval, limit=limit, start_ms=start_ms, end_ms=end_ms)
        return [OHLCV.from_binance_kline(r) for r in raw]

    def _request_klines(
        self,
        symbol: str,
        interval: str,
        *,
        limit: int,
        start_ms: int | None = None,
        end_ms: int | None = None,
    ) -> list:
        params: dict[str, str | int] = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        if start_ms is not None:
            params["startTime"] = int(start_ms)
        if end_ms is not None:
            params["endTime"] = int(end_ms)

        query = urllib.parse.urlencode(params)
        bases = (self.base_url,) if self.base_url else ENDPOINTS
        last_err: Exception | None = None

        for base in bases:
            if not base:
                continue
            url = f"{base}/api/v3/klines?{query}"
            try:
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": "noela-stack/0.1"},
                    method="GET",
                )
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                if not isinstance(data, list):
                    raise RuntimeError(f"unexpected response: {data!r}")
                return data
            except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
                last_err = exc
                time.sleep(0.2)
                continue

        raise RuntimeError(f"Binance klines failed for {symbol} {interval}: {last_err}")
