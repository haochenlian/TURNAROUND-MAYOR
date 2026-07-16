"""Turnaround Mayor — API server.

Run locally:
    python app.py          # http://localhost:5001

The client dev server (Vite, :5173) proxies /api/* here.
"""
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager

from config import Config
from models import db
import auth


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    JWTManager(app)
    # Dev convenience; in production the client is served from the same origin.
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    app.register_blueprint(auth.bp)

    @app.get("/api/health")
    def health():
        return jsonify(status="ok", service="turnaround-mayor-api")

    with app.app_context():
        db.create_all()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
