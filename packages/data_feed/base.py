"""Abstract data feed interface."""

from __future__ import annotations

from typing import Protocol, Sequence

from data_feed.models import OHLCV


class DataFeed(Protocol):
    def fetch_ohlcv(
        self,
        symbol: str,
        interval: str,
        *,
        limit: int = 500,
        start_ms: int | None = None,
        end_ms: int | None = None,
    ) -> Sequence[OHLCV]:
        """Return oldest→newest OHLCV bars."""
        ...
