import os

import pytest

from app.services.phase5_service import build_phase5_graph


if os.getenv("LANGCHAIN_PROJECT") is None:
    os.environ["LANGCHAIN_PROJECT"] = "AI-Readiness-POC-01-P5"


def _create_admin_token(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Phase5 Admin",
            "email": "phase5-admin@test.com",
            "password": "Admin@1234",
            "admin_code": "ADMIN2026",
        },
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "phase5-admin@test.com", "password": "Admin@1234"},
    )
    return response.json()["access_token"]


def _create_user_token(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Phase5 User",
            "email": "phase5-user@test.com",
            "password": "User@1234",
        },
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "phase5-user@test.com", "password": "User@1234"},
    )
    return response.json()["access_token"]


def _seed_application(client, admin_token):
    auth_headers = {"Authorization": f"Bearer {admin_token}"}

    applicant_resp = client.post(
        "/api/v1/applicants",
        json={
            "name": "Phase5 Applicant",
            "email": "phase5-applicant@test.com",
            "phone": "9999911111",
            "credit_score": 765,
            "annual_income": 1200000.0,
            "employment_status": "salaried",
        },
        headers=auth_headers,
    )
    applicant_id = applicant_resp.json()["id"]

    app_resp = client.post(
        "/api/v1/applications/",
        json={
            "applicant_id": applicant_id,
            "loan_type": "home",
            "amount_requested": 1500000.0,
            "tenure_months": 180,
            "purpose": "Primary residence",
        },
        headers=auth_headers,
    )
    application_id = app_resp.json()["id"]

    client.post(
        f"/api/v1/applications/{application_id}/documents",
        json={"doc_type": "id_proof", "file_name": "id.pdf"},
        headers=auth_headers,
    )
    client.post(
        f"/api/v1/applications/{application_id}/documents",
        json={"doc_type": "income_proof", "file_name": "income.pdf"},
        headers=auth_headers,
    )
    client.post(
        f"/api/v1/applications/{application_id}/documents",
        json={"doc_type": "bank_statement", "file_name": "bank.pdf"},
        headers=auth_headers,
    )
    client.post(
        f"/api/v1/applications/{application_id}/documents",
        json={"doc_type": "property_docs", "file_name": "property.pdf"},
        headers=auth_headers,
    )

    return application_id


# TC-01-P5-GRAPH-01

def test_phase5_graph_builds(db_session):
    graph = build_phase5_graph(db_session)
    assert graph is not None
    assert hasattr(graph, "invoke")


# TC-01-P5-API-01

def test_phase5_health_endpoint(client):
    response = client.get("/api/v1/phase5/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["phase"] == 5
    assert "supervisor" not in payload.get("agents", [])
    assert len(payload.get("agents", [])) == 4


# TC-01-P5-API-02

def test_phase5_evaluate_requires_admin(client):
    user_token = _create_user_token(client)
    response = client.post(
        "/api/v1/phase5/evaluate/1",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert response.status_code == 403


# TC-01-P5-API-03

def test_phase5_evaluate_runs_pipeline(client):
    admin_token = _create_admin_token(client)
    app_id = _seed_application(client, admin_token)

    response = client.post(
        f"/api/v1/phase5/evaluate/{app_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200

    report = response.json()["report"]
    assert report["application_id"] == app_id
    assert "risk_assessment" in report
    assert "compliance_assessment" in report
    assert "decision" in report


# TC-01-P5-GRAPH-02

def test_supervisor_routes_through_all_agents(client):
    admin_token = _create_admin_token(client)
    app_id = _seed_application(client, admin_token)

    response = client.post(
        f"/api/v1/phase5/evaluate/{app_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200

    trace = response.json()["report"].get("route_trace", [])
    expected = ["data_collector", "risk_assessor", "compliance_checker", "decision_maker"]
    for name in expected:
        assert name in trace


# TC-01-P5-API-04

def test_phase5_report_endpoint_returns_latest(client):
    admin_token = _create_admin_token(client)
    app_id = _seed_application(client, admin_token)
    headers = {"Authorization": f"Bearer {admin_token}"}

    evaluate = client.post(f"/api/v1/phase5/evaluate/{app_id}", headers=headers)
    assert evaluate.status_code == 200

    report_resp = client.get(f"/api/v1/phase5/report/{app_id}", headers=headers)
    assert report_resp.status_code == 200

    report = report_resp.json()["report"]
    assert report["application_id"] == app_id
    assert report["decision"].get("recommendation") in {"approve", "manual_review", "reject"}


# TC-01-P5-API-05

def test_phase5_not_found_for_missing_application(client):
    admin_token = _create_admin_token(client)
    response = client.post(
        "/api/v1/phase5/evaluate/9999",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 404


# TC-01-P5-OBS-01

def test_phase5_report_contains_trace_metadata(client):
    admin_token = _create_admin_token(client)
    app_id = _seed_application(client, admin_token)

    response = client.post(
        f"/api/v1/phase5/evaluate/{app_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200

    report = response.json()["report"]
    assert isinstance(report.get("generated_at"), str)
    assert len(report.get("route_trace", [])) >= 4


@pytest.mark.skipif(not os.getenv("LANGCHAIN_API_KEY"), reason="LANGCHAIN_API_KEY not set")
def test_phase5_langsmith_env_present():
    assert os.getenv("LANGCHAIN_PROJECT") == "AI-Readiness-POC-01-P5"
