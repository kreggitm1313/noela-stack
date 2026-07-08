"""Base meme scanner — plug data source later; demo uses snapshots."""

from __future__ import annotations

from typing import Callable, Iterable

from core.decision_log import DecisionLogger
from base_meme.filters import SafetyFilter, SafetyReport, TokenSnapshot


class BaseMemeScanner:
    """
    Scan pipeline:
    1. ingest new tokens (callback / API)
    2. run SafetyFilter
    3. log + optional telegram formatter
    """

    def __init__(
        self,
        safety: SafetyFilter | None = None,
        logger: DecisionLogger | None = None,
        on_alert: Callable[[SafetyReport], None] | None = None,
        min_alert_score: float = 60.0,
    ) -> None:
        self.safety = safety or SafetyFilter()
        self.logger = logger or DecisionLogger()
        self.on_alert = on_alert
        self.min_alert_score = min_alert_score

    def scan_one(self, token: TokenSnapshot) -> SafetyReport:
        report = self.safety.evaluate(token)
        self.logger.log(
            "base_meme_scanner",
            "safety_check",
            f"{token.symbol} {token.address[:10]}…",
            f"{report.label.value} score={report.score}",
            score=report.score,
            approved=report.score >= self.min_alert_score,
            reasons=report.reasons[:6] + [f"HARD:{h}" for h in report.hard_fails],
            payload={"address": token.address, "label": report.label.value},
        )
        if report.score >= self.min_alert_score and self.on_alert:
            self.on_alert(report)
        return report

    def scan_many(self, tokens: Iterable[TokenSnapshot]) -> list[SafetyReport]:
        return [self.scan_one(t) for t in tokens]

    def rank(self, tokens: Iterable[TokenSnapshot]) -> list[SafetyReport]:
        reports = self.scan_many(tokens)
        return sorted(reports, key=lambda r: r.score, reverse=True)
