import asyncio
import json
import os
import re
from functools import lru_cache
from typing import AsyncIterator

import structlog
from langchain_google_genai import ChatGoogleGenerativeAI
from opentelemetry import trace
from sqlalchemy import func
from sqlalchemy.orm import Session

TOOL_CALL_SPAN = "agent.tool_call"
TOOL_NAME_ATTR = "tool.name"

from app.config import GEMINI_MODEL
from app.models.applicant import Applicant
from app.models.application import ApplicationStatus, LoanApplication, LoanType
from app.services import rag_service

logger = structlog.get_logger()
tracer = trace.get_tracer("phase3-agent")

LOAN_AGENT_SYSTEM_PROMPT = """You are a professional Loan Application Assistant for a banking system.
You help with loan applications, applicants, pipeline status, and policy guidance.

Rules:
- Use only the provided tool results.
- Do not invent IDs, statuses, amounts, policy details, or dates.
- If information is unavailable, clearly say so.
- Stay in scope: loan application management and related policy/process topics.

Response style:
- Be concise and professional.
- Prefer bullet-style facts when there are multiple data points.
- For mixed policy + live data queries, combine both in one clear answer.
"""

OUT_OF_SCOPE_MESSAGE = "I'm specialized in loan application management. How can I help you with that?"

STATUS_VALUES = {s.value for s in ApplicationStatus}
LOAN_TYPE_VALUES = {lt.value for lt in LoanType}

TOOL_GUIDE = {
    "get_application_details": "Use for a specific application ID.",
    "list_applications": "Use for list/count/summarize requests for multiple applications.",
    "get_dashboard_summary": "Use for overall pipeline/dashboard totals.",
    "search_loan_policy": "Use for policy/process/eligibility/document questions.",
    "get_applicant_details": "Use for a specific applicant ID.",
}


def _extract_first_int(pattern: str, text: str) -> str:
    match = re.search(pattern, text, flags=re.IGNORECASE)
    return match.group(1) if match else ""


def _extract_status(question: str) -> str:
    q = question.lower()
    for status in STATUS_VALUES:
        if status in q:
            return status

    synonyms = {
        "pending": "under_review",
        "in review": "under_review",
        "review": "under_review",
    }
    for key, mapped in synonyms.items():
        if key in q:
            return mapped
    return ""


def _extract_loan_type(question: str) -> str:
    q = question.lower()
    for loan_type in LOAN_TYPE_VALUES:
        if loan_type in q:
            return loan_type
    return ""


def _is_out_of_scope(question: str) -> bool:
    q = question.lower()
    domain_keywords = [
        "loan", "application", "applicant", "credit", "emi", "policy",
        "document", "eligibility", "dashboard", "status", "disbursed",
        "approved", "rejected", "under_review",
    ]
    return not any(keyword in q for keyword in domain_keywords)


def _dedupe_plan(plan: list[dict]) -> list[dict]:
    seen = set()
    deduped = []
    for item in plan:
        key = (item["tool"], json.dumps(item.get("args", {}), sort_keys=True))
        if key in seen:
            continue
        seen.add(key)
        deduped.append(item)
    return deduped


def _plan_tool_calls(question: str) -> list[dict]:
    q = question.lower()
    calls: list[dict] = []

    app_id = _extract_first_int(r"(?:application|app)\s*(?:id\s*)?#?\s*(\d+)", question)
    applicant_id = _extract_first_int(r"applicant\s*(?:id\s*)?#?\s*(\d+)", question)
    status = _extract_status(question)
    loan_type = _extract_loan_type(question)

    asks_policy = any(word in q for word in [
        "policy", "eligibility", "document", "documents", "requirement",
        "requirements", "process", "emi", "procedure", "guideline",
    ])

    asks_overview = any(word in q for word in [
        "dashboard", "pipeline", "overall", "total applications", "summary",
    ])

    mentions_application_entity = any(token in q for token in ["application", "applications", " app "])
    asks_list = (
        mentions_application_entity
        and any(word in q for word in ["list", "all", "how many", "count", "summarize", "pending", "under_review"])
    ) or (mentions_application_entity and bool(status))

    asks_status_of_specific = any(phrase in q for phrase in ["status of application", "status of app", "application status"])
    asks_compare_or_mixed = any(word in q for word in [" and ", " also ", "along with", "plus", "both"])

    if app_id:
        calls.append({"tool": "get_application_details", "args": {"application_id": app_id}})

    if applicant_id:
        calls.append({"tool": "get_applicant_details", "args": {"applicant_id": applicant_id}})

    if asks_overview:
        calls.append({"tool": "get_dashboard_summary", "args": {}})

    if asks_list and not app_id:
        calls.append({
            "tool": "list_applications",
            "args": {"status": status, "loan_type": loan_type},
        })

    if asks_status_of_specific and not app_id:
        calls.append({
            "tool": "list_applications",
            "args": {"status": status, "loan_type": loan_type},
        })

    if asks_policy:
        calls.append({"tool": "search_loan_policy", "args": {"query": question}})

    if asks_compare_or_mixed and not asks_policy and (loan_type or "policy" in q):
        calls.append({"tool": "search_loan_policy", "args": {"query": question}})

    # Default to policy lookup when unclear but still in domain.
    if not calls:
        calls.append({"tool": "search_loan_policy", "args": {"query": question}})

    return _dedupe_plan(calls)


def _build_trace_metadata(question: str, plan: list[dict], tool_results: list[dict]) -> dict:
    return {
        "query": question,
        "planned_tools": [item["tool"] for item in plan],
        "executed_tools": [item["tool"] for item in tool_results],
        "tool_count": len(tool_results),
        "tool_guide": TOOL_GUIDE,
    }


def _is_policy_only_plan(plan: list[dict]) -> bool:
    return len(plan) == 1 and plan[0].get("tool") == "search_loan_policy"


def _is_direct_application_lookup(plan: list[dict]) -> bool:
    return len(plan) == 1 and plan[0].get("tool") == "get_application_details"


@lru_cache(maxsize=1)
def _gemini_llm() -> ChatGoogleGenerativeAI:
    if not os.getenv("GOOGLE_API_KEY"):
        raise RuntimeError("GOOGLE_API_KEY is not configured for Gemini.")
    return ChatGoogleGenerativeAI(
        model=GEMINI_MODEL,
        temperature=0.1,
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


async def _summarize_if_long(text: str, threshold: int = 2000) -> str:
    if len(text) <= threshold:
        return text

    with tracer.start_as_current_span("agent.summarize") as span:
        span.set_attribute("input_length", len(text))
        summary_prompt = (
            "Summarize this loan system data. Keep IDs, statuses, counts, and amounts.\n\n"
            f"Data:\n{text}\n\nSummary:"
        )
        summary = await _gemini_generate(summary_prompt)
        span.set_attribute("output_length", len(summary))
        return summary or text


async def _tool_get_application_details(db: Session, application_id: str) -> str:
    with tracer.start_as_current_span(TOOL_CALL_SPAN) as span:
        span.set_attribute(TOOL_NAME_ATTR, "get_application_details")
        span.set_attribute("tool.input", application_id)

        if not application_id.isdigit():
            return f"Invalid application ID: {application_id}."

        app = db.query(LoanApplication).filter(LoanApplication.id == int(application_id)).first()
        if not app:
            return f"Application {application_id} not found."

        latest_note = "No status history available"
        if app.status_history:
            latest = sorted(app.status_history, key=lambda item: item.changed_at)[-1]
            latest_note = (
                f"{latest.new_status.value} by {latest.changed_by}"
                f" ({latest.remarks or 'No remarks'})"
            )

        return (
            f"Application ID: {app.id}\n"
            f"Applicant ID: {app.applicant_id}\n"
            f"Loan Type: {app.loan_type.value}\n"
            f"Amount Requested: INR {app.amount_requested:,.0f}\n"
            f"Tenure: {app.tenure_months} months\n"
            f"Status: {app.status.value}\n"
            f"Submitted: {str(app.submitted_at)[:19]}\n"
            f"Purpose: {app.purpose}\n"
            f"Latest Update: {latest_note}"
        )


async def _tool_list_applications(db: Session, status: str = "", loan_type: str = "") -> str:
    with tracer.start_as_current_span(TOOL_CALL_SPAN) as span:
        span.set_attribute(TOOL_NAME_ATTR, "list_applications")
        query = db.query(LoanApplication)

        if status:
            try:
                query = query.filter(LoanApplication.status == ApplicationStatus(status))
            except ValueError:
                return f"Invalid status filter: {status}."

        if loan_type:
            try:
                query = query.filter(LoanApplication.loan_type == LoanType(loan_type))
            except ValueError:
                return f"Invalid loan type filter: {loan_type}."

        items = query.order_by(LoanApplication.submitted_at.desc()).limit(50).all()
        total = query.count()

        if not items:
            return "No applications found matching the criteria."

        lines = [f"Found {total} application(s)."]
        for app in items[:10]:
            lines.append(
                f"- ID {app.id}: {app.loan_type.value} loan, INR {app.amount_requested:,.0f}, status {app.status.value}"
            )
        if total > 10:
            lines.append(f"... and {total - 10} more applications.")

        return await _summarize_if_long("\n".join(lines))


async def _tool_get_dashboard_summary(db: Session) -> str:
    with tracer.start_as_current_span(TOOL_CALL_SPAN) as span:
        span.set_attribute(TOOL_NAME_ATTR, "get_dashboard_summary")

        total_applications = db.query(LoanApplication).count()
        total_amount = db.query(func.sum(LoanApplication.amount_requested)).scalar() or 0.0

        by_status: dict[str, int] = {}
        for status in ApplicationStatus:
            by_status[status.value] = db.query(LoanApplication).filter(LoanApplication.status == status).count()

        by_loan_type: dict[str, int] = {}
        for loan_type in LoanType:
            by_loan_type[loan_type.value] = db.query(LoanApplication).filter(LoanApplication.loan_type == loan_type).count()

        lines = [
            "Dashboard Summary:",
            f"Total Applications: {total_applications}",
            f"Total Amount Requested: INR {total_amount:,.0f}",
            "By Status:",
        ]
        for key, value in by_status.items():
            lines.append(f"- {key}: {value}")

        lines.append("By Loan Type:")
        for key, value in by_loan_type.items():
            lines.append(f"- {key}: {value}")

        return "\n".join(lines)


async def _tool_search_loan_policy(query: str) -> str:
    with tracer.start_as_current_span(TOOL_CALL_SPAN) as span:
        span.set_attribute(TOOL_NAME_ATTR, "search_loan_policy")
        span.set_attribute("tool.query", query)
        result = await rag_service.answer_question(query)
        answer = result.get("answer", "")
        return answer or "I don't have information about that in the user manual. Please contact our helpdesk."


async def _tool_get_applicant_details(db: Session, applicant_id: str) -> str:
    with tracer.start_as_current_span(TOOL_CALL_SPAN) as span:
        span.set_attribute(TOOL_NAME_ATTR, "get_applicant_details")
        span.set_attribute("tool.input", applicant_id)

        if not applicant_id.isdigit():
            return f"Invalid applicant ID: {applicant_id}."

        applicant = db.query(Applicant).filter(Applicant.id == int(applicant_id)).first()
        if not applicant:
            return f"Applicant {applicant_id} not found."

        return (
            f"Applicant ID: {applicant.id}\n"
            f"Name: {applicant.name}\n"
            f"Email: {applicant.email}\n"
            f"Phone: {applicant.phone}\n"
            f"Employment Status: {applicant.employment_status.value}\n"
            f"Annual Income: INR {applicant.annual_income:,.0f}\n"
            f"Credit Score: {applicant.credit_score if applicant.credit_score is not None else 'Not provided'}"
        )


async def _run_tool_call(db: Session, call: dict) -> dict:
    tool = call["tool"]
    args = call.get("args", {})

    try:
        if tool == "get_application_details":
            observation = await _tool_get_application_details(db, args.get("application_id", ""))
        elif tool == "list_applications":
            observation = await _tool_list_applications(
                db,
                status=args.get("status", ""),
                loan_type=args.get("loan_type", ""),
            )
        elif tool == "get_dashboard_summary":
            observation = await _tool_get_dashboard_summary(db)
        elif tool == "search_loan_policy":
            observation = await _tool_search_loan_policy(args.get("query", ""))
        elif tool == "get_applicant_details":
            observation = await _tool_get_applicant_details(db, args.get("applicant_id", ""))
        else:
            observation = f"Unsupported tool: {tool}"
    except Exception as exc:  # noqa: BLE001
        logger.error("agent_tool_error", tool=tool, error=str(exc))
        observation = f"Tool execution failed for {tool}: {exc}"

    logger.info("agent_tool_executed", tool=tool, args=args, observation_length=len(observation))

    return {
        "tool": tool,
        "args": args,
        "observation": observation,
    }


def _build_final_prompt(question: str, tool_results: list[dict]) -> str:
    tool_context = "\n\n".join(
        [
            f"Tool: {result['tool']}\n"
            f"Input: {json.dumps(result['args'])}\n"
            f"Observation:\n{result['observation']}"
            for result in tool_results
        ]
    )

    return (
        f"{LOAN_AGENT_SYSTEM_PROMPT}\n\n"
        f"Question: {question}\n\n"
        f"Tool Results:\n{tool_context}\n\n"
        "Final Answer:"
    )


async def run_agent_query(question: str, db: Session) -> dict:
    if _is_out_of_scope(question):
        return {
            "answer": OUT_OF_SCOPE_MESSAGE,
            "sources": [],
            "tool_calls": [],
            "metadata": {
                "query": question,
                "planned_tools": [],
                "executed_tools": [],
                "tool_count": 0,
                "out_of_scope": True,
            },
        }

    with tracer.start_as_current_span("agent.reasoning") as span:
        plan = _plan_tool_calls(question)
        span.set_attribute("agent.plan_size", len(plan))
        span.set_attribute("agent.plan", ",".join(item["tool"] for item in plan))

    logger.info("agent_plan_created", question=question, tools=[item["tool"] for item in plan])

    tool_results = []
    for call in plan:
        tool_results.append(await _run_tool_call(db, call))

    metadata = _build_trace_metadata(question, plan, tool_results)

    # Fast path: for manual/policy-only queries, return tool output directly.
    # This avoids an extra Gemini generation step and improves responsiveness.
    if _is_policy_only_plan(plan):
        policy_answer = tool_results[0]["observation"]
        metadata["response_strategy"] = "policy_direct"
        return {
            "answer": policy_answer,
            "sources": [f"search_loan_policy: {policy_answer[:220]}"],
            "tool_calls": plan,
            "metadata": metadata,
        }

    if _is_direct_application_lookup(plan):
        observation = tool_results[0]["observation"]
        metadata["response_strategy"] = "application_direct"
        return {
            "answer": observation,
            "sources": [f"get_application_details: {observation[:220]}"],
            "tool_calls": plan,
            "metadata": metadata,
        }

    final_prompt = _build_final_prompt(question, tool_results)
    try:
        answer = await _gemini_generate(final_prompt)
    except Exception as exc:  # noqa: BLE001
        logger.error("agent_generation_error", error=str(exc))
        answer = "I encountered an error while generating the final response. Please try again."

    sources = [f"{result['tool']}: {result['observation'][:220]}" for result in tool_results]

    return {
        "answer": answer or "I don't have enough information to answer that.",
        "sources": sources,
        "tool_calls": plan,
        "metadata": metadata,
    }


async def stream_agent_query(question: str, db: Session) -> AsyncIterator[str]:
    if _is_out_of_scope(question):
        yield f"data: {json.dumps({'type': 'chunk', 'content': OUT_OF_SCOPE_MESSAGE})}\n\n"
        yield f"data: {json.dumps({'type': 'metadata', 'metadata': {'query': question, 'planned_tools': [], 'executed_tools': [], 'tool_count': 0, 'out_of_scope': True}})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"
        return

    try:
        with tracer.start_as_current_span("agent.reasoning") as span:
            plan = _plan_tool_calls(question)
            span.set_attribute("agent.plan_size", len(plan))

        yield f"data: {json.dumps({'type': 'tool_calls', 'tool_calls': plan})}\n\n"

        if _is_policy_only_plan(plan):
            metadata = {
                "query": question,
                "planned_tools": ["search_loan_policy"],
                "executed_tools": ["search_loan_policy"],
                "tool_count": 1,
                "tool_guide": TOOL_GUIDE,
                "response_strategy": "policy_direct_stream",
            }
            yield f"data: {json.dumps({'type': 'metadata', 'metadata': metadata})}\n\n"

            async for event in rag_service.stream_answer(question):
                yield event
            return

        if _is_direct_application_lookup(plan):
            tool_result = await _run_tool_call(db, plan[0])
            observation = tool_result["observation"]
            metadata = _build_trace_metadata(question, plan, [tool_result])
            metadata["response_strategy"] = "application_direct_stream"
            yield f"data: {json.dumps({'type': 'metadata', 'metadata': metadata})}\n\n"
            yield f"data: {json.dumps({'type': 'chunk', 'content': observation})}\n\n"
            yield f"data: {json.dumps({'type': 'sources', 'sources': [f'get_application_details: {observation[:220]}']})}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
            return

        tool_results = []
        for call in plan:
            tool_results.append(await _run_tool_call(db, call))

        metadata = _build_trace_metadata(question, plan, tool_results)

        yield f"data: {json.dumps({'type': 'metadata', 'metadata': metadata})}\n\n"

        prompt = _build_final_prompt(question, tool_results)
        async for chunk in _gemini_stream(prompt):
            yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"

        sources = [f"{result['tool']}: {result['observation'][:220]}" for result in tool_results]
        yield f"data: {json.dumps({'type': 'sources', 'sources': sources})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"
    except Exception as exc:  # noqa: BLE001
        logger.error("agent_stream_error", error=str(exc))
        yield f"data: {json.dumps({'type': 'error', 'message': 'Unable to process your request right now. Verify GOOGLE_API_KEY and Gemini API access.'})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"

