"""Environment-based configuration.

Local dev needs zero setup (SQLite file). Production (Railway/Render) sets
DATABASE_URL to a PostgreSQL DSN and this just works.
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _load_dotenv():
    """Read server/.env if it exists. No dependency, no magic.

    Real environment variables always win, so a deployment that sets its own
    config is never overridden by a file someone forgot to delete.
    """
    path = os.path.join(BASE_DIR, ".env")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip().strip("'\""))


_load_dotenv()


class Config:
    # --- database ---
    _db_url = os.environ.get("DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'dev.db')}")
    # Railway/Heroku style URLs use postgres:// which SQLAlchemy 2 rejects
    if _db_url.startswith("postgres://"):
        _db_url = _db_url.replace("postgres://", "postgresql://", 1)
    SQLALCHEMY_DATABASE_URI = _db_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- auth ---
    JWT_SECRET_KEY = os.environ.get(
        "JWT_SECRET_KEY",
        "dev-only-change-this-secret-before-production",
    )
    JWT_ACCESS_TOKEN_EXPIRES = 60 * 60 * 24 * 7  # 7 days, fine for a game

    # --- AI narrative layer (server-side proxy; key never reaches browser) ---
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
