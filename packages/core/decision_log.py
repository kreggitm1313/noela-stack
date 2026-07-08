"""Append-only decision logger for multi-agent transparency."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from core.types import DecisionLog


class DecisionLogger:
    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else None
        self._logs: list[DecisionLog] = []
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def log(
        self,
        agent: str,
        action: str,
        input_summary: str,
        output_summary: str,
        *,
        score: float | None = None,
        approved: bool | None = None,
        reasons: list[str] | None = None,
        payload: dict[str, Any] | None = None,
        parent_decision_id: str | None = None,
    ) -> DecisionLog:
        entry = DecisionLog(
            agent=agent,
            action=action,
            input_summary=input_summary,
            output_summary=output_summary,
            score=score,
            approved=approved,
            reasons=reasons or [],
            payload=payload or {},
            parent_decision_id=parent_decision_id,
        )
        self._logs.append(entry)
        if self.path:
            with self.path.open("a", encoding="utf-8") as f:
                f.write(entry.model_dump_json() + "\n")
        return entry

    def all(self) -> list[DecisionLog]:
        return list(self._logs)

    def by_agent(self, agent: str) -> list[DecisionLog]:
        return [d for d in self._logs if d.agent == agent]

    def dump_json(self, path: str | Path) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(
            json.dumps([d.model_dump(mode="json") for d in self._logs], indent=2),
            encoding="utf-8",
        )

    def clear(self) -> None:
        self._logs.clear()
