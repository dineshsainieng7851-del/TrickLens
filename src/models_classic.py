"""Classic baselines (project.md §23.4).

Phase 3 adds only the keyword rule baseline, so the warehouse holds real model facts before
the labels exist. TF-IDF + NB/LR/SVM (``build_tfidf``, ``train_classic_models``, ...) follow
in Phase 4.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.constants import (
    LEGAL,
    NOT_UNFAVORABLE,
    POST_PURCHASE,
    PURCHASE_BILLING,
    TERMINATION_ACCOUNT,
)
from src.keywords import KEYWORDS, match_keywords

# Keyword label -> (category, type code or None), in PRIORITY order: when a sentence matches
# several keywords, the first entry here decides. Specific phrases come before generic words
# ("restocking" before "fee", "class action" before "waive"). None = category only.
RULE_CATEGORY: tuple[tuple[str, str, str | None], ...] = (
    ("class action", LEGAL, "LG3"),
    ("civil code 1542", LEGAL, "LG2"),
    ("arbitration", LEGAL, "LG2"),
    ("waive", LEGAL, "LG2"),
    ("liquidated damages", LEGAL, "LG4"),
    ("free trial", PURCHASE_BILLING, "PB2"),
    ("auto-renew", PURCHASE_BILLING, "PB1"),
    ("late payment", PURCHASE_BILLING, "PB4"),
    ("restocking", POST_PURCHASE, "PP10"),
    ("return shipping", POST_PURCHASE, "PP9"),
    ("store credit", POST_PURCHASE, "PP6"),
    ("cancellation fee", POST_PURCHASE, "PP4"),
    ("termination fee", POST_PURCHASE, "PP4"),
    ("non-cancellable", POST_PURCHASE, "PP3"),
    ("all sales are final", POST_PURCHASE, "PP2"),
    ("final sale", POST_PURCHASE, "PP2"),
    ("no refund", POST_PURCHASE, "PP2"),
    ("non-refundable", POST_PURCHASE, None),
    ("reactivation", TERMINATION_ACCOUNT, "TA1"),
    ("inactive", TERMINATION_ACCOUNT, "TA2"),
    ("forfeit", TERMINATION_ACCOUNT, None),
    ("gift card / coupon", TERMINATION_ACCOUNT, None),
    ("expire", TERMINATION_ACCOUNT, None),
    ("jurisdiction", LEGAL, "LG4"),
    ("refund", POST_PURCHASE, None),
    ("cancel", POST_PURCHASE, None),
    ("chargeback", PURCHASE_BILLING, None),
    ("price change", PURCHASE_BILLING, None),
    ("recurring", PURCHASE_BILLING, None),
    ("subscription", PURCHASE_BILLING, None),
    ("penalty", PURCHASE_BILLING, None),
    ("administrative fee", PURCHASE_BILLING, None),
    ("handling charge", PURCHASE_BILLING, None),
    ("surcharge", PURCHASE_BILLING, None),
    ("customs duties", PURCHASE_BILLING, None),
    ("fee", PURCHASE_BILLING, None),
    ("increase", PURCHASE_BILLING, None),
)
_RULE_RANK = {label: i for i, (label, _, _) in enumerate(RULE_CATEGORY)}
_RULE_MAP = {label: (cat, code) for label, cat, code in RULE_CATEGORY}

assert set(_RULE_MAP) == {label for label, _ in KEYWORDS}, "every keyword needs a rule category"


def rule_baseline(texts, keywords=KEYWORDS) -> np.ndarray:
    """1 if any keyword matches the sentence, else 0 (project.md §23.4)."""
    if keywords is KEYWORDS:
        return np.fromiter((bool(match_keywords(t)) for t in texts), dtype=np.int8)
    import re

    rx = [re.compile(rf"\b(?:{p})\b", re.IGNORECASE) for _, p in keywords]
    return np.fromiter((any(r.search(t) for r in rx) for t in texts), dtype=np.int8)


def rule_category(matches: list[str]) -> tuple[str, str | None]:
    """(category, type code) for a sentence's matched keyword labels."""
    if not matches:
        return NOT_UNFAVORABLE, None
    best = min(matches, key=_RULE_RANK.__getitem__)
    return _RULE_MAP[best]


def rule_predictions(corpus: pd.DataFrame) -> pd.DataFrame:
    """Predictions file for model 'Rules' (contract: context/api_contracts.md §predictions).

    Uses the keyword matches already stored by data_prep (``kw_matches``, "|"-joined) so it is
    exactly the Phase 1 pre-filter. Rules give no probability, so confidence is left empty.
    """
    matches = corpus["kw_matches"].fillna("").map(lambda s: [m for m in s.split("|") if m])
    cats = matches.map(rule_category)
    return pd.DataFrame(
        {
            "term_id": corpus["term_id"].to_numpy(),
            "pred_label": (matches.str.len() > 0).astype("int8").to_numpy(),
            "pred_category": [c for c, _ in cats],
            "pred_type": [t for _, t in cats],
            "confidence": np.nan,
        }
    )
