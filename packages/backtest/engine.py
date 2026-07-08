"""Bar-walk backtest engine wired to NOELA sniper + risk manager."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

from core.decision_log import DecisionLogger
from core.types import Side
from data_feed.features import FeatureEngine
from data_feed.models import OHLCV
from noela_v2.risk_manager import RiskConfig, RiskManager
from noela_v2.sniper import NoelaSniper
from noela_v2.rule_engine import RuleEngine

from backtest.metrics import PerformanceMetrics, compute_metrics
from backtest.portfolio import Portfolio, Trade


@dataclass
class BacktestConfig:
    symbol: str = "BTCUSDT"
    interval: str = "5m"
    warmup: int = 60
    starting_equity: float = 10_000.0
    min_confluence: float = 65.0
    max_positions: int = 1
    cooldown_bars: int = 3  # bars to wait after close before re-entry
    use_partials: bool = True
    decision_log: bool = False
    log_path: str | None = None
    config_dir: str | Path | None = None
    # If True, only trade when liquidity state is sweep_reclaim (stricter)
    require_sweep_reclaim: bool = False


@dataclass
class BacktestResult:
    config: BacktestConfig
    metrics: PerformanceMetrics
    trades: list[Trade]
    equity_curve: list[dict[str, Any]]
    signals_seen: int
    signals_taken: int
    bars: int
    notes: list[str] = field(default_factory=list)

    def summary(self) -> str:
        m = self.metrics
        lines = [
            f"=== Backtest {self.config.symbol} {self.config.interval} ===",
            f"Bars: {self.bars} | Warmup: {self.config.warmup}",
            f"Signals seen: {self.signals_seen} | Taken: {self.signals_taken}",
            f"Trades: {m.trades} (W{m.wins}/L{m.losses}) | Win rate: {m.win_rate:.1f}%",
            f"Net PnL: ${m.net_pnl:.2f} ({m.return_pct:.2f}%)",
            f"Profit factor: {m.profit_factor:.2f} | Expectancy: ${m.expectancy:.2f}",
            f"Max DD: {m.max_drawdown_pct:.2f}% | Avg confluence: {m.avg_confluence:.1f}",
            f"Equity: ${m.starting_equity:.2f} → ${m.ending_equity:.2f}",
            f"Long/Short: {m.long_trades}/{m.short_trades}",
        ]
        for n in self.notes:
            lines.append(f"Note: {n}")
        return "\n".join(lines)


class BacktestEngine:
    """
    Walk bars left→right:
    1) Manage open trades vs bar OHLC (SL / TP / partials)
    2) After warmup, run NOELA analyze on lookback window
    3) If risk approved and slot free → open trade next-bar open style (same bar close as fill for simplicity)
    """

    def __init__(self, config: BacktestConfig | None = None, sniper: NoelaSniper | None = None) -> None:
        self.config = config or BacktestConfig()
        self.features = FeatureEngine()
        logger = DecisionLogger(self.config.log_path if self.config.decision_log else None)
        if sniper is not None:
            self.sniper = sniper
        elif self.config.config_dir:
            self.sniper = NoelaSniper.from_config_dir(self.config.config_dir, logger=logger)
        else:
            risk = RiskManager(
                RiskConfig(
                    account_equity=self.config.starting_equity,
                    min_confluence=self.config.min_confluence,
                )
            )
            self.sniper = NoelaSniper(logger=logger, risk=risk)
        # Keep risk equity in sync with config
        self.sniper.risk.config.account_equity = self.config.starting_equity
        self.sniper.risk.config.min_confluence = self.config.min_confluence
        self.sniper.risk.state.equity = self.config.starting_equity

    def run(self, bars: Sequence[OHLCV]) -> BacktestResult:
        cfg = self.config
        if len(bars) <= cfg.warmup + 2:
            raise ValueError(f"need > warmup+2 bars; got {len(bars)}, warmup={cfg.warmup}")

        portfolio = Portfolio(cfg.starting_equity)
        signals_seen = 0
        signals_taken = 0
        cooldown = 0
        notes: list[str] = []

        # Daily loss tracking (UTC day)
        day_key = None

        for i in range(len(bars)):
            bar = bars[i]

            # Reset daily PnL tracker on day change
            d = bar.ts.date().isoformat()
            if d != day_key:
                day_key = d
                # realized today approx from equity change not perfect; use risk state
                self.sniper.risk.state.realized_pnl_today = 0.0

            # 1) Manage open positions on this bar
            self._manage_open(portfolio, bar)

            # Sync risk equity with portfolio
            self.sniper.risk.state.equity = portfolio.equity
            self.sniper.risk.state.open_risk_usd = sum(t.risk_usd * (t.remaining_units / t.size_units) for t in portfolio.open_trades)

            portfolio.mark(bar.ts)

            if i < cfg.warmup:
                continue
            if cooldown > 0:
                cooldown -= 1
                continue
            if len(portfolio.open_trades) >= cfg.max_positions:
                continue

            window = bars[: i + 1]
            lookback = window[-(cfg.warmup) :]
            ctx = self.features.to_context(cfg.symbol, cfg.interval, lookback)
            candles = self.features.to_candles(lookback)

            # Fresh risk manager state for sizing (don't accumulate paper daily wrong)
            result = self.sniper.analyze(ctx, candles=candles)
            sig = result["signal"]
            risk = result["risk"]
            sweep = result.get("sweep")

            tradeable = (
                sig.side != Side.FLAT
                and sig.confidence >= cfg.min_confluence
                and risk.approved
                and sig.entry
                and sig.stop_loss
            )
            if cfg.require_sweep_reclaim:
                state = (sweep.liquidity_state if sweep else "") or sig.metadata.get("liquidity_state")
                tradeable = tradeable and state == "sweep_reclaim"

            if sig.side != Side.FLAT and sig.confidence >= cfg.min_confluence:
                signals_seen += 1

            if not tradeable:
                continue

            # Fill at current bar close (conservative alternative: next open)
            entry = bar.close
            # Adjust SL/TP distances relative to signal entry → map to actual fill
            assert sig.entry is not None and sig.stop_loss is not None
            offset = entry - sig.entry
            sl = sig.stop_loss + offset
            tps = [tp + offset for tp in sig.take_profits]

            partials = []
            if self.config.use_partials and risk.partial_targets:
                partials = [p["close_frac"] for p in risk.partial_targets]
            elif tps:
                partials = [1.0 / len(tps)] * len(tps)

            trade = portfolio.open_trade(
                symbol=cfg.symbol,
                side=sig.side,
                entry_price=entry,
                entry_ts=bar.ts,
                stop_loss=sl,
                take_profits=tps,
                size_units=risk.position_size_units,
                risk_usd=risk.risk_usd,
                confluence=sig.confidence,
                partial_fracs=partials or [1.0],
                reason="; ".join(sig.reasons[:2]),
                metadata={
                    "grade": sig.metadata.get("grade"),
                    "liquidity_state": sig.metadata.get("liquidity_state"),
                    "signal_id": sig.id,
                },
            )
            self.sniper.risk.register_fill(risk.risk_usd)
            signals_taken += 1
            cooldown = cfg.cooldown_bars
            _ = trade

        # Close leftovers at last close
        if portfolio.open_trades:
            n_open = len(portfolio.open_trades)
            last = bars[-1]
            portfolio.force_close_all(last.close, last.ts, reason="end_of_data")
            notes.append(f"force-closed {n_open} open position(s) at end of series")

        metrics = compute_metrics(
            cfg.starting_equity,
            portfolio.closed_trades,
            portfolio.equity_curve,
            ending_equity=portfolio.equity,
        )
        curve = [
            {"ts": p.ts.isoformat(), "equity": p.equity, "drawdown_pct": p.drawdown_pct}
            for p in portfolio.equity_curve
        ]
        return BacktestResult(
            config=cfg,
            metrics=metrics,
            trades=portfolio.closed_trades,
            equity_curve=curve,
            signals_seen=signals_seen,
            signals_taken=signals_taken,
            bars=len(bars),
            notes=notes,
        )

    def _manage_open(self, portfolio: Portfolio, bar: OHLCV) -> None:
        for trade in list(portfolio.open_trades):
            # Intrabar path: conservative — stop checked before TP for same bar ambiguity
            if trade.side == Side.LONG:
                # Stop
                if bar.low <= trade.stop_loss:
                    portfolio.close_units(
                        trade, trade.stop_loss, bar.ts, trade.remaining_units, "stop_loss"
                    )
                    self.sniper.risk.register_close(trade.risk_usd, trade.realized_pnl)
                    continue
                # Partials / TPs
                for idx, tp in enumerate(list(trade.take_profits)):
                    if trade.remaining_units <= 0:
                        break
                    if bar.high >= tp:
                        frac = trade.partial_fracs[idx] if idx < len(trade.partial_fracs) else 0.0
                        # units for this TP based on original size
                        units = trade.size_units * frac
                        units = min(units, trade.remaining_units)
                        # If last TP, close all remaining
                        if idx == len(trade.take_profits) - 1:
                            units = trade.remaining_units
                        if units > 0:
                            portfolio.close_units(trade, tp, bar.ts, units, f"tp{idx+1}")
                        # remove hit tp so we don't re-hit
                        trade.take_profits[idx] = float("inf")
                if trade.status == "closed":
                    self.sniper.risk.register_close(trade.risk_usd, trade.realized_pnl)

            elif trade.side == Side.SHORT:
                if bar.high >= trade.stop_loss:
                    portfolio.close_units(
                        trade, trade.stop_loss, bar.ts, trade.remaining_units, "stop_loss"
                    )
                    self.sniper.risk.register_close(trade.risk_usd, trade.realized_pnl)
                    continue
                for idx, tp in enumerate(list(trade.take_profits)):
                    if trade.remaining_units <= 0:
                        break
                    if bar.low <= tp:
                        frac = trade.partial_fracs[idx] if idx < len(trade.partial_fracs) else 0.0
                        units = trade.size_units * frac
                        units = min(units, trade.remaining_units)
                        if idx == len(trade.take_profits) - 1:
                            units = trade.remaining_units
                        if units > 0:
                            portfolio.close_units(trade, tp, bar.ts, units, f"tp{idx+1}")
                        trade.take_profits[idx] = float("-inf")
                if trade.status == "closed":
                    self.sniper.risk.register_close(trade.risk_usd, trade.realized_pnl)
