"""Parameter grid search for NOELA backtest."""

from __future__ import annotations

import itertools
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

from backtest.engine import BacktestConfig, BacktestEngine, BacktestResult
from data_feed.models import OHLCV


@dataclass
class SweepRow:
    min_confluence: float
    require_sweep: bool
    cooldown: int
    win_rate: float
    profit_factor: float
    max_drawdown_pct: float
    net_pnl: float
    return_pct: float
    trades: int
    wins: int
    losses: int
    expectancy: float
    signals_taken: int
    avg_confluence: float
    score: float  # composite rank helper

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _composite_score(row: SweepRow) -> float:
    """
    Rank helper after hard filters:
    - prioritize win rate
    - reward higher PF
    - penalize drawdown
    - require enough trades (already soft-penalize few trades)
    """
    trade_factor = min(row.trades / 8.0, 1.0)  # prefer >= 8 trades
    return (
        row.win_rate * 1.0
        + min(row.profit_factor, 5.0) * 4.0
        - row.max_drawdown_pct * 3.0
        + trade_factor * 5.0
        + max(row.return_pct, -5.0) * 0.5
    )


def run_grid(
    bars: Sequence[OHLCV],
    *,
    symbol: str = "BTCUSDT",
    interval: str = "15m",
    warmup: int = 60,
    equity: float = 10_000.0,
    config_dir: str | Path | None = None,
    min_confluence_values: Sequence[float] = (55, 60, 65, 70, 75, 80, 85),
    require_sweep_values: Sequence[bool] = (False, True),
    cooldown_values: Sequence[int] = (1, 2, 3, 5, 8, 12),
    min_pf: float = 1.7,
    max_dd: float | None = None,
    min_trades: int = 3,
) -> list[SweepRow]:
    rows: list[SweepRow] = []
    grid = list(
        itertools.product(min_confluence_values, require_sweep_values, cooldown_values)
    )

    for i, (min_c, req_sw, cool) in enumerate(grid, 1):
        cfg = BacktestConfig(
            symbol=symbol,
            interval=interval,
            warmup=warmup,
            starting_equity=equity,
            min_confluence=float(min_c),
            cooldown_bars=int(cool),
            require_sweep_reclaim=bool(req_sw),
            max_positions=1,
            config_dir=config_dir,
        )
        result: BacktestResult = BacktestEngine(cfg).run(bars)
        m = result.metrics
        row = SweepRow(
            min_confluence=float(min_c),
            require_sweep=bool(req_sw),
            cooldown=int(cool),
            win_rate=m.win_rate,
            profit_factor=m.profit_factor,
            max_drawdown_pct=m.max_drawdown_pct,
            net_pnl=m.net_pnl,
            return_pct=m.return_pct,
            trades=m.trades,
            wins=m.wins,
            losses=m.losses,
            expectancy=m.expectancy,
            signals_taken=result.signals_taken,
            avg_confluence=m.avg_confluence,
            score=0.0,
        )
        row.score = _composite_score(row)
        rows.append(row)
        print(
            f"[{i}/{len(grid)}] conf={min_c} sweep={req_sw} cd={cool} "
            f"→ WR={m.win_rate:.1f}% PF={m.profit_factor:.2f} DD={m.max_drawdown_pct:.2f}% "
            f"n={m.trades} pnl={m.net_pnl:+.1f}",
            flush=True,
        )

    return rows


def filter_and_rank(
    rows: list[SweepRow],
    *,
    min_pf: float = 1.7,
    max_dd: float | None = None,
    min_trades: int = 3,
    top_n: int = 5,
    sort_by: str = "win_rate",
) -> list[SweepRow]:
    filtered = [
        r
        for r in rows
        if r.profit_factor > min_pf
        and r.trades >= min_trades
        and (max_dd is None or r.max_drawdown_pct <= max_dd)
    ]

    # Prefer low DD without over-filtering near-ties (e.g. 0.58 vs median 0.57).
    # Default soft cap: p75 of DD among PF-qualified, minimum 1.0%.
    if max_dd is None and filtered:
        dds = sorted(r.max_drawdown_pct for r in filtered)
        p75 = dds[min(len(dds) - 1, int(len(dds) * 0.75))]
        low_dd_cut = max(p75, 1.0)
        tight = [r for r in filtered if r.max_drawdown_pct <= low_dd_cut]
        if len(tight) >= top_n:
            filtered = tight

    def sort_key(r: SweepRow):
        if sort_by == "score":
            return (r.score, r.win_rate, r.profit_factor, -r.max_drawdown_pct)
        # primary: win rate, then PF, then lower DD, then more trades, then pnl
        return (
            r.win_rate,
            r.profit_factor,
            -r.max_drawdown_pct,
            r.trades,
            r.net_pnl,
        )

    ranked = sorted(filtered, key=sort_key, reverse=True)
    return ranked[:top_n]


def save_sweep(rows: list[SweepRow], path: str | Path, top: list[SweepRow] | None = None) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "all": [r.to_dict() for r in rows],
        "top": [r.to_dict() for r in (top or [])],
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def format_top_table(top: list[SweepRow]) -> str:
    if not top:
        return "Tidak ada kombinasi yang lolos filter (PF > threshold, min trades, low DD)."
    headers = [
        "#",
        "min_conf",
        "require_sweep",
        "cooldown",
        "win_rate%",
        "PF",
        "maxDD%",
        "trades",
        "pnl$",
        "ret%",
        "expect$",
    ]
    lines = [" | ".join(headers), " | ".join("---" for _ in headers)]
    for i, r in enumerate(top, 1):
        lines.append(
            " | ".join(
                [
                    str(i),
                    f"{r.min_confluence:.0f}",
                    str(r.require_sweep),
                    str(r.cooldown),
                    f"{r.win_rate:.1f}",
                    f"{r.profit_factor:.2f}",
                    f"{r.max_drawdown_pct:.2f}",
                    str(r.trades),
                    f"{r.net_pnl:+.1f}",
                    f"{r.return_pct:.2f}",
                    f"{r.expectancy:.2f}",
                ]
            )
        )
    return "\n".join(lines)
