import os
import time
from typing import Any, Callable

import httpx
import structlog
from opentelemetry import trace

from app.utils.otel_config import setup_telemetry


setup_telemetry("loan-mcp-server")
tracer = trace.get_tracer("mcp_server")
logger = structlog.get_logger()


API_BASE_URL = os.getenv("PHASE4_API_BASE_URL", "http://127.0.0.1:8001/api/v1")
MCP_USER_EMAIL = os.getenv("PHASE4_MCP_USER_EMAIL", "mcp.officer@test.com")
MCP_USER_PASSWORD = os.getenv("PHASE4_MCP_USER_PASSWORD", "Test@1234")
MCP_USER_NAME = os.getenv("PHASE4_MCP_USER_NAME", "MCP Officer")


_token_cache: dict[str, Any] = {"token": None, "expires_at": 0}


class _ToolManager:
    def __init__(self):
        self.tools: dict[str, Callable[..., dict[str, Any]]] = {}


class SimpleMCP:
    def __init__(self, name: str):
        self.name = name
        self._tool_manager = _ToolManager()

    def tool(self, name: str | None = None):
        def decorator(func: Callable[..., dict[str, Any]]):
            tool_name = name or func.__name__
            self._tool_manager.tools[tool_name] = func
            return func

        return decorator

    def run(self):
        return {
            "name": self.name,
            "tool_count": len(self._tool_manager.tools),
            "status": "ready",
        }


mcp = SimpleMCP("loan-application-mcp")


def _normalize_error(resp: httpx.Response) -> dict[str, Any]:
    try:
        payload = resp.json()
    except Exception:
        payload = {"detail": resp.text}

    detail = payload.get("detail", payload)
    if isinstance(detail, list):
        message = "; ".join(str(item) for item in detail)
    else:
        message = str(detail)

    return {
        "error": message,
        "status_code": resp.status_code,
        "details": payload,
    }


def _register_or_login_user() -> dict[str, Any]:
    with httpx.Client(timeout=20.0) as client:
        client.post(
            f"{API_BASE_URL}/auth/register",
            json={
                "name": MCP_USER_NAME,
                "email": MCP_USER_EMAIL,
                "password": MCP_USER_PASSWORD,
            },
        )

        login = client.post(
            f"{API_BASE_URL}/auth/login",
            json={"email": MCP_USER_EMAIL, "password": MCP_USER_PASSWORD},
        )

        if login.status_code >= 400:
            return _normalize_error(login)

        payload = login.json()
        token = payload.get("access_token")
        if not token:
            return {"error": "Unable to acquire access token from login response"}

        _token_cache["token"] = token
        _token_cache["expires_at"] = int(time.time()) + int(payload.get("expires_in", 3600)) - 30
        return {"token": token}


def _get_token() -> str | None:
    if _token_cache.get("token") and int(time.time()) < int(_token_cache.get("expires_at", 0)):
        return _token_cache["token"]

    token_result = _register_or_login_user()
    return token_result.get("token")


def _request(
    method: str,
    path: str,
    *,
    json_body: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
    tool_name: str,
) -> dict[str, Any]:
    token = _get_token()
    if not token:
        return {"error": "Authentication failed for MCP service user"}

    headers = {"Authorization": f"Bearer {token}"}

    with tracer.start_as_current_span("mcp.tool_invoke") as span:
        span.set_attribute("mcp.tool", tool_name)
        span.set_attribute("http.method", method.upper())
        span.set_attribute("http.path", path)

        with httpx.Client(timeout=30.0) as client:
            try:
                response = client.request(
                    method=method,
                    url=f"{API_BASE_URL}{path}",
                    headers=headers,
                    json=json_body,
                    params=params,
                )
            except Exception as exc:
                logger.error("mcp_tool_http_error", tool=tool_name, error=str(exc))
                return {"error": str(exc)}

        span.set_attribute("http.status_code", response.status_code)

    if response.status_code >= 400:
        return _normalize_error(response)

    try:
        payload = response.json()
    except Exception:
        payload = {"result": response.text}

    logger.info("mcp_tool_completed", tool=tool_name, status_code=response.status_code)
    return payload


@mcp.tool("submit_loan_application")
def submit_loan_application(
    applicant_id: int,
    loan_type: str,
    amount_requested: float,
    tenure_months: int,
    purpose: str,
) -> dict[str, Any]:
    return _request(
        "POST",
        "/applications/",
        json_body={
            "applicant_id": applicant_id,
            "loan_type": loan_type,
            "amount_requested": amount_requested,
            "tenure_months": tenure_months,
            "purpose": purpose,
        },
        tool_name="submit_loan_application",
    )


@mcp.tool("get_application_details")
def get_application_details(application_id: int) -> dict[str, Any]:
    return _request(
        "GET",
        f"/applications/{application_id}",
        tool_name="get_application_details",
    )


@mcp.tool("update_application_status")
def update_application_status(
    application_id: int,
    new_status: str,
    remarks: str = "",
) -> dict[str, Any]:
    return _request(
        "PATCH",
        f"/applications/{application_id}/status",
        json_body={"new_status": new_status, "remarks": remarks},
        tool_name="update_application_status",
    )


@mcp.tool("list_applications_by_filter")
def list_applications_by_filter(
    status: str = "",
    loan_type: str = "",
    page: int = 1,
    limit: int = 10,
) -> dict[str, Any]:
    params: dict[str, Any] = {"page": page, "limit": limit}
    if status:
        params["status"] = status
    if loan_type:
        params["loan_type"] = loan_type

    return _request(
        "GET",
        "/applications/",
        params=params,
        tool_name="list_applications_by_filter",
    )


@mcp.tool("get_dashboard_summary")
def get_dashboard_summary() -> dict[str, Any]:
    return _request(
        "GET",
        "/dashboard/summary",
        tool_name="get_dashboard_summary",
    )


@mcp.tool("upload_document_metadata")
def upload_document_metadata(
    application_id: int,
    doc_type: str,
    file_name: str,
) -> dict[str, Any]:
    return _request(
        "POST",
        f"/applications/{application_id}/documents",
        json_body={
            "application_id": application_id,
            "doc_type": doc_type,
            "file_name": file_name,
        },
        tool_name="upload_document_metadata",
    )
