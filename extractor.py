
from dotenv import load_dotenv
from openai import OpenAI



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
  "report_date": "its the date of the email",
  "description": "A pipe burst under the kitchen sink and flooded the floor.",
  "amount": null
}
"""




def extract_claim(email_text: str) -> str:
    load_dotenv()
    client = OpenAI()
    response = client.chat.completions.create(
        model="gpt-6-luna",
        
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": email_text},
        ],
    )
    return response.choices[0].message.content


if __name__ == "__main__":
    sample_email = """
    Subject: Fender bender - Policy POL-99104
    Date: 2026-06-02

    Hello, my name is Alex Smith. On June 1, 2026, someone rear-ended my car at a red light. 
    The repair quote came back at $1,450.00. Please let me know what else you need.
    """

    result = extract_claim(sample_email)
    print(result)
