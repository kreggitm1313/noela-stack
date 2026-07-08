"""Prompt library for PFP, banner, teaser — cyberpunk/hacker style."""

from __future__ import annotations

from pathlib import Path

from core.prompts import PROMPTS_DIR, load_prompt, list_prompts


class BrandPromptLibrary:
    STYLE_DNA = (
        "cyberpunk hacker aesthetic, dark UI, neon cyan and magenta accents, "
        "glitch fragments, terminal typography, high contrast, no stock photo vibe"
    )

    def list_all(self) -> list[str]:
        return list_prompts("brand") + list_prompts("noela") + list_prompts("agents")

    def pfp(self, alias: str = "NOELA", motif: str = "sniper reticle + circuit") -> str:
        try:
            return load_prompt("brand/pfp.md", alias=alias, motif=motif, style=self.STYLE_DNA)
        except FileNotFoundError:
            return (
                f"Profile picture for @{alias}: {motif}. Style: {self.STYLE_DNA}. "
                "Centered subject, readable at 48px, square 1:1."
            )

    def banner(self, tagline: str = "systems over vibes") -> str:
        try:
            return load_prompt("brand/banner.md", tagline=tagline, style=self.STYLE_DNA)
        except FileNotFoundError:
            return (
                f"X banner 3:1, tagline '{tagline}'. Style: {self.STYLE_DNA}. "
                "Wide composition, left text safe zone, subtle grid/map background."
            )

    def teaser(self, feature: str) -> str:
        try:
            return load_prompt("brand/teaser.md", feature=feature, style=self.STYLE_DNA)
        except FileNotFoundError:
            return (
                f"Product teaser visual for: {feature}. Style: {self.STYLE_DNA}. "
                "UI mock fragment, score meters, 'coming online' mood, no fake logos of others."
            )

    def load(self, relative: str, **vars: str) -> str:
        return load_prompt(relative, **vars)

    def export_index(self, path: str | Path) -> None:
        path = Path(path)
        lines = ["# Prompt Library Index", ""]
        for p in self.list_all():
            lines.append(f"- `{p}`")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
