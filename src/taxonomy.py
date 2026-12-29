"""Taxonomy of unfavorable financial terms (Tsai et al., WWW 2025, Table 2 / Appendix E).

Type names are copied exactly from the paper's Table 2. The paper's text says "22 types in
4 categories" but Table 2 prints 23 named rows; the 23rd ("Other Legal Unfavorable Financial
Term") is a catch-all with no example. We keep all 23 so every label has a home
(see context/decisions.md D-9).

Category names: the paper writes e.g. "Purchase and Billing Terms"; we use the short names
in src/constants.py everywhere in code, data and the warehouse. PAPER_CATEGORY_NAMES maps them.

Severity (0-3) is OUR rating, not the paper's (used for the Trick Score and OLAP Q9). It is a
proposal for the team to confirm during the labeling practice round.
"""

from __future__ import annotations

from typing import NamedTuple

from src.constants import (
    LEGAL,
    NOT_UNFAVORABLE,
    POST_PURCHASE,
    PURCHASE_BILLING,
    TERMINATION_ACCOUNT,
)

PAPER_CATEGORY_NAMES: dict[str, str] = {
    PURCHASE_BILLING: "Purchase and Billing Terms",
    POST_PURCHASE: "Post-Purchase Terms",
    TERMINATION_ACCOUNT: "Termination and Account Recovery Terms",
    LEGAL: "Legal Terms",
}


class TermType(NamedTuple):
    code: str  # short stable id used in label sheets, e.g. "PB1"
    name: str  # exact name from the paper's Table 2
    category: str
    severity: int  # our rating: 1 low, 2 medium, 3 high


TERM_TYPES: tuple[TermType, ...] = (
    # Purchase & Billing
    TermType("PB1", "Immediate Automatic Subscription", PURCHASE_BILLING, 3),
    TermType("PB2", "Automatic Subscription after Free Trial", PURCHASE_BILLING, 3),
    TermType("PB3", "Unilateral Unauthorized Account Upgrades", PURCHASE_BILLING, 3),
    TermType("PB4", "Late or Unsuccessful Payment Penalty", PURCHASE_BILLING, 2),
    TermType("PB5", "Overuse Penalty", PURCHASE_BILLING, 2),
    TermType("PB6", "Retroactive Application of Price Change", PURCHASE_BILLING, 3),
    # Post-Purchase
    TermType("PP1", "Non-Refundable Subscription Fee", POST_PURCHASE, 2),
    TermType("PP2", "No Refund For Purchase", POST_PURCHASE, 3),
    TermType("PP3", "Strict No Cancellation Policy", POST_PURCHASE, 2),
    TermType("PP4", "Cancellation Fee or Penalty", POST_PURCHASE, 2),
    TermType("PP5", "Non-Refundable Additional Fee", POST_PURCHASE, 2),
    TermType("PP6", "Non-Monetary Refund Alternatives", POST_PURCHASE, 2),
    TermType("PP7", "No Responsibility for Delivery Delays", POST_PURCHASE, 1),
    TermType("PP8", "Customers Responsible for Shipping Issues", POST_PURCHASE, 1),
    TermType("PP9", "Customers Pay Return Shipping", POST_PURCHASE, 1),
    TermType("PP10", "Restocking Fee", POST_PURCHASE, 2),
    # Termination & Account Recovery
    TermType("TA1", "Account Recovery Fee", TERMINATION_ACCOUNT, 2),
    TermType(
        "TA2", "Digital Currency, Reward, Money Seizure on Inactivity", TERMINATION_ACCOUNT, 2
    ),
    TermType(
        "TA3",
        "Digital Currency, Reward, Money Seizure on Termination or Account Closure",
        TERMINATION_ACCOUNT,
        2,
    ),
    # Legal
    TermType("LG1", "Exorbitant Legal Document Request Fee", LEGAL, 2),
    TermType("LG2", "Forced Waiver of Legal Protections", LEGAL, 3),
    TermType("LG3", "Forced Waiver of Class Action Rights", LEGAL, 3),
    TermType("LG4", "Other Legal Unfavorable Financial Term", LEGAL, 1),
)

TYPE_BY_CODE: dict[str, TermType] = {t.code: t for t in TERM_TYPES}
TYPE_BY_NAME: dict[str, TermType] = {t.name: t for t in TERM_TYPES}

# Category-level severity = max severity of its types; "Not Unfavorable" = 0.
CATEGORY_SEVERITY: dict[str, int] = {NOT_UNFAVORABLE: 0}
for _t in TERM_TYPES:
    CATEGORY_SEVERITY[_t.category] = max(CATEGORY_SEVERITY.get(_t.category, 0), _t.severity)


def types_in(category: str) -> list[TermType]:
    """All term types belonging to ``category``."""
    return [t for t in TERM_TYPES if t.category == category]
