"""
Phase 2 Generation Tests
TC-01-P2-GEN-01 through TC-01-P2-GEN-06
"""
import os
import sys
import pytest

RAG_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "rag")
sys.path.insert(0, RAG_DIR)

CHROMA_DIR = os.path.join(RAG_DIR, "chroma_db")
pytestmark = pytest.mark.skipif(
    not os.getenv("GOOGLE_API_KEY") or not os.path.exists(CHROMA_DIR),
    reason="GOOGLE_API_KEY not set or chroma_db not found — run ingest.py first"
)


@pytest.fixture(scope="module")
def rag_components():
    from rag_chain import build_rag_chain
    chain, retriever = build_rag_chain()
    return chain, retriever


# TC-01-P2-GEN-01: Answer grounded in context — CIBIL score personal loan
def test_answer_grounded_in_context(rag_components):
    chain, retriever = rag_components
    answer = chain.invoke("What is the minimum CIBIL score for a personal loan?")

    assert isinstance(answer, str)
    assert len(answer) > 10
    assert "650" in answer


# TC-01-P2-GEN-02: Correct document requirements listed
def test_answer_references_correct_doc_type(rag_components):
    chain, retriever = rag_components
    answer = chain.invoke("What documents are required for a home loan?")
    answer_lower = answer.lower()

    required_terms = ["id", "income", "bank", "property"]
    found = [term for term in required_terms if term in answer_lower]
    assert len(found) >= 3, f"Answer missing key documents. Found: {found}. Answer: {answer}"


# TC-01-P2-GEN-03: FAQ question answered correctly
def test_answer_for_faq_question(rag_components):
    chain, retriever = rag_components
    answer = chain.invoke("How long does the personal loan approval process take?")
    assert any(word in answer.lower() for word in ["day", "week", "business", "hours"])


# TC-01-P2-GEN-04: No hallucination on out-of-scope query
def test_no_hallucination_on_out_of_scope(rag_components):
    chain, retriever = rag_components
    answer = chain.invoke("What is the interest rate for gold loans?")
    out_of_scope_indicators = [
        "don't have", "not available", "contact", "helpdesk",
        "not in", "unable to", "no information", "cannot find",
        "do not have", "not mentioned"
    ]
    assert any(phrase in answer.lower() for phrase in out_of_scope_indicators), \
        f"Chatbot may have hallucinated: {answer}"


# TC-01-P2-GEN-05: Response format is a string
def test_response_format_is_string(rag_components):
    chain, retriever = rag_components
    answer = chain.invoke("What are the age requirements for a personal loan?")
    assert isinstance(answer, str)
    assert len(answer.strip()) > 0


# TC-01-P2-GEN-06: Query about rejection process
def test_answer_about_rejection_process(rag_components):
    chain, retriever = rag_components
    answer = chain.invoke("What happens if my loan application is rejected?")
    assert any(phrase in answer.lower() for phrase in
               ["new application", "90 day", "rejection reason", "reason", "reapply", "rejected"])
