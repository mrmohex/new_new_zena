
import json
from pathlib import Path

from contracts.validate import validate


PROJECT_ROOT = Path(__file__).resolve().parents[1]

SMOKE_STRATEGY_PATH = (
    PROJECT_ROOT / "configs" / "smoke_strategy.json"
)


def load_smoke_strategy_records() -> dict[str, dict]:

    strategy = json.loads(
        SMOKE_STRATEGY_PATH.read_text(encoding="utf-8")
    )

    if not isinstance(strategy, dict):
        raise ValueError("Invalid strategy record")

    if strategy.get("schema") != "strategy/1":
        raise ValueError("Expected strategy/1 schema")

    problems = validate(strategy)

    if problems:
        raise ValueError(
            "Invalid strategy:\n"
            + "\n".join(problems)
        )

    return {
        strategy["id"]: strategy
    }
