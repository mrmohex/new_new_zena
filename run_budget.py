import time

class BudgetExceededError(RuntimeError):
    pass


class RunBudget:
    def __init__(self, max_requests,max_candidates,max_rounds,max_runtime_seconds):
        self.max_requests = max_requests
        self.requests_used = 0
        self.max_candidates=max_candidates
        self.candidates_used = 0
        self.max_rounds = max_rounds
        self.rounds_used = 0
        self.max_runtime_seconds =  max_runtime_seconds
        self.start_time = time.monotonic()

        if max_requests <= 0:
            raise ValueError("max_requests must be positive")

        if max_candidates <= 0:
            raise ValueError("max_candidates must be positive")

        if max_rounds <= 0:
            raise ValueError("max_rounds must be positive")

        if max_runtime_seconds <= 0:
            raise ValueError("max_runtime_seconds must be positive")

    def consume_request(self):
        if self.requests_used >= self.max_requests:
            raise BudgetExceededError("Request limit reached")

        self.requests_used += 1


    def consume_candidate(self):
        if self.candidates_used >= self.max_candidates:
            raise BudgetExceededError("Request limit reached")
        self.candidates_used += 1

    def consume_candidates(self,amount):
        if amount <= 0:
            raise ValueError('Amount must be positive')

        if self.candidates_used + amount > self.max_candidates:
            raise BudgetExceededError("Candidate limit reached")

        self.candidates_used += amount

    def consume_round(self):
        if self.rounds_used >= self.max_rounds:
            raise BudgetExceededError("Round limit reached")
        self.rounds_used += 1

    def check_runtime(self):
        elapsed = time.monotonic() - self.start_time
        if elapsed >= self.max_runtime_seconds:
            raise BudgetExceededError("Time limit reached")

if __name__ == "__main__":
    budget = RunBudget(
        max_requests=20,
        max_candidates=20,
        max_rounds=3,
        max_runtime_seconds=2
    )

    time.sleep(3)
    budget.check_runtime()