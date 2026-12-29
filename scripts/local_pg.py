"""Zero-install local PostgreSQL 16 for development (uses the pgserver package).

    python scripts/local_pg.py start     # starts the server in .pgdata/, prints DATABASE_URL
    python scripts/local_pg.py stop
    python scripts/local_pg.py run -- -m etl.etl_pipeline --load    # run a command against it

Use this until PostgreSQL 16 is installed (docs/setup_guide.md); the ETL and OLAP code is the
same for both. Data lives in .pgdata/ (gitignored). Neon is still the hosted target.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PGDATA = ROOT / ".pgdata"


def server(cleanup_mode: str | None = None):
    """``cleanup_mode=None`` keeps the server running after this process exits."""
    try:
        import pgserver
    except ImportError:
        sys.exit("pgserver is not installed: pip install -r requirements-dev.txt")
    return pgserver.get_server(PGDATA, cleanup_mode=cleanup_mode)


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "start"
    if cmd == "stop":
        if not PGDATA.exists():
            print("no local server")
            return 0
        server(cleanup_mode="stop").cleanup()  # attach, then stop it on release
        print("stopped")
        return 0
    srv = server()
    url = srv.get_uri()
    if cmd == "start":
        print(f"DATABASE_URL={url}")
        print("(put it in .env, or use: python scripts/local_pg.py run -- <python args>)")
        return 0
    if cmd == "run":
        args = argv[2:] if len(argv) > 1 and argv[1] == "--" else argv[1:]
        env = {**os.environ, "DATABASE_URL": url}
        return subprocess.run([sys.executable, *args], cwd=ROOT, env=env, check=False).returncode
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
