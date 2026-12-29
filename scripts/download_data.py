"""Download the raw datasets into data/raw/ (Phase 1).

    python scripts/download_data.py                 # ShopTC split 1 + pinned Tranco list
    python scripts/download_data.py --splits 1 2    # more ShopTC splits
    python scripts/download_data.py --force         # re-download existing files

Sources (cite both in the report):
- ShopTC-100K, MIT licence: https://huggingface.co/datasets/eltsai/ShopTC-100K
- Tranco top-1M list (Le Pochat et al., NDSS 2019): https://tranco-list.eu  (list id pinned below)
"""

from __future__ import annotations

import argparse
import shutil
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import RAW_DIR, ensure_dirs  # noqa: E402
from src.constants import TRANCO_LIST_ID  # noqa: E402

SHOPTC_URL = (
    "https://huggingface.co/datasets/eltsai/ShopTC-100K/resolve/main/sanitized_split{n}.csv"
)
TRANCO_URL = f"https://tranco-list.eu/download/{TRANCO_LIST_ID}/1000000"


def download(url: str, dest: Path, force: bool = False) -> Path:
    """Stream ``url`` to ``dest`` (via a .part file so interrupted runs never look complete)."""
    if dest.exists() and not force:
        print(f"[skip] {dest.name} already exists ({dest.stat().st_size / 1e6:.1f} MB)")
        return dest
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "tricklens-student-project"})
    print(f"[get ] {url}")
    with urllib.request.urlopen(req, timeout=60) as resp, open(tmp, "wb") as out:
        shutil.copyfileobj(resp, out, length=1 << 20)
    tmp.replace(dest)
    print(f"[done] {dest.name} ({dest.stat().st_size / 1e6:.1f} MB)")
    return dest


def main() -> int:
    parser = argparse.ArgumentParser(description="Download TrickLens raw data")
    parser.add_argument("--splits", nargs="+", type=int, default=[1], choices=[1, 2, 3, 4])
    parser.add_argument("--skip-tranco", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    ensure_dirs()
    for n in args.splits:
        download(SHOPTC_URL.format(n=n), RAW_DIR / f"sanitized_split{n}.csv", args.force)
    if not args.skip_tranco:
        download(TRANCO_URL, RAW_DIR / f"tranco_{TRANCO_LIST_ID}.csv", args.force)
    return 0


if __name__ == "__main__":
    sys.exit(main())
