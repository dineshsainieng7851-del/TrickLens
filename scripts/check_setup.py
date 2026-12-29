"""Phase 0 setup check: run this on every team member's machine and on Colab.

    python scripts/check_setup.py              # full check incl. database
    python scripts/check_setup.py --skip-db    # packages + folders only
    python scripts/check_setup.py --dl         # also check deep-learning packages / GPU

Exit code 0 = everything required passed.
"""

from __future__ import annotations

import argparse
import importlib
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config  # noqa: E402

CORE = [
    "pandas",
    "numpy",
    "pyarrow",
    "datasets",
    "sqlalchemy",
    "psycopg2",
    "dotenv",
    "sklearn",
    "lime",
    "matplotlib",
    "seaborn",
    "tqdm",
]
DL = ["torch", "transformers", "accelerate", "sentence_transformers", "bertopic"]

OK, FAIL, WARN = "[ OK ]", "[FAIL]", "[WARN]"


def check_python() -> bool:
    ok = sys.version_info >= (3, 10)
    print(f"{OK if ok else FAIL} Python {sys.version.split()[0]} (need >= 3.10)")
    return ok


def check_packages(names: list[str], required: bool = True) -> bool:
    all_ok = True
    for name in names:
        try:
            mod = importlib.import_module(name)
            print(f"{OK} {name} {getattr(mod, '__version__', '')}")
        except ImportError:
            print(f"{FAIL if required else WARN} {name} not installed")
            all_ok = False
    return all_ok or not required


def check_folders() -> bool:
    config.ensure_dirs()
    for d in (config.RAW_DIR, config.PROCESSED_DIR, config.LABELED_DIR, config.MODELS_DIR):
        print(f"{OK} folder {d.relative_to(config.ROOT)}")
    return True


def check_gpu() -> None:
    try:
        import torch
    except ImportError:
        return
    if torch.cuda.is_available():
        print(f"{OK} GPU: {torch.cuda.get_device_name(0)}")
    else:
        print(f"{WARN} no GPU (fine locally; use a Colab T4 for DistilBERT)")


def check_database(env_names: list[str]) -> bool:
    from etl.etl_pipeline import MissingDatabaseURL, check_connection, get_engine

    loaded = config.load_env()
    status = "loaded" if loaded else "not found (using real env vars)"
    print(f"{OK if loaded else WARN} .env {status}")
    all_ok = True
    for env in env_names:
        if env != "DATABASE_URL" and not os.environ.get(env):
            print(f"{WARN} {env} not set (optional)")
            continue
        try:
            info = check_connection(get_engine(env))
            print(
                f"{OK} {env}: connected to '{info['database']}' as '{info['user']}' "
                f"({info['version'].split(',')[0]})"
            )
        except MissingDatabaseURL as exc:
            print(f"{FAIL} {exc}")
            all_ok = False
        except Exception as exc:
            print(f"{FAIL} {env}: {type(exc).__name__}: {str(exc).splitlines()[0]}")
            all_ok = False
    return all_ok


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--skip-db", action="store_true", help="skip the database check")
    parser.add_argument("--dl", action="store_true", help="also check deep-learning packages")
    args = parser.parse_args()

    print(f"TrickLens setup check  (root: {config.ROOT})\n")
    results = [check_python(), check_packages(CORE), check_folders()]
    if args.dl:
        check_packages(DL, required=False)
        check_gpu()
    if not args.skip_db:
        results.append(check_database(["DATABASE_URL", "DATABASE_URL_ADMIN"]))

    ok = all(results)
    print(f"\n{'All required checks passed.' if ok else 'Some checks failed - see above.'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
