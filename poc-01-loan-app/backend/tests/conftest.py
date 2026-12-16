import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os
import sys

# Ensure backend is on path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.main import app
from app.database import Base, get_db

TEST_DATABASE_URL = "sqlite:///./test_loan.db"


@pytest.fixture(scope="function")
def db_engine():
    engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(scope="function")
def db_session(db_engine):
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def client(db_engine):
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def auth_token(client):
    client.post("/api/v1/auth/register", json={
        "name": "Test Officer",
        "email": "officer@test.com",
        "password": "Test@1234"
    })
    response = client.post("/api/v1/auth/login", json={
        "email": "officer@test.com",
        "password": "Test@1234"
    })
    return response.json()["access_token"]


@pytest.fixture
def test_applicant(client, auth_token):
    response = client.post("/api/v1/applicants", json={
        "name": "Test Applicant",
        "email": "applicant@test.com",
        "phone": "9876543210",
        "credit_score": 720,
        "annual_income": 600000.0,
        "employment_status": "salaried"
    }, headers={"Authorization": f"Bearer {auth_token}"})
    return response.json()


@pytest.fixture
def test_user(db_session):
    from app.models.user import User
    from app.utils.auth import hash_password
    user = User(name="Test User", email="test@test.com",
                hashed_password=hash_password("Test@1234"))
    db_session.add(user)
    db_session.commit()
    return user
