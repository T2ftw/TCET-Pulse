"""TCET Pulse: Intelligent Campus Brain — Main Flask Application.

Run with:
    python app.py

Then visit http://127.0.0.1:5000 in your browser.
"""

import os
import secrets
from pathlib import Path
from flask import Flask, jsonify, send_from_directory

from backend.database import init_db
from backend.routes import api_bp

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "frontend"


def create_app() -> Flask:
    """Application factory: configures Flask, initializes SQLite, and registers routes."""
    app = Flask(
        __name__,
        static_folder=str(FRONTEND_DIR),
        static_url_path="",
    )
    app.config["SECRET_KEY"] = os.environ.get("TCET_SECRET_KEY") or secrets.token_hex(32)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    # Ensure database schema and seed data exist before serving requests
    init_db()

    # Register REST API blueprint (/api/*)
    app.register_blueprint(api_bp)

    # Clean page routes for all interactive modules
    @app.get("/")
    def page_dashboard():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/index.html")
    def page_dashboard_html():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/connect")
    @app.get("/pages/connect.html")
    def page_connect():
        return send_from_directory(FRONTEND_DIR / "pages", "connect.html")

    @app.get("/navigator")
    @app.get("/pages/navigator.html")
    def page_navigator():
        return send_from_directory(FRONTEND_DIR / "pages", "navigator.html")

    @app.get("/grievance")
    @app.get("/pages/grievance.html")
    def page_grievance():
        return send_from_directory(FRONTEND_DIR / "pages", "grievance.html")

    @app.get("/intelligence")
    @app.get("/pages/intelligence.html")
    def page_intelligence():
        return send_from_directory(FRONTEND_DIR / "pages", "intelligence.html")

    @app.get("/assistant")
    @app.get("/pages/assistant.html")
    def page_assistant():
        return send_from_directory(FRONTEND_DIR / "pages", "assistant.html")

    # Helpful JSON error handlers for API routes
    @app.errorhandler(404)
    def handle_404(_error):
        return jsonify({"error": "Resource not found."}), 404

    @app.errorhandler(500)
    def handle_500(_error):
        return jsonify({"error": "Internal server error."}), 500

    return app


app = create_app()


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    print(f"TCET Pulse running at http://{host}:{port}")
    app.run(host=host, port=port, debug=debug)
