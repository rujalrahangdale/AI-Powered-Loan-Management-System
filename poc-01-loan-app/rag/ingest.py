"""
RAG Ingestion Pipeline — Phase 2
Loads user_manual.md, chunks it, embeds with Google text-embedding-004,
and stores in ChromaDB collection 'poc_01_loan_manual'.
"""
import os
import sys
import time
import json
import structlog
from dotenv import load_dotenv
from opentelemetry import trace

RAG_DIR = os.path.dirname(__file__)
BACKEND_ENV_PATH = os.path.join(RAG_DIR, "..", "backend", ".env")

load_dotenv(BACKEND_ENV_PATH)
load_dotenv()

if not os.getenv("LANGCHAIN_API_KEY"):
    os.environ["LANGCHAIN_TRACING_V2"] = "false"

# Configure logging
import logging
import structlog

structlog.configure(
    processors=[
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    logger_factory=structlog.stdlib.LoggerFactory(),
)
logging.basicConfig(format="%(message)s", stream=sys.stdout, level=logging.INFO)

logger = structlog.get_logger()

# OTel setup
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor
from opentelemetry.sdk.resources import Resource

_provider = TracerProvider(resource=Resource.create({"service.name": "rag-ingest"}))
_provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
trace.set_tracer_provider(_provider)

tracer = trace.get_tracer("rag-ingest")


def _emit_stdout(payload: dict):
    print(json.dumps(payload))


def _resolve_chroma_dir() -> str:
    configured = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
    if os.path.isabs(configured):
        return configured
    return os.path.normpath(os.path.join(RAG_DIR, configured))


def ingest_manual(manual_path: str = None):
    if manual_path is None:
        # Resolve relative to this file
        manual_path = os.path.join(os.path.dirname(__file__), "user_manual.md")

    from langchain_community.document_loaders import TextLoader
    from langchain.text_splitter import RecursiveCharacterTextSplitter
    from langchain_chroma import Chroma
    from local_embeddings import LocalEmbeddings

    log = logger.bind(poc_id="POC-01", phase=2, operation="ingest_manual")
    log.info("ingestion_started", file_path=manual_path)
    _emit_stdout({"span": "rag.document_load", "file_path": manual_path})

    # Step 1: Load document
    with tracer.start_as_current_span("rag.document_load") as span:
        span.set_attribute("rag.source", manual_path)
        file_size = os.path.getsize(manual_path)
        span.set_attribute("rag.file_size_bytes", file_size)

        loader = TextLoader(manual_path, encoding="utf-8")
        documents = loader.load()
        span.set_attribute("rag.document_count", len(documents))
        log.info("document_loaded",
                 file=manual_path,
                 doc_count=len(documents),
                 file_size_bytes=file_size)
        _emit_stdout({"span": "rag.document_load", "doc_count": len(documents)})

    # Step 2: Split into chunks
    with tracer.start_as_current_span("rag.chunk") as span:
        chunk_size = int(os.getenv("CHUNK_SIZE", 512))
        chunk_overlap = int(os.getenv("CHUNK_OVERLAP", 50))
        span.set_attribute("rag.chunk_size", chunk_size)
        span.set_attribute("rag.chunk_overlap", chunk_overlap)

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        chunks = splitter.split_documents(documents)
        span.set_attribute("rag.chunk_count", len(chunks))
        log.info("document_chunked",
                 chunk_count=len(chunks),
                 chunk_size=chunk_size,
                 chunk_overlap=chunk_overlap)
        _emit_stdout({"span": "rag.chunk", "chunk_count": len(chunks)})

    # Step 3: Embed and store
    with tracer.start_as_current_span("rag.embed") as span:
        span.set_attribute("rag.embedding_model", "text-embedding-004")

        embeddings = LocalEmbeddings()

        # Assign IDs for deduplication
        ids = [f"chunk_{i}" for i in range(len(chunks))]

        chroma_dir = _resolve_chroma_dir()
        vectorstore = Chroma(
            collection_name="poc_01_loan_manual",
            embedding_function=embeddings,
            persist_directory=chroma_dir
        )

        # Add with IDs (overwrites if same ID exists — deduplication)
        vectorstore.add_documents(chunks, ids=ids)
        span.set_attribute("rag.vectors_stored", len(chunks))
        log.info("vectors_stored",
                 collection="poc_01_loan_manual",
                 count=len(chunks),
                 chroma_dir=chroma_dir)
        _emit_stdout({"span": "rag.embed", "vectors_stored": len(chunks)})

    log.info("ingestion_complete",
             chunks_created=len(chunks),
             collection="poc_01_loan_manual",
             result="success")
    return len(chunks)


if __name__ == "__main__":
    count = ingest_manual()
    print(f"\nIngestion complete: {count} chunks stored in ChromaDB")
    print("Collection: poc_01_loan_manual")
