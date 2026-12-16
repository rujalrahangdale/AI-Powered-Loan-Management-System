"""
Streamlit Chat Interface — Phase 2
Run: streamlit run chatbot.py
"""
import os
import sys
import streamlit as st
from dotenv import load_dotenv

# Add parent dir to path so we can import rag_chain
sys.path.insert(0, os.path.dirname(__file__))

load_dotenv(os.path.join(os.path.dirname(__file__), "..", "backend", ".env"))
load_dotenv()

if not os.getenv("LANGCHAIN_API_KEY"):
    os.environ["LANGCHAIN_TRACING_V2"] = "false"

from rag_chain import build_rag_chain, answer_question

st.set_page_config(
    page_title="Loan Application Assistant",
    page_icon="🏦",
    layout="wide"
)

st.title("🏦 Loan Application Assistant")
st.caption("Ask questions about our loan application process, eligibility, and documentation requirements.")

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []

if "rag_chain" not in st.session_state:
    with st.spinner("Loading knowledge base..."):
        try:
            chain, retriever = build_rag_chain()
            st.session_state.rag_chain = chain
            st.session_state.retriever = retriever
            st.success("Knowledge base loaded!")
        except Exception as e:
            st.error(f"Failed to load knowledge base: {e}")
            st.info("Run `python ingest.py` first to populate the knowledge base.")
            st.stop()

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and "sources" in message:
            with st.expander("📄 Source Excerpts"):
                for i, src in enumerate(message["sources"], 1):
                    st.text(f"Source {i}: {src[:300]}...")

# Chat input
if prompt := st.chat_input("Ask about loan application process..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate response
    with st.chat_message("assistant"):
        with st.spinner("Searching knowledge base..."):
            try:
                result = answer_question(
                    prompt,
                    st.session_state.rag_chain,
                    st.session_state.retriever
                )
                st.markdown(result["answer"])
                with st.expander(f"📄 Based on {result['num_sources']} sources"):
                    for i, src in enumerate(result["source_documents"], 1):
                        st.text(f"Source {i}: {src}...")

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": result["answer"],
                    "sources": result["source_documents"]
                })
            except Exception as e:
                error_msg = f"Error generating answer: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg
                })

# Sidebar
with st.sidebar:
    st.header("Sample Questions")
    sample_questions = [
        "What documents are required for a home loan?",
        "What is the minimum credit score for a personal loan?",
        "How long does loan approval take?",
        "How is my EMI calculated?",
        "What happens if my application is rejected?"
    ]
    for q in sample_questions:
        if st.button(q, key=q):
            st.session_state.messages.append({"role": "user", "content": q})
            st.rerun()

    st.divider()
    st.header("About")
    st.markdown("""
    **POC-01 — Phase 2**  
    RAG-powered Q&A chatbot  
    Knowledge source: Loan Application User Manual  
    Model: Gemini 2.0 Flash  
    Vector DB: ChromaDB  
    """)

    if st.button("🗑️ Clear Chat"):
        st.session_state.messages = []
        st.rerun()
