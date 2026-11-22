# Support Agent Project

A conversational customer-support agent for a fictional e-commerce store, built as interview prep for forward-deployed AI PM roles (Cresta in particular).

## Why this project

Every piece maps to the Cresta Associate FDPM posting:

| Posting line | Project piece |
|---|---|
| Designing and running evaluations and A/B tests of AI agents | `evals/` harness: 15 golden cases, rubric, LLM-as-judge scoring |
| Iterate prompt and context engineering | `evals/iteration_log.md`: prompt versions, scores, deltas |
| Improve playbooks for agent development and customer deployment | `agent/BUILD_NOTES.md` + README |
| Technical understanding, systems thinking, exposure to building agents | `docs/architecture.md`: full pipeline, failure modes, tradeoffs |

## Timeline (evenings, ~2 weeks)

- **Week 1:** agent core, 3 tools, escalation logic, chat UI working end to end
- **Week 2:** eval suite built, 2-3 prompt iteration rounds, architecture doc, README polish

## Layout

```
support-agent/
  README.md            <- this file
  agent/
    BUILD_NOTES.md     <- component specs (you write the code)
  evals/
    golden_cases.json  <- 15 test cases, ready to run
    rubric.md          <- scoring rubric for LLM-as-judge + spot checks
    iteration_log.md   <- prompt version log (template)
  docs/
    architecture.md    <- one-pager outline (you fill it in as you build)
```

## Suggested build order

1. Mock data first: 8-10 orders in Supabase (or a JSON file to start), ~20 KB docs as markdown files.
2. Tool loop: one file, raw API calls, three tools. Get one happy-path conversation working before anything else.
3. Escalation policy: hard rules first (max 2 failed attempts, profanity, out-of-policy requests), then refine.
4. Chat UI: Streamlit, one page, conversation history visible.
5. Evals: run all 15 cases against v1 prompts, score, then iterate twice.
6. Architecture doc: fill it in last, when you actually know the failure modes because you hit them.

## Tech notes

- Python, raw tool loop (own the mechanics; frameworks hide what interviewers ask about).
- OpenAI Responses API with function calling, via the `openai` Python SDK. Start with `gpt-4.1-mini`; override with `OPENAI_MODEL`. See agent/GUIDE.md for API key setup.
- Measure costs from token usage; start with a small evaluation run.
