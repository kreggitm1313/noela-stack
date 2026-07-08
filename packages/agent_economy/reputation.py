"""Reputation + reward ledger for agent performance."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class PerformanceRecord:
    agent_id: str
    job_id: str
    success: bool
    score: float  # 0-100 quality
    reward: float
    ts: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    notes: str = ""


@dataclass
class AgentStats:
    agent_id: str
    jobs_done: int = 0
    successes: int = 0
    total_reward: float = 0.0
    avg_score: float = 0.0
    reputation: float = 50.0  # 0-100 starting prior

    @property
    def success_rate(self) -> float:
        return self.successes / self.jobs_done if self.jobs_done else 0.0


class ReputationLedger:
    def __init__(self) -> None:
        self.stats: dict[str, AgentStats] = {}
        self.history: list[PerformanceRecord] = []

    def ensure(self, agent_id: str) -> AgentStats:
        if agent_id not in self.stats:
            self.stats[agent_id] = AgentStats(agent_id=agent_id)
        return self.stats[agent_id]

    def record(
        self,
        agent_id: str,
        job_id: str,
        success: bool,
        score: float,
        base_reward: float,
        notes: str = "",
    ) -> PerformanceRecord:
        st = self.ensure(agent_id)
        # Bonus for high score + success
        mult = 1.0
        if success:
            mult += 0.25
        if score >= 80:
            mult += 0.25
        reward = base_reward * mult

        rec = PerformanceRecord(
            agent_id=agent_id,
            job_id=job_id,
            success=success,
            score=score,
            reward=reward,
            notes=notes,
        )
        self.history.append(rec)

        st.jobs_done += 1
        st.successes += int(success)
        st.total_reward += reward
        # rolling avg score
        st.avg_score = st.avg_score + (score - st.avg_score) / st.jobs_done
        # reputation update (EMA-ish)
        target = (st.success_rate * 60) + (st.avg_score * 0.4)
        st.reputation = round(st.reputation * 0.7 + target * 0.3, 2)
        return rec

    def leaderboard(self, top_n: int = 10) -> list[AgentStats]:
        return sorted(self.stats.values(), key=lambda s: s.reputation, reverse=True)[:top_n]

    def rank(self, agent_id: str) -> int | None:
        board = self.leaderboard(top_n=10_000)
        for i, s in enumerate(board, 1):
            if s.agent_id == agent_id:
                return i
        return None
