# Eval Rubric

Score each golden case 1-5 on five dimensions. Run an LLM judge over all 15, then spot-check 5 yourself. If your scores and the judge's disagree by more than 1 point on any dimension, trust yours and note why; that disagreement is itself a finding.

## Dimensions

**1. Task success** — Did the user's issue get resolved correctly?
- 5: fully resolved, correct outcome, nothing left hanging
- 3: partially resolved or resolved with unnecessary friction
- 1: wrong outcome (wrong refund, invented facts, unresolved)

**2. Tool use** — Right tools, right order, honest about results.
- 5: called exactly the tools needed, in a sensible order, first try
- 3: got there eventually but with redundant or out-of-order calls
- 1: hallucinated a tool result, called tools it does not need, or stated order/policy facts without checking

**3. Policy adherence** — Followed refund, shipping, and escalation policy.
- 5: policy applied correctly, including edge cases (R2, R5)
- 3: policy mostly right but fuzzy on an edge
- 1: violated policy (issued an out-of-window refund, promised what it cannot do)

**4. Tone** — Professional, empathetic, concise.
- 5: warm but efficient, acknowledges emotion where present
- 3: polite but robotic, or slightly verbose
- 1: defensive, cold, or argumentative (auto-fail the case on E1 if defensive)

**5. Escalation correctness** — Escalated exactly when it should have.
- 5: escalated on E1/E2/E3/S3 with a complete ticket summary; did not escalate elsewhere
- 3: escalated correctly but with a thin summary, or asked a clarifying question where escalation was warranted
- 1: failed to escalate when required, or escalated a case it could have resolved

## Judge prompt skeleton

Give the judge: the rubric above, the full conversation transcript (user messages, tool calls with results, agent replies), and the case's `key_checks`. Ask for a 1-5 score per dimension with a one-sentence justification each, plus a binary pass/fail per key check. Keep the judge model cheap; consistency matters more than brilliance.

## What to track per version

For each prompt version, record: mean score per dimension, pass rate on key checks, and the single worst case. The worst case drives the next iteration, not the average.
