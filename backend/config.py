import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent

# Load .env from the backend folder first, then the repo root
# (so the server works no matter which directory it is started from).
load_dotenv(BASE_DIR / ".env")
load_dotenv(REPO_ROOT / ".env")

WORKSPACE_DIR = BASE_DIR / "workspace" / "projects"
DB_PATH = BASE_DIR / "workspace" / "szam.db"

# Create workspace automatically
WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# Flask
DEBUG = os.getenv("DEBUG", "True").lower() == "true"
PORT = int(os.getenv("PORT", "5000"))

# Frontend
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

# Allow both Vite default port and fallback port
FRONTEND_URLS = list(dict.fromkeys([
    FRONTEND_URL,
    "http://localhost:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
]))

# AI provider (auto-detected in services.llm_service)
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "")

# Preview builds: run a real `npm install && npm run build` for generated
# apps when Node/npm is available; otherwise fall back to the lightweight
# single-file preview.html. Tune with SZAM_BUILD_TIMEOUT (seconds, 30-900).
BUILD_TIMEOUT = max(30, min(900, int(os.getenv("SZAM_BUILD_TIMEOUT", "300"))))
NODE_AVAILABLE_HINT = os.getenv("SZAM_DISABLE_NPM_BUILD", "false").lower() != "true"
