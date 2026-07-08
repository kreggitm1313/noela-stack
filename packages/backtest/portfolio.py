"""Portfolio + trade ledger for backtests."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import uuid4

from core.types import Side


@dataclass
class Trade:
    id: str
    symbol: str
    side: Side
    entry_price: float
    entry_ts: datetime
    stop_loss: float
    take_profits: list[float]
    partial_fracs: list[float]  # aligned with TPs; remainder trail/exit on last or SL
    size_units: float  # original units
    risk_usd: float
    confluence: float
    reason: str = ""
    # runtime
    remaining_units: float = 0.0
    realized_pnl: float = 0.0
    exit_price: float | None = None
    exit_ts: datetime | None = None
    exit_reason: str | None = None
    status: str = "open"  # open | closed
    hits: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.remaining_units <= 0:
            self.remaining_units = self.size_units


@dataclass
class EquityPoint:
    ts: datetime
    equity: float
    drawdown_pct: float


class Portfolio:
    def __init__(self, starting_equity: float = 10_000.0) -> None:
        self.starting_equity = starting_equity
        self.cash = starting_equity
        self.open_trades: list[Trade] = []
        self.closed_trades: list[Trade] = []
        self.equity_curve: list[EquityPoint] = []
        self.peak_equity = starting_equity

    @property
    def equity(self) -> float:
        # mark-to-market not included for simplicity (flat when open uses entry notionally)
        return self.cash

    def mark(self, ts: datetime) -> None:
        eq = self.equity
        self.peak_equity = max(self.peak_equity, eq)
        dd = 0.0 if self.peak_equity <= 0 else (self.peak_equity - eq) / self.peak_equity * 100
        self.equity_curve.append(EquityPoint(ts=ts, equity=eq, drawdown_pct=dd))

    def open_trade(
        self,
        *,
        symbol: str,
        side: Side,
        entry_price: float,
        entry_ts: datetime,
        stop_loss: float,
        take_profits: list[float],
        size_units: float,
        risk_usd: float,
        confluence: float,
        partial_fracs: list[float] | None = None,
        reason: str = "",
        metadata: dict | None = None,
    ) -> Trade:
        if partial_fracs is None:
            n = max(len(take_profits), 1)
            partial_fracs = [1.0 / n] * n
        # normalize fracs to sum <= 1
        s = sum(partial_fracs) or 1.0
        partial_fracs = [f / s for f in partial_fracs]
        trade = Trade(
            id=str(uuid4())[:8],
            symbol=symbol,
            side=side,
            entry_price=entry_price,
            entry_ts=entry_ts,
            stop_loss=stop_loss,
            take_profits=list(take_profits),
            partial_fracs=partial_fracs,
            size_units=size_units,
            remaining_units=size_units,
            risk_usd=risk_usd,
            confluence=confluence,
            reason=reason,
            metadata=metadata or {},
        )
        self.open_trades.append(trade)
        return trade

    def _pnl(self, side: Side, entry: float, exit_px: float, units: float) -> float:
        if side == Side.LONG:
            return (exit_px - entry) * units
        return (entry - exit_px) * units

    def close_units(
        self,
        trade: Trade,
        price: float,
        ts: datetime,
        units: float,
        reason: str,
    ) -> float:
        units = min(units, trade.remaining_units)
        if units <= 0:
            return 0.0
        pnl = self._pnl(trade.side, trade.entry_price, price, units)
        trade.remaining_units -= units
        trade.realized_pnl += pnl
        self.cash += pnl
        trade.hits.append(
            {"ts": ts.isoformat(), "price": price, "units": units, "pnl": pnl, "reason": reason}
        )
        if trade.remaining_units <= 1e-12:
            trade.remaining_units = 0.0
            trade.status = "closed"
            trade.exit_price = price
            trade.exit_ts = ts
            trade.exit_reason = reason
            self.open_trades = [t for t in self.open_trades if t.id != trade.id]
            self.closed_trades.append(trade)
        return pnl

    def force_close_all(self, price: float, ts: datetime, reason: str = "eod") -> None:
        for trade in list(self.open_trades):
            self.close_units(trade, price, ts, trade.remaining_units, reason)
