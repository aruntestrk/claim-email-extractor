import json
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest

from costs import AiCallRecord
from extractor import extract_claim
from usage_store import UsageStore

CALL = AiCallRecord("test-model", 1, 744, 0, 105, Decimal("0.0001269"))


def test_no_database_set_up_means_no_store(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "")

    assert UsageStore.from_env("cli") is None


def test_database_failure_does_not_lose_the_answer(monkeypatch, capsys):
    def fail(*args, **kwargs):
        raise psycopg.OperationalError("cannot reach secret-host")

    monkeypatch.setattr("usage_store.psycopg.connect", fail)

    UsageStore("postgresql://secret-host/db", "api").save_call(CALL, uuid4())

    assert capsys.readouterr().err == "Cost not saved: OperationalError\n"


def test_a_call_and_its_retry_are_both_saved_with_one_request_id(monkeypatch):
    # The first reply is useless but still billed. The second one is good.
    good = {
        "claim_type": "home",
        "policy_number": "POL-88412",
        "incident_date": "2026-03-01",
        "report_date": "2026-03-02",
        "description": "A pipe burst.",
        "amount": None,
        "late_report": False,
    }
    replies = iter(["not JSON", json.dumps(good)])

    def fake_create(**kwargs):
        message = SimpleNamespace(content=next(replies))
        usage = SimpleNamespace(prompt_tokens=10, completion_tokens=5, prompt_tokens_details=None)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)

    completions = SimpleNamespace(create=fake_create)
    fake_client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    monkeypatch.setattr("extractor.OpenAI", lambda: fake_client)

    saved = []
    store = SimpleNamespace(
        check_budget=lambda: None,
        save_call=lambda call, request_id: saved.append((call, request_id)),
    )

    extract_claim("A pipe burst.", store)

    assert [call.attempt for call, _ in saved] == [1, 2]
    assert saved[0][1] == saved[1][1]
