"""
Claim email extractor: turns an insurance claim email into a JSON record.

What it does
    1. Takes the text of a claim email.
    2. Sends it to an OpenAI model together with SYSTEM_PROMPT.
    3. Checks the reply against the ClaimRecord model, which has these
       fields: claim_type, policy_number, incident_date, report_date,
       description and amount.
    4. If the check fails, sends the error back and asks once more.
    5. Returns a ClaimRecord, or raises a clear error after two failures.

The prompt
    - Names each field and its format, and asks for JSON only.
    - Asks for null when something is not in the email.
    - Shows one example email and reply (one-shot prompting). The model
      copies the example, so it must look exactly like a real reply.

Not done yet
    An empty email is still sent to the model, and API errors or a missing
    key are not handled.

How to run
    uv run python extractor.py
    This reads OPENAI_API_KEY from .env and makes one paid API call
    (two if the first reply fails the check) using the sample email at the
    bottom of this file.
"""
import sys
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import ValidationError

from models.claimrecord import ClaimRecord



SYSTEM_PROMPT = """
You extract data from insurance claim emails.
Reply with valid JSON only. Do not include any extra text, explanations, or markdown code fences.

Fields:
- claim_type: one of "motor", "home", "travel", or "other"
- policy_number: string (e.g., "POL-12345")
- incident_date: string in YYYY-MM-DD format
- report_date: the date of the email, in YYYY-MM-DD format.
- description: brief string summarizing the incident
- amount: number (float or integer, without currency symbols)

If a field is missing or not mentioned in the email, set its value to null.

Example email:
Subject: Kitchen pipe burst - Policy POL-88412
Date: 2026-05-14

Hi, I'm Jane Doe. Yesterday, May 13, 2026, a pipe burst under my kitchen sink and flooded the floor. I am waiting for the plumber's invoice before I know the final repair cost.

Example reply:
{
  "claim_type": "home",
  "policy_number": "POL-88412",
  "incident_date": "2026-05-13",
  "report_date": "2026-05-14",
  "description": "A pipe burst under the kitchen sink and flooded the floor.",
  "amount": null
}
"""




def extract_claim(email_text: str) -> ClaimRecord:
    """Extract a checked claim record from one email, retrying once.

    Args:
        email_text: the email, including its subject and date.

    Returns:
        A ClaimRecord that passed all the checks.

    Raises:
        ValueError: if both replies fail the checks.
    """
    load_dotenv()
    client = OpenAI()

    if not email_text or not email_text.strip():
        raise ValueError("Email content is empty and LLM will not be invoked.")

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
        # content can be None (a refusal, for example); "" fails the check.
        raw_json = response.choices[0].message.content or ""

        try:
            # Parses the JSON and applies every rule in ClaimRecord.
            # Returning here ends the loop, so a good reply costs one call.
            return ClaimRecord.model_validate_json(raw_json)
        except ValidationError as error:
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
        print(extract_claim(email_text))
    except ValueError as error:
        raise SystemExit(str(error))
