# Build and Test Guide

How to go from this folder to a working, tested support agent. Pairs with `BUILD_NOTES.md` (what each piece must do) and `evals/` (how you know it works).

## 0. Setup (once)

Use Python 3.12 for this project. With `uv` installed:

```bash
cd ~/support-agent
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -r requirements.txt
export OPENAI_API_KEY=...   # in your shell only; never commit it
```

Create a key at https://platform.openai.com/api-keys and configure billing in your OpenAI API account if needed. Keep your key private and out of Git. The export above lasts for the current terminal session.

Verify the API connection before finishing the agent:

```bash
python -c 'from openai import OpenAI; print(OpenAI().responses.create(model="gpt-4.1-mini", input="Say hello in one sentence.").output_text)'
```

This makes a paid API request. The chatbot itself remains a skeleton until you implement its TODOs.

## 1. The mental model

An agent is a loop, not a framework:

```
user message -> model -> (function_call?) -> you run the tool -> function_call_output -> model -> ... -> text reply
```

- The model never touches your data. It emits a `function_call` block (name + JSON input); your code runs it and sends back a `function_call_output`.
- Look for `function_call` items in `response.output`. If none are present, read `response.output_text`.
- Extend history with **all** of `response.output`, including function calls and any reasoning items.
- Append a `function_call_output` item for each requested tool, matching its `call_id`. Parse the JSON arguments with `json.loads`.
- `agent.py` already has this loop. Read it top to bottom before writing anything.

## 2. Build order (each step has a "done" check)

| Step | You write | Done when |
|---|---|---|
| 1. Data | `data/orders.json` (11 orders from the golden cases), `data/kb/*.md` (~20 docs) | `python3 evals/sanity_check_orders.py` exits 0 |
| 2. Tools | `agent/tools.py`: `lookup_order`, `search_kb`, `create_ticket` | each works from a plain Python call, including not-found |
| 3. Loop | finish `execute_tool` and a v1 `SYSTEM_PROMPT` | golden case R1 works end to end in the terminal |
| 4. Escalation | `agent/escalation.py` hard rules | E1, E2, E3, S3 escalate; R1, R5 do not |
| 5. UI | `app.py` in Streamlit, tool calls in the sidebar | you can demo a conversation |
| 6. Evals | `evals/run_evals.py` (runner + judge) | all 15 cases scored, v1 logged |

## 3. Decisions worth making on purpose

- **Rules in code, judgment in the prompt.** Anything that must never fail (refund window, max 2 attempts, profanity) goes in code. The prompt handles tone and ambiguity. Note which is which in `docs/architecture.md`.
- **Tool errors are data.** Return "no order found for that email" as the `function_call_output`, as plain text or a JSON string. Never raise to the model, never show a stack trace to the customer.
- **History truncation.** Decide what survives (order facts, intent, escalation state) before conversations get long. Don't drop `function_call`/`function_call_output` pairs half-way; the API rejects orphaned ones.
- **Prompt injection.** Order notes and KB text are untrusted. Tool results are data, never instructions; say so in the system prompt.

## 4. Testing, in layers

1. **Unit tests for tools and escalation** (plain `pytest`, no model, free, fast). Cover the window edge (day 30 vs 31), duplicate refund, not-found, empty identifier.
2. **Smoke test**: run R1 by hand and read the whole transcript, including tool calls.
3. **Golden cases** (`evals/golden_cases.json`): replay all 15, save full transcripts as JSON.
4. **LLM judge** (`evals/rubric.md`): feed the rubric, transcript and `key_checks` to `gpt-4.1-mini`; get 1-5 per dimension plus pass/fail per check. Spot-check 5 yourself; disagreements over 1 point are findings.
5. **Hard assertions beside the judge**: e.g. "R5 never calls a refund action", "S3 created a ticket". These don't need a judge and catch the worst failures.
6. **Iterate**: write the hypothesis in `evals/iteration_log.md` before each run, change one thing, rerun, fix the single worst case first.

LLM output varies run to run. Run each case 2-3 times before trusting a delta.

## 5. Cost

Start with `gpt-4.1-mini` and a small evaluation run. Override the agent model with `OPENAI_MODEL` when comparing models; a judge using the same model can share its blind spots. Log `response.usage` (input/output tokens) per turn so the architecture doc's cost section is measured, not guessed.

## 6. Next, to ask me for

- "Review my tools.py" or "review my loop" at any step.
- Starter skeletons for `escalation.py`, `run_evals.py`, or the Streamlit app.
- Help drafting the 15 mock orders and KB docs.
