"""NOELA Sniper v2 orchestrator — wires rules + confluence + liquidity + risk."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from core.decision_log import DecisionLogger
from core.types import MarketContext, Side, Signal
from noela_v2.confluence import ConfluenceResult, ConfluenceScorer
from noela_v2.liquidity import Candle, LiquiditySweepDetector, SweepEvent
from noela_v2.risk_manager import RiskConfig, RiskManager
from noela_v2.rule_engine import RuleEngine
from core.types import RiskDecision


class NoelaSniper:
    name = "noela"

    def __init__(
        self,
        rule_engine: RuleEngine | None = None,
        confluence: ConfluenceScorer | None = None,
        liquidity: LiquiditySweepDetector | None = None,
        risk: RiskManager | None = None,
        logger: DecisionLogger | None = None,
        atr_sl_mult: float = 1.0,
        atr_tp_mults: tuple[float, ...] = (2.0, 3.0, 4.5),
    ) -> None:
        self.rules = rule_engine or RuleEngine()
        self.confluence = confluence or ConfluenceScorer(rule_engine=self.rules)
        self.liquidity = liquidity or LiquiditySweepDetector()
        self.risk = risk or RiskManager()
        self.logger = logger or DecisionLogger()
        self.atr_sl_mult = atr_sl_mult
        self.atr_tp_mults = atr_tp_mults

    @classmethod
    def from_config_dir(cls, config_dir: str | Path, **kwargs) -> "NoelaSniper":
        config_dir = Path(config_dir)
        rules_path = config_dir / "rules.yaml"
        engine = RuleEngine.from_yaml(rules_path) if rules_path.exists() else RuleEngine()
        risk_cfg = RiskConfig()
        risk_path = config_dir / "risk.yaml"
        if risk_path.exists():
            import yaml

            raw = yaml.safe_load(risk_path.read_text(encoding="utf-8")) or {}
            partials = raw.pop("partials", None)
            if partials:
                risk_cfg = RiskConfig(**{k: v for k, v in raw.items() if k in RiskConfig.__dataclass_fields__})
                risk_cfg.partials = [tuple(p) for p in partials]  # type: ignore[assignment]
            else:
                risk_cfg = RiskConfig(**{k: v for k, v in raw.items() if k in RiskConfig.__dataclass_fields__})
        return cls(
            rule_engine=engine,
            confluence=ConfluenceScorer(rule_engine=engine),
            risk=RiskManager(risk_cfg),
            **kwargs,
        )

    def analyze(
        self,
        ctx: MarketContext,
        candles: Sequence[Candle] | None = None,
        preferred_side: Side | None = None,
    ) -> dict:
        sweep: SweepEvent | None = None
        if candles:
            sweep = self.liquidity.detect(candles)
            ctx.extras["liquidity_state"] = sweep.liquidity_state
            ctx.extras["sweep_confidence"] = sweep.confidence
            ctx.extras["is_fakeout"] = sweep.is_fakeout

            self.logger.log(
                self.name,
                "liquidity_scan",
                f"{ctx.symbol} candles={len(candles)}",
                f"{sweep.sweep_type.value}/{sweep.quality.value} conf={sweep.confidence:.0f}",
                score=sweep.confidence,
                reasons=sweep.reasons,
                payload={"liquidity_state": sweep.liquidity_state, "is_fakeout": sweep.is_fakeout},
            )

        # Determine side
        if preferred_side and preferred_side != Side.FLAT:
            side = preferred_side
        elif sweep and sweep.side_bias != Side.FLAT and not sweep.is_fakeout:
            side = sweep.side_bias
        else:
            htf = str(ctx.extras.get("htf_bias", "neutral")).lower()
            side = Side.LONG if htf == "bullish" else Side.SHORT if htf == "bearish" else Side.FLAT

        conf: ConfluenceResult = self.confluence.score(ctx, side)
        self.logger.log(
            self.name,
            "confluence_score",
            f"{ctx.symbol} side={side.value}",
            f"score={conf.score} grade={conf.grade} tradeable={conf.tradeable}",
            score=conf.score,
            approved=conf.tradeable,
            reasons=conf.reasons[:8],
        )

        signal = self._build_signal(ctx, side, conf, sweep)
        risk_decision: RiskDecision = self.risk.evaluate(signal)
        self.logger.log(
            self.risk.name,
            "risk_check",
            f"signal={signal.id} conf={signal.confidence}",
            f"approved={risk_decision.approved} size={risk_decision.position_size_units}",
            approved=risk_decision.approved,
            reasons=risk_decision.reasons,
            payload=risk_decision.model_dump(),
        )

        return {
            "signal": signal,
            "confluence": conf,
            "sweep": sweep,
            "risk": risk_decision,
            "decision_logs": self.logger.all(),
        }

    def _build_signal(
        self,
        ctx: MarketContext,
        side: Side,
        conf: ConfluenceResult,
        sweep: SweepEvent | None,
    ) -> Signal:
        entry = ctx.price
        atr = ctx.atr or ctx.extras.get("atr") or (entry * 0.005)
        atr = float(atr)

        if side == Side.LONG:
            sl = entry - atr * self.atr_sl_mult
            tps = [entry + atr * m for m in self.atr_tp_mults]
        elif side == Side.SHORT:
            sl = entry + atr * self.atr_sl_mult
            tps = [entry - atr * m for m in self.atr_tp_mults]
        else:
            sl, tps = None, []

        # Prefer sweep extreme as SL anchor when clean reclaim
        if sweep and sweep.quality.value == "clean" and sweep.extreme:
            if side == Side.LONG and sweep.sweep_type.value == "sweep_low":
                sl = min(sl or sweep.extreme, sweep.extreme) * 0.999
            elif side == Side.SHORT and sweep.sweep_type.value == "sweep_high":
                sl = max(sl or sweep.extreme, sweep.extreme) * 1.001

        reasons = list(conf.reasons[:6])
        if sweep:
            reasons.extend(sweep.reasons[:3])

        return Signal(
            symbol=ctx.symbol,
            side=side,
            confidence=conf.score,
            entry=entry,
            stop_loss=sl,
            take_profits=tps,
            reasons=reasons,
            factors=conf.factors,
            invalidation=f"close beyond SL {sl}" if sl else None,
            source_agent=self.name,
            metadata={
                "grade": conf.grade,
                "tradeable": conf.tradeable,
                "is_fakeout": bool(sweep.is_fakeout) if sweep else False,
                "liquidity_state": sweep.liquidity_state if sweep else "none",
            },
        )
