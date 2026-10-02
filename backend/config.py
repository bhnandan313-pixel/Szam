import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = BASE_DIR / "workspace" / "projects"

# Create workspace automatically
WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)

# Flask
DEBUG = os.getenv("DEBUG", "True").lower() == "true"

# Frontend
FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "http://localhost:5173"
)

# Allow both Vite default port and fallback port
FRONTEND_URLS = [
    FRONTEND_URL,
    "http://localhost:5174",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
]

# AI provider
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")