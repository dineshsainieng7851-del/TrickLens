"""Keyword list for the labeling pre-filter (Phase 1) and the rule baseline (Phase 4).

One list, used by both ``data_prep.keyword_filter`` and ``models_classic.rule_baseline``,
so the baseline is exactly "flag if the pre-filter matched".

Each entry is (label, regex). Regexes are matched case-insensitively on cleaned text with
word boundaries. Hyphens/spaces are flexible ("auto-renew" = "auto renew" = "autorenew").
Starting list = project.md §13.2; extended from the paper's taxonomy (marked "tax").
Extend during EDA and record additions in docs/labeling_guide.md.
"""

from __future__ import annotations

import re

_SEP = r"[-\s]?"  # optional hyphen or space

KEYWORDS: tuple[tuple[str, str], ...] = (
    # --- project.md §13.2 starting list ---
    ("refund", r"refund\w*"),
    ("non-refundable", rf"non{_SEP}refundable"),
    ("no refund", r"no\s+refunds?"),
    ("store credit", r"store\s+credits?"),
    ("final sale", r"final\s+sales?"),
    ("all sales are final", r"all\s+sales\s+are\s+final"),
    ("restocking", rf"re{_SEP}stocking"),
    ("return shipping", r"return\s+shipping"),
    ("auto-renew", rf"auto(?:matic(?:ally)?)?{_SEP}renew\w*"),
    ("recurring", r"recurring"),
    ("subscription", r"subscri(?:be|bed|ption|ptions)"),
    ("cancel", r"cancel\w*"),
    ("cancellation fee", r"cancell?ation\s+(?:fee|charge|penalty)s?"),
    ("termination fee", r"termination\s+(?:fee|charge)s?"),
    ("reactivation", rf"re{_SEP}activat\w*"),
    ("inactive", r"inactiv\w*|dormant"),
    ("forfeit", r"forfeit\w*"),
    ("expire", r"expir\w*"),
    ("fee", r"fees?"),
    ("surcharge", r"surcharges?"),
    ("handling charge", r"handling\s+(?:charge|fee)s?"),
    ("price change", r"price\s+(?:change|increase)s?"),
    ("increase", r"increas\w*"),
    ("arbitration", r"arbitrat\w*"),
    ("class action", rf"class{_SEP}action"),
    ("waive", r"waive\w*|waiver"),
    ("jurisdiction", r"jurisdiction\w*"),
    ("chargeback", rf"charge{_SEP}backs?"),
    ("liquidated damages", r"liquidated\s+damages"),
    ("administrative fee", r"administrat\w*\s+(?:fee|charge)s?"),
    # --- added from the paper's taxonomy (tax) ---
    ("free trial", rf"free{_SEP}trials?"),
    ("late payment", r"late\s+(?:payment|fee|charge)s?|interest\s+(?:at|of|charge)"),
    ("non-cancellable", rf"non{_SEP}cancell?able|cannot\s+be\s+cancell?ed"),
    ("customs duties", r"customs|import\s+(?:duties|taxes)"),
    ("gift card / coupon", rf"gift{_SEP}cards?|coupons?|vouchers?"),
    ("civil code 1542", r"1542"),
    ("penalty", r"penalt(?:y|ies)"),
)

_COMPILED: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (label, re.compile(rf"\b(?:{pattern})\b", re.IGNORECASE)) for label, pattern in KEYWORDS
)


def match_keywords(text: str) -> list[str]:
    """Return the labels of all keywords found in ``text`` (empty list if none)."""
    return [label for label, rx in _COMPILED if rx.search(text)]


def has_keyword(text: str) -> bool:
    """True if any keyword matches ``text``."""
    return any(rx.search(text) for _, rx in _COMPILED)
