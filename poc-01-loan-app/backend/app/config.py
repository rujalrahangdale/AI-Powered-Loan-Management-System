import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "change-this-secret-key-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./loan_app.db")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
POC_ID = os.getenv("POC_ID", "POC-01")
PHASE = int(os.getenv("PHASE", "1"))
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", os.getenv("PORT", "7000")))
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
TOP_K_RESULTS = int(os.getenv("TOP_K_RESULTS", "4"))
