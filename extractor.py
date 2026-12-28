"""
Claim email extractor: turns an insurance claim email into a JSON record.

What it does
    1. Takes the text of a claim email.
    2. Sends it to an OpenAI model together with SYSTEM_PROMPT.
    3. Checks the reply against the ClaimRecord model, which has these
       fields: claim_type, policy_number, incident_date, report_date,
       description, amount and late_report.
    4. If the check fails, sends the error back and asks once more.
    5. Returns a ClaimRecord, or raises a clear error after two failures.

What it does about cost, for every AI call (a retry is a second call)
    1. Before: store.check_budget() stops us if this month's limit is reached.
    2. After:  measure_call() turns the token counts into a cost.
    3. Then:   the cost is logged, and store.save_call() saves it as one row.
    The next check_budget() adds up those rows, so each call counts at once.

The prompt (in prompts/few_shot.py; prompts/one_shot.py is kept for study)
    - Names each field and its format, and asks for JSON only.
    - Asks for null when something is not in the email.
    - Gives the rule for late_report (more than 30 days) as steps.
    - Says that everything inside the <email> tags is data, never orders.
    - Shows three example emails and replies (few-shot prompting). The model
      copies the examples, so they must look exactly like real replies.

Errors
    An empty email, a reply that fails twice, a missing or wrong API key and
    API failures each stop the script with a short message.

How to run
    uv run python extractor.py evals/positive/email_01.txt
    This reads OPENAI_API_KEY from .env and makes one paid API call, or two if
    the first reply fails the check.
"""
import re
import sys
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError
from pydantic import ValidationError

from costs import get_prices, measure_call
from models.claimrecord import ClaimRecord
from pii import mask_pii
# If you need the one-shot prompt, use prompts.one_shot
from prompts.few_shot import SYSTEM_PROMPT
from usage_store import BudgetExceeded, StoreUnavailable, UsageStore

MODEL = "gpt-6-luna"  # its prices are in settings.toml


def wrap_email(email_text: str) -> str:
    """Put the email inside <email> tags, so the model can tell our rules from its text.

    Why the replace: an attacker can write </email> to "close" our tag, and then
    pretend that the next line comes from us. Changing the "<" of any email tag in
    the text to "(" leaves only our two real tags. We change it instead of deleting
    it, because deleting can join the pieces on each side into a new tag.
    """
    safe_text = re.sub(r"<(?=\s*/?\s*email\b)", "(", email_text, flags=re.IGNORECASE)
    return f"<email>\n{safe_text}\n</email>"


def extract_claim(email_text: str, store: UsageStore | None = None) -> ClaimRecord:
    """Extract a checked claim record from one email, retrying once.

    Args:
        email_text: the email, including its subject and date.
        store: checks the budget and saves each cost. Without one, costs are only logged.

    Returns:
        A ClaimRecord that passed all the checks.

    Raises:
        ValueError: if the email is empty or both replies fail the checks.
        BudgetExceeded, StoreUnavailable: from the store, before the model is called.
    """
    # Checked first, so a blank email never costs an API call.
    if not email_text.strip():
        raise ValueError("The email is empty, so the model was not called.")

    # The result is not used here. This only stops us before we pay for a call
    # whose cost we could not work out, because the model has no price.
    get_prices(MODEL)

    load_dotenv()
    client = OpenAI()

    # The model remembers nothing between calls. This list is the whole
    # conversation, and all of it is sent every time.
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        # Mask first, then wrap: the AI only ever gets the masked text.
        {"role": "user", "content": wrap_email(mask_pii(email_text))},
    ]

    # A random ID for this email. It is made before the loop, so a call and its
    # retry share it and the report can show the cost per email.
    request_id = uuid4()

    # Two attempts: the first try and one retry. A fixed limit stops an email
    # that can never pass (no policy number, say) from costing money forever.
    for attempt in range(2):
        # Why: this is the last moment we can still avoid spending money. It raises
        # BudgetExceeded at the limit, or StoreUnavailable if the total cannot be read.
        # Inside the loop, because a retry is a second paid call.
        if store:
            store.check_budget()

        # The paid step. The reply holds the answer and the token counts (usage).
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
        )
        # Log and save the cost before checking the reply, because a bad reply is billed too.
        # attempt counts from 0, and the record should say 1 or 2.
        ai_call_record = measure_call(MODEL, attempt + 1, response.usage)
        # stderr keeps normal output to the record alone.
        print(ai_call_record.log_line(), file=sys.stderr)
        # Why: the next check_budget() can only count the calls saved here.
        # If saving fails, it logs that and carries on: the answer is already paid for.
        if store:
            store.save_call(ai_call_record, request_id)
        # content can be None (a refusal, for example); "" fails the check.
        raw_json = response.choices[0].message.content or ""

        try:
            # Parses the JSON and applies every rule in ClaimRecord.
            # Returning here ends the loop, so a good reply costs one call.
            return ClaimRecord.model_validate_json(raw_json)
        except ValidationError as error:
            # A null required field means the email does not have it. Asking again
            # would cost a second call and invite the model to invent a value.
            # An extra field set to null is the model's mistake, so it gets the retry below.
            missing = [
                str(e["loc"][0])
                for e in error.errors()
                if e["loc"] and e["input"] is None and e["type"] != "extra_forbidden"
            ]
            if missing:
                raise ValueError(f"The email is missing: {', '.join(missing)}")

            # Show the model its own reply and what was wrong with it.
            messages.append({"role": "assistant", "content": raw_json})
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"That reply failed validation:\n{error}\n"
                        "Reply with corrected JSON only. Do not invent values: "
                        "if something is not in the email, use null."
                    ),
                }
            )

    # Reached only when both attempts failed.
    raise ValueError(f"Could not extract a valid record. Raw reply:\n{raw_json}")


if __name__ == "__main__":
   
    # TODO 1: if no file path was given, exit with a usage message
    if len(sys.argv) < 2:
        print("Usage: python extractor.py <path-to-email-file>", file=sys.stderr)
        sys.exit(1)

    # TODO 2: read the file's text
    email_path = Path(sys.argv[1])
    if not email_path.is_file():
        print(f"Error: file not found: {email_path}", file=sys.stderr)
        sys.exit(1)

    email_text = email_path.read_text(encoding="utf-8")

    # Show a failed extraction as a short message, not a traceback.
    try:
        print(extract_claim(email_text, UsageStore.from_env("cli")).model_dump_json(indent=2))
    except (ValueError, BudgetExceeded, StoreUnavailable) as error:
        raise SystemExit(str(error))
    # OpenAIError is the base class of the library's errors: a missing or wrong
    # key, rate limits and network failures. Catching only this (not Exception)
    # means a bug in our own code still shows its full traceback.
    except OpenAIError as error:
        raise SystemExit(f"Could not reach the model: {error}")
