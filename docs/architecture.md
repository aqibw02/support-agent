# Architecture: Support Agent

One page. Fill it in as you build; the failure-modes section gets written last, after the evals have embarrassed you.

## System overview

(Draw the pipeline: user message -> agent loop -> tools -> response/escalation. Keep it to 5-7 boxes.)

## Request flow

1. ___
2. ___
3. ___

## Components

**Tool router:** how the model decides which tool to call, and what happens when it picks wrong.

**Context management:** what lives in the conversation history, where it gets truncated, and what survives truncation (order facts, user intent, escalation state). This is where your Umbrage context-limit experience goes.

**Guardrails:** what the agent is never allowed to do (invent order data, issue out-of-policy refunds, negotiate under threat). Where each guardrail is enforced: prompt, code, or both, and why.

**Escalation:** the four hard rules from BUILD_NOTES, plus what the handoff ticket contains and why each field matters to the human who picks it up.

## Failure modes

| Component | Failure | How you found it | Mitigation |
|---|---|---|---|
| | | | |
| | | | |
| | | | |

Aim for 4-6 real ones from your eval runs, not hypotheticals.

## Latency and cost

- Typical turns per conversation, tool calls per turn, tokens per turn (measure this, do not estimate).
- Where the latency actually goes (model calls vs tool calls).
- What you would change if this served 10x the volume.

## Observability

What you log per conversation: tool calls and results, escalation triggers, judge scores. What dashboard you would build first for a deployment.

## Feedback loop

How conversation data flows back into evals: new failure cases become new golden cases, judge disagreements become rubric updates. This is the "improve our playbooks" muscle the posting asks for.
