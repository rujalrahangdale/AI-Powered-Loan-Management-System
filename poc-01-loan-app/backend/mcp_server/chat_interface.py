import os
from dataclasses import dataclass
from typing import Any, Callable

import structlog
from langsmith import traceable

from app.utils.otel_config import setup_telemetry
from mcp_server.mcp_app import (
    submit_loan_application,
    get_application_details,
    update_application_status,
    list_applications_by_filter,
    get_dashboard_summary,
    upload_document_metadata,
)


setup_telemetry("loan-mcp-chat")
logger = structlog.get_logger()


@dataclass
class MCPTool:
    name: str
    description: str
    func: Callable[..., dict[str, Any]]

    def invoke(self, kwargs: dict[str, Any]) -> dict[str, Any]:
        return self.func(**kwargs)


@dataclass
class ToolAction:
    tool: str
    tool_input: dict[str, Any]


MCP_TOOLS = [
    MCPTool(
        name="submit_loan_application",
        description="Submit a new loan application",
        func=submit_loan_application,
    ),
    MCPTool(
        name="get_application_details",
        description="Get details of one application",
        func=get_application_details,
    ),
    MCPTool(
        name="update_application_status",
        description="Update application status",
        func=update_application_status,
    ),
    MCPTool(
        name="list_applications_by_filter",
        description="List applications with optional filters",
        func=list_applications_by_filter,
    ),
    MCPTool(
        name="get_dashboard_summary",
        description="Get dashboard aggregate summary",
        func=get_dashboard_summary,
    ),
    MCPTool(
        name="upload_document_metadata",
        description="Upload document metadata to an application",
        func=upload_document_metadata,
    ),
]


import re as _re

VALID_STATUSES = {"submitted", "under_review", "approved", "rejected", "disbursed"}

STATUS_ALIASES = {
    "approve": "approved",
    "reject": "rejected",
    "disburse": "disbursed",
    "review": "under_review",
    "under review": "under_review",
    "approve it": "approved",
    "mark as approved": "approved",
    "mark as rejected": "rejected",
}

UPDATE_KEYWORDS = [
    "change status", "update status", "set status", "mark as",
    "approve application", "reject application", "disburse application",
    "change to", "update to",
]

_TOOL_MAP = {tool.name: tool for tool in MCP_TOOLS}


class RuleBasedExecutor:
    def __init__(self):
        self._tool_map = _TOOL_MAP

    @staticmethod
    def _extract_dashboard_lines(observation: dict[str, Any]) -> list[str]:
        lines = []
        total = observation.get("total_applications")
        amount = observation.get("total_amount_requested")
        by_status = observation.get("by_status", {})
        by_loan_type = observation.get("by_loan_type", {})

        if total is not None:
            lines.append(f"Total applications: {total}")
        if amount is not None:
            lines.append(f"Total amount requested: INR {amount:,.0f}")

        if by_status:
            status_line = ", ".join([f"{k}: {v}" for k, v in by_status.items()])
            lines.append(f"By status: {status_line}")

        if by_loan_type:
            loan_type_line = ", ".join([f"{k}: {v}" for k, v in by_loan_type.items()])
            lines.append(f"By loan type: {loan_type_line}")

        return lines

    @staticmethod
    def _extract_application_list_lines(observation: dict[str, Any]) -> list[str]:
        lines = []
        items = observation.get("items", [])
        total = observation.get("total_count", len(items))
        lines.append(f"Found {total} application(s).")

        for app in items[:5]:
            lines.append(
                f"- Application {app.get('id')}: {app.get('loan_type')} loan, "
                f"INR {float(app.get('amount_requested', 0)):,.0f}, status {app.get('status')}"
            )

        if total > 5:
            lines.append(f"...and {total - 5} more.")

        return lines

    @staticmethod
    def _extract_application_details_lines(observation: dict[str, Any]) -> list[str]:
        lines = []
        app_id = observation.get("id")
        if app_id is None:
            return lines

        lines.append(f"Application {app_id} details:")
        lines.append(
            f"- {observation.get('loan_type')} loan, INR {float(observation.get('amount_requested', 0)):,.0f}, "
            f"status {observation.get('status')}"
        )
        lines.append(
            f"- Tenure: {observation.get('tenure_months')} months; "
            f"Purpose: {observation.get('purpose')}"
        )
        return lines

    def _format_observation(self, tool_name: str, observation: dict[str, Any]) -> list[str]:
        if not isinstance(observation, dict):
            return [str(observation)]

        if "error" in observation:
            return [f"{tool_name}: {observation.get('error')}"]

        if tool_name == "get_dashboard_summary":
            return self._extract_dashboard_lines(observation)

        if tool_name == "list_applications_by_filter":
            return self._extract_application_list_lines(observation)

        if tool_name == "get_application_details":
            return self._extract_application_details_lines(observation)

        if tool_name == "update_application_status":
            if "error" in observation:
                return [f"❌ Status update failed: {observation.get('error')}"]
            return [
                f"✅ Application {observation.get('application_id')} status updated to {observation.get('new_status')}.",
                f"   Updated by: {observation.get('changed_by', 'MCP officer')}" if observation.get("changed_by") else "",
            ]

        if tool_name == "submit_loan_application":
            return [f"Application submitted successfully with ID {observation.get('id')}."]

        if tool_name == "upload_document_metadata":
            return [
                f"Document metadata uploaded for application {observation.get('application_id')} "
                f"as {observation.get('doc_type')}."
            ]

        return [f"{tool_name} completed successfully."]

    def invoke(self, payload: dict[str, Any]) -> dict[str, Any]:
        message = str(payload.get("input", "") or "").strip()
        session_id = str(payload.get("session_id", "default-session"))

        if not message:
            return {
                "output": "Please provide a valid question.",
                "intermediate_steps": [],
                "session_id": session_id,
            }

        steps: list[tuple[ToolAction, dict[str, Any]]] = []

        lower = message.lower()

        if "dashboard" in lower:
            obs = self._tool_map["get_dashboard_summary"].invoke({})
            steps.append((ToolAction("get_dashboard_summary", {}), obs))

        if (
            ("pending" in lower or "under review" in lower or "under_review" in lower)
            and any(token in lower for token in ["list", "show", "all", "pending", "lost"])
        ):
            args = {"status": "under_review", "loan_type": "", "page": 1, "limit": 10}
            obs = self._tool_map["list_applications_by_filter"].invoke(args)
            steps.append((ToolAction("list_applications_by_filter", args), obs))

        if "submitted applications" in lower or "all submitted" in lower:
            args = {"status": "submitted", "loan_type": "", "page": 1, "limit": 5}
            obs = self._tool_map["list_applications_by_filter"].invoke(args)
            steps.append((ToolAction("list_applications_by_filter", args), obs))

        if "application" in lower and any(k in lower for k in ["detail", "status", "number", "application 1"]):
            app_id = 1
            for token in lower.replace("?", " ").split():
                if token.isdigit():
                    app_id = int(token)
                    break
            args = {"application_id": app_id}
            obs = self._tool_map["get_application_details"].invoke(args)
            steps.append((ToolAction("get_application_details", args), obs))

        # Detect status update: "update/change [the] application X [status] to Y"
        update_trigger = (
            any(kw in lower for kw in UPDATE_KEYWORDS) or
            (any(s in lower for s in ["approve", "reject", "disburse"]) and "application" in lower) or
            (any(action in lower for action in ["update", "change", "set", "move"]) and
             "application" in lower and
             any(s in lower for s in list(VALID_STATUSES) + ["to approved", "to rejected", "to submitted", "to under_review", "to disbursed"]))
        )
        if update_trigger:
            # Extract application ID
            app_id_match = _re.search(r'application\s*(?:id\s*)?#?\s*(\d+)', lower)
            digit_match = _re.search(r'\b(\d+)\b', lower)
            app_id = int(app_id_match.group(1)) if app_id_match else (
                int(digit_match.group(1)) if digit_match else None
            )

            # Extract new status from message
            new_status = None
            for alias, mapped in STATUS_ALIASES.items():
                if alias in lower:
                    new_status = mapped
                    break
            if new_status is None:
                for s in VALID_STATUSES:
                    if s in lower or s.replace("_", " ") in lower:
                        new_status = s
                        break

            # Extract remarks if present
            remarks = ""
            remarks_match = _re.search(r'(?:remarks?|reason|note)[:\s]+(.+)', lower)
            if remarks_match:
                remarks = remarks_match.group(1).strip()

            if app_id and new_status:
                args = {"application_id": app_id, "new_status": new_status, "remarks": remarks}
                obs = self._tool_map["update_application_status"].invoke(args)
                steps.append((ToolAction("update_application_status", args), obs))

        if not steps:
            obs = self._tool_map["get_dashboard_summary"].invoke({})
            steps.append((ToolAction("get_dashboard_summary", {}), obs))

        response_lines = []
        for action, observation in steps:
            response_lines.extend(self._format_observation(action.tool, observation))

        # De-duplicate consecutive duplicate lines for clearer answers.
        deduped = []
        for line in response_lines:
            if not deduped or deduped[-1] != line:
                deduped.append(line)

        return {
            "output": "\n".join(deduped),
            "intermediate_steps": steps,
            "session_id": session_id,
        }


def build_executor() -> RuleBasedExecutor:
    return RuleBasedExecutor()


@traceable(name="phase4_chat_process", project_name="AI-Readiness-POC-01-P4")
def _traced_process(message: str, session_id: str, executor: RuleBasedExecutor):
    return executor.invoke({"input": message, "session_id": session_id})


def process_message(message: str, session_id: str, executor: RuleBasedExecutor | None = None) -> dict[str, Any]:
    if executor is None:
        executor = build_executor()

    logger.info(
        "chat_message_received",
        operation="chat_message_received",
        session_id=session_id,
        message=message,
        phase=4,
        poc_id="POC-01",
    )

    os.environ.setdefault("LANGCHAIN_PROJECT", "AI-Readiness-POC-01-P4")
    has_langsmith_key = bool(os.getenv("LANGCHAIN_API_KEY"))

    try:
        if has_langsmith_key:
            result = _traced_process(message, session_id, executor)
        else:
            result = executor.invoke({"input": message, "session_id": session_id})
    except Exception as exc:
        logger.error("chat_message_failed", operation="chat_message_failed", session_id=session_id, error=str(exc))
        return {"output": f"Unable to process message: {exc}", "intermediate_steps": [], "session_id": session_id}

    logger.info(
        "chat_message_completed",
        operation="chat_message_completed",
        session_id=session_id,
        tool_calls=len(result.get("intermediate_steps", [])),
    )
    return result
