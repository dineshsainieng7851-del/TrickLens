"""Project-wide paths, seed and environment loading.

Every module and notebook imports paths from here, so nothing hard-codes
``C:\\...`` or Colab ``/content/...`` paths.
"""

from __future__ import annotations

import os
import random
from pathlib import Path

SEED: int = 42

# Repo root = parent of src/. Override with TRICKLENS_ROOT (e.g. on Colab/Drive).
ROOT: Path = Path(os.environ.get("TRICKLENS_ROOT", Path(__file__).resolve().parents[1]))

DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
LABELED_DIR = DATA_DIR / "labeled"
MODELS_DIR = ROOT / "models"
SQL_DIR = ROOT / "sql"
ETL_DIR = ROOT / "etl"
FIGURES_DIR = ROOT / "report" / "figures"
DOCS_DIR = ROOT / "docs"


def load_env(path: Path | None = None) -> bool:
    """Load variables from ``.env`` (repo root by default) without overriding real env vars.

    Returns True if a .env file was found and loaded.
    """
    try:
        from dotenv import load_dotenv
    except ImportError:  # python-dotenv not installed: rely on real env vars only
        return False
    env_path = path or ROOT / ".env"
    return bool(load_dotenv(env_path, override=False)) if env_path.exists() else False


def set_seed(seed: int = SEED) -> None:
    """Seed Python, NumPy and (if installed) PyTorch for reproducible runs."""
    random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)
    try:
        import numpy as np

        np.random.seed(seed)
    except ImportError:
        pass
    try:
        import torch

        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except ImportError:
        pass


def ensure_dirs() -> None:
    """Create the data/model/figure folders if missing (e.g. on a fresh Colab clone)."""
    for d in (RAW_DIR, PROCESSED_DIR, LABELED_DIR, MODELS_DIR, FIGURES_DIR):
        d.mkdir(parents=True, exist_ok=True)
