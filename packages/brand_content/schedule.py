"""Simple content calendar + posting schedule."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Any


class ContentType(str, Enum):
    THREAD = "thread"
    REPLY = "reply"
    TEASER = "teaser"
    UPDATE = "update"
    MEME = "meme"


@dataclass
class ContentItem:
    day: date
    content_type: ContentType
    title: str
    body: str = ""
    tags: list[str] = field(default_factory=list)
    status: str = "planned"  # planned | drafted | posted
    meta: dict[str, Any] = field(default_factory=dict)


class ContentCalendar:
    def __init__(self) -> None:
        self.items: list[ContentItem] = []

    def add(self, item: ContentItem) -> None:
        self.items.append(item)

    def week_plan(self, start: date | None = None) -> list[ContentItem]:
        """Default weekly cadence for a builder-trader brand."""
        start = start or date.today()
        templates = [
            (0, ContentType.THREAD, "Weekly market map", "HTF bias + key levels"),
            (1, ContentType.REPLY, "Engage alpha CT", "5 thoughtful replies"),
            (2, ContentType.UPDATE, "Build log", "What you shipped this week"),
            (3, ContentType.TEASER, "Tool teaser", "Screenshot / feature hint"),
            (4, ContentType.THREAD, "Trade post-mortem", "Win or loss — process"),
            (5, ContentType.MEME, "Culture drop", "cyberpunk builder humor"),
            (6, ContentType.REPLY, "Community Sunday", "Ask / answer questions"),
        ]
        out: list[ContentItem] = []
        for offset, ctype, title, body in templates:
            item = ContentItem(
                day=start + timedelta(days=offset),
                content_type=ctype,
                title=title,
                body=body,
            )
            out.append(item)
            self.items.append(item)
        return out

    def due_on(self, day: date | None = None) -> list[ContentItem]:
        day = day or date.today()
        return [i for i in self.items if i.day == day and i.status != "posted"]

    def mark_posted(self, title: str) -> None:
        for i in self.items:
            if i.title == title:
                i.status = "posted"
                i.meta["posted_at"] = datetime.utcnow().isoformat()

    def as_markdown(self) -> str:
        lines = ["# Content Calendar", ""]
        for i in sorted(self.items, key=lambda x: x.day):
            lines.append(
                f"- **{i.day.isoformat()}** [{i.content_type.value}] {i.title} — _{i.status}_"
            )
            if i.body:
                lines.append(f"  - {i.body}")
        return "\n".join(lines)
