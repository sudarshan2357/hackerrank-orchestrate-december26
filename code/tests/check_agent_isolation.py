"""Fail if anything under code/agent (or code/main.py) can reach the worked answers.

Checks every file for the worked-answer file name, and every Python import for
modules outside the agent that do read it (tests, evaluation).
Run after every change, next to score_samples.py.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
FORBIDDEN_TEXT = re.compile(r"sample_output", re.I)
FORBIDDEN_IMPORT = re.compile(r"^\s*(from|import)\s+(tests|evaluation)\b", re.M)


def main() -> int:
    files = [p for p in (CODE / "agent").rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    files.append(CODE / "main.py")
    bad = []
    for f in files:
        t = f.read_text("utf-8", "replace")
        if FORBIDDEN_TEXT.search(t):
            bad.append(f"{f.relative_to(CODE)}: mentions sample_output")
        if f.suffix == ".py" and FORBIDDEN_IMPORT.search(t):
            bad.append(f"{f.relative_to(CODE)}: imports tests/evaluation")
    print(f"checked {len(files)} files under code/agent and code/main.py: "
          + ("OK, no access to sample_output.csv" if not bad else "FAIL"))
    for b in bad:
        print("  ", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
