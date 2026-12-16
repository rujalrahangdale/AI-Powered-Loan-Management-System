import uuid
import sys
from pathlib import Path

import streamlit as st

# Ensure backend root is importable when launched with `streamlit run`.
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from mcp_server.chat_interface import build_executor, process_message


st.set_page_config(page_title="POC-01 MCP Chat", page_icon="💬", layout="wide")
st.title("POC-01 Loan MCP Chat")
st.caption("Phase 4 chat interface backed by MCP tools and LangChain-style executor")


if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())[:8]

if "executor" not in st.session_state:
    st.session_state.executor = build_executor()

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.subheader("Session")
    st.write(f"Session ID: {st.session_state.session_id}")
    if st.button("Start New Session"):
        st.session_state.session_id = str(uuid.uuid4())[:8]
        st.session_state.messages = []
        st.rerun()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

        tool_calls = msg.get("tool_calls", [])
        if tool_calls:
            with st.expander("Tool Calls", expanded=False):
                for i, tc in enumerate(tool_calls, start=1):
                    st.write(f"{i}. {tc['tool']} args={tc['args']}")

user_text = st.chat_input("Ask about dashboard, applications, status, or documents...")

if user_text:
    st.session_state.messages.append({"role": "user", "content": user_text})

    with st.chat_message("user"):
        st.markdown(user_text)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            result = process_message(
                user_text,
                st.session_state.session_id,
                st.session_state.executor,
            )

        output = result.get("output", "No response generated")
        steps = result.get("intermediate_steps", [])

        tool_calls = []
        for action, _ in steps:
            tool_calls.append({
                "tool": getattr(action, "tool", "unknown"),
                "args": getattr(action, "tool_input", {}),
            })

        st.markdown(output)

        if tool_calls:
            with st.expander("Tool Calls", expanded=False):
                for i, tc in enumerate(tool_calls, start=1):
                    st.write(f"{i}. {tc['tool']} args={tc['args']}")

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": output,
                "tool_calls": tool_calls,
            }
        )
