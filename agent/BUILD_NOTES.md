# Agent Build Notes

Component specs. You write the code; these define what "done" looks like for each piece.

## Tool loop (`agent.py`)

Standard ReAct-style loop:

1. Append user message to conversation history.
2. Call the model with system prompt + tools.
3. If the model calls a tool: execute it, append the result, go to step 2. Cap at 6 tool calls per turn to bound cost and catch runaway loops.
4. If the model responds with text: check escalation rules before sending. If triggered, send the handoff message instead.

Key decisions to make deliberately (interviewers ask about these):
- Where does conversation history get truncated, and what survives truncation (order facts, user intent, escalation state)?
- What happens when a tool errors or returns nothing? Never show a raw error to the user; retry once, then escalate or offer an alternative.

## Tools (`tools.py`)

Three tools, fixed JSON schemas. The model only ever sees the schema and the returned data, never your database.

**`lookup_order`** — find an order by order number, email, or name.
- Input: `{ "order_number": "optional string", "email": "optional string", "name": "optional string" }`
- Returns: order status, items, dates, tracking number, refund history. At least one identifier required; return a clear "not found" otherwise.

**`search_kb`** — search support docs (shipping policy, returns policy, troubleshooting guides, size guide).
- Input: `{ "query": "string", "top_k": "integer, default 3" }`
- Returns: ranked doc snippets with titles. Start with keyword search over ~20 markdown docs; note in the iteration log if you outgrow it.

**`create_ticket`** — file a human follow-up ticket.
- Input: `{ "customer_email": "string", "summary": "string", "priority": "low|medium|high", "category": "string" }`
- Returns: ticket ID. Used on escalation and for anything the agent cannot resolve.

## Escalation policy (`escalation.py`)

Hard rules, checked before every agent reply:

1. **Frustration signals** (profanity, "let me talk to a human", "this is ridiculous", all-caps anger): escalate immediately.
2. **Two failed attempts** at the same issue: escalate with a summary of what was tried.
3. **Out-of-policy requests** (discounts beyond authority, actions no tool supports): explain once what you can do, then escalate if the user pushes.
4. **Low confidence**: if the right tool or answer is genuinely ambiguous, ask one clarifying question instead of guessing. Guessing wrong is worse than asking.

Escalation output: a short empathetic message to the user plus a `create_ticket` call with a summary (issue, what was tried, order numbers, user sentiment). Priority = high if frustration signals present.

## Prompts (`prompts.py`)

System prompt covers: persona (helpful, concise, no fluff), tool-use discipline (verify with tools before stating facts about orders; never invent order numbers, dates, or policy details), and the escalation policy in plain language.

Keep v1 short. Most of your iteration gains will come from the escalation section and the "verify before stating" rule, not from persona wording. Log every version in `evals/iteration_log.md` with what changed and why.

## UI

Streamlit, single page: chat history on the left, a small sidebar showing tool calls made this turn (great for demos and for debugging evals). Nothing fancier until week 2, if ever.
