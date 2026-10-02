from flask import Flask
from flask_cors import CORS

from config import DEBUG, FRONTEND_URLS

from routes.project_routes import project_bp
from routes.agent_routes import agent_bp
from routes.preview_routes import preview_bp


def create_app():
    app = Flask(__name__)

    # Allow React frontend to communicate with Flask
    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": FRONTEND_URLS
            }
        }
    )

    # Register routes
    app.register_blueprint(project_bp, url_prefix="/api")
    app.register_blueprint(agent_bp, url_prefix="/api")
    app.register_blueprint(preview_bp, url_prefix="/api")

    @app.get("/")
    def home():
        return {
            "status": "online",
            "message": "AI Website Builder Backend is running"
        }

    @app.get("/api/health")
    def health():
        return {
            "status": "ok"
        }

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=DEBUG
    )