from decimal import Decimal
from types import SimpleNamespace

import pytest

import costs

# Fixed prices, so a price change in settings.toml never breaks these tests.
TEST_PRICES = {
    "test-model": {
        "input": Decimal("0.10"),
        "cached_input": Decimal("0.01"),
        "output": Decimal("0.50"),
    }
}


@pytest.fixture(autouse=True)
def fixed_prices(monkeypatch):
    monkeypatch.setattr(costs, "PRICES", TEST_PRICES)


def usage(input_tokens, output_tokens, cached=None):
    details = None if cached is None else SimpleNamespace(cached_tokens=cached)
    return SimpleNamespace(
        prompt_tokens=input_tokens,
        completion_tokens=output_tokens,
        prompt_tokens_details=details,
    )


def test_input_and_output_have_their_own_price():
    # 744 x 0.10 = 74.4 and 105 x 0.50 = 52.5. Together 126.9, per million.
    call = costs.measure_call("test-model", 1, usage(744, 105))

    assert call.cost_usd == Decimal("0.0001269")


def test_cached_input_is_cheaper():
    # 600 x 0.10 + 400 x 0.01 = 64, per million.
    call = costs.measure_call("test-model", 1, usage(1000, 0, cached=400))

    assert call.cost_usd == Decimal("0.000064")


def test_model_without_a_price_is_refused():
    with pytest.raises(RuntimeError, match="No price for unknown-model"):
        costs.get_prices("unknown-model")


def test_log_line_shows_tokens_and_cost():
    line = costs.measure_call("test-model", 2, usage(744, 105)).log_line()

    assert line == (
        "model=test-model attempt=2 input=744 cached=0 output=105 cost_usd=0.00012690"
    )
