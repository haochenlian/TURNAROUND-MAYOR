"""Import the verified Scranton 2020-2024 backtest window into the database.

Usage:
    cd server
    ../server/venv/bin/python ../scripts/import_scranton_backtest.py

The importer calls the same validation function used by the REST API. Running
it more than once is safe: an existing window with the same name and years is
reported instead of duplicated.
"""

import json
import os
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(ROOT, "server")
DATASET = os.path.join(SERVER, "data", "scranton_2020_2024.json")
if SERVER not in sys.path:
    sys.path.insert(0, SERVER)

from app import create_app  # noqa: E402
from backtests import validate_window_payload  # noqa: E402
from models import BacktestWindow, db  # noqa: E402


def load_payload(path=DATASET):
    with open(path, encoding="utf-8") as source:
        document = json.load(source)
    return document["payload"]


def import_window(app=None, path=DATASET):
    application = app or create_app()
    with application.app_context():
        db.create_all()
        payload = load_payload(path)
        cleaned, error = validate_window_payload(payload)
        if error:
            raise ValueError(f"Scranton dataset is invalid: {error}")

        existing = BacktestWindow.query.filter_by(
            name=cleaned["name"],
            city=cleaned["city"],
            start_year=cleaned["start_year"],
            end_year=cleaned["end_year"],
        ).first()
        if existing:
            return {
                "id": existing.id,
                "city": existing.city,
                "startYear": existing.start_year,
                "endYear": existing.end_year,
            }, False

        window = BacktestWindow(**cleaned)
        db.session.add(window)
        db.session.commit()
        return {
            "id": window.id,
            "city": window.city,
            "startYear": window.start_year,
            "endYear": window.end_year,
        }, True


if __name__ == "__main__":
    imported, created = import_window()
    verb = "Created" if created else "Already present"
    print(
        f"{verb}: backtest_windows id={imported['id']}, "
        f"{imported['city']}, {imported['startYear']}-{imported['endYear']}"
    )
