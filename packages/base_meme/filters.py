"""Safety filters for new Base tokens — score Safe-to-Ape vs High Risk."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from core.scoring import clamp_score, weighted_score
from core.types import FactorScore


class RiskLabel(str, Enum):
    SAFE_TO_APE = "Safe to Ape"
    CAUTION = "Caution"
    HIGH_RISK = "High Risk"
    AVOID = "Avoid"


@dataclass
class TokenSnapshot:
    address: str
    symbol: str
    name: str = ""
    chain: str = "base"
    liquidity_usd: float = 0.0
    liquidity_locked: bool = False
    lock_days: float = 0.0
    renounced: bool = False
    buy_tax_pct: float = 0.0
    sell_tax_pct: float = 0.0
    holder_count: int = 0
    top10_holder_pct: float = 100.0
    team_wallet_pct: float = 0.0
    team_wallets_flagged: bool = False
    contract_verified: bool = False
    honeypot: bool = False
    age_minutes: float = 0.0
    metadata: dict = field(default_factory=dict)


@dataclass
class SafetyReport:
    address: str
    symbol: str
    score: float
    label: RiskLabel
    factors: list[FactorScore]
    reasons: list[str]
    hard_fails: list[str] = field(default_factory=list)
    telegram_summary: str = ""


class SafetyFilter:
    """
    Weighted safety score 0-100.

    Hard fails → force AVOID regardless of soft score:
    - honeypot
    - extreme tax
    - team dump pattern
    """

    def __init__(
        self,
        max_buy_tax: float = 10.0,
        max_sell_tax: float = 10.0,
        min_liquidity_usd: float = 5_000.0,
        max_top10_pct: float = 40.0,
        min_lock_days: float = 30.0,
    ) -> None:
        self.max_buy_tax = max_buy_tax
        self.max_sell_tax = max_sell_tax
        self.min_liquidity_usd = min_liquidity_usd
        self.max_top10_pct = max_top10_pct
        self.min_lock_days = min_lock_days

    def evaluate(self, token: TokenSnapshot) -> SafetyReport:
        factors: list[FactorScore] = []
        hard_fails: list[str] = []

        if token.honeypot:
            hard_fails.append("honeypot detected")

        # Liquidity lock
        if token.liquidity_locked and token.lock_days >= self.min_lock_days:
            factors.append(
                FactorScore(
                    name="liquidity_lock",
                    score=100,
                    weight=1.5,
                    passed=True,
                    reason=f"locked {token.lock_days:.0f}d",
                )
            )
        elif token.liquidity_locked:
            factors.append(
                FactorScore(
                    name="liquidity_lock",
                    score=60,
                    weight=1.5,
                    passed=True,
                    reason=f"locked only {token.lock_days:.0f}d (<{self.min_lock_days:.0f})",
                )
            )
        else:
            factors.append(
                FactorScore(
                    name="liquidity_lock",
                    score=10,
                    weight=1.5,
                    passed=False,
                    reason="liquidity NOT locked",
                )
            )
            hard_fails.append("liquidity unlocked")

        # Renounced
        factors.append(
            FactorScore(
                name="renounced",
                score=100 if token.renounced else 25,
                weight=1.2,
                passed=token.renounced,
                reason="ownership renounced" if token.renounced else "ownership NOT renounced",
            )
        )

        # Tax
        buy_ok = token.buy_tax_pct <= self.max_buy_tax
        sell_ok = token.sell_tax_pct <= self.max_sell_tax
        tax_score = 100.0
        if not buy_ok or not sell_ok:
            tax_score = 20.0
            hard_fails.append(
                f"tax too high buy={token.buy_tax_pct}% sell={token.sell_tax_pct}%"
            )
        elif token.buy_tax_pct + token.sell_tax_pct > 10:
            tax_score = 55.0
        factors.append(
            FactorScore(
                name="tax",
                score=tax_score,
                weight=1.3,
                passed=buy_ok and sell_ok,
                reason=f"buy={token.buy_tax_pct}% sell={token.sell_tax_pct}%",
            )
        )

        # Holder distribution
        if token.top10_holder_pct <= 25:
            h_score = 100
        elif token.top10_holder_pct <= self.max_top10_pct:
            h_score = 70
        elif token.top10_holder_pct <= 60:
            h_score = 35
        else:
            h_score = 10
            hard_fails.append(f"top10 holders {token.top10_holder_pct:.0f}% concentrated")
        factors.append(
            FactorScore(
                name="holder_distribution",
                score=float(h_score),
                weight=1.4,
                passed=h_score >= 60,
                reason=f"top10={token.top10_holder_pct:.1f}% holders={token.holder_count}",
            )
        )

        # Team wallet
        if token.team_wallets_flagged or token.team_wallet_pct > 15:
            factors.append(
                FactorScore(
                    name="team_wallet",
                    score=15,
                    weight=1.3,
                    passed=False,
                    reason=f"team wallet risk pct={token.team_wallet_pct:.1f}% flagged={token.team_wallets_flagged}",
                )
            )
            hard_fails.append("team wallet risk")
        elif token.team_wallet_pct > 5:
            factors.append(
                FactorScore(
                    name="team_wallet",
                    score=55,
                    weight=1.3,
                    passed=True,
                    reason=f"team holds {token.team_wallet_pct:.1f}%",
                )
            )
        else:
            factors.append(
                FactorScore(
                    name="team_wallet",
                    score=95,
                    weight=1.3,
                    passed=True,
                    reason=f"team holds {token.team_wallet_pct:.1f}%",
                )
            )

        # Liquidity depth
        if token.liquidity_usd >= self.min_liquidity_usd * 4:
            liq_s = 100
        elif token.liquidity_usd >= self.min_liquidity_usd:
            liq_s = 75
        elif token.liquidity_usd >= self.min_liquidity_usd * 0.5:
            liq_s = 40
        else:
            liq_s = 15
        factors.append(
            FactorScore(
                name="liquidity_depth",
                score=float(liq_s),
                weight=1.0,
                passed=liq_s >= 60,
                reason=f"liquidity=${token.liquidity_usd:,.0f}",
            )
        )

        # Verified contract
        factors.append(
            FactorScore(
                name="verified",
                score=90 if token.contract_verified else 40,
                weight=0.7,
                passed=token.contract_verified,
                reason="contract verified" if token.contract_verified else "unverified contract",
            )
        )

        score, reasons = weighted_score(factors)
        score = clamp_score(score)

        if hard_fails or token.honeypot:
            score = min(score, 25.0)
            label = RiskLabel.AVOID if token.honeypot or len(hard_fails) >= 2 else RiskLabel.HIGH_RISK
        elif score >= 80:
            label = RiskLabel.SAFE_TO_APE
        elif score >= 60:
            label = RiskLabel.CAUTION
        elif score >= 40:
            label = RiskLabel.HIGH_RISK
        else:
            label = RiskLabel.AVOID

        tg = self._telegram_summary(token, score, label, hard_fails)
        return SafetyReport(
            address=token.address,
            symbol=token.symbol,
            score=round(score, 2),
            label=label,
            factors=factors,
            reasons=reasons,
            hard_fails=hard_fails,
            telegram_summary=tg,
        )

    @staticmethod
    def _telegram_summary(
        token: TokenSnapshot, score: float, label: RiskLabel, hard_fails: list[str]
    ) -> str:
        emoji = {
            RiskLabel.SAFE_TO_APE: "✅",
            RiskLabel.CAUTION: "⚠️",
            RiskLabel.HIGH_RISK: "🟠",
            RiskLabel.AVOID: "🚨",
        }[label]
        lines = [
            f"{emoji} *{token.symbol}* — {label.value} ({score:.0f}/100)",
            f"`{token.address}`",
            f"Liq: ${token.liquidity_usd:,.0f} | Lock: {'yes' if token.liquidity_locked else 'NO'} | Renounced: {'yes' if token.renounced else 'NO'}",
            f"Tax: {token.buy_tax_pct}/{token.sell_tax_pct}% | Top10: {token.top10_holder_pct:.0f}%",
        ]
        if hard_fails:
            lines.append("Fails: " + "; ".join(hard_fails))
        return "\n".join(lines)
