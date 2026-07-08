#!/usr/bin/env python3
"""Run full stack demo from repo root."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages"))

from noela_stack.cli import main

if __name__ == "__main__":
    main(["demo-all"])
