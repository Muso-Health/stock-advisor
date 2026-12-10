"""Writes the published OpenAPI contract (contract/openapi.json) from the app.

python scripts/dump_openapi.py [path]
"""

import json
import sys
from pathlib import Path

from stock_advisor.api.app import create_app
from stock_advisor.config.settings import Settings

ROOT = Path(__file__).resolve().parent.parent
CONTRACT = Path("contract/openapi.json")


def render() -> str:
    app = create_app(Settings.model_construct())
    return json.dumps(app.openapi(), indent=2, ensure_ascii=False) + "\n"


def write(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(), encoding="utf-8")


def main(argv: list[str]) -> int:
    path = Path(argv[0]) if argv else ROOT / CONTRACT
    write(path)
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
