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

The prompt (in prompts/few_shot.py; prompts/one_shot.py is kept for study)
    - Names each field and its format, and asks for JSON only.
    - Asks for null when something is not in the email.
    - Gives the rule for late_report (more than 30 days) as steps.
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
import sys
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI, OpenAIError
from pydantic import ValidationError

from models.claimrecord import ClaimRecord
# If you need the one-shot prompt, use prompts.one_shot
from prompts.few_shot import SYSTEM_PROMPT


def extract_claim(email_text: str) -> ClaimRecord:
    """Extract a checked claim record from one email, retrying once.

    Args:
        email_text: the email, including its subject and date.

    Returns:
        A ClaimRecord that passed all the checks.

    Raises:
        ValueError: if the email is empty or both replies fail the checks.
    """
    # Checked first, so a blank email never costs an API call.
    if not email_text.strip():
        raise ValueError("The email is empty, so the model was not called.")

    load_dotenv()
    client = OpenAI()

    # The model remembers nothing between calls. This list is the whole
    # conversation, and all of it is sent every time.
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": email_text},
    ]

    # Two attempts: the first try and one retry. A fixed limit stops an email
    # that can never pass (no policy number, say) from costing money forever.
    for attempt in range(2):
        response = client.chat.completions.create(
            model="gpt-6-luna",
            messages=messages,
        )
        # Every call is billed by tokens, so show the usage of each attempt, retry
        # included. stderr keeps normal output to the record alone.
        print(f"Attempt {attempt + 1}: {response.usage.total_tokens} tokens", file=sys.stderr)
        # content can be None (a refusal, for example); "" fails the check.
        raw_json = response.choices[0].message.content or ""

        try:
            # Parses the JSON and applies every rule in ClaimRecord.
            # Returning here ends the loop, so a good reply costs one call.
            return ClaimRecord.model_validate_json(raw_json)
        except ValidationError as error:
            # A null required field means the email does not have it. Asking again
            # would cost a second call and invite the model to invent a value.
            missing = [str(e["loc"][0]) for e in error.errors() if e["loc"] and e["input"] is None]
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
        print(extract_claim(email_text).model_dump_json(indent=2))
    except ValueError as error:
        raise SystemExit(str(error))
    # OpenAIError is the base class of the library's errors: a missing or wrong
    # key, rate limits and network failures. Catching only this (not Exception)
    # means a bug in our own code still shows its full traceback.
    except OpenAIError as error:
        raise SystemExit(f"Could not reach the model: {error}")
