"""Score the whole corpus with the keyword rule baseline -> predictions_Rules.parquet.

    python scripts/predict_rules.py

These are the first model facts in the warehouse (Phase 3). Phase 4 evaluates the same
baseline on the labeled test split.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from src.config import PROCESSED_DIR  # noqa: E402
from src.models_classic import rule_predictions  # noqa: E402


def main() -> int:
    corpus = pd.read_parquet(PROCESSED_DIR / "clean_sample.parquet")
    pred = rule_predictions(corpus)
    out = PROCESSED_DIR / "predictions_Rules.parquet"
    pred.to_parquet(out, index=False)
    print(f"{len(pred):,} predictions -> {out.relative_to(PROCESSED_DIR.parents[1])}")
    print(f"flagged {pred['pred_label'].sum():,} ({pred['pred_label'].mean():.1%})")
    print(pred.loc[pred["pred_label"] == 1, "pred_category"].value_counts().to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
