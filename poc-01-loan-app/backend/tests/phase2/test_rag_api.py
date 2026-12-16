import app.routers.rag as rag_router


def test_rag_query_returns_answer_and_sources(client, monkeypatch):
    async def fake_answer_question(question: str):
        assert question == "What documents are required?"
        return {
            "answer": "You need ID proof and income proof.",
            "sources": ["Documents: ID proof, income proof"],
        }

    monkeypatch.setattr(rag_router, "answer_question", fake_answer_question)

    response = client.post("/api/v1/rag/query", json={"question": "What documents are required?"})

    assert response.status_code == 200
    assert response.json() == {
        "answer": "You need ID proof and income proof.",
        "sources": ["Documents: ID proof, income proof"],
    }


def test_rag_stream_returns_server_sent_events(client, monkeypatch):
    async def fake_stream_answer(question: str):
        assert question == "How long does approval take?"
        yield 'data: {"type":"chunk","content":"Approval takes 2-3 business days."}\n\n'
        yield 'data: {"type":"sources","sources":["Approvals section"]}\n\n'
        yield 'data: {"type":"done"}\n\n'

    monkeypatch.setattr(rag_router, "stream_answer", fake_stream_answer)

    response = client.post("/api/v1/rag/stream", json={"question": "How long does approval take?"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert '"type":"chunk"' in response.text
    assert '"type":"sources"' in response.text


def test_rag_health_reports_service_state(client, monkeypatch):
    async def fake_health_status():
        return {
            "status": "available",
            "model": "llama3.1:8b",
            "model_available": True,
            "manual_loaded": True,
        }

    monkeypatch.setattr(rag_router, "health_status", fake_health_status)

    response = client.get("/api/v1/rag/health")

    assert response.status_code == 200
    assert response.json()["status"] == "available"
    assert response.json()["model_available"] is True