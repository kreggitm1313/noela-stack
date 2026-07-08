"""Trading crew orchestration + message bus."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Sequence
from uuid import uuid4

from core.decision_log import DecisionLogger
from core.types import MarketContext
from multi_agent.agents import (
    ExecutorAgent,
    LeaderAgent,
    ResearcherAgent,
    RiskGuardianAgent,
)
from noela_v2.liquidity import Candle
from noela_v2.sniper import NoelaSniper


@dataclass
class AgentMessage:
    id: str = field(default_factory=lambda: str(uuid4()))
    sender: str = ""
    recipient: str = ""
    kind: str = "info"
    body: dict[str, Any] = field(default_factory=dict)
    ts: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class TradingCrew:
    """
    Leader (Noela) + Researcher + Executor + Risk Guardian.

    Modes: scalping | swing | meme
    All decisions append to DecisionLogger (JSONL).
    """

    def __init__(
        self,
        sniper: NoelaSniper | None = None,
        log_path: str | None = "data/logs/decisions.jsonl",
    ) -> None:
        self.logger = DecisionLogger(log_path)
        sniper = sniper or NoelaSniper(logger=self.logger)
        self.researcher = ResearcherAgent(self.logger)
        self.leader = LeaderAgent(self.logger, sniper=sniper)
        self.risk_guardian = RiskGuardianAgent(self.logger, risk=sniper.risk)
        self.executor = ExecutorAgent(self.logger)
        self.bus: list[AgentMessage] = []

    def _emit(self, sender: str, recipient: str, kind: str, body: dict) -> AgentMessage:
        msg = AgentMessage(sender=sender, recipient=recipient, kind=kind, body=body)
        self.bus.append(msg)
        return msg

    def run(
        self,
        ctx: MarketContext,
        candles: Sequence[Candle] | None = None,
        mode: str = "scalping",
        dry_run: bool = True,
    ) -> dict[str, Any]:
        self.logger.log(
            "crew",
            "pipeline_start",
            f"{ctx.symbol} mode={mode}",
            "starting multi-agent pipeline",
            payload={"mode": mode, "dry_run": dry_run},
        )

        # 1) Research
        ctx = self.researcher.research(ctx, candles)
        self._emit("researcher", "noela_leader", "context", {"extras": dict(ctx.extras)})

        # 2) Leader decision (includes internal confluence + liquidity)
        lead = self.leader.decide(ctx, candles=candles, mode=mode)
        signal = lead["signal"]
        self._emit(
            "noela_leader",
            "risk_guardian",
            "signal",
            {"signal_id": signal.id, "side": signal.side.value, "confidence": signal.confidence},
        )

        # 3) Risk gate (second pass — guardian always re-evaluates)
        gated = self.risk_guardian.gate(signal)
        risk = gated["risk"]
        self._emit(
            "risk_guardian",
            "executor",
            "risk_verdict",
            {"approved": risk.approved, "units": risk.position_size_units},
        )

        # 4) Execute
        order = self.executor.execute(signal, risk, dry_run=dry_run)

        self.logger.log(
            "crew",
            "pipeline_end",
            f"signal={signal.id}",
            f"order_status={order.get('status')}",
            approved=risk.approved,
            payload={"order": order},
        )

        return {
            "context": ctx,
            "signal": signal,
            "confluence": lead.get("confluence"),
            "sweep": lead.get("sweep"),
            "risk": risk,
            "order": order,
            "messages": self.bus,
            "decisions": self.logger.all(),
        }
