"""
Saves what each AI call cost, and stops new calls at the monthly limit.
The only file that talks to the database.

The table is in schema.sql. The address is DATABASE_URL, in .env and in Vercel.
"""
import os
import sys
from decimal import Decimal
from uuid import UUID

import psycopg
from dotenv import load_dotenv

from costs import MONTHLY_BUDGET_USD, AiCallRecord

WARN_AT = Decimal("0.8")  # log a warning from 80% of the budget

# %(name)s are placeholders: the driver sends the values separately, so a value
# can never be run as SQL (no SQL injection).
INSERT_CALL = """
INSERT INTO ai_calls (request_id, source, model, attempt,
                      input_tokens, cached_tokens, output_tokens, cost_usd)
VALUES (%(request_id)s, %(source)s, %(model)s, %(attempt)s,
        %(input_tokens)s, %(cached_tokens)s, %(output_tokens)s, %(cost_usd)s)
"""

# Everything since the 1st of this month, in UTC. No rows gives 0, not null.
MONTH_TOTAL = """
SELECT coalesce(sum(cost_usd), 0) FROM ai_calls
WHERE created_at >= date_trunc('month', now(), 'UTC')
"""

# How each period is named, for example 2026-12, 2026 Q4, 2026 H2 and 2026.
PERIODS = {
    "Month": "to_char(day, 'YYYY-MM')",
    "Quarter": "to_char(day, 'YYYY \"Q\"Q')",
    "Half-year": "to_char(day, 'YYYY') || CASE WHEN extract(month FROM day) <= 6 THEN ' H1' ELSE ' H2' END",
    "Year": "to_char(day, 'YYYY')",
}

# {label} is always one of the PERIODS above, never something a user typed.
PERIOD_TOTALS = """
SELECT {label} AS period, count(DISTINCT request_id), count(*), sum(cost_usd)
FROM (SELECT created_at AT TIME ZONE 'UTC' AS day, request_id, cost_usd FROM ai_calls) AS calls
GROUP BY period ORDER BY period DESC
"""


class BudgetExceeded(Exception):
    """This month's spending has reached the limit."""


class StoreUnavailable(Exception):
    """The database cannot be reached, so the spending is unknown."""


class UsageStore:
    def __init__(self, database_url: str, source: str):
        self._database_url = database_url
        self._source = source  # 'api', 'eval' or 'cli'

    @classmethod
    def from_env(cls, source: str) -> "UsageStore | None":
        """The store, or None when no database is set up."""
        load_dotenv()
        database_url = os.getenv("DATABASE_URL")
        return cls(database_url, source) if database_url else None

    def check_budget(self) -> None:
        """Call this before every AI call. Raises if the call must not happen.

        Why: OpenAI bills us afterwards, so this is where we can still say no.
        It adds up this month's rows and compares the total with the limit in
        settings.toml. Requests running at the same moment see the same total,
        so the limit can be passed by the cost of a few calls.

        Raises:
            BudgetExceeded: the limit is reached.
            StoreUnavailable: the total cannot be read.
        """
        try:
            with psycopg.connect(self._database_url, connect_timeout=5) as connection:
                spent = connection.execute(MONTH_TOTAL).fetchone()[0]
        except psycopg.Error as error:
            # Unknown spending could be over the limit, so refuse.
            raise StoreUnavailable(f"Cannot read the spending: {type(error).__name__}") from None

        if spent >= MONTHLY_BUDGET_USD:
            raise BudgetExceeded(f"Monthly budget reached: ${spent:.2f} of ${MONTHLY_BUDGET_USD}")
        # Still allowed, but say so early: with a limit of $5, this starts at $4.
        if spent >= MONTHLY_BUDGET_USD * WARN_AT:
            print(f"Budget warning: ${spent:.2f} of ${MONTHLY_BUDGET_USD} used", file=sys.stderr)

    def read_report(self) -> tuple[Decimal, dict[str, list[tuple]]]:
        """This month's total, and (period, emails, calls, cost) rows for each kind of period."""
        with psycopg.connect(self._database_url, connect_timeout=5) as connection:
            spent = connection.execute(MONTH_TOTAL).fetchone()[0]
            totals = {
                name: connection.execute(PERIOD_TOTALS.format(label=label)).fetchall()
                for name, label in PERIODS.items()
            }
        return spent, totals

    def save_call(self, ai_call_record: AiCallRecord, request_id: UUID) -> None:
        """Save one row. Call this after every AI call, good reply or bad.

        Why: check_budget() can only count the rows saved here.
        Never raises on a database error: the call is already paid for by now,
        so the user still gets the answer. That cost is then missing from the total.
        """
        # The names match the %(name)s placeholders in INSERT_CALL. The database
        # adds id and created_at itself.
        row = {
            "request_id": request_id,
            "source": self._source,
            "model": ai_call_record.model,
            "attempt": ai_call_record.attempt,
            "input_tokens": ai_call_record.input_tokens,
            "cached_tokens": ai_call_record.cached_tokens,
            "output_tokens": ai_call_record.output_tokens,
            "cost_usd": ai_call_record.cost_usd,
        }
        try:
            # "with" commits the row and closes the connection.
            with psycopg.connect(self._database_url, connect_timeout=5) as connection:
                connection.execute(INSERT_CALL, row)
        except psycopg.Error as error:
            # Only the type: the message can hold the database address.
            print(f"Cost not saved: {type(error).__name__}", file=sys.stderr)
