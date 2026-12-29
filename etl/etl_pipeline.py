"""ETL pipeline for the TrickLens warehouse (project.md §15, §23.3).

Phase 0 provides the connection layer (``get_engine``, ``check_connection``).
Schema creation and dimension/fact loaders are added in Phase 3.

Usage:
    python -m etl.etl_pipeline --check            # test DATABASE_URL
    python -m etl.etl_pipeline --check --env DATABASE_URL_ADMIN
"""

from __future__ import annotations

import argparse
import os
import sys
from urllib.parse import urlsplit

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from src.config import load_env


class MissingDatabaseURL(RuntimeError):
    """Raised when the requested database URL environment variable is not set."""


def _normalise_url(url: str) -> str:
    """Make a Postgres URL usable by SQLAlchemy + psycopg2.

    Neon/Heroku-style ``postgres://`` and bare ``postgresql://`` URLs are mapped to
    ``postgresql+psycopg2://``. Other drivers given explicitly are left unchanged.
    """
    url = url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://") :]
    return url


def redact_url(url: str) -> str:
    """Return the URL with the password hidden, safe to print or log."""
    parts = urlsplit(url)
    if parts.password:
        netloc = parts.netloc.replace(f":{parts.password}@", ":****@")
        return parts._replace(netloc=netloc).geturl()
    return url


def get_engine(url_env: str = "DATABASE_URL", echo: bool = False) -> Engine:
    """Create a SQLAlchemy engine from the URL stored in env var ``url_env``.

    Loads ``.env`` from the repo root first (real env vars win). The same code
    targets local PostgreSQL or Neon depending on the URL.
    """
    load_env()
    url = os.environ.get(url_env, "").strip()
    if not url:
        raise MissingDatabaseURL(
            f"{url_env} is not set. Copy .env.example to .env and fill it in "
            f"(or set it in Colab secrets)."
        )
    return create_engine(_normalise_url(url), echo=echo, pool_pre_ping=True, future=True)


def check_connection(engine: Engine) -> dict:
    """Run a trivial query and return server info: version, database, user."""
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT version(), current_database(), current_user")
        ).one()
    return {"version": row[0], "database": row[1], "user": row[2]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TrickLens ETL")
    parser.add_argument("--check", action="store_true", help="test the database connection")
    parser.add_argument("--env", default="DATABASE_URL", help="env var holding the DB URL")
    args = parser.parse_args(argv)

    if not args.check:
        parser.print_help()
        return 0
    try:
        engine = get_engine(args.env)
        info = check_connection(engine)
    except MissingDatabaseURL as exc:
        print(f"[FAIL] {exc}")
        return 1
    except Exception as exc:  # connection/auth/network errors
        print(f"[FAIL] could not connect: {type(exc).__name__}: {exc}")
        return 1
    print(f"[OK] connected to '{info['database']}' as '{info['user']}'")
    print(f"     {info['version'].split(',')[0]}")
    print(f"     url: {redact_url(engine.url.render_as_string(hide_password=False))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
