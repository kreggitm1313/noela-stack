"""Pretty + JSON reports for backtest results."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backtest.engine import BacktestResult


def result_to_dict(result: BacktestResult) -> dict[str, Any]:
    return {
        "config": {
            "symbol": result.config.symbol,
            "interval": result.config.interval,
            "warmup": result.config.warmup,
            "starting_equity": result.config.starting_equity,
            "min_confluence": result.config.min_confluence,
            "max_positions": result.config.max_positions,
            "cooldown_bars": result.config.cooldown_bars,
            "require_sweep_reclaim": result.config.require_sweep_reclaim,
        },
        "metrics": result.metrics.to_dict(),
        "signals_seen": result.signals_seen,
        "signals_taken": result.signals_taken,
        "bars": result.bars,
        "notes": result.notes,
        "trades": [
            {
                "id": t.id,
                "side": t.side.value,
                "entry": t.entry_price,
                "exit": t.exit_price,
                "pnl": round(t.realized_pnl, 4),
                "confluence": t.confluence,
                "exit_reason": t.exit_reason,
                "entry_ts": t.entry_ts.isoformat(),
                "exit_ts": t.exit_ts.isoformat() if t.exit_ts else None,
                "hits": t.hits,
            }
            for t in result.trades
        ],
        "equity_curve": result.equity_curve,
    }


def save_report(result: BacktestResult, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result_to_dict(result), indent=2), encoding="utf-8")
    return path


def print_report(result: BacktestResult, show_trades: int = 10) -> None:
    print(result.summary())
    if not result.trades:
        print("No closed trades.")
        return
    print(f"\nLast {min(show_trades, len(result.trades))} trades:")
    for t in result.trades[-show_trades:]:
        exit_s = f"{t.exit_price:.4g}" if t.exit_price is not None else "-"
        print(
            f"  {t.entry_ts.date()} {t.side.value:5} entry={t.entry_price:.4g} "
            f"exit={exit_s} pnl={t.realized_pnl:+.2f} "
            f"conf={t.confluence:.0f} ({t.exit_reason})"
        )
