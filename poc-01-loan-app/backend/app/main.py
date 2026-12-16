import structlog
import time
from contextlib import asynccontextmanager
import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from app.database import init_db
from app.config import API_HOST, API_PORT
from app.routers import auth, applicants, applications, dashboard, rag, agent, mcp_chat, phase5
from app.utils.logging_config import configure_logging

API_V1_PREFIX = "/api/v1"
from app.utils.otel_config import setup_telemetry

configure_logging()
setup_telemetry("loan-app-api")
logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    logger.info("database_initialized", poc_id="POC-01", phase=1)
    yield
    logger.info("application_stopped")


app = FastAPI(
    title="Loan Application Management API",
    version="1.0.0",
    description="POC-01 — Loan Application Management System",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:9000",
        "http://localhost:9100",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:9000",
        "http://127.0.0.1:9100",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    start_time = time.time()
    request_id = request.headers.get("X-Request-ID", f"req_{int(time.time() * 1000)}")

    log = logger.bind(
        request_id=request_id,
        method=request.method,
        path=request.url.path,
        poc_id="POC-01",
        phase=1
    )
    log.info("request_started")

    response = await call_next(request)
    duration_ms = int((time.time() - start_time) * 1000)

    log.info("request_completed",
             status_code=response.status_code,
             duration_ms=duration_ms,
             result="success" if response.status_code < 400 else "failure")
    response.headers["X-Request-ID"] = request_id
    return response


app.include_router(auth.router, prefix=f"{API_V1_PREFIX}/auth", tags=["auth"])
app.include_router(applicants.router, prefix=f"{API_V1_PREFIX}/applicants", tags=["applicants"])
app.include_router(applications.router, prefix=f"{API_V1_PREFIX}/applications", tags=["applications"])
app.include_router(dashboard.router, prefix=f"{API_V1_PREFIX}/dashboard", tags=["dashboard"])
app.include_router(rag.router, prefix=API_V1_PREFIX, tags=["rag"])
app.include_router(agent.router, prefix=API_V1_PREFIX, tags=["agent"])
app.include_router(mcp_chat.router, prefix=API_V1_PREFIX, tags=["Phase 4 MCP Chat"])
app.include_router(phase5.router, prefix=API_V1_PREFIX, tags=["Phase 5 Multi-Agent"])


@app.get("/health")
def health():
    return {
        "status": "ok",
        "poc_id": "POC-01",
        "phases": [1, 2, 3, 4, 5],
        "routes": {
            "auth": "/api/v1/auth",
            "applicants": "/api/v1/applicants",
            "applications": "/api/v1/applications",
            "dashboard": "/api/v1/dashboard",
            "rag": "/api/v1/rag",
            "agent": "/api/v1/agent",
            "mcp_chat": "/api/v1/mcp",
            "phase5": "/api/v1/phase5",
        },
    }


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=API_HOST,
        port=API_PORT,
        reload=True,
        reload_excludes=["venv", ".venv", "__pycache__", ".pytest_cache", "*.db", "*.pyc"],
    )
