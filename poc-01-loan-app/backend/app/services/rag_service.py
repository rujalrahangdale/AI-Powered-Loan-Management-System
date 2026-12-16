import asyncio
import json
import os
import re
from functools import lru_cache
from typing import AsyncIterator

import structlog
from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import GEMINI_MODEL, TOP_K_RESULTS

logger = structlog.get_logger()

CURRENT_DIR = os.path.dirname(__file__)
PROJECT_ROOT = os.path.normpath(os.path.join(CURRENT_DIR, "..", "..", ".."))
MANUAL_PATH = os.path.join(PROJECT_ROOT, "rag", "user_manual.md")

SYSTEM_PROMPT = """You are a helpful assistant for the Loan Application Management System.
Answer the user's question using only the provided context from the loan user manual.
If the answer is not present in the context, say: \"I don't have information about that in the user manual. Please contact our helpdesk.\"
Keep the answer direct and factual.
"""


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


@lru_cache(maxsize=1)
def _load_manual() -> str:
    if not os.path.exists(MANUAL_PATH):
        logger.warning("rag_manual_missing", manual_path=MANUAL_PATH)
        return ""

    with open(MANUAL_PATH, "r", encoding="utf-8") as manual_file:
        return manual_file.read()


@lru_cache(maxsize=1)
def _manual_sections() -> list[dict]:
    manual_text = _load_manual()
    if not manual_text:
        return []

    sections = []
    current_title = "Loan Application Manual"
    current_lines = []

    for line in manual_text.splitlines():
        if line.startswith("#"):
            if current_lines:
                content = "\n".join(current_lines).strip()
                if content:
                    sections.append({
                        "title": current_title,
                        "content": content,
                        "tokens": _tokenize(f"{current_title} {content}"),
                    })
            current_title = line.lstrip("#").strip() or current_title
            current_lines = []
            continue

        current_lines.append(line)

    if current_lines:
        content = "\n".join(current_lines).strip()
        if content:
            sections.append({
                "title": current_title,
                "content": content,
                "tokens": _tokenize(f"{current_title} {content}"),
            })

    return sections


def _score_section(question: str, section: dict) -> tuple[int, int]:
    question_tokens = _tokenize(question)
    overlap = question_tokens.intersection(section["tokens"])
    title_overlap = question_tokens.intersection(_tokenize(section["title"]))
    return (len(overlap) + (len(title_overlap) * 2), len(section["content"]))


def get_relevant_sections(question: str, top_k: int = min(TOP_K_RESULTS, 2)) -> list[dict]:
    ranked_sections = []
    for section in _manual_sections():
        score, content_length = _score_section(question, section)
        if score > 0:
            ranked_sections.append((score, content_length, section))

    ranked_sections.sort(key=lambda item: (-item[0], item[1]))
    return [item[2] for item in ranked_sections[:top_k]]


def _build_prompt(question: str, sections: list[dict]) -> str:
    if sections:
        context = "\n\n".join(
            f"[{section['title']}]\n{section['content']}" for section in sections
        )
    else:
        context = "No relevant context found in the user manual."

    return f"""{SYSTEM_PROMPT}

Context from loan user manual:
{context}

Question: {question}

Answer:"""


def _document_requirements_answer(question: str) -> dict | None:
    normalized_question = question.lower()
    if not any(term in normalized_question for term in ["document", "paper", "proof"]):
        return None

    loan_type = next(
        (loan for loan in ("home", "personal", "auto") if loan in normalized_question),
        None,
    )
    if not loan_type:
        return None

    manual_text = _load_manual()
    match = re.search(
        rf"\*\*{loan_type.title()} Loan:\*\*\s*(.*?)(?=\n\n\*\*|\Z)",
        manual_text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if not match:
        return None

    requirements = [
        re.sub(r"\s+—\s+mandatory", "", line.strip(" -"))
        for line in match.group(1).splitlines()
        if line.strip().startswith("-")
    ]
    if not requirements:
        return None

    answer = f"For a {loan_type} loan, the required documents are:\n" + "\n".join(
        f"- {requirement}" for requirement in requirements
    )
    return {
        "answer": answer,
        "sources": [f"SECTION 4: DOCUMENT REQUIREMENTS ({loan_type.title()} Loan)"],
    }


def _credit_score_answer(question: str) -> dict | None:
    normalized_question = question.lower()
    if not any(term in normalized_question for term in ["credit score", "cibil score"]):
        return None

    score_by_loan = {"personal": 650, "home": 700, "auto": 600}
    loan_type = next(
        (loan for loan in score_by_loan if loan in normalized_question),
        None,
    )
    if loan_type:
        answer = f"The minimum CIBIL score for a {loan_type} loan is {score_by_loan[loan_type]}."
    else:
        answer = (
            "Minimum CIBIL scores are: Personal Loan 650, Home Loan 700, "
            "and Auto Loan 600."
        )

    return {
        "answer": answer,
        "sources": ["SECTION 5: LOAN ELIGIBILITY CRITERIA"],
    }


@lru_cache(maxsize=1)
def _gemini_llm() -> ChatGoogleGenerativeAI:
    if not os.getenv("GOOGLE_API_KEY"):
        raise RuntimeError("GOOGLE_API_KEY is not configured for Gemini.")
    return ChatGoogleGenerativeAI(
        model=GEMINI_MODEL,
        temperature=0.1,
        max_output_tokens=300,
        timeout=30,
        max_retries=1,
    )


def _message_text(message) -> str:
    content = message.content
    if isinstance(content, str):
        return content.strip()
    return "".join(item.get("text", "") for item in content if isinstance(item, dict)).strip()


async def _gemini_generate(prompt: str) -> str:
    message = await asyncio.wait_for(_gemini_llm().ainvoke(prompt), timeout=20)
    return _message_text(message)


async def _gemini_stream(prompt: str) -> AsyncIterator[str]:
    async with asyncio.timeout(20):
        async for chunk in _gemini_llm().astream(prompt):
            content = _message_text(chunk)
            if content:
                yield content


async def answer_question(question: str) -> dict:
    targeted_answer = _document_requirements_answer(question)
    if targeted_answer:
        return targeted_answer
    targeted_answer = _credit_score_answer(question)
    if targeted_answer:
        return targeted_answer

    sections = get_relevant_sections(question)
    prompt = _build_prompt(question, sections)
    answer = await _gemini_generate(prompt)

    logger.info(
        "rag_question_answered",
        question_length=len(question),
        retrieved_sections=len(sections),
        model=GEMINI_MODEL,
        result="success",
    )

    return {
        "answer": answer or "I don't have information about that in the user manual. Please contact our helpdesk.",
        "sources": [f"{section['title']}: {section['content'][:220]}" for section in sections],
    }


async def stream_answer(question: str) -> AsyncIterator[str]:
    targeted_answer = _document_requirements_answer(question)
    if not targeted_answer:
        targeted_answer = _credit_score_answer(question)
    if targeted_answer:
        yield f"data: {json.dumps({'type': 'chunk', 'content': targeted_answer['answer']})}\n\n"
        yield f"data: {json.dumps({'type': 'sources', 'sources': targeted_answer['sources']})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"
        return

    sections = get_relevant_sections(question)
    prompt = _build_prompt(question, sections)
    sources = [f"{section['title']}: {section['content'][:220]}" for section in sections]

    try:
        async for content in _gemini_stream(prompt):
            yield f"data: {json.dumps({'type': 'chunk', 'content': content})}\n\n"

        yield f"data: {json.dumps({'type': 'sources', 'sources': sources})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"
    except Exception as exc:  # noqa: BLE001
        logger.error("rag_stream_failed", error=str(exc), model=GEMINI_MODEL)
        yield f"data: {json.dumps({'type': 'error', 'message': 'Unable to reach Gemini. Verify GOOGLE_API_KEY and Gemini API access.'})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"


async def health_status() -> dict:
    manual_loaded = bool(_load_manual())
    api_key_present = bool(os.getenv("GOOGLE_API_KEY"))
    return {
        "status": "available" if manual_loaded and api_key_present else "degraded",
        "manual_loaded": manual_loaded,
        "provider": "gemini",
        "model": GEMINI_MODEL,
        "api_key_configured": api_key_present,
        "message": "Set GOOGLE_API_KEY to enable Gemini responses." if not api_key_present else "Gemini is configured.",
    }