"""Mini market where agents can post jobs and hire other agents."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable
from uuid import uuid4

from agent_economy.reputation import ReputationLedger
from core.decision_log import DecisionLogger


class JobStatus(str, Enum):
    OPEN = "open"
    ASSIGNED = "assigned"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Bid:
    agent_id: str
    price: float  # requested reward
    eta_sec: float = 0.0
    pitch: str = ""
    ts: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class Job:
    id: str
    poster: str
    task_type: str  # research | risk | execute | content | scan
    description: str
    budget: float
    status: JobStatus = JobStatus.OPEN
    assignee: str | None = None
    bids: list[Bid] = field(default_factory=list)
    result: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class AgentMarket:
    """
    Experimental agent economy:
    - post job
    - agents bid
    - hire by best score = f(reputation, price, pitch)
    - settle reward via ReputationLedger
    """

    def __init__(
        self,
        ledger: ReputationLedger | None = None,
        logger: DecisionLogger | None = None,
    ) -> None:
        self.ledger = ledger or ReputationLedger()
        self.logger = logger or DecisionLogger()
        self.jobs: dict[str, Job] = {}
        self.handlers: dict[str, Callable[[Job], dict[str, Any]]] = {}

    def register_handler(self, task_type: str, fn: Callable[[Job], dict[str, Any]]) -> None:
        self.handlers[task_type] = fn

    def post_job(self, poster: str, task_type: str, description: str, budget: float) -> Job:
        job = Job(
            id=str(uuid4())[:8],
            poster=poster,
            task_type=task_type,
            description=description,
            budget=budget,
        )
        self.jobs[job.id] = job
        self.logger.log(
            "agent_market",
            "job_posted",
            f"{poster} → {task_type}",
            f"job={job.id} budget={budget}",
            payload={"job_id": job.id, "description": description},
        )
        return job

    def bid(self, job_id: str, agent_id: str, price: float, pitch: str = "", eta_sec: float = 0) -> Bid:
        job = self.jobs[job_id]
        if job.status != JobStatus.OPEN:
            raise ValueError("job not open")
        if price > job.budget:
            raise ValueError("bid exceeds budget")
        b = Bid(agent_id=agent_id, price=price, pitch=pitch, eta_sec=eta_sec)
        job.bids.append(b)
        self.ledger.ensure(agent_id)
        return b

    def hire_best(self, job_id: str) -> Job:
        job = self.jobs[job_id]
        if not job.bids:
            raise ValueError("no bids")

        def score(b: Bid) -> float:
            rep = self.ledger.ensure(b.agent_id).reputation
            # higher rep better, lower price better
            price_score = 100 * (1 - b.price / max(job.budget, 1e-9))
            return rep * 0.7 + price_score * 0.3

        best = max(job.bids, key=score)
        job.assignee = best.agent_id
        job.status = JobStatus.ASSIGNED
        self.logger.log(
            "agent_market",
            "hired",
            f"job={job.id}",
            f"assignee={best.agent_id} price={best.price}",
            payload={"pitch": best.pitch, "score": score(best)},
        )
        return job

    def run_job(self, job_id: str) -> Job:
        job = self.jobs[job_id]
        if job.status != JobStatus.ASSIGNED or not job.assignee:
            raise ValueError("job not assigned")
        handler = self.handlers.get(job.task_type)
        success = True
        quality = 70.0
        try:
            if handler:
                job.result = handler(job)
                quality = float(job.result.get("quality", 70))
                success = bool(job.result.get("success", True))
            else:
                job.result = {"echo": job.description, "quality": 60, "success": True}
                quality = 60.0
            job.status = JobStatus.DONE if success else JobStatus.FAILED
        except Exception as exc:  # noqa: BLE001
            success = False
            quality = 0.0
            job.status = JobStatus.FAILED
            job.result = {"error": str(exc)}

        bid_price = next((b.price for b in job.bids if b.agent_id == job.assignee), job.budget * 0.5)
        rec = self.ledger.record(
            job.assignee,
            job.id,
            success=success,
            score=quality,
            base_reward=bid_price,
            notes=job.task_type,
        )
        self.logger.log(
            "agent_market",
            "settled",
            f"job={job.id}",
            f"success={success} reward={rec.reward} rep→{self.ledger.stats[job.assignee].reputation}",
            approved=success,
            score=quality,
        )
        return job

    def open_jobs(self) -> list[Job]:
        return [j for j in self.jobs.values() if j.status == JobStatus.OPEN]
