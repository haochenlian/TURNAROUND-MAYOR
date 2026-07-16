"""Environment-based configuration.

Local dev needs zero setup (SQLite file). Production (Railway/Render) sets
DATABASE_URL to a PostgreSQL DSN and this just works.
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class Config:
    # --- database ---
    _db_url = os.environ.get("DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'dev.db')}")
    # Railway/Heroku style URLs use postgres:// which SQLAlchemy 2 rejects
    if _db_url.startswith("postgres://"):
        _db_url = _db_url.replace("postgres://", "postgresql://", 1)
    SQLALCHEMY_DATABASE_URI = _db_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- auth ---
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-only-change-me")
    JWT_ACCESS_TOKEN_EXPIRES = 60 * 60 * 24 * 7  # 7 days, fine for a game

    # --- AI narrative layer (server-side proxy; key never reaches browser) ---
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
