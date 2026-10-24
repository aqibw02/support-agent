"""Support agent: raw tool loop on the Anthropic Messages API.

Skeleton. Everything marked TODO is yours to write; see agent/GUIDE.md for why.
"""

import anthropic

client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment

MODEL = "claude-opus-5-5"  # baseline; swap to "claude-haiku-5-5" for cheap eval runs and the judge
MAX_TOOL_CALLS_PER_TURN = 6

# Each tool is a name, a description the model reads, and a JSON schema for its input.
# The model never sees your data, only these schemas and whatever you return.
TOOLS = [
    {
        "name": "lookup_order",
        "description": "Find an order by order number, email, or customer name. "
        "Provide at least one identifier. Returns status, items, dates, tracking and refund history.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_number": {"type": "string"},
                "email": {"type": "string"},
                "name": {"type": "string"},
            },
        },
    },
    # TODO: search_kb  (query: string, top_k: integer, default 3)
    # TODO: create_ticket  (customer_email, summary, priority: low|medium|high, category)
]

SYSTEM_PROMPT = """TODO: v1 prompt. Persona, 'verify with tools before stating order or policy facts',
escalation policy in plain language. Keep it short; log it in evals/iteration_log.md."""


def execute_tool(name: str, tool_input: dict) -> str:
    """Run one tool and return a string for the model.

    TODO: dispatch to tools.py. Never raise to the model: on error return a short,
    honest message ("no order found for that email") so it can recover or escalate.
    """
    raise NotImplementedError


def run_turn(messages: list, user_text: str) -> str:
    """Handle one user message. Mutates `messages` (the conversation history)."""
    messages.append({"role": "user", "content": user_text})
    tool_calls = 0

    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )
        # Keep the full content (text + tool_use blocks), not just the text.
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            break  # model produced a final answer

        tool_calls += 1
        if tool_calls > MAX_TOOL_CALLS_PER_TURN:
            # TODO: bail out safely (escalate / apologise) instead of looping forever
            break

        # Run every tool the model asked for and return ALL results in one user message.
        results = []
        for block in response.content:
            if block.type == "tool_use":
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,  # must match the tool_use block
                        "content": execute_tool(block.name, block.input),
                    }
                )
        messages.append({"role": "user", "content": results})

    reply = "".join(b.text for b in response.content if b.type == "text")

    # TODO: escalation.py hard rules go here, BEFORE returning the reply.
    return reply


if __name__ == "__main__":
    history: list = []
    while True:
        text = input("you> ")
        print("agent>", run_turn(history, text))
