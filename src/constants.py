"""Single source of truth for fixed names used across data, warehouse and web app.

Exact strings must match context/api_contracts.md (and web/lib/constants.ts later).
The paper's 22 term types are added in Phase 1 after verifying them against the paper.
"""

from __future__ import annotations

from typing import NamedTuple

# ---- Categories (4 unfavorable + "Not Unfavorable") ----
PURCHASE_BILLING = "Purchase & Billing"
POST_PURCHASE = "Post-Purchase"
TERMINATION_ACCOUNT = "Termination & Account Recovery"
LEGAL = "Legal"
NOT_UNFAVORABLE = "Not Unfavorable"

UNFAVORABLE_CATEGORIES: tuple[str, ...] = (
    PURCHASE_BILLING,
    POST_PURCHASE,
    TERMINATION_ACCOUNT,
    LEGAL,
)
CATEGORIES: tuple[str, ...] = UNFAVORABLE_CATEGORIES + (NOT_UNFAVORABLE,)


# ---- Popularity bands (Tranco rank) ----
class Band(NamedTuple):
    name: str
    rank_min: int | None
    rank_max: int | None


POPULARITY_BANDS: tuple[Band, ...] = (
    Band("Top 1K", 1, 1_000),
    Band("1K-10K", 1_001, 10_000),
    Band("10K-50K", 10_001, 50_000),
    Band("50K-100K", 50_001, 100_000),
    Band("Not ranked", None, None),
)
BAND_NAMES: tuple[str, ...] = tuple(b.name for b in POPULARITY_BANDS)
NOT_RANKED = "Not ranked"


# ---- Models (dim_model) ----
class ModelInfo(NamedTuple):
    name: str
    family: str  # Human / Rules / ML / DL / LLM
    params_millions: float | None


MODELS: tuple[ModelInfo, ...] = (
    ModelInfo("GroundTruth", "Human", None),
    ModelInfo("Rules", "Rules", None),
    ModelInfo("NB", "ML", None),
    ModelInfo("LR", "ML", None),
    ModelInfo("SVM", "ML", None),
    ModelInfo("DistilBERT", "DL", 66.0),
)
MODEL_NAMES: tuple[str, ...] = tuple(m.name for m in MODELS)
GROUND_TRUTH = "GroundTruth"
BEST_MODEL = "DistilBERT"  # model whose predictions drive prevalence OLAP


# ---- Tranco list (pinned for reproducibility; cite id + date in the report) ----
TRANCO_LIST_ID = "X8L4N"  # daily list created 2026-12-28 (window 2026-11-29 .. 2026-12-28)
TRANCO_LIST_DATE = "2026-12-28"

# ---- Data sources / markets ----
SOURCE_SHOPTC = "ShopTC-100K"
SOURCE_INDIA = "India"
MARKET_GLOBAL = "Global"
MARKET_INDIA = "India"


# ---- Preprocessing limits (project.md §12, Phase 1) ----
MIN_WORDS = 5
MAX_WORDS = 120


# ---- Labeling (project.md §13) ----
POOL_N_KEYWORD = 600
POOL_N_RANDOM = 600
OVERLAP_N = 200
SPLIT_RATIOS = {"train": 0.70, "val": 0.15, "test": 0.15}
