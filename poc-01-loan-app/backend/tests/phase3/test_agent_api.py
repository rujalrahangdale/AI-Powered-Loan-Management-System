import app.routers.agent as agent_router


def test_agent_query_returns_answer_sources_tool_calls_and_metadata(client, auth_token, monkeypatch):
    async def fake_run_agent_query(question, db):
        assert question == "What is the status of application 1?"
        return {
            "answer": "Application 1 is under_review.",
            "sources": ["get_application_details: Application ID 1"],
            "tool_calls": [{"tool": "get_application_details", "args": {"application_id": "1"}}],
            "metadata": {
                "query": "What is the status of application 1?",
                "planned_tools": ["get_application_details"],
                "executed_tools": ["get_application_details"],
                "tool_count": 1,
            },
        }

    monkeypatch.setattr(agent_router, "run_agent_query", fake_run_agent_query)

    response = client.post(
        "/api/v1/agent/query",
        json={"question": "What is the status of application 1?"},
        headers={"Authorization": f"Bearer {auth_token}"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["answer"] == "Application 1 is under_review."
    assert payload["tool_calls"][0]["tool"] == "get_application_details"
    assert payload["metadata"]["tool_count"] == 1


def test_agent_query_requires_auth(client):
    response = client.post("/api/v1/agent/query", json={"question": "status of application 1"})
    assert response.status_code == 401


def test_agent_stream_returns_server_sent_events_with_trace_metadata(client, auth_token, monkeypatch):
    async def fake_stream_agent_query(question, db):
        assert question == "Status and policy for home loan"
        yield 'data: {"type":"tool_calls","tool_calls":[{"tool":"get_application_details","args":{"application_id":"1"}},{"tool":"search_loan_policy","args":{"query":"Status and policy for home loan"}}]}\n\n'
        yield 'data: {"type":"metadata","metadata":{"planned_tools":["get_application_details","search_loan_policy"],"executed_tools":["get_application_details","search_loan_policy"],"tool_count":2}}\n\n'
        yield 'data: {"type":"chunk","content":"Application 1 is under review."}\n\n'
        yield 'data: {"type":"sources","sources":["get_application_details: Application 1", "search_loan_policy: Home loan docs"]}\n\n'
        yield 'data: {"type":"done"}\n\n'

    monkeypatch.setattr(agent_router, "stream_agent_query", fake_stream_agent_query)

    response = client.post(
        "/api/v1/agent/stream",
        json={"question": "Status and policy for home loan"},
        headers={"Authorization": f"Bearer {auth_token}"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert '"type":"tool_calls"' in response.text
    assert '"type":"metadata"' in response.text
    assert '"type":"chunk"' in response.text
    assert '"type":"done"' in response.text
