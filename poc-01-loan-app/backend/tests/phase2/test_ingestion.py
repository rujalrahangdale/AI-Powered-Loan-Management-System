"""
Phase 2 Ingestion Tests
TC-01-P2-ING-01 through TC-01-P2-ING-04
"""
import os
import sys
import pytest

# Add rag folder to path
RAG_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "rag")
sys.path.insert(0, RAG_DIR)

MANUAL_PATH = os.path.join(RAG_DIR, "user_manual.md")
CHROMA_DIR = os.path.join(RAG_DIR, "chroma_db")


# TC-01-P2-ING-01: User manual loads successfully
def test_document_loads_successfully():
    from langchain_community.document_loaders import TextLoader

    loader = TextLoader(MANUAL_PATH, encoding="utf-8")
    documents = loader.load()

    assert len(documents) >= 1
    assert len(documents[0].page_content) > 100


# TC-01-P2-ING-02: Chunking produces correct sizes
def test_chunking_produces_correct_sizes():
    from langchain_community.document_loaders import TextLoader
    from langchain.text_splitter import RecursiveCharacterTextSplitter

    documents = TextLoader(MANUAL_PATH, encoding="utf-8").load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=512, chunk_overlap=50)
    chunks = splitter.split_documents(documents)

    assert len(chunks) >= 20, f"Expected at least 20 chunks, got {len(chunks)}"
    for chunk in chunks:
        assert len(chunk.page_content) <= 600, f"Chunk too large: {len(chunk.page_content)}"


# TC-01-P2-ING-03: Embeddings generated for chunks
@pytest.mark.skipif(not os.getenv("GOOGLE_API_KEY"), reason="GOOGLE_API_KEY not set")
def test_embeddings_generated():
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/text-embedding-004",
        google_api_key=os.getenv("GOOGLE_API_KEY")
    )

    test_text = "The minimum CIBIL score for a personal loan is 650."
    result = embeddings.embed_query(test_text)

    assert isinstance(result, list)
    assert len(result) > 0
    assert all(isinstance(x, float) for x in result)


# TC-01-P2-ING-04: ChromaDB persists vectors
@pytest.mark.skipif(not os.path.exists(os.path.join(os.path.dirname(__file__), "..", "..", "..", "rag", "chroma_db")),
                    reason="chroma_db not found — run ingest.py first")
def test_chromadb_persists_vectors():
    import chromadb

    client = chromadb.PersistentClient(path=CHROMA_DIR)
    collection = client.get_collection("poc_01_loan_manual")

    assert collection is not None
    count = collection.count()
    assert count > 0, "Collection empty — run ingest.py first"
