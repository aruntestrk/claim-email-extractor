"""
Shows how much of this month's budget is used, and the cost per month, quarter,
half-year and year. Reads the database only: free, and the AI is not called.

How to run
    uv run python cost_report.py
"""
import psycopg

from costs import MONTHLY_BUDGET_USD
from usage_store import UsageStore


def format_report(spent, totals, budget) -> str:
    left = max(budget - spent, 0)
    percent = f" ({spent / budget:.2%})" if budget else ""
    lines = [
        "This month's budget (US dollars, UTC months)",
        f"  Used  ${spent:.4f} of ${budget:.2f}{percent}",
        f"  Left  ${left:.4f}",
    ]
    for name, rows in totals.items():
        lines.append(f"\n{name:<10} {'Emails':>7} {'Calls':>7} {'Cost':>11} {'Per email':>11}")
        for period, emails, calls, cost in rows:
            lines.append(f"{period:<10} {emails:>7} {calls:>7} {cost:>11.4f} {cost / emails:>11.6f}")
    return "\n".join(lines)


if __name__ == "__main__":
    store = UsageStore.from_env("cli")
    if store is None:
        raise SystemExit("DATABASE_URL is not set in .env, so there are no costs to show.")
    try:
        print(format_report(*store.read_report(), MONTHLY_BUDGET_USD))
    except psycopg.Error as error:
        raise SystemExit(f"Cannot read the costs: {type(error).__name__}")
