from decimal import Decimal

from cost_report import format_report


def test_report_shows_budget_used_left_and_cost_per_email():
    # 4 emails took 5 calls, because one was retried.
    totals = {"Month": [("2026-12", 4, 5, Decimal("1.00"))]}

    report = format_report(Decimal("1.00"), totals, Decimal("5.00"))

    assert "Used  $1.0000 of $5.00 (20.00%)" in report
    assert "Left  $4.0000" in report
    assert report.splitlines()[-1].split() == ["2026-12", "4", "5", "1.0000", "0.250000"]


def test_nothing_left_when_over_the_budget():
    report = format_report(Decimal("5.01"), {}, Decimal("5.00"))

    assert "Left  $0.0000" in report
