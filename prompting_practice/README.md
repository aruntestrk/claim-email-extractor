# Prompting practice

Two small scripts that try out one prompting technique each. They are for study only: the API does not import them. The techniques the app really uses are in [prompts/few_shot.py](../prompts/few_shot.py).

| Script | Technique | What it shows |
| --- | --- | --- |
| [auto_cot.py](auto_cot.py) | Chain-of-thought, one step per call | The model works through `start`, `plan` and `output` before it answers |
| [persona_prompting.py](persona_prompting.py) | Persona | A role, a tone and rules in the system prompt change how the model answers |

## Run them

You need `OPENAI_API_KEY` in `.env` (see the [main README](../README.md#run-it-locally)). From the project folder:

```bash
uv run python prompting_practice/auto_cot.py
uv run python prompting_practice/persona_prompting.py
```

These make real, paid calls to `gpt-4o-mini`. They do not go through the app's cost tracking, so they are not in `cost_report.py` and the $5 monthly limit does not stop them.

## auto_cot.py: one reasoning step at a time

**Question it asks:** two trains, 300 miles apart, drive towards each other at 60 and 90 mph. When do they meet? The answer is 2 hours.

| Lines | What happens | Why |
| --- | --- | --- |
| 12-18 | `ReasoningStep` allows only `start`, `plan` or `output`, plus the text | Code can rely on the shape of each reply |
| 21-32 | The system prompt explains the three phases and asks for one step per reply | Stops the model jumping straight to an answer |
| 42 | The loop runs at most 10 times | A model that never finishes cannot run up a bill |
| 44-48 | `parse()` sends the `ReasoningStep` schema with the call | This is structured outputs: the API makes the reply match the schema |
| 56 | Each step is added to `messages` | The API remembers nothing between calls, so we send the history |
| 59-60 | `output` ends the loop | The answer is ready |
| 62 | An error if 10 steps were not enough | Better than returning half an answer |

A run on 28 December 2026, shortened:

```text
[START]: The goal is to determine the time it takes for two trains ... to meet
[PLAN]: 1. Calculate the combined speed ... 2. Use the formula: Time = Distance / Speed ...
[OUTPUT]: ... Time = 300 miles / 150 mph = 2 hours.
```

**About the name:** the course calls this Auto-CoT, because the loop moves through the steps by itself. In the research paper, Auto-CoT means something else: the model writes the worked examples that go into a few-shot prompt. This script does not do that.

## persona_prompting.py: a role in the system prompt

**Question it asks:** should a personal blog use microservices, Kubernetes and GraphQL? The persona, a grumpy senior engineer, says no and suggests a simple site.

| Lines | What happens | Why |
| --- | --- | --- |
| 10-23 | The system prompt sets the role, the tone and the rules | The rules do most of the work; a job title alone adds little |
| 26-33 | One call with the system prompt and the question | The persona stays separate from what the user types |
| 32 | `temperature=0.7` | Allows some variety in the wording, so the answer differs from run to run |

## How this connects to the claim extractor

| Technique | In the practice script | In the app |
| --- | --- | --- |
| Persona | A grumpy engineer, for tone | A careful claims officer who never guesses, for accuracy ([few_shot.py line 13](../prompts/few_shot.py#L13)) |
| Chain-of-thought | Every step is shown, one call each | Numbered steps for `late_report`, in one call, with the steps not shown ([lines 33-37](../prompts/few_shot.py#L33-L37)) |
| Structured outputs | The API applies the schema | Not used: the prompt asks for JSON and Pydantic checks it ([extractor.py](../extractor.py)) |
| Few-shot | Not used | Three worked examples ([lines 40-96](../prompts/few_shot.py#L40-L96)) |

**Why the app does not loop:** three calls for each email would be slower and cost more, and the history is sent again each time. One call scores 25 of 25 on the test emails, and code checks the date rule.

## Known limits

- If the model refuses, `parsed` is `None` and `auto_cot.py` stops with an error.
- There are no automated tests or evals for these scripts.
- A persona is not a security control. It does not stop prompt injection.

## Quiz

<details><summary>1. Why does auto_cot.py add each reply to <code>messages</code>?</summary>

The API remembers nothing between calls. Without the history, the model would not know which step comes next.
</details>

<details><summary>2. What does <code>max_steps</code> protect against?</summary>

A loop that never reaches <code>output</code> and keeps making paid calls.
</details>

<details><summary>3. Does a schema make the answer correct?</summary>

No. It fixes the shape, not the facts. The model can return a valid <code>output</code> step with the wrong number.
</details>

<details><summary>4. Why does chain-of-thought suit the late-report rule?</summary>

The rule has several parts: find two dates, count the days, compare with 30. Going through them in order makes it less likely that one is skipped. Code still checks the result.
</details>

<details><summary>5. Which would you pick for a customer chatbot: a persona, chain-of-thought, or both?</summary>

Start with a persona for a steady tone and limits. Add steps only for questions with several conditions, and only if the test score improves.
</details>
