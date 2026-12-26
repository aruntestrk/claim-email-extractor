"""
Claim email extractor: turns an insurance claim email into a JSON record.

What it does
    1. Takes the text of a claim email.
    2. Sends it to an OpenAI model together with SYSTEM_PROMPT.
    3. Returns the model's reply, which should be JSON with these fields:
       claim_type, policy_number, incident_date, report_date,
       description and amount.

The prompt
    - Names each field and its format, and asks for JSON only.
    - Asks for null when something is not in the email.
    - Shows one example email and reply (one-shot prompting). The model
      copies the example, so it must look exactly like a real reply.

Not done yet
    The reply is returned as plain text and is not checked. A Pydantic
    ClaimRecord model and one retry are the next step.

How to run
    uv run python extractor.py
    This reads OPENAI_API_KEY from .env and makes one paid API call
    using the sample email at the bottom of this file.
"""

from dotenv import load_dotenv
from openai import OpenAI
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
    """Send one claim email to the model and return its reply.

    Args:
        email_text: the email, including its subject and date.

    Returns:
        The reply text. It is expected to be JSON but is not checked yet.
    """
    load_dotenv()
    client = OpenAI()
    response = client.chat.completions.create(
        model="gpt-6-luna",
        
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": email_text},
        ],
    )
    raw_json = response.choices[0].message.content
    record = ClaimRecord.model_validate_json(raw_json)
   
    return record


if __name__ == "__main__":
    sample_email = """
    Subject: Fender bender - Policy POL-99104
    Date: 2026-06-02

    Hello, my name is Alex Smith. On June 1, 2026, someone rear-ended my car at a red light. 
    The repair quote came back at $1,450.00. Please let me know what else you need.
    """

    result = extract_claim(sample_email)
    print(result)
