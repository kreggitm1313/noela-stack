"""Load prompt templates from the prompts/ directory."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROMPTS_DIR = ROOT / "prompts"


def load_prompt(relative: str, **vars: str) -> str:
    """Load a prompt file and format with {vars}."""
    path = PROMPTS_DIR / relative
    if not path.exists():
        raise FileNotFoundError(f"Prompt not found: {path}")
    text = path.read_text(encoding="utf-8")
    if vars:
        return text.format(**vars)
    return text


def list_prompts(subdir: str = "") -> list[str]:
    base = PROMPTS_DIR / subdir if subdir else PROMPTS_DIR
    if not base.exists():
        return []
    return sorted(str(p.relative_to(PROMPTS_DIR)) for p in base.rglob("*.md"))
