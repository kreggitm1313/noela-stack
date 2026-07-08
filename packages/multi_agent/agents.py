"""Specialized trading agents with mandatory decision logging."""

from __future__ import annotations

from typing import Any, Sequence

from core.decision_log import DecisionLogger
from core.types import MarketContext, Side, Signal
from noela_v2.liquidity import Candle
from noela_v2.risk_manager import RiskManager
from noela_v2.sniper import NoelaSniper


class BaseAgent:
    name: str = "base"

    def __init__(self, logger: DecisionLogger) -> None:
        self.logger = logger

    def log(self, action: str, inp: str, out: str, **kwargs: Any):
        return self.logger.log(self.name, action, inp, out, **kwargs)


class ResearcherAgent(BaseAgent):
    """Gathers / normalizes market context, tags session, structure hints."""

    name = "researcher"

    SESSION_MAP = {
        # hour UTC rough buckets
        range(0, 7): "asia",
        range(7, 12): "london",
        range(12, 16): "london_ny_overlap",
        range(16, 21): "ny",
        range(21, 24): "off",
    }

    def research(self, ctx: MarketContext, candles: Sequence[Candle] | None = None) -> MarketContext:
        hour = ctx.timestamp.hour
        session = "unknown"
        for hours, name in self.SESSION_MAP.items():
            if hour in hours:
                session = name
                break
        ctx.extras.setdefault("session", session)

        if candles and len(candles) >= 10:
            closes = [c.close for c in candles[-20:]]
            if closes[-1] > closes[0] * 1.002:
                ctx.extras.setdefault("structure", "bullish_bos")
            elif closes[-1] < closes[0] * 0.998:
                ctx.extras.setdefault("structure", "bearish_bos")
            else:
                ctx.extras.setdefault("structure", "range")

            vols = [c.volume for c in candles[-20:] if c.volume]
            if vols:
                avg = sum(vols) / len(vols)
                ctx.extras.setdefault("volume_ratio", candles[-1].volume / avg if avg else 1.0)

        self.log(
            "research",
            f"{ctx.symbol} @{ctx.price}",
            f"session={ctx.extras.get('session')} structure={ctx.extras.get('structure')}",
            payload={"extras": dict(ctx.extras)},
        )
        return ctx


class LeaderAgent(BaseAgent):
    """NOELA leader — decides bias & produces candidate signal via sniper core."""

    name = "noela_leader"

    def __init__(self, logger: DecisionLogger, sniper: NoelaSniper | None = None) -> None:
        super().__init__(logger)
        self.sniper = sniper or NoelaSniper(logger=logger)

    def decide(
        self,
        ctx: MarketContext,
        candles: Sequence[Candle] | None = None,
        mode: str = "scalping",
    ) -> dict:
        # Mode tweaks
        if mode == "swing":
            self.sniper.atr_sl_mult = 1.5
            self.sniper.atr_tp_mults = (2.5, 4.0, 6.0)
        elif mode == "meme":
            self.sniper.atr_sl_mult = 1.2
            self.sniper.atr_tp_mults = (2.5, 5.0, 8.0)
        else:  # scalping — keep RR >= ~2.0 to clear risk min_rr
            self.sniper.atr_sl_mult = 1.0
            self.sniper.atr_tp_mults = (2.0, 3.0, 4.5)

        result = self.sniper.analyze(ctx, candles=candles)
        signal: Signal = result["signal"]
        self.log(
            "lead_decision",
            f"mode={mode} {ctx.symbol}",
            f"side={signal.side.value} conf={signal.confidence:.1f} grade={signal.metadata.get('grade')}",
            score=signal.confidence,
            approved=bool(signal.metadata.get("tradeable")),
            reasons=signal.reasons[:5],
            payload={"signal_id": signal.id, "mode": mode},
        )
        return result


class RiskGuardianAgent(BaseAgent):
    """Final veto power on size & approval."""

    name = "risk_guardian"

    def __init__(self, logger: DecisionLogger, risk: RiskManager | None = None) -> None:
        super().__init__(logger)
        self.risk = risk or RiskManager()

    def gate(self, signal: Signal) -> dict:
        decision = self.risk.evaluate(signal)
        self.log(
            "gate",
            f"signal={signal.id}",
            f"approved={decision.approved} risk_usd={decision.risk_usd}",
            approved=decision.approved,
            reasons=decision.reasons,
            payload=decision.model_dump(),
        )
        return {"risk": decision, "signal": signal}


class ExecutorAgent(BaseAgent):
    """
    Paper / dry-run executor by default.
    On-chain hooks are pluggable (set execute_fn).
    """

    name = "executor"

    def __init__(self, logger: DecisionLogger, execute_fn=None) -> None:
        super().__init__(logger)
        self.execute_fn = execute_fn  # optional: callable(order) -> receipt
        self.orders: list[dict] = []

    def execute(self, signal: Signal, risk: Any, dry_run: bool = True) -> dict:
        if not getattr(risk, "approved", False):
            self.log(
                "skip",
                f"signal={signal.id}",
                "risk not approved — no execution",
                approved=False,
            )
            return {"status": "skipped", "reason": "risk_rejected"}

        order = {
            "symbol": signal.symbol,
            "side": signal.side.value,
            "entry": signal.entry,
            "stop_loss": signal.stop_loss,
            "take_profits": signal.take_profits,
            "units": risk.position_size_units,
            "notional_usd": risk.position_size_usd,
            "partial_targets": risk.partial_targets,
            "dry_run": dry_run,
            "signal_id": signal.id,
        }

        if dry_run or self.execute_fn is None:
            order["status"] = "paper_filled"
            self.orders.append(order)
            self.log(
                "paper_execute",
                f"{order['side']} {order['symbol']}",
                f"units={order['units']} @ {order['entry']}",
                approved=True,
                payload=order,
            )
            return order

        receipt = self.execute_fn(order)
        order["status"] = "submitted"
        order["receipt"] = receipt
        self.orders.append(order)
        self.log(
            "onchain_execute",
            f"{order['side']} {order['symbol']}",
            f"receipt={receipt}",
            approved=True,
            payload=order,
        )
        return order
