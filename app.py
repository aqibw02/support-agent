"""Browser chat interface. Run with: python -m streamlit run app.py"""

import os
from copy import deepcopy

import streamlit as st

st.set_page_config(page_title="Support Agent", page_icon="💬")
st.title("Support Agent")
st.caption("Ask about your order or our store policies. This demo uses fictional data.")

# Check before importing agent.py, which creates the OpenAI client.
if not os.getenv("OPENAI_API_KEY"):
    st.warning("Set OPENAI_API_KEY in your terminal, then restart Streamlit.")
    st.stop()

from agent.agent import run_turn

# Streamlit reruns this file after interactions; session_state preserves history.
# Model history includes tool calls; display history contains only chat messages.
if "model_history" not in st.session_state:
    st.session_state.model_history = []
    st.session_state.chat_history = []
    st.session_state.tool_calls = []

with st.sidebar:
    if st.button("New conversation"):
        st.session_state.model_history = []
        st.session_state.chat_history = []
        st.session_state.tool_calls = []
        st.rerun()
    st.subheader("Tools requested this turn")
    tool_panel = st.empty()

for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Ask about an order or store policy")
if prompt:
    with st.chat_message("user"):
        st.markdown(prompt)

    # Commit history only after success, so failed requests don't leave orphaned
    # tool calls in the next API request. Our current tools only read data.
    working_history = deepcopy(st.session_state.model_history)
    start = len(working_history)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Checking your request…"):
                reply = run_turn(working_history, prompt)
        except Exception:
            st.error("The request could not be completed. Check your API connection and billing, then try again. This turn was not saved.")
            st.session_state.tool_calls = []
        else:
            st.markdown(reply)
            st.session_state.model_history = working_history
            st.session_state.chat_history.extend([
                {"role": "user", "content": prompt},
                {"role": "assistant", "content": reply},
            ])
            st.session_state.tool_calls = [
                {"name": item.name, "arguments": item.arguments}
                for item in working_history[start:]
                if getattr(item, "type", None) == "function_call"
            ]

with tool_panel.container():
    if not st.session_state.tool_calls:
        st.caption("No tools requested.")
    for call in st.session_state.tool_calls:
        st.markdown(f"**{call['name']}**")
        st.code(call["arguments"], language="json")
