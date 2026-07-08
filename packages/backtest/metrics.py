"""Performance metrics from closed trades + equity curve."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from backtest.portfolio import EquityPoint, Trade


@dataclass
class PerformanceMetrics:
    starting_equity: float
    ending_equity: float
    net_pnl: float
    return_pct: float
    trades: int
    wins: int
    losses: int
    win_rate: float
    avg_win: float
    avg_loss: float
    profit_factor: float
    max_drawdown_pct: float
    avg_confluence: float
    expectancy: float
    long_trades: int
    short_trades: int
    avg_bars_held_proxy: float  # based on hit count as crude proxy if no bars

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compute_metrics(
    starting_equity: float,
    closed: list[Trade],
    equity_curve: list[EquityPoint],
    ending_equity: float | None = None,
) -> PerformanceMetrics:
    end_eq = ending_equity if ending_equity is not None else (
        equity_curve[-1].equity if equity_curve else starting_equity
    )
    net = end_eq - starting_equity
    ret = (net / starting_equity * 100) if starting_equity else 0.0

    wins_pnl = [t.realized_pnl for t in closed if t.realized_pnl > 0]
    losses_pnl = [t.realized_pnl for t in closed if t.realized_pnl <= 0]
    wins = len(wins_pnl)
    losses = len(losses_pnl)
    total = len(closed)
    win_rate = wins / total * 100 if total else 0.0
    avg_win = sum(wins_pnl) / wins if wins else 0.0
    avg_loss = sum(losses_pnl) / losses if losses else 0.0
    gross_win = sum(wins_pnl)
    gross_loss = abs(sum(losses_pnl))
    pf = gross_win / gross_loss if gross_loss > 0 else (float("inf") if gross_win > 0 else 0.0)
    max_dd = max((p.drawdown_pct for p in equity_curve), default=0.0)
    avg_conf = sum(t.confluence for t in closed) / total if total else 0.0
    expectancy = net / total if total else 0.0
    longs = sum(1 for t in closed if t.side.value == "long")
    shorts = sum(1 for t in closed if t.side.value == "short")
    avg_hits = sum(len(t.hits) for t in closed) / total if total else 0.0

    return PerformanceMetrics(
        starting_equity=round(starting_equity, 2),
        ending_equity=round(end_eq, 2),
        net_pnl=round(net, 2),
        return_pct=round(ret, 3),
        trades=total,
        wins=wins,
        losses=losses,
        win_rate=round(win_rate, 2),
        avg_win=round(avg_win, 2),
        avg_loss=round(avg_loss, 2),
        profit_factor=round(pf, 3) if pf != float("inf") else 999.0,
        max_drawdown_pct=round(max_dd, 3),
        avg_confluence=round(avg_conf, 2),
        expectancy=round(expectancy, 2),
        long_trades=longs,
        short_trades=shorts,
        avg_bars_held_proxy=round(avg_hits, 2),
    )
