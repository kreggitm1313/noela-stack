"""Declarative rule engine — YAML/dict rules, not hard-coded if-else soup."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import yaml

from core.types import MarketContext

# Built-in operators
OPS: dict[str, Callable[[Any, Any], bool]] = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "gt": lambda a, b: a is not None and a > b,
    "gte": lambda a, b: a is not None and a >= b,
    "lt": lambda a, b: a is not None and a < b,
    "lte": lambda a, b: a is not None and a <= b,
    "in": lambda a, b: a in b,
    "not_in": lambda a, b: a not in b,
    "truthy": lambda a, _b: bool(a),
    "falsy": lambda a, _b: not bool(a),
}


@dataclass
class Rule:
    id: str
    description: str
    field: str  # dotted path into MarketContext / extras
    op: str
    value: Any = None
    weight: float = 1.0
    score_pass: float = 100.0
    score_fail: float = 0.0
    tags: list[str] = field(default_factory=list)
    enabled: bool = True


@dataclass
class RuleResult:
    rule_id: str
    passed: bool
    score: float
    weight: float
    reason: str
    observed: Any
    expected: Any


def _resolve(ctx: MarketContext, path: str) -> Any:
    """Resolve field like 'price', 'extras.rsi', 'atr'."""
    parts = path.split(".")
    if parts[0] == "extras":
        cur: Any = ctx.extras
        for p in parts[1:]:
            if not isinstance(cur, dict):
                return None
            cur = cur.get(p)
        return cur
    data = ctx.model_dump()
    cur = data
    for p in parts:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(p)
    return cur


class RuleEngine:
    def __init__(self, rules: list[Rule] | None = None) -> None:
        self.rules = rules or []

    @classmethod
    def from_yaml(cls, path: str | Path) -> "RuleEngine":
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        rules = []
        for item in raw.get("rules", []):
            rules.append(Rule(**item))
        return cls(rules)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RuleEngine":
        return cls([Rule(**item) for item in data.get("rules", [])])

    def add(self, rule: Rule) -> None:
        self.rules.append(rule)

    def evaluate(self, ctx: MarketContext, tags: list[str] | None = None) -> list[RuleResult]:
        results: list[RuleResult] = []
        for rule in self.rules:
            if not rule.enabled:
                continue
            if tags and not set(rule.tags) & set(tags):
                continue
            observed = _resolve(ctx, rule.field)
            op_fn = OPS.get(rule.op)
            if op_fn is None:
                results.append(
                    RuleResult(
                        rule_id=rule.id,
                        passed=False,
                        score=0.0,
                        weight=rule.weight,
                        reason=f"unknown op '{rule.op}'",
                        observed=observed,
                        expected=rule.value,
                    )
                )
                continue
            try:
                passed = bool(op_fn(observed, rule.value))
            except Exception as exc:  # noqa: BLE001
                results.append(
                    RuleResult(
                        rule_id=rule.id,
                        passed=False,
                        score=0.0,
                        weight=rule.weight,
                        reason=f"eval error: {exc}",
                        observed=observed,
                        expected=rule.value,
                    )
                )
                continue
            score = rule.score_pass if passed else rule.score_fail
            reason = (
                f"{rule.description} → PASS ({observed} {rule.op} {rule.value})"
                if passed
                else f"{rule.description} → FAIL ({observed} {rule.op} {rule.value})"
            )
            results.append(
                RuleResult(
                    rule_id=rule.id,
                    passed=passed,
                    score=score,
                    weight=rule.weight,
                    reason=reason,
                    observed=observed,
                    expected=rule.value,
                )
            )
        return results

    def summary(self, results: list[RuleResult]) -> dict[str, Any]:
        if not results:
            return {"passed": 0, "total": 0, "pass_rate": 0.0, "weighted_score": 0.0}
        tw = sum(r.weight for r in results) or 1.0
        ws = sum(r.score * r.weight for r in results) / tw
        passed = sum(1 for r in results if r.passed)
        return {
            "passed": passed,
            "total": len(results),
            "pass_rate": passed / len(results),
            "weighted_score": round(ws, 2),
            "reasons": [r.reason for r in results],
        }
