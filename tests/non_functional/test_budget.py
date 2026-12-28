"""
Non-functional: monthly spending limit.

Risk:       heavy use, or a leaked key, runs up the OpenAI bill.
Protection: before every AI call, usage_store.py adds up this month's costs and
            refuses at the limit in settings.toml. If the database cannot be
            read, it refuses too, because the spending is unknown.
AI:         faked, and so is the database. These tests are free.
"""
from decimal import Decimal
from types import SimpleNamespace

import psycopg
import pytest
from fastapi.testclient import TestClient

import usage_store
from api.claim_api import app
from extractor import extract_claim
from usage_store import BudgetExceeded, StoreUnavailable, UsageStore

client = TestClient(app)
STORE = UsageStore("postgresql://secret-host/db", "api")


@pytest.fixture
def spent(monkeypatch):
    """Pretend this much was spent this month, with a limit of 5 dollars."""

    class FakeConnection:
        def __init__(self, total):
            self.total = Decimal(total)

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def execute(self, sql):
            return SimpleNamespace(fetchone=lambda: (self.total,))

    def _spent(total):
        monkeypatch.setattr(usage_store, "MONTHLY_BUDGET_USD", Decimal("5.00"))
        monkeypatch.setattr(
            "usage_store.psycopg.connect", lambda *args, **kwargs: FakeConnection(total)
        )

    return _spent


# NF-14: just under the limit still works, with a warning in the log.
def test_under_the_limit_is_allowed_with_a_warning(spent, capsys):
    spent("4.99")

    STORE.check_budget()

    assert "Budget warning: $4.99 of $5.00 used" in capsys.readouterr().err


def test_low_spending_gives_no_warning(spent, capsys):
    spent("3.99")

    STORE.check_budget()

    assert capsys.readouterr().err == ""


# NF-15: at the limit, the AI is never called.
def test_at_the_limit_the_ai_is_not_called(spent, monkeypatch):
    spent("5.00")

    def fail_if_called(**kwargs):
        pytest.fail("The AI was called over the budget")

    completions = SimpleNamespace(create=fail_if_called)
    fake_client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    monkeypatch.setattr("extractor.OpenAI", lambda: fake_client)

    with pytest.raises(BudgetExceeded):
        extract_claim("A pipe burst.", STORE)


# NF-16: unknown spending is treated as too much.
def test_database_down_refuses_the_call(monkeypatch):
    def fail(*args, **kwargs):
        raise psycopg.OperationalError("cannot reach secret-host")

    monkeypatch.setattr("usage_store.psycopg.connect", fail)

    with pytest.raises(StoreUnavailable) as error:
        STORE.check_budget()

    assert "secret-host" not in str(error.value)


# NF-17: the caller gets a 503 with fixed text.
@pytest.mark.parametrize(
    "error, detail",
    [
        (BudgetExceeded("$5.00 of $5.00"), "Monthly budget reached"),
        (StoreUnavailable("OperationalError"), "Cost tracking is unavailable"),
    ],
)
def test_refusal_is_a_503_with_fixed_text(monkeypatch, error, detail):
    def refuse(email_text, store):
        raise error

    assert post(monkeypatch, refuse) == (503, {"detail": detail})


# NF-18: the live API never runs without a limit.
def test_api_without_a_database_refuses_everyone(monkeypatch):
    def fail_if_called(email_text, store):
        pytest.fail("extract_claim was called without a spending limit")

    no_store = SimpleNamespace(from_env=lambda source: None)
    monkeypatch.setattr("api.claim_api.UsageStore", no_store)

    assert post(monkeypatch, fail_if_called) == (503, {"detail": "Cost tracking is not set up"})


def post(monkeypatch, fake_extract):
    monkeypatch.setenv("APP_API_KEY", "test-key")
    monkeypatch.setattr("api.claim_api.extract_claim", fake_extract)
    response = client.post(
        "/extract", json={"email_text": "My pipe burst."}, headers={"X-API-Key": "test-key"}
    )
    return response.status_code, response.json()
