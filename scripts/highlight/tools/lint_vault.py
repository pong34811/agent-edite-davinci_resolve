#!/usr/bin/env python3
"""Thin wrapper delegating to the canonical vault linter in skills/llm-wiki/scripts/lint_vault.py."""
import pathlib
import runpy
import sys

CANONICAL = pathlib.Path(__file__).resolve().parents[3] / "skills" / "llm-wiki" / "scripts" / "lint_vault.py"

if __name__ == "__main__":
    sys.path.insert(0, str(CANONICAL.parent))
    runpy.run_path(str(CANONICAL), run_name="__main__")
