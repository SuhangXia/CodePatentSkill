#!/usr/bin/env python3
"""Wrapper for the local CodePatentSkill CLI."""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from repo_to_disclosure.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
