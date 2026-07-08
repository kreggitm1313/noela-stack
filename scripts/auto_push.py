#!/usr/bin/env python3
"""Shim: jalankan auto_push dari root agar path repo konsisten."""

from __future__ import annotations

import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
runpy.run_path(str(ROOT / "auto_push.py"), run_name="__main__")
