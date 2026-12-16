"""
Phase 1 API Integration Tests
TC-01-P1-API-01 through TC-01-P1-API-08
"""
import pytest


# TC-01-P1-API-01: POST /applications returns 201
def test_post_application_success(client, auth_token, test_applicant):
    response = client.post("/api/v1/applications", json={
        "applicant_id": test_applicant["id"],
        "loan_type": "personal",
        "amount_requested": 100000.0,
        "tenure_months": 24,
        "purpose": "Home renovation"
    }, headers={"Authorization": f"Bearer {auth_token}"})

    assert response.status_code == 201
    data = response.json()
    assert data["id"] is not None
    assert data["status"] == "submitted"
    assert data["loan_type"] == "personal"
    assert data["amount_requested"] == 100000.0


def test_post_application_rejects_duplicate_loan_type(client, auth_token):
    applicant_response = client.post("/api/v1/applicants", json={
        "name": "Test Officer Applicant",
        "email": "officer@test.com",
        "phone": "9876543210",
        "credit_score": 720,
        "annual_income": 600000.0,
        "employment_status": "salaried",
    }, headers={"Authorization": f"Bearer {auth_token}"})
    applicant_id = applicant_response.json()["id"]
    payload = {
        "applicant_id": applicant_id,
        "loan_type": "personal",
        "amount_requested": 100000.0,
        "tenure_months": 24,
        "purpose": "First personal loan",
    }
    headers = {"Authorization": f"Bearer {auth_token}"}

    first_response = client.post("/api/v1/applications", json=payload, headers=headers)
    assert first_response.status_code == 201

    second_response = client.post(
        "/api/v1/applications",
        json={**payload, "purpose": "Second personal loan"},
        headers=headers,
    )
    assert second_response.status_code == 400
    assert second_response.json()["detail"] == "You have already applied for this loan type."


def test_post_application_rejects_income_below_minimum(client, auth_token):
    applicant_resp = client.post("/api/v1/applicants", json={
        "name": "Low Income Applicant",
        "email": "low-income@test.com",
        "phone": "9876543210",
        "credit_score": 650,
        "annual_income": 10000.0,
        "employment_status": "salaried"
    }, headers={"Authorization": f"Bearer {auth_token}"})
    applicant_id = applicant_resp.json()["id"]

    response = client.post("/api/v1/applications", json={
        "applicant_id": applicant_id,
        "loan_type": "personal",
        "amount_requested": 50000.0,
        "tenure_months": 12,
        "purpose": "Repayment capacity check"
    }, headers={"Authorization": f"Bearer {auth_token}"})

    assert response.status_code == 400
    assert "minimum annual income" in response.json()["detail"].lower()
    assert "300000" in response.json()["detail"].replace(",", "")


# TC-01-P1-API-02: POST /applications with missing fields returns 422
def test_post_application_missing_fields(client, auth_token, test_applicant):
    response = client.post("/api/v1/applications", json={
        "applicant_id": test_applicant["id"],
        # Missing: loan_type, amount_requested, tenure_months, purpose
    }, headers={"Authorization": f"Bearer {auth_token}"})

    assert response.status_code == 422
    errors = response.json()["detail"]
    field_names = [e["loc"][-1] for e in errors]
    assert "loan_type" in field_names


# TC-01-P1-API-03: GET /applications/{id} returns full details
def test_get_application_by_id(client, auth_token, test_applicant):
    create_resp = client.post("/api/v1/applications", json={
        "applicant_id": test_applicant["id"],
        "loan_type": "home",
        "amount_requested": 2000000.0,
        "tenure_months": 120,
        "purpose": "Buy home"
    }, headers={"Authorization": f"Bearer {auth_token}"})
    app_id = create_resp.json()["id"]

    response = client.get(f"/api/v1/applications/{app_id}",
                          headers={"Authorization": f"Bearer {auth_token}"})

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == app_id
    assert "status_history" in data
    assert len(data["status_history"]) >= 1
    assert data["status_history"][0]["new_status"] == "submitted"


# TC-01-P1-API-04: GET /applications/{id} not found returns 404
def test_get_application_not_found(client, auth_token):
    response = client.get("/api/v1/applications/99999",
                          headers={"Authorization": f"Bearer {auth_token}"})
    assert response.status_code == 404
    assert "detail" in response.json()


# TC-01-P1-API-05: PATCH /status with valid transition returns 200
def test_patch_status_valid_transition(client, auth_token, test_applicant):
    create = client.post("/api/v1/applications", json={
        "applicant_id": test_applicant["id"],
        "loan_type": "auto",
        "amount_requested": 500000.0,
        "tenure_months": 48,
        "purpose": "Car"
    }, headers={"Authorization": f"Bearer {auth_token}"})
    app_id = create.json()["id"]

    response = client.patch(f"/api/v1/applications/{app_id}/status", json={
        "new_status": "under_review",
        "remarks": "Documents look good, starting review"
    }, headers={"Authorization": f"Bearer {auth_token}"})

    assert response.status_code == 200

    get_resp = client.get(f"/api/v1/applications/{app_id}",
                          headers={"Authorization": f"Bearer {auth_token}"})
    assert get_resp.json()["status"] == "under_review"


# TC-01-P1-API-06: PATCH /status without JWT returns 401
def test_patch_status_unauthorized(client):
    response = client.patch("/api/v1/applications/1/status", json={
        "new_status": "under_review",
        "remarks": "test"
    })
    assert response.status_code == 401


# TC-01-P1-API-07: GET /applications with filters returns filtered results
def test_list_applications_with_filters(client, auth_token, test_applicant):
    for i in range(2):
        client.post("/api/v1/applications", json={
            "applicant_id": test_applicant["id"],
            "loan_type": "personal",
            "amount_requested": 50000.0,
            "tenure_months": 12,
            "purpose": f"Purpose {i}"
        }, headers={"Authorization": f"Bearer {auth_token}"})

    response = client.get("/api/v1/applications?status=submitted",
                          headers={"Authorization": f"Bearer {auth_token}"})

    assert response.status_code == 200
    data = response.json()
    items = data.get("items", data if isinstance(data, list) else [])
    assert all(item["status"] == "submitted" for item in items)
    assert len(items) >= 2


# TC-01-P1-API-08: GET /dashboard/summary returns correct counts
def test_get_dashboard_summary(client, auth_token, test_applicant):
    client.post("/api/v1/applications", json={
        "applicant_id": test_applicant["id"],
        "loan_type": "personal",
        "amount_requested": 100000.0,
        "tenure_months": 12,
        "purpose": "Test"
    }, headers={"Authorization": f"Bearer {auth_token}"})

    response = client.get("/api/v1/dashboard/summary",
                          headers={"Authorization": f"Bearer {auth_token}"})

    assert response.status_code == 200
    data = response.json()
    assert "total_applications" in data
    assert data["total_applications"] >= 1
    assert "by_status" in data
    assert "by_loan_type" in data
    assert isinstance(data["by_status"], dict)
