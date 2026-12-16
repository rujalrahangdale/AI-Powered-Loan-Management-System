"""
Phase 2 Retrieval Tests
TC-01-P2-RET-01 through TC-01-P2-RET-06
"""
import os
import sys
import time
import pytest

RAG_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "rag")
sys.path.insert(0, RAG_DIR)

CHROMA_DIR = os.path.join(RAG_DIR, "chroma_db")
pytestmark = pytest.mark.skipif(
    not os.getenv("GOOGLE_API_KEY") or not os.path.exists(CHROMA_DIR),
    reason="GOOGLE_API_KEY not set or chroma_db not found — run ingest.py first"
)


@pytest.fixture(scope="module")
def retriever():
    from langchain_google_genai import GoogleGenerativeAIEmbeddings
    from langchain_chroma import Chroma

    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/text-embedding-004",
        google_api_key=os.getenv("GOOGLE_API_KEY")
    )
    vectorstore = Chroma(
        collection_name="poc_01_loan_manual",
        embedding_function=embeddings,
        persist_directory=CHROMA_DIR
    )
    return vectorstore.as_retriever(search_kwargs={"k": 4})


# TC-01-P2-RET-01: Relevant chunk retrieved for document query
def test_relevant_chunk_retrieved_for_doc_query(retriever):
    docs = retriever.invoke("What documents are required for a home loan?")

    combined_text = " ".join(doc.page_content.lower() for doc in docs)
    assert any(term in combined_text for term in
               ["id_proof", "income_proof", "property", "bank_statement", "id proof", "income proof"])


# TC-01-P2-RET-02: Top-K returns correct number of results
def test_top_k_returns_k_results(retriever):
    docs = retriever.invoke("loan application status")
    assert len(docs) == 4


# TC-01-P2-RET-03: Out-of-scope query returns low-relevance chunks
def test_irrelevant_query_low_similarity(retriever):
    docs = retriever.invoke("What is the best recipe for pasta carbonara?")

    combined = " ".join(doc.page_content.lower() for doc in docs)
    assert "pasta" not in combined
    assert "recipe" not in combined


# TC-01-P2-RET-04: Retrieval for credit score query
def test_retrieval_for_credit_score_query(retriever):
    docs = retriever.invoke("What is the minimum credit score for a home loan?")
    combined = " ".join(doc.page_content.lower() for doc in docs)
    assert "credit" in combined or "cibil" in combined


# TC-01-P2-RET-05: Empty query handled gracefully
def test_empty_query_handled(retriever):
    try:
        docs = retriever.invoke("")
        assert isinstance(docs, list)
    except Exception as e:
        pytest.fail(f"Empty query raised exception: {e}")


# TC-01-P2-RET-06: Retrieval latency under threshold
def test_retrieval_latency_under_threshold(retriever):
    start = time.time()
    docs = retriever.invoke("How long does loan approval take?")
    elapsed = time.time() - start
    assert elapsed < 5.0, f"Retrieval took {elapsed:.2f}s, expected < 5s"
