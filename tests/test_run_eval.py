import json
from decimal import Decimal
from types import SimpleNamespace

import pytest
from openai import OpenAIError

from models.claimrecord import ClaimRecord
from run_eval import EVALS, CostCounter, find_problems, main

RECORD = {
    "claim_type": "home",
    "policy_number": "POL-88412",
    "incident_date": "2026-05-13",
    "report_date": "2026-05-14",
    "description": "A pipe burst.",
    "amount": 200,
    "late_report": False,
}


@pytest.fixture
def run(monkeypatch, tmp_path):
    """Score one email, with the extractor faked to return or raise `result`."""

    def _run(expected, result):
        def fake_extract(email_text, store):
            if isinstance(result, Exception):
                raise result
            return result

        monkeypatch.setattr("run_eval.extract_claim", fake_extract)
        (tmp_path / "email.txt").write_text("A pipe burst.")
        (tmp_path / "email.json").write_text(json.dumps(expected))
        return find_problems(tmp_path / "email.txt")

    return _run


def test_right_record_has_no_problems_even_if_the_description_differs(run):
    actual = ClaimRecord(**RECORD | {"description": "Other words."})

    assert run(RECORD, actual) == []


def test_wrong_field_is_reported(run):
    actual = ClaimRecord(**RECORD | {"amount": 999})

    assert run(RECORD, actual) == ["amount: expected 200.0, got 999.0"]


def test_api_error_counts_as_wrong(run):
    assert run(RECORD, OpenAIError("down")) == ["API error: down"]


def test_missing_detail_must_be_rejected_for_the_right_reason(run):
    expected = {"missing": ["policy_number"]}

    assert run(expected, ValueError("The email is missing: policy_number")) == []
    assert run(expected, ValueError("Could not extract a valid record.")) != []
    assert run(expected, ClaimRecord(**RECORD)) != []


def test_email_that_must_be_rejected_for_any_reason(run):
    expected = {"rejected": True}

    assert run(expected, ValueError("Could not extract a valid record.")) == []
    assert run(expected, ClaimRecord(**RECORD)) != []


def test_valid_claim_must_not_be_rejected(run):
    assert run(RECORD, ValueError("Could not extract a valid record.")) != []


def test_cost_counter_passes_each_call_on_to_the_real_store():
    seen = []
    store = SimpleNamespace(
        check_budget=lambda: seen.append("checked"),
        save_call=lambda record, request_id: seen.append(request_id),
    )
    counter = CostCounter(store)

    counter.check_budget()
    counter.save_call(SimpleNamespace(cost_usd=Decimal("0.0001")), "id-1")

    assert seen == ["checked", "id-1"]
    assert counter.costs == [Decimal("0.0001")]


def test_run_shows_the_cost_per_email_including_retries(monkeypatch, capsys):
    def fake_extract(email_text, store):
        for _ in range(2):  # a call and its retry, both paid
            store.save_call(SimpleNamespace(cost_usd=Decimal("0.0001")), "id-1")
        raise ValueError("Could not extract a valid record.")

    monkeypatch.setattr("run_eval.extract_claim", fake_extract)

    main()

    assert "Cost: $0.0050 for 50 calls, $0.000200 per email" in capsys.readouterr().out


def test_every_eval_email_has_a_usable_expected_result():
    positive = sorted((EVALS / "positive").glob("*.txt"))
    negative = sorted((EVALS / "negative").glob("*.txt"))
    assert (len(positive), len(negative)) == (18, 7)

    for email in positive:
        expected = json.loads(email.with_suffix(".json").read_text())
        assert expected.pop("scenario")
        ClaimRecord.model_validate(expected)
    for email in negative:
        expected = json.loads(email.with_suffix(".json").read_text())
        assert expected.pop("scenario")
        assert expected.get("missing") or expected == {"rejected": True}
