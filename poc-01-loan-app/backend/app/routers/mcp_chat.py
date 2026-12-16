"""Phase 4: MCP Chat router — exposes MCP chat and tool-listing as REST endpoints."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.utils.auth import require_admin

router = APIRouter(prefix="/mcp", tags=["Phase 4 MCP Chat"])


class ChatRequest(BaseModel):
    message: str
    session_id: str = ""


class ToolCallInfo(BaseModel):
    tool: str
    args: dict[str, Any] = {}


class ChatResponse(BaseModel):
    output: str
    session_id: str
    tool_calls: list[ToolCallInfo] = []


class MCPToolInfo(BaseModel):
    name: str
    description: str


@router.post("/chat", response_model=ChatResponse)
def mcp_chat(request: ChatRequest, current_user=Depends(require_admin)):
    """Process a chat message through the MCP executor (Phase 4)."""
    _ = current_user
    from mcp_server.chat_interface import build_executor, process_message

    session_id = request.session_id or str(uuid.uuid4())[:8]
    executor = build_executor()
    result = process_message(request.message, session_id, executor)

    steps = result.get("intermediate_steps", [])
    tool_calls = [
        ToolCallInfo(
            tool=getattr(action, "tool", "unknown"),
            args=getattr(action, "tool_input", {}),
        )
        for action, _ in steps
    ]

    return ChatResponse(
        output=result.get("output", ""),
        session_id=session_id,
        tool_calls=tool_calls,
    )


@router.get("/tools", response_model=list[MCPToolInfo])
def list_mcp_tools(current_user=Depends(require_admin)):
    """List all registered MCP tools (Phase 4)."""
    _ = current_user
    from mcp_server.chat_interface import MCP_TOOLS

    return [MCPToolInfo(name=t.name, description=t.description) for t in MCP_TOOLS]


@router.get("/health")
def mcp_health():
    from mcp_server.mcp_app import mcp

    info = mcp.run()
    return {"status": "ok", "phase": 4, **info}
