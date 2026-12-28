"""
Works out what one AI call cost. No database and no network here.

OpenAI counts the tokens and sends the counts with every reply. The prices
come from settings.toml.

    cost = tokens x price / 1,000,000, for input, cached input and output
"""
import tomllib
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

SETTINGS_FILE = Path(__file__).parent / "settings.toml"
# Decimal keeps tiny amounts of money exact. A float would round them.
SETTINGS = tomllib.loads(SETTINGS_FILE.read_text(encoding="utf-8"), parse_float=Decimal)
PRICES = SETTINGS["prices"]
MONTHLY_BUDGET_USD = SETTINGS["budget"]["monthly_usd"]


@dataclass(frozen=True)
class AiCallRecord:
    """The receipt for one finished AI call. Creating it does not call the AI.

    Never holds email text or the reply. frozen=True means the numbers cannot
    be changed after the record is made.
    """

    model: str
    attempt: int  # 1 is the first try, 2 is the retry
    input_tokens: int  # includes the cached ones
    cached_tokens: int
    output_tokens: int
    cost_usd: Decimal

    def log_line(self) -> str:
        """One line for the log: numbers only, so no claim details can leak."""
        return (
            f"model={self.model} attempt={self.attempt} input={self.input_tokens} "
            f"cached={self.cached_tokens} output={self.output_tokens} "
            f"cost_usd={self.cost_usd:.8f}"
        )


def get_prices(model: str) -> dict:
    """Call this before the AI, so a model with no price never costs money."""
    if model not in PRICES:
        raise RuntimeError(f"No price for {model}. Add it to settings.toml.")
    return PRICES[model]


def measure_call(model: str, attempt: int, usage) -> AiCallRecord:
    """Turn the token counts in an OpenAI reply into a cost.

    Example, with prices of 0.10, 0.01 and 0.50: 2,000 input tokens (500 of them
    cached) and 200 output tokens cost (150 + 5 + 100) / 1,000,000 = $0.000255.
    """
    prices = get_prices(model)
    details = usage.prompt_tokens_details
    # Input that OpenAI has just seen is cheaper. The details can be missing.
    cached = (details.cached_tokens or 0) if details else 0

    # prompt_tokens includes the cached ones, so take them out of the full-price
    # part. Otherwise they would be charged twice.
    cost = (
        (usage.prompt_tokens - cached) * prices["input"]
        + cached * prices["cached_input"]
        + usage.completion_tokens * prices["output"]
    ) / 1_000_000  # the prices are per 1 million tokens

    return AiCallRecord(model, attempt, usage.prompt_tokens, cached, usage.completion_tokens, cost)
