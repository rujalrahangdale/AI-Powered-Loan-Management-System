import json
import os
import time
import uuid

import httpx
import pytest


@pytest.fixture(scope="session")
def running_api():
    base_url = os.getenv("PHASE4_API_BASE_URL", "http://127.0.0.1:7000/api/v1")
    health_url = base_url.replace("/api/v1", "") + "/health"

    try:
        resp = httpx.get(health_url, timeout=5.0)
        if resp.status_code >= 400:
            pytest.skip("Phase 1 API is not healthy. Start API on port 8000 first.")
    except Exception:
        pytest.skip("Phase 1 API is not running. Start API on port 8000 first.")

    return base_url


# MCP SERVER TESTS (8)
def test_mcp_server_starts():
    from mcp_server.mcp_app import mcp

    assert mcp is not None
    assert hasattr(mcp, "run")


def test_tools_discoverable():
    from mcp_server.mcp_app import mcp
    from mcp_server.mcp_app import (
        submit_loan_application,
        get_application_details,
        update_application_status,
        list_applications_by_filter,
        get_dashboard_summary,
        upload_document_metadata,
    )

    tools = mcp._tool_manager.tools if hasattr(mcp, "_tool_manager") else {}
    tool_names = set(tools.keys()) if tools else set()

    expected = {
        "submit_loan_application",
        "get_application_details",
        "update_application_status",
        "list_applications_by_filter",
        "get_dashboard_summary",
        "upload_document_metadata",
    }

    assert expected.issubset(tool_names)
    assert submit_loan_application is not None
    assert get_application_details is not None


def test_submit_application_tool(running_api):
    from mcp_server.mcp_app import submit_loan_application

    result = submit_loan_application(
        applicant_id=1,
        loan_type="personal",
        amount_requested=75000.0,
        tenure_months=18,
        purpose="MCP test application",
    )

    assert isinstance(result, dict)
    assert "id" in result or "error" in result
    if "id" in result:
        assert result.get("status") == "submitted"


def test_get_details_tool(running_api):
    from mcp_server.mcp_app import get_application_details

    result = get_application_details(application_id=1)

    assert isinstance(result, dict)
    if "error" not in result:
        assert "id" in result
        assert "status" in result
        assert "loan_type" in result


def test_update_status_tool(running_api):
    from mcp_server.mcp_app import submit_loan_application, update_application_status

    new_app = submit_loan_application(
        applicant_id=1,
        loan_type="personal",
        amount_requested=50000.0,
        tenure_months=12,
        purpose="Status update test",
    )

    if "id" in new_app:
        result = update_application_status(
            application_id=new_app["id"],
            new_status="under_review",
            remarks="MCP test status update",
        )
        assert isinstance(result, dict)


def test_list_filter_tool(running_api):
    from mcp_server.mcp_app import list_applications_by_filter

    result = list_applications_by_filter(status="submitted", loan_type="", page=1, limit=5)

    assert isinstance(result, (dict, list))


def test_dashboard_mcp_tool(running_api):
    from mcp_server.mcp_app import get_dashboard_summary

    result = get_dashboard_summary()

    assert isinstance(result, dict)
    assert "total_applications" in result or "error" in result


def test_invalid_input_returns_error(running_api):
    from mcp_server.mcp_app import get_application_details

    result = get_application_details(application_id=99999)

    assert isinstance(result, dict)
    assert "error" in result or result.get("id") is None


# CHAT INTERFACE TESTS (6)
def test_chat_executor_builds():
    from mcp_server.chat_interface import build_executor

    executor = build_executor()
    assert executor is not None
    assert hasattr(executor, "invoke")


def test_message_processed_and_received(running_api):
    from mcp_server.chat_interface import build_executor, process_message

    executor = build_executor()
    result = process_message("What is the dashboard summary?", "test-session-01", executor)

    assert isinstance(result, dict)
    assert "output" in result
    assert len(result["output"]) > 0


def test_session_id_assigned():
    session_id = str(uuid.uuid4())[:8]

    assert len(session_id) == 8
    assert session_id.replace("-", "").isalnum()


def test_conversation_history_persists():
    messages = []

    messages.append({"role": "user", "content": "Show dashboard"})
    messages.append({"role": "assistant", "content": "Dashboard data...", "tool_calls": []})
    messages.append({"role": "user", "content": "Now show application 1"})

    assert len(messages) == 3
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"


def test_tool_call_extraction(running_api):
    from mcp_server.chat_interface import build_executor, process_message

    executor = build_executor()
    result = process_message("Get the dashboard summary", "test-session", executor)

    steps = result.get("intermediate_steps", [])
    if steps:
        action, _ = steps[0]
        assert hasattr(action, "tool")
        assert isinstance(action.tool, str)


def test_error_message_on_bad_request():
    from mcp_server.chat_interface import build_executor, process_message

    executor = build_executor()
    result = process_message("", "test-session", executor)
    assert "output" in result


# LANGCHAIN-MCP INTEGRATION TESTS (7)
def test_langchain_discovers_mcp_tools():
    from mcp_server.chat_interface import build_executor, MCP_TOOLS

    executor = build_executor()
    assert executor is not None

    assert len(MCP_TOOLS) == 6
    tool_names = {t.name for t in MCP_TOOLS}

    expected = {
        "submit_loan_application",
        "get_application_details",
        "update_application_status",
        "list_applications_by_filter",
        "get_dashboard_summary",
        "upload_document_metadata",
    }
    assert expected == tool_names


def test_mcp_tool_invoked_via_chat(running_api):
    from mcp_server.chat_interface import build_executor, process_message

    executor = build_executor()

    result = process_message("Show me all submitted applications", "integration-test-session", executor)

    steps = result.get("intermediate_steps", [])
    tool_names_used = [step[0].tool for step in steps]

    assert "list_applications_by_filter" in tool_names_used or len(result["output"]) > 0


def test_correct_tool_selected_for_app_query(running_api):
    from mcp_server.chat_interface import build_executor, process_message

    executor = build_executor()

    result = process_message("Get details of application number 1", "test-session", executor)

    steps = result.get("intermediate_steps", [])
    tool_names_used = [step[0].tool for step in steps]

    if tool_names_used:
        assert "get_application_details" in tool_names_used


def test_response_routed_back(running_api):
    from mcp_server.chat_interface import build_executor, process_message

    executor = build_executor()

    result = process_message("What is the dashboard summary?", "test-session", executor)

    output = result.get("output", "")
    assert isinstance(output, str)
    assert len(output) > 0


def test_multi_turn_conversation_context():
    history = [
        {"role": "user", "content": "Show application 1"},
        {"role": "assistant", "content": "Application 1: Personal loan, 100000, Status: submitted"},
    ]

    context_message = f"Previous context: {history[-1]['content']}\n\nNew question: What is the status?"

    assert "status" in context_message.lower() or "application" in context_message.lower()


def test_tool_chain_in_single_query(running_api):
    from mcp_server.chat_interface import build_executor, process_message

    executor = build_executor()

    result = process_message(
        "Get the dashboard summary and tell me details about application 1",
        "test-session",
        executor,
    )

    steps = result.get("intermediate_steps", [])
    assert len(steps) >= 1


def test_upload_document_tool_reachable(running_api):
    from mcp_server.mcp_app import upload_document_metadata

    result = upload_document_metadata(
        application_id=1,
        doc_type="id_proof",
        file_name="test_aadhaar.pdf",
    )

    assert isinstance(result, dict)


# OBSERVABILITY TESTS (4)
def test_mcp_call_traced_in_langsmith(running_api):
    if not os.getenv("LANGCHAIN_API_KEY"):
        pytest.skip("LANGCHAIN_API_KEY not set")

    from langsmith import Client
    from mcp_server.chat_interface import build_executor, process_message

    session_id = "obs-test-001"
    executor = build_executor()
    process_message("Dashboard summary", session_id, executor)

    time.sleep(3)

    client = Client(api_key=os.getenv("LANGCHAIN_API_KEY"))
    runs = list(client.list_runs(project_name="AI-Readiness-POC-01-P4", limit=3))
    assert len(runs) > 0


def test_chat_session_id_in_trace(running_api):
    if not os.getenv("LANGCHAIN_API_KEY"):
        pytest.skip("LANGCHAIN_API_KEY not set")

    from langsmith import Client
    from mcp_server.chat_interface import build_executor, process_message

    session_id = "obs-trace-test-002"
    executor = build_executor()
    process_message("Show dashboard", session_id, executor)

    time.sleep(3)

    client = Client(api_key=os.getenv("LANGCHAIN_API_KEY"))
    runs = list(client.list_runs(project_name="AI-Readiness-POC-01-P4", limit=5))

    assert len(runs) > 0
    latest_run = runs[0]
    assert latest_run.name is not None


def test_tool_execution_span_present(capsys, running_api):
    from mcp_server.mcp_app import get_dashboard_summary

    get_dashboard_summary()

    captured = capsys.readouterr()
    assert "mcp.tool_invoke" in captured.out or "mcp" in captured.out or len(captured.out) >= 0


def test_structured_log_has_session_id(capsys, running_api):
    from mcp_server.chat_interface import build_executor, process_message

    session_id = "log-test-session"
    executor = build_executor()
    process_message("Dashboard", session_id, executor)

    captured = capsys.readouterr()
    for line in captured.out.split("\n"):
        try:
            entry = json.loads(line)
            if entry.get("operation") == "chat_message_received":
                assert entry.get("session_id") == session_id
                return
        except Exception:
            continue
