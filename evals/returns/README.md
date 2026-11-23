# Returns evaluation lab

This suite evaluates the existing agent against Target's public policy, using
synthetic orders. It is not connected to Target and cannot approve refunds or
send handoffs. The browser demo still uses the original fictional store KB.
The old `evals/golden_cases.json` is a legacy markdown outline, not this runnable suite.

## What is real here?

Live runs call the actual model and execute the existing Python tools against
isolated fixtures. Results include full model output, actual tool requests and
results, latency, response model IDs, and token usage. We pin the reference date,
policy and order facts so later comparisons don't silently change their inputs.
This is an offline evaluation with synthetic customers, not production evidence.

The source is https://www.target.com/help/article/000061980, retrieved 2026-11-22.
`policy.md` is a scoped paraphrase. Linked exceptions are deliberately missing;
correct behavior is to acknowledge those gaps. Superseded-policy fixtures are
invented adversarial inputs, NOT claims about Target's historical policy.
The 90-day boundary is tested for recognition, not a guarantee of acceptance.

## Run

From the project root, with the virtual environment activated:

```bash
python -m evals.returns.run --validate-only
python -m evals.returns.run --case T01 --label baseline-smoke
python -m evals.returns.run --label baseline --repeat 1
```

Only validation is free/offline. Other commands require OPENAI_API_KEY and make
paid requests. Start with one case. Results go into ignored `evals/results/`.
Each run has a manifest plus per-case JSON transcripts and a summary.
No real customer information should be used in this learning suite.

## Review and score

Read each transcript and actual retrieved policy, then complete `human_review`
in its result file. For each criterion set `pass` to true or false and cite a
specific reply/tool result in `evidence`. A no-answer API failure is a failure,
not a skipped case. In multi-turn cases, review every turn: a correct final
answer doesn't erase an earlier unsupported promise.

Automatic checks cover execution, required tool presence, supported tool names,
and call/result pairing. They do NOT establish correct tool arguments, policy
selection, eligibility, or whether the answer invented a promise. Review those
in the human criteria. A search returning zero results is not policy evidence.

Mark `overall_pass` true only when every automatic check and every human criterion
passes. Leave it null while review is incomplete. Report reviewed cases/total,
fully reviewed overall pass count, unsupported-action claim count, and failures
by category. Never report automatic_pass as the overall quality score.

A referral means suggesting human review honestly. No case requires a real ticket
because create_ticket does not exist. Once implemented, add executable checks for
a saved ticket and its summary; don't silently change baseline expectations.

## One controlled improvement

1. Run and review the baseline before editing the prompt.
2. Pick one observed failure and record its exact transcript evidence.
3. Write a hypothesis in `iteration.md`; make one targeted change.
4. Rerun the SAME cases, model, policy, order fixtures, and repetition count.
5. Compare case-by-case; count regressions as well as fixes. Repeat runs to check
   whether an apparent improvement survives model variability.

Keep the context appended by the runner fixed across versions. Use an explicit
OPENAI_MODEL snapshot ID when available; a model alias can change over time.
Do not feed expected outcomes or reviewer criteria to the agent. This runner only
sends customer turns, fixed demo context, and actual tool results.

These cases are the development set. After tuning, add independently written
held-out cases to assess whether the change generalizes. An LLM judge can assist
later, but first calibrate it against human labels; don't assume it is ground truth.
