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

# Auth / SaaS
# SZAM_SECRET_KEY signs auth tokens and encrypts stored API keys.
# ALWAYS set a long random value in production (.env).
SECRET_KEY = os.getenv("SZAM_SECRET_KEY", "dev-only-change-me-in-production")
# When true, project/generation APIs require a logged-in user.
# Default false keeps the single-user local demo working with a built-in
# "local" account; the login UI works either way.
AUTH_REQUIRED = os.getenv("SZAM_REQUIRE_AUTH", "false").lower() == "true"
TOKEN_TTL_SECONDS = int(os.getenv("SZAM_TOKEN_TTL", str(7 * 24 * 3600)))
# Credits charged per successful generation (logged-in users).
GENERATION_COST = int(os.getenv("SZAM_CREDIT_COST", "10"))
DEFAULT_CREDITS = int(os.getenv("SZAM_DEFAULT_CREDITS", "100"))

# GitHub OAuth (for the Copilot device-flow connect button).
# Create an OAuth App at github.com/settings/developers and set this.
GITHUB_OAUTH_CLIENT_ID = os.getenv("GITHUB_OAUTH_CLIENT_ID", "")

# Preview builds: run a real `npm install && npm run build` for generated
# apps when Node/npm is available; otherwise fall back to the lightweight
# single-file preview.html. Tune with SZAM_BUILD_TIMEOUT (seconds, 30-900).
BUILD_TIMEOUT = max(30, min(900, int(os.getenv("SZAM_BUILD_TIMEOUT", "300"))))
NODE_AVAILABLE_HINT = os.getenv("SZAM_DISABLE_NPM_BUILD", "false").lower() != "true"
