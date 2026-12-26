"""Seed the WatchVerse database (products + starter reviews).

Usage (from the backend folder):
    python -m app.seed            # create tables + seed missing catalog rows
"""
from __future__ import annotations

from sqlmodel import Session

from .database import create_db_and_tables, engine
from .services import seed_database


def main() -> None:
    create_db_and_tables()
    with Session(engine) as session:
        seed_database(session)
        total = len(session.exec(__import__("sqlmodel").select(__import__("app.models", fromlist=["Product"]).Product)).all())
    print(f"WatchVerse database ready - {total} products seeded.")


if __name__ == "__main__":
    main()
