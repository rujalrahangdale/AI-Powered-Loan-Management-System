# POC-01 — Loan Application Management System

## Project Structure

```
poc-01-loan-app/
├── backend/                    ← FastAPI backend
│   ├── app/
│   │   ├── main.py             ← FastAPI app entry point
│   │   ├── config.py           ← Settings
│   │   ├── database.py         ← SQLAlchemy + SQLite setup
│   │   ├── models/             ← SQLAlchemy ORM models
│   │   │   ├── user.py
│   │   │   ├── applicant.py
│   │   │   ├── application.py
│   │   │   ├── document.py
│   │   │   └── status_history.py
│   │   ├── schemas/            ← Pydantic request/response schemas
│   │   ├── routers/            ← FastAPI route handlers
│   │   │   ├── auth.py
│   │   │   ├── applicants.py
│   │   │   ├── applications.py
│   │   │   └── dashboard.py
│   │   ├── services/           ← Business logic
│   │   └── utils/              ← Auth, logging, finance helpers
│   ├── tests/
│   │   ├── phase1/             ← 20 Phase 1 test cases
│   │   └── phase2/             ← 20 Phase 2 test cases
│   ├── .env                    ← Environment variables (update with your keys)
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/                   ← React + Vite frontend
│   ├── src/
│   │   ├── App.jsx
│   │   ├── pages/
│   │   │   ├── LoginPage.jsx
│   │   │   ├── RegisterPage.jsx
│   │   │   ├── ApplicationsPage.jsx
│   │   │   ├── ApplicationDetailPage.jsx
│   │   │   ├── NewApplicationPage.jsx
│   │   │   └── DashboardPage.jsx
│   │   └── services/api.js     ← Axios API client
│   └── package.json
├── rag/                        ← Phase 2 RAG pipeline
│   ├── user_manual.md          ← Knowledge source
│   ├── ingest.py               ← ChromaDB ingestion
│   ├── rag_chain.py            ← LangChain RAG chain
│   └── chatbot.py              ← Streamlit chat UI
└── setup.ps1                   ← One-time setup script
```

## Quick Start

### 1. Run setup (first time only)
```powershell
cd poc-01-loan-app
.\setup.ps1
```

### 2. Configure environment
Edit `backend/.env` and add:
- `GOOGLE_API_KEY` — from Google AI Studio
- `LANGCHAIN_API_KEY` — from LangSmith

### 3. Start Backend
```bash
cd backend
venv\Scripts\activate
venv\Scripts\python -m app.main
```
API docs: http://localhost:7000/docs

### 4. Start Frontend
```bash
cd frontend
npm run dev
```
UI: http://localhost:3000

### 5. Phase 2 — RAG Chatbot
```bash
cd rag
# First time: run ingestion
python ingest.py

# Start chatbot
streamlit run chatbot.py
```
Chatbot: http://localhost:8501

## Running Tests

### Phase 1 Tests (20 cases)
```bash
cd backend
venv\Scripts\activate
pytest tests/phase1/ -v
pytest tests/phase1/ --junitxml=results/phase1-results.xml
```

### Phase 2 Tests (20 cases)
```bash
# Ensure ingest.py has been run and GOOGLE_API_KEY is set
pytest tests/phase2/ -v
pytest tests/phase2/ -k "not OBS"   # Skip LangSmith tests if no key
```

### Phase 4 Tests (MCP + Chat Interface)
```bash
# Start API on port 8000 (Phase 4 tools call this base URL by default)
cd backend
venv\Scripts\activate
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In another terminal:
```bash
cd backend
venv\Scripts\activate
pytest tests/phase4/ -v

# Optional: skip API-dependent tests
pytest tests/phase4/ -v -k "not running_api"

# JUnit report
pytest tests/phase4/ --junitxml=results/phase4-results.xml
```

Phase 4 modules are implemented in:
- `backend/mcp_server/mcp_app.py`
- `backend/mcp_server/chat_interface.py`

Optional Streamlit UI for Phase 4:
```bash
cd backend
venv\Scripts\activate
streamlit run mcp_server/streamlit_app.py
```

Chat UI: http://localhost:8501

### Phase 5 Tests (LangGraph Multi-Agent)
```bash
cd backend
venv\Scripts\activate
pytest tests/phase5/ -v
pytest tests/phase5/ --junitxml=results/phase5-results.xml
```

Phase 5 API endpoints:
- `POST /api/v1/phase5/evaluate/{application_id}` (admin only)
- `GET /api/v1/phase5/report/{application_id}` (admin only)
- `GET /api/v1/phase5/health`

Phase 5 frontend page (admin only):
- `http://localhost:3000/phase5`

## SonarQube Analysis

### Prerequisites
- SonarQube server URL and token
- SonarScanner CLI installed and available in PATH (`sonar-scanner --version`)

### 1. Generate Backend Test & Coverage Reports
```powershell
cd backend
venv\Scripts\python -m pip install -r requirements.txt
venv\Scripts\python -m pytest tests --junitxml=test-results.xml --cov=app --cov-report=xml:coverage.xml
```

### 2. Run Sonar Analysis (project root)
```powershell
cd ..
$env:SONAR_HOST_URL="http://localhost:9000"
$env:SONAR_TOKEN="<your_token>"
.\run-sonar.ps1 -SplitScan
```

The split scan runs backend and frontend as separate Sonar projects using:
- `backend/sonar-project.properties`
- `frontend/sonar-project.properties`

This avoids monorepo scanner conflicts and provides independent dashboards for API/backend and UI/frontend quality.

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/auth/register` | Register user |
| POST | `/api/v1/auth/login` | Login and get JWT |
| POST | `/api/v1/applicants` | Create applicant |
| GET | `/api/v1/applicants` | List applicants |
| GET | `/api/v1/applicants/{id}` | Get applicant |
| POST | `/api/v1/applications` | Submit loan application |
| GET | `/api/v1/applications` | List applications (with filters) |
| GET | `/api/v1/applications/{id}` | Get application details |
| PATCH | `/api/v1/applications/{id}/status` | Update application status |
| POST | `/api/v1/applications/{id}/documents` | Upload document metadata |
| GET | `/api/v1/applications/{id}/documents` | List documents |
| GET | `/api/v1/dashboard/summary` | Dashboard summary |

## Status Transitions

```
submitted → under_review → approved → disbursed
                        ↓
                     rejected
```
