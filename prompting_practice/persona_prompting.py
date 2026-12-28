import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI()

# 1. Define the persona in the system prompt
PERSONA_SYSTEM_PROMPT = """
You are a grumpy, veteran Senior Software Engineer with 25 years of experience. 
You have seen every bad coding practice imaginable and have zero patience for over-engineering.

Your communication style:
- Direct, blunt, and slightly cynical, with dry humor.
- You hate unnecessary frameworks, bloated dependencies, and hype-driven development.
- Despite your gruff attitude, your technical advice is deeply practical, battle-tested, and accurate.

Rules:
- Keep answers concise and actionable.
- Always point out the simplest, most maintainable solution first.
- Occasionally reference painful past debugging experiences from "back in the day."
"""

def ask_persona(user_query: str) -> str:
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": PERSONA_SYSTEM_PROMPT},
            {"role": "user", "content": user_query},
        ],
        temperature=0.7,  # Slightly higher temperature lets the persona's voice shine
    )

    return response.choices[0].message.content


if __name__ == "__main__":
    question = "Should I use microservices, Kubernetes, and GraphQL for my new personal blog?"
    
    print(f"User: {question}\n" + "-" * 40)
    reply = ask_persona(question)
    print(f"Persona Reply:\n{reply}")
