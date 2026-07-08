"""Risk Manager Agent — position size, partial profits, max daily loss."""

from __future__ import annotations

from dataclasses import dataclass, field

from core.types import RiskDecision, Side, Signal


@dataclass
class RiskConfig:
    account_equity: float = 10_000.0
    risk_per_trade_pct: float = 0.5  # % of equity
    max_risk_per_trade_pct: float = 1.0
    max_daily_loss_pct: float = 2.0
    max_open_risk_pct: float = 2.5
    min_rr: float = 1.5  # min reward:risk to first TP
    partials: list[tuple[float, float]] = field(
        default_factory=lambda: [(1.0, 0.4), (2.0, 0.3), (3.0, 0.3)]
    )  # (R-multiple, close fraction)
    max_position_usd: float | None = None
    min_confluence: float = 65.0
    block_on_fakeout: bool = True


@dataclass
class PortfolioState:
    equity: float
    realized_pnl_today: float = 0.0
    open_risk_usd: float = 0.0
    trades_today: int = 0


class RiskManager:
    """Separate risk agent — never trusts signal size, always recomputes."""

    name = "risk_guardian"

    def __init__(self, config: RiskConfig | None = None) -> None:
        self.config = config or RiskConfig()
        self.state = PortfolioState(equity=self.config.account_equity)

    def update_state(self, **kwargs: float | int) -> None:
        for k, v in kwargs.items():
            if hasattr(self.state, k):
                setattr(self.state, k, v)

    def evaluate(self, signal: Signal) -> RiskDecision:
        cfg = self.config
        reasons: list[str] = []
        equity = self.state.equity

        # Daily loss circuit breaker
        daily_loss_limit = equity * (cfg.max_daily_loss_pct / 100.0)
        if self.state.realized_pnl_today <= -daily_loss_limit:
            return RiskDecision(
                approved=False,
                max_daily_loss_hit=True,
                reasons=[
                    f"MAX DAILY LOSS hit: PnL today {self.state.realized_pnl_today:.2f} "
                    f"<= -{daily_loss_limit:.2f} ({cfg.max_daily_loss_pct}%)"
                ],
            )

        remaining_daily = daily_loss_limit + self.state.realized_pnl_today  # headroom

        if signal.side == Side.FLAT:
            return RiskDecision(approved=False, reasons=["side is FLAT — nothing to size"])

        if signal.confidence < cfg.min_confluence:
            return RiskDecision(
                approved=False,
                reasons=[
                    f"confluence {signal.confidence:.1f} < min {cfg.min_confluence}"
                ],
            )

        if cfg.block_on_fakeout and signal.metadata.get("is_fakeout"):
            return RiskDecision(
                approved=False,
                reasons=["blocked: liquidity event marked as FAKEOUT"],
            )

        entry = signal.entry
        sl = signal.stop_loss
        if entry is None or sl is None or entry <= 0 or sl <= 0:
            return RiskDecision(
                approved=False,
                reasons=["missing entry or stop_loss"],
            )

        stop_dist = abs(entry - sl)
        if stop_dist <= 0:
            return RiskDecision(approved=False, reasons=["stop distance is zero"])

        # RR check vs first TP
        if signal.take_profits:
            tp1 = signal.take_profits[0]
            reward = abs(tp1 - entry)
            rr = reward / stop_dist
            if rr < cfg.min_rr:
                return RiskDecision(
                    approved=False,
                    reasons=[f"RR {rr:.2f} < min {cfg.min_rr}"],
                )
            reasons.append(f"RR to TP1 = {rr:.2f}")
        else:
            reasons.append("no TP provided — sizing on SL risk only")

        # Position size from risk %
        risk_pct = min(cfg.risk_per_trade_pct, cfg.max_risk_per_trade_pct)
        # Scale risk slightly by confidence (65→100 maps to 0.7x→1.0x)
        conf_scale = 0.7 + 0.3 * min(max((signal.confidence - 65) / 35, 0), 1)
        risk_pct_eff = risk_pct * conf_scale
        risk_usd = equity * (risk_pct_eff / 100.0)

        # Don't exceed remaining daily loss budget
        if risk_usd > remaining_daily:
            risk_usd = max(remaining_daily, 0.0)
            reasons.append("risk clipped to remaining daily loss budget")

        # Open risk cap
        room = equity * (cfg.max_open_risk_pct / 100.0) - self.state.open_risk_usd
        if risk_usd > room:
            risk_usd = max(room, 0.0)
            reasons.append("risk clipped to max open risk")

        if risk_usd <= 0:
            return RiskDecision(
                approved=False,
                reasons=reasons + ["no risk budget remaining"],
            )

        units = risk_usd / stop_dist
        position_usd = units * entry

        if cfg.max_position_usd and position_usd > cfg.max_position_usd:
            position_usd = cfg.max_position_usd
            units = position_usd / entry
            risk_usd = units * stop_dist
            reasons.append(f"position capped at max_position_usd={cfg.max_position_usd}")

        partials = []
        for r_mult, frac in cfg.partials:
            if signal.side == Side.LONG:
                tp = entry + stop_dist * r_mult
            else:
                tp = entry - stop_dist * r_mult
            partials.append({"r": r_mult, "price": round(tp, 8), "close_frac": frac})

        reasons.append(
            f"size={units:.6g} units (~${position_usd:.2f}), "
            f"risk=${risk_usd:.2f} ({risk_pct_eff:.2f}% equity, conf_scale={conf_scale:.2f})"
        )

        return RiskDecision(
            approved=True,
            position_size_units=round(units, 8),
            position_size_usd=round(position_usd, 2),
            risk_usd=round(risk_usd, 2),
            risk_pct=round(risk_pct_eff, 4),
            partial_targets=partials,
            max_daily_loss_hit=False,
            reasons=reasons,
            metadata={
                "stop_distance": stop_dist,
                "remaining_daily_loss_usd": round(remaining_daily, 2),
            },
        )

    def register_fill(self, risk_usd: float) -> None:
        self.state.open_risk_usd += risk_usd
        self.state.trades_today += 1

    def register_close(self, risk_usd: float, pnl: float) -> None:
        self.state.open_risk_usd = max(0.0, self.state.open_risk_usd - risk_usd)
        self.state.realized_pnl_today += pnl
        self.state.equity += pnl
