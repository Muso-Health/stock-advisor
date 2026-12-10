"""The full gate: ruff, ruff format --check, mypy strict and pytest. Run before every commit.

python scripts/gate.py
"""

import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

PY = sys.executable
COMMANDS: list[list[str]] = [
    [PY, "-m", "ruff", "check", "."],
    [PY, "-m", "ruff", "format", "--check", "."],
    [PY, "-m", "mypy", "--strict", "src", "tests", "scripts"],
    [PY, "-m", "pytest"],
]


def run_all(commands: Sequence[Sequence[str]], cwd: Path) -> int:
    for command in commands:
        print("$", " ".join(command[1:] if command[0] == PY else command), flush=True)
        code = subprocess.run(command, cwd=cwd).returncode
        if code != 0:
            return code if code > 0 else 1
    return 0


def main() -> int:
    code = run_all(COMMANDS, cwd=Path(__file__).resolve().parent.parent)
    print("GATE PASSED" if code == 0 else f"GATE FAILED ({code})")
    return code


if __name__ == "__main__":
    sys.exit(main())
