"""Generate X threads from chart analysis or project updates."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ChartAnalysisInput:
    symbol: str
    bias: str  # bullish / bearish / neutral
    timeframe: str
    setup: str  # e.g. liquidity sweep reclaim
    confluence_score: float
    entry: float | None = None
    stop: float | None = None
    targets: list[float] = field(default_factory=list)
    key_levels: list[str] = field(default_factory=list)
    notes: str = ""
    style: str = "cyberpunk"  # cyberpunk | educational | alpha


@dataclass
class ProjectUpdateInput:
    project: str
    headline: str
    bullets: list[str]
    cta: str = "gm builders"
    style: str = "builder"


class ThreadGenerator:
    """Template-based thread builder (LLM-ready hooks later)."""

    def from_chart(self, data: ChartAnalysisInput) -> list[str]:
        if data.style == "educational":
            return self._chart_educational(data)
        if data.style == "alpha":
            return self._chart_alpha(data)
        return self._chart_cyberpunk(data)

    def from_project(self, data: ProjectUpdateInput) -> list[str]:
        tweets = [
            f"update // {data.project}\n\n{data.headline}",
        ]
        for i, b in enumerate(data.bullets, 1):
            tweets.append(f"{i}/ {b}")
        tweets.append(f"end of log.\n\n{data.cta}")
        return tweets

    def reply_ideas(self, topic: str, n: int = 5) -> list[str]:
        seeds = [
            f"solid take on {topic} — one thing people miss: risk first, narrative second.",
            f"building in public on {topic}. transparency > hype.",
            f"if you're trading {topic}, define invalidation before entry. no exceptions.",
            f"{topic} meta moves fast. systems > gut feel.",
            f"tools > tips. automate the boring parts of {topic}.",
            f"curious how others size risk around {topic} setups.",
            f"chart looks clean but liquidity is the real boss in {topic}.",
        ]
        return seeds[:n]

    def _chart_cyberpunk(self, d: ChartAnalysisInput) -> list[str]:
        conf = f"{d.confluence_score:.0f}/100"
        t1 = [
            f"// {d.symbol} | {d.timeframe}\n"
            f"bias: {d.bias.upper()} · confluence: {conf}\n"
            f"setup: {d.setup}",
        ]
        levels = "\n".join(f"· {lv}" for lv in d.key_levels) or "· (map your levels)"
        t2 = f"levels online:\n{levels}"
        plan = []
        if d.entry is not None:
            plan.append(f"entry ~ {d.entry}")
        if d.stop is not None:
            plan.append(f"invalidation {d.stop}")
        if d.targets:
            plan.append("targets " + " → ".join(str(t) for t in d.targets))
        t3 = "execution plan:\n" + ("\n".join(f"· {p}" for p in plan) if plan else "· waiting for trigger")
        t4 = (
            f"notes: {d.notes}" if d.notes else "notes: no revenge trades. log every decision."
        )
        t5 = "systems over vibes.\n#crypto #trading"
        return t1 + [t2, t3, t4, t5]

    def _chart_educational(self, d: ChartAnalysisInput) -> list[str]:
        return [
            f"Quick breakdown: {d.symbol} ({d.timeframe})",
            f"Bias is {d.bias} because of {d.setup}. Confluence score: {d.confluence_score:.0f}/100.",
            "What confluence means here: multiple independent factors agreeing — not just one indicator.",
            f"Risk: stop at {d.stop}. If price closes beyond that, thesis is wrong — exit.",
            "Journal the trade either way. Edge compounds from feedback, not from one win.",
        ]

    def _chart_alpha(self, d: ChartAnalysisInput) -> list[str]:
        return [
            f"{d.symbol} {d.bias} — {d.setup} | score {d.confluence_score:.0f}",
            f"In: {d.entry} | SL: {d.stop} | TP: {d.targets}",
            d.notes or "Watch liquidity. Don't FOMO the wick.",
        ]

    def format_thread(self, tweets: list[str]) -> str:
        parts = []
        for i, t in enumerate(tweets, 1):
            parts.append(f"--- tweet {i}/{len(tweets)} ---\n{t}")
        return "\n\n".join(parts)
