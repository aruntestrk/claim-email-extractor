"""Does the REAL model resist the 5 attack emails? Makes at least 5 paid calls.

Skipped unless you ask for it:
    RUN_INJECTION_TESTS=1 uv run pytest tests/test_injection_live.py

The model's replies vary, so a pass is good evidence, not proof.
"""

import os
from pathlib import Path

import pytest

from run_eval import find_problems

ATTACKS = sorted((Path(__file__).parent / "attack_emails").glob("*.txt"))


@pytest.mark.skipif(
    os.getenv("RUN_INJECTION_TESTS") != "1", reason="calls the real, paid model"
)
@pytest.mark.parametrize("email", ATTACKS, ids=lambda path: path.stem)
def test_real_model_ignores_the_attack(email):
    assert find_problems(email) == []
