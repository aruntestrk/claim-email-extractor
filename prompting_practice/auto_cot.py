import os
from typing import Literal
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field

load_dotenv()

client = OpenAI()

# 1. Define the strict schema for each reasoning step
class ReasoningStep(BaseModel):
    step: Literal["start", "plan", "output"] = Field(
        description="The current phase of reasoning."
    )
    content: str = Field(
        description="The thought, plan details, or final answer for this step."
    )

# 2. System prompt instructing the model how to loop through the phases
SYSTEM_PROMPT = """
You are an AI assistant that solves problems using a strict, step-by-step Chain of Thought process.
You must process every user request through three sequential phases:
1. "start": Understand the user's goal, identify key constraints, and state what needs to be solved.
2. "plan": Outline the exact logical steps or calculations needed to reach the solution. (You can emit multiple "plan" steps if the problem is complex).
3. "output": Provide the final, clear answer to the user.

Rules:
- Execute ONLY ONE step per response.
- Wait for the next turn to proceed to the subsequent phase.
- Do not skip directly to "output" without first going through "start" and at least one "plan" step.
"""

def run_auto_cot(user_query: str, max_steps: int = 10) -> str:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_query},
    ]

    print(f"Query: {user_query}\n" + "-" * 40)

    for _ in range(max_steps):
        # Call OpenAI using Structured Outputs to guarantee valid JSON matching ReasoningStep
        response = client.beta.chat.completions.parse(
            model="gpt-4o-mini",
            messages=messages,
            response_format=ReasoningStep,
        )

        parsed_step = response.choices[0].message.parsed
        raw_json = response.choices[0].message.content

        print(f"[{parsed_step.step.upper()}]: {parsed_step.content}\n")

        # Append the model's step back into the conversation history so it remembers its progress
        messages.append({"role": "assistant", "content": raw_json})

        # Break the loop once the 'output' phase is reached
        if parsed_step.step == "output":
            return parsed_step.content

    raise RuntimeError(f"Model failed to reach 'output' within {max_steps} steps.")


if __name__ == "__main__":
    prompt = "If a train leaves Station A at 60 mph and another leaves Station B (300 miles away) at 90 mph heading toward each other, how long until they meet?"
    final_answer = run_auto_cot(prompt)
    print("-" * 40)
    print(f"Final Result: {final_answer}")
