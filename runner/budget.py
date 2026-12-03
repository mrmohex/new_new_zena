import time
import math
from pathlib import Path

from run_budget import BudgetExceededError
from runner.config import RunConfig


class RunStoppedError(RuntimeError):
    pass


class BudgetManager:

    def __init__(
        self,
        max_attempts: int,
        max_cost_usd: float,
        max_runtime_seconds: float,
        kill_file: Path
    ):

        # Validate attempt limit
        if type(max_attempts) is not int or max_attempts <= 0:
            raise ValueError(
                "Invalid attempt limit: must be a positive integer"
            )

        # Validate cost limit
        if (
                isinstance(max_cost_usd, bool)
                or not isinstance(max_cost_usd, (int, float))
                or not math.isfinite(max_cost_usd)
                or max_cost_usd < 0
        ):
            raise ValueError(
                "Invalid cost limit: must be a finite non-negative number"
            )

        # Validate runtime limit
        if (
                isinstance(max_runtime_seconds, bool)
                or not isinstance(max_runtime_seconds, (int, float))
                or not math.isfinite(max_runtime_seconds)
                or max_runtime_seconds <= 0
        ):
            raise ValueError(
                "Invalid runtime limit: must be a finite positive number"
            )

        self.max_attempts = max_attempts
        self.max_cost_usd = max_cost_usd
        self.max_runtime_seconds = max_runtime_seconds

        self.kill_file = Path(kill_file)

        self.attempts = 0
        self.spent_usd = 0.0

        self.started_at = time.monotonic()

    @classmethod
    def from_config(
        cls,
        config: RunConfig,
        run_dir: str | Path
    ) -> "BudgetManager":

        budget = config.budget

        return cls(
            max_attempts=budget["max_attempts"],
            max_cost_usd=budget["max_cost_usd"],
            max_runtime_seconds=budget["max_runtime_seconds"],
            kill_file=Path(run_dir) / "KILL"
        )

    def check_can_start(self):

        if self.kill_file.exists():
            raise RunStoppedError("Kill switch activated")

        elapsed = time.monotonic() - self.started_at

        if elapsed >= self.max_runtime_seconds:
            raise BudgetExceededError("Runtime limit reached")

        if self.attempts >= self.max_attempts:
            raise BudgetExceededError("Attempt limit reached")

    def reserve_attempt(self):

        self.check_can_start()

        self.attempts += 1

    def charge_cost(self, amount_usd: float):

        # Reject invalid numeric types and non-finite values
        if (
                isinstance(amount_usd, bool)
                or not isinstance(amount_usd, (int, float))
                or not math.isfinite(amount_usd)
        ):
            raise ValueError(
                "Cost must be a finite number"
            )

        # Reject negative costs
        if amount_usd < 0:
            raise ValueError(
                "Cost cannot be negative"
            )

        # Enforce the cost budget
        if self.spent_usd + amount_usd > self.max_cost_usd:
            raise BudgetExceededError(
                "Cost limit reached"
            )

        # Update cost only after successful validation
        self.spent_usd += amount_usd