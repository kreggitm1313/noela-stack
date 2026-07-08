"""Shared domain types for the whole NOELA stack."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class Side(str, Enum):
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


class Bias(str, Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"


class Timeframe(str, Enum):
    M1 = "1m"
    M5 = "5m"
    M15 = "15m"
    H1 = "1h"
    H4 = "4h"
    D1 = "1d"


class FactorScore(BaseModel):
    """Single confluence / safety factor with explainability."""

    name: str
    score: float = Field(ge=0, le=100)
    weight: float = Field(default=1.0, ge=0)
    passed: bool = True
    reason: str = ""


class MarketContext(BaseModel):
    symbol: str
    timeframe: Timeframe = Timeframe.M5
    price: float
    bid: float | None = None
    ask: float | None = None
    volume: float | None = None
    high: float | None = None
    low: float | None = None
    open: float | None = None
    atr: float | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    extras: dict[str, Any] = Field(default_factory=dict)


class Signal(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    symbol: str
    side: Side
    bias: Bias = Bias.NEUTRAL
    confidence: float = Field(ge=0, le=100)
    entry: float | None = None
    stop_loss: float | None = None
    take_profits: list[float] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
    factors: list[FactorScore] = Field(default_factory=list)
    invalidation: str | None = None
    source_agent: str = "noela"
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class DecisionLog(BaseModel):
    """Transparent decision record — every agent must log here."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    agent: str
    action: str
    input_summary: str
    output_summary: str
    score: float | None = None
    approved: bool | None = None
    reasons: list[str] = Field(default_factory=list)
    payload: dict[str, Any] = Field(default_factory=dict)
    parent_decision_id: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class RiskDecision(BaseModel):
    approved: bool
    position_size_units: float = 0.0
    position_size_usd: float = 0.0
    risk_usd: float = 0.0
    risk_pct: float = 0.0
    partial_targets: list[dict[str, float]] = Field(default_factory=list)
    max_daily_loss_hit: bool = False
    reasons: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
