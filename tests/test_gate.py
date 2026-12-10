import sys
from pathlib import Path

from scripts.gate import COMMANDS, run_all


def test_gate_runs_ruff_format_mypy_strict_and_pytest() -> None:
    joined = [" ".join(c[1:]) for c in COMMANDS]

    assert joined == [
        "-m ruff check .",
        "-m ruff format --check .",
        "-m mypy --strict src tests scripts",
        "-m pytest",
    ]


def test_gate_stops_at_the_first_failure(tmp_path: Path) -> None:
    marker = tmp_path / "ran"
    commands = [
        [sys.executable, "-c", "raise SystemExit(3)"],
        [sys.executable, "-c", f"open({str(marker)!r}, 'w')"],
    ]

    assert run_all(commands, cwd=tmp_path) == 3
    assert not marker.exists()
