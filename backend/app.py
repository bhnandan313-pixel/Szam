import shutil

from flask import Flask
from flask_cors import CORS

from config import DEBUG, FRONTEND_URLS, PORT, AUTH_REQUIRED, GITHUB_OAUTH_CLIENT_ID
from services import project_store
from services.llm_service import get_active_provider, PROVIDER_CONFIGS
import os

from routes.project_routes import project_bp
from routes.agent_routes import agent_bp
from routes.preview_routes import preview_bp
from routes.auth_routes import auth_bp
from routes.settings_routes import settings_bp
from routes.billing_routes import billing_bp


def create_app():
    project_store.init_db()

    app = Flask(__name__)

    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": FRONTEND_URLS
            }
        }
    )

    app.register_blueprint(project_bp, url_prefix="/api")
    app.register_blueprint(agent_bp, url_prefix="/api")
    app.register_blueprint(preview_bp, url_prefix="/api")
    app.register_blueprint(auth_bp, url_prefix="/api")
    app.register_blueprint(settings_bp, url_prefix="/api")
    app.register_blueprint(billing_bp, url_prefix="/api")

    @app.get("/")
    def home():
        return {
            "status": "online",
            "message": "Szam — AI App Builder backend is running",
        }

    @app.get("/api/health")
    def health():
        provider = get_active_provider()
        config = PROVIDER_CONFIGS.get(provider, {})
        key_env = config.get("key_env")
        llm_configured = bool(os.getenv(key_env)) if key_env else provider == "ollama"
        return {
            "status": "ok",
            "llm_provider": provider,
            "llm_configured": llm_configured,
            "llm_model": os.getenv(config.get("model_env", ""), config.get("default_model", ""))
            if config.get("model_env") else config.get("default_model", ""),
            "node_available": shutil.which("npm") is not None,
            "template_engine": "always available (no key required)",
            "auth_required": AUTH_REQUIRED,
            "copilot_device_flow": bool(GITHUB_OAUTH_CLIENT_ID),
        }

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=PORT,
        debug=DEBUG
    )
