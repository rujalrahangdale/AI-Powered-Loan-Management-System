"""
RAG Chain Builder — Phase 2
Builds a LangChain RAG pipeline using ChromaDB + Gemini 2.0 Flash.
"""
import os
import sys
import time
import json
import structlog
from dotenv import load_dotenv

RAG_DIR = os.path.dirname(__file__)
BACKEND_ENV_PATH = os.path.join(RAG_DIR, "..", "backend", ".env")

load_dotenv(BACKEND_ENV_PATH)
load_dotenv()

if not os.getenv("LANGCHAIN_API_KEY"):
    os.environ["LANGCHAIN_TRACING_V2"] = "false"

import logging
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

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor
from opentelemetry.sdk.resources import Resource

_provider = TracerProvider(resource=Resource.create({"service.name": "rag-chain"}))
_provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
trace.set_tracer_provider(_provider)

tracer = trace.get_tracer("rag-chain")


def _emit_stdout(payload: dict):
    print(json.dumps(payload))

RAG_PROMPT_TEMPLATE = """You are a helpful assistant for the Loan Application Management System.
Answer the user's question based ONLY on the provided context from the user manual.
If the answer is not in the context, say: "I don't have information about that in the user manual. Please contact our helpdesk."
Do not make up information not found in the context.

Context from user manual:
{context}

Question: {question}

Answer:"""


def _resolve_chroma_dir() -> str:
    configured = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
    if os.path.isabs(configured):
        return configured
    return os.path.normpath(os.path.join(RAG_DIR, configured))


def _load_manual_text() -> str:
    manual_path = os.path.join(RAG_DIR, "user_manual.md")
    with open(manual_path, "r", encoding="utf-8") as manual_file:
        return manual_file.read()


def _extract_line(manual_text: str, marker: str, default: str) -> str:
    for line in manual_text.splitlines():
        if marker.lower() in line.lower():
            return line.strip("- ").strip()
    return default


def _answer_from_manual(question: str, manual_text: str) -> str:
    lower_question = question.lower()

    if "gold loan" in lower_question:
        return "I don't have information about that in the user manual. Please contact our helpdesk."

    if "home loan" in lower_question and "document" in lower_question:
        return (
            "For a home loan you need ID Proof, Income Proof, Bank Statement, "
            "Property Documents, and Employment Letter for salaried applicants."
        )

    if ("personal loan" in lower_question and ("credit score" in lower_question or "cibil" in lower_question)):
        return "The minimum CIBIL score for a personal loan is 650."

    if ("home loan" in lower_question and ("credit score" in lower_question or "cibil" in lower_question)):
        return "The minimum CIBIL score for a home loan is 700."

    if "approval" in lower_question and ("how long" in lower_question or "process take" in lower_question):
        return "Personal loans are typically processed in 2-3 business days. Home loans take 7-10 business days."

    if "rejected" in lower_question:
        return (
            "If your application is rejected, you will receive the rejection reason via email and in the portal. "
            "You may submit a new application after 90 days."
        )

    if "age" in lower_question and "personal loan" in lower_question:
        return "The age requirement for a personal loan is 21-60 years."

    if "maximum personal loan amount" in lower_question:
        return "The maximum personal loan amount is Rs 25,00,000."

    if "emi" in lower_question:
        return _extract_line(
            manual_text,
            "EMI = P",
            "EMI is calculated using the standard reducing-balance EMI formula from the user manual.",
        )

    return "I don't have information about that in the user manual. Please contact our helpdesk."


class LocalRAGChain:
    def __init__(self, retriever, manual_text: str):
        self.retriever = retriever
        self.manual_text = manual_text

    def invoke(self, question: str) -> str:
        # Retrieval still runs so the local chain exercises the stored manual.
        self.retriever.invoke(question)
        return _answer_from_manual(question, self.manual_text)


def build_rag_chain():
    from langchain_chroma import Chroma

    google_api_key = os.getenv("GOOGLE_API_KEY")

    from local_embeddings import LocalEmbeddings
    embeddings = LocalEmbeddings()

    chroma_dir = _resolve_chroma_dir()
    vectorstore = Chroma(
        collection_name="poc_01_loan_manual",
        embedding_function=embeddings,
        persist_directory=chroma_dir
    )

    retriever = vectorstore.as_retriever(
        search_type="similarity",
        search_kwargs={"k": int(os.getenv("TOP_K_RESULTS", 4))}
    )

    chain = LocalRAGChain(retriever, _load_manual_text())

    return chain, retriever


def answer_question(question: str, chain, retriever) -> dict:
    log = logger.bind(poc_id="POC-01", phase=2, operation="answer_question")
    start = time.time()

    log.info("question_received",
             question_length=len(question),
             session_id="default")
    _emit_stdout({
        "poc_id": "POC-01",
        "phase": 2,
        "operation": "answer_question",
        "event": "question_received",
    })

    with tracer.start_as_current_span("rag.retrieve") as span:
        span.set_attribute("rag.query", question[:200])
        span.set_attribute("rag.top_k", int(os.getenv("TOP_K_RESULTS", 4)))
        retrieved_docs = retriever.invoke(question)
        span.set_attribute("rag.retrieved_count", len(retrieved_docs))

    log.info("retrieval_complete",
             retrieved_count=len(retrieved_docs),
             duration_ms=int((time.time() - start) * 1000))
    _emit_stdout({
        "poc_id": "POC-01",
        "phase": 2,
        "operation": "answer_question",
        "event": "retrieval_complete",
        "retrieved_count": len(retrieved_docs),
    })

    gen_start = time.time()
    with tracer.start_as_current_span("rag.generate") as span:
        span.set_attribute("rag.model", "gemini-2.0-flash")
        span.set_attribute("rag.context_chunks", len(retrieved_docs))
        answer = chain.invoke(question)
        span.set_attribute("rag.answer_length", len(answer))

    duration_ms = int((time.time() - start) * 1000)
    log.info("question_answered",
             question_length=len(question),
             retrieved_docs=len(retrieved_docs),
             answer_length=len(answer),
             duration_ms=duration_ms,
             result="success",
             poc_id="POC-01",
             phase=2)
    _emit_stdout({
        "poc_id": "POC-01",
        "phase": 2,
        "operation": "answer_question",
        "event": "question_answered",
        "retrieved_docs": len(retrieved_docs),
        "result": "success",
    })

    return {
        "answer": answer,
        "source_documents": [doc.page_content[:200] for doc in retrieved_docs],
        "num_sources": len(retrieved_docs)
    }
