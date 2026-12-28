"""
Scores the extractor on the made-up emails in evals/.

evals/positive/  emails that must give a record. The .json next to each email
                 holds the expected record. Every field must match except the
                 description, because its wording varies.
evals/negative/  emails that must be rejected. The .json says what to expect:
                 { "missing": ["policy_number"] }  rejected for exactly this
                 { "rejected": true }              rejected for any reason

Each .json also has a "scenario": what the email tests. It is kept out of the
.txt because the whole .txt goes to the model, and a note would be a hint.

How to run
    uv run python run_eval.py
    This makes about 25 paid API calls, plus one for each retry. The last line
    shows what the run cost, in total and per email.
"""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from openai import OpenAIError

from extractor import extract_claim
from models.claimrecord import ClaimRecord
from usage_store import BudgetExceeded, StoreUnavailable, UsageStore

EVALS = Path(__file__).parent / "evals"
TARGET = 23  # of 25, about 90%


class CostCounter:
    """Stands in front of the real store and remembers the costs of this run.

    Why: extract_claim returns only the record, and the database holds every run
    together. Without a database (store is None), it still counts.
    """

    def __init__(self, store: UsageStore | None):
        self._store = store
        self.costs = []  # one per AI call, so a retry adds a second one

    def check_budget(self) -> None:
        if self._store:
            self._store.check_budget()

    def save_call(self, ai_call_record, request_id) -> None:
        self.costs.append(ai_call_record.cost_usd)
        if self._store:
            self._store.save_call(ai_call_record, request_id)


def find_problems(email_path: Path, store=None) -> list[str]:
    """Run one email and list what is wrong. An empty list means fully right."""
    expected = json.loads(email_path.with_suffix(".json").read_text(encoding="utf-8"))
    expected.pop("scenario", None)  # a note for people, not a field to compare
    missing = expected.get("missing")
    must_reject = "missing" in expected or "rejected" in expected

    try:
        email_text = email_path.read_text(encoding="utf-8")
        actual = extract_claim(email_text, store)
    except ValueError as error:
        right_reason = (
            not missing or str(error) == f"The email is missing: {', '.join(missing)}"
        )
        return [] if must_reject and right_reason else [f"rejected: {error}"]
    except OpenAIError as error:
        # A failed call counts as wrong, and the run carries on.
        return [f"API error: {error}"]

    if must_reject:
        return [f"accepted, but it must be rejected: {actual}"]

    # Through ClaimRecord, so "2026-06-01" and date(2026, 6, 1) compare equal.
    wanted = ClaimRecord.model_validate(expected).model_dump(exclude={"description"})
    got = actual.model_dump(exclude={"description"})
    return [
        f"{field}: expected {wanted[field]}, got {got[field]}"
        for field in wanted
        if got[field] != wanted[field]
    ]


def main() -> None:
    emails = sorted(EVALS.glob("*/*.txt"))
    # Evals use the real AI, so their cost is saved and counts towards the budget.
    counter = CostCounter(UsageStore.from_env("eval"))
    # A thread pool is a small team of workers that share a list of jobs.
    # Each job is one email. Nearly all of its time is spent waiting for the
    # model, so 5 workers wait side by side and the run ends about 5x sooner.
    # More workers could hit OpenAI's limit on requests per minute.
    #
    # pool.map gives each email to the next free worker, which calls
    # find_problems(email). Results come back in the order of `emails`, even
    # if a later email finishes first. "with" waits for all the workers and
    # then closes the pool. In Java: an ExecutorService with 5 threads.
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(lambda email: find_problems(email, counter), emails))

    for email, problems in zip(emails, results):
        print(f"{email.stem}: {'WRONG' if problems else 'ok'}")
        for problem in problems:
            print(f"    {problem}")

    print()
    for folder in ("positive", "negative"):
        group = [r for e, r in zip(emails, results) if e.parent.name == folder]
        print(f"{folder}: {group.count([])} of {len(group)}")

    score = results.count([])
    print(f"Fully right: {score} of {len(emails)} (target {TARGET})")

    total = sum(counter.costs)
    print(
        f"Cost: ${total:.4f} for {len(counter.costs)} calls, "
        f"${total / len(emails):.6f} per email"
    )


if __name__ == "__main__":
    try:
        main()
    except (BudgetExceeded, StoreUnavailable) as error:
        # Not the AI's fault, so stop instead of counting emails as wrong.
        raise SystemExit(f"Eval stopped, no score: {error}")
