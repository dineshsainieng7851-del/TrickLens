"""Run the Phase 1 data-prep pipeline and write its outputs.

    python scripts/run_data_prep.py                  # all sites in ShopTC split 1
    python scripts/run_data_prep.py --n-sites 1000   # random sample of sites

Outputs:
    data/processed/clean_sample.parquet   cleaned sentences (not committed; regenerate)
    data/processed/prep_stats.json        row counts per step (committed copy in docs/)
    data/label_pool.csv                   ~1,200 sentences to label in Phase 2 (committed)
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import DATA_DIR, DOCS_DIR, PROCESSED_DIR, RAW_DIR, SEED, ensure_dirs  # noqa: E402
from src.constants import TRANCO_LIST_DATE, TRANCO_LIST_ID  # noqa: E402
from src.data_prep import build_label_pool, describe_corpus, prepare_corpus  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="TrickLens Phase 1 data prep")
    parser.add_argument("--split", type=int, default=1)
    parser.add_argument("--n-sites", type=int, default=None)
    args = parser.parse_args()

    ensure_dirs()
    shoptc = RAW_DIR / f"sanitized_split{args.split}.csv"
    tranco = RAW_DIR / f"tranco_{TRANCO_LIST_ID}.csv"
    for p in (shoptc, tranco):
        if not p.exists():
            print(f"missing {p} - run: python scripts/download_data.py")
            return 1

    t0 = time.perf_counter()
    corpus, stats = prepare_corpus(shoptc, tranco, n_sites=args.n_sites, seed=SEED)
    corpus.to_parquet(PROCESSED_DIR / "clean_sample.parquet", index=False)

    pool = build_label_pool(corpus, seed=SEED)
    pool.to_csv(DATA_DIR / "label_pool.csv", index=False, encoding="utf-8")

    summary = {
        "source": f"ShopTC-100K sanitized_split{args.split}.csv",
        "n_sites_sampled": args.n_sites,
        "tranco_list": {"id": TRANCO_LIST_ID, "date": TRANCO_LIST_DATE},
        "seed": SEED,
        "steps": stats,
        "corpus": describe_corpus(corpus),
        "pool": {
            "rows": len(pool),
            "by_source": pool["pool_source"].value_counts().to_dict(),
            "overlap": int(pool["overlap"].sum()),
            "websites": int(pool["domain"].nunique()),
            "kw_candidate_in_random_half": int(
                pool.loc[pool["pool_source"] == "random", "kw_candidate"].sum()
            ),
        },
        "seconds": round(time.perf_counter() - t0, 1),
    }
    text = json.dumps(summary, indent=2, default=int)
    (PROCESSED_DIR / "prep_stats.json").write_text(text, encoding="utf-8")
    (DOCS_DIR / "prep_stats.json").write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
