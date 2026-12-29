"""Excel labeling sheet writer (works in Excel, LibreOffice and Google Sheets import).

Tab "Labels": one row per sentence; dropdowns for label / category / type; inconsistent rows
turn red. Tab "Guide": categories, the 23 type codes with short definitions, and the key rules.
"""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

from src.constants import CATEGORIES, NOT_UNFAVORABLE
from src.taxonomy import TERM_TYPES

# Short definitions (our wording) shown in the Guide tab; full rules: docs/labeling_guide.md
TYPE_HINTS = {
    "PB1": "recurring charge starts at purchase/sign-up until cancelled",
    "PB2": "free trial turns into a paid recurring plan unless cancelled",
    "PB3": "company may move you to a higher plan/charges on its own",
    "PB4": "late or failed payment adds fees or interest",
    "PB5": "extra charges for going over a usage limit",
    "PB6": "price change applied to past/committed purchases",
    "PP1": "subscription fees already paid are kept on cancellation",
    "PP2": "purchases final / no refunds",
    "PP3": "order cannot be cancelled once placed/processing",
    "PP4": "cancelling costs money (or free only before a deadline)",
    "PP5": "extra fees kept even when the item is refunded",
    "PP6": "refund as store credit / coupon / voucher, not money",
    "PP7": "no liability or compensation for late delivery",
    "PP8": "customer bears customs, duties, held/lost parcel costs",
    "PP9": "customer pays return shipping",
    "PP10": "fee or % deducted from returns",
    "TA1": "fee to recover a suspended/closed account",
    "TA2": "points/credit/balance lost after inactivity or expiry",
    "TA3": "balance/digital goods forfeited when account is closed/terminated",
    "LG1": "high fees for requesting records/legal documents",
    "LG2": "customer waives statutory rights (e.g. Civil Code 1542)",
    "LG3": "customer waives class actions / class arbitration",
    "LG4": "other legal clause with a clear financial cost to the customer",
}

RULES = [
    "Core question: does this sentence impose a cost, penalty, or loss of money / a financial "
    "right on the person accepting the terms, beyond paying the stated price? Yes = 1, No = 0.",
    "label 0 -> category 'Not Unfavorable' (may be left blank) and no type.",
    "label 1 -> one of the 4 unfavorable categories + the best-matching type.",
    "Negation or customer-friendly ('we do NOT charge restocking fees') -> 0.",
    "Plain price/shipping info -> 0 (except customer pays RETURN shipping = PP9).",
    "Conditional costs still count ('if you cancel after 24h a fee applies' -> 1, PP4).",
    "Several types -> most severe, then most specific; others in notes.",
    "Not sure after 30 seconds -> best guess + write 'unsure' in notes. Never leave blank.",
    "A row turns RED when label and category contradict each other.",
    "Full guide: docs/labeling_guide.md",
]

HEADER_FILL = PatternFill("solid", fgColor="1F3A5F")
READONLY_FILL = PatternFill("solid", fgColor="F3F4F6")
ERROR_FILL = PatternFill("solid", fgColor="FADBD8")
POSITIVE_FILL = PatternFill("solid", fgColor="FDEBD0")
THIN = Side(style="thin", color="D1D5DB")
WIDTHS = {"id": 12, "text": 90, "domain": 22, "label": 8, "category": 30, "type": 50,
          "annotator": 11, "notes": 32}  # fmt: skip


def _guide(wb: Workbook) -> tuple[str, str]:
    """Build the Guide tab; return the ranges used by the category and type dropdowns."""
    ws = wb.create_sheet("Guide")
    bold = Font(bold=True)
    ws["A1"], ws["A1"].font = "Categories", bold
    for i, c in enumerate(CATEGORIES, start=2):
        ws.cell(row=i, column=1, value=c)
    cat_range = f"Guide!$A$2:$A${1 + len(CATEGORIES)}"

    ws["C1"], ws["D1"], ws["E1"], ws["F1"] = "Type (choose in sheet)", "Category", "Means", "Sev."
    for cell in ("C1", "D1", "E1", "F1"):
        ws[cell].font = bold
    for i, t in enumerate(TERM_TYPES, start=2):
        ws.cell(row=i, column=3, value=f"{t.code} · {t.name}")
        ws.cell(row=i, column=4, value=t.category)
        ws.cell(row=i, column=5, value=TYPE_HINTS[t.code])
        ws.cell(row=i, column=6, value=t.severity)
    type_range = f"Guide!$C$2:$C${1 + len(TERM_TYPES)}"

    start = len(TERM_TYPES) + 4
    ws.cell(row=start, column=1, value="Rules").font = bold
    for j, rule in enumerate(RULES, start=start + 1):
        ws.cell(row=j, column=1, value=f"{j - start}. {rule}")
    for col, w in zip("ABCDEF", (32, 2, 62, 30, 60, 6), strict=True):
        ws.column_dimensions[col].width = w
    return cat_range, type_range


def write_xlsx(rows: pd.DataFrame, path: str | Path) -> None:
    """Write ``rows`` (SHEET_COLUMNS) to an Excel labeling workbook at ``path``."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Labels"
    cols = list(rows.columns)
    ws.append(cols)
    for c, name in enumerate(cols, start=1):
        cell = ws.cell(row=1, column=c)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(vertical="center")
        ws.column_dimensions[cell.column_letter].width = WIDTHS.get(name, 14)

    for r in rows.itertuples(index=False):
        ws.append([("" if pd.isna(v) else v) for v in r])

    n = len(rows) + 1
    col = {name: ws.cell(row=1, column=i).column_letter for i, name in enumerate(cols, start=1)}
    for i in range(2, n + 1):
        text = str(ws[f"{col['text']}{i}"].value or "")
        ws.row_dimensions[i].height = max(1, math.ceil(len(text) / 95)) * 15 + 3
        for name in cols:
            cell = ws[f"{col[name]}{i}"]
            cell.alignment = Alignment(wrap_text=name in {"text", "notes"}, vertical="top")
            cell.border = Border(bottom=THIN)
            if name in {"id", "text", "domain", "annotator"}:
                cell.fill = READONLY_FILL

    cat_range, type_range = _guide(wb)
    dv_label = DataValidation(type="list", formula1='"0,1"', allow_blank=True,
                              showErrorMessage=True, errorTitle="label",
                              error="Use 0 (not unfavorable) or 1 (unfavorable).")  # fmt: skip
    dv_cat = DataValidation(type="list", formula1=cat_range, allow_blank=True,
                            showErrorMessage=True, errorTitle="category",
                            error="Pick a category from the list.")  # fmt: skip
    dv_type = DataValidation(type="list", formula1=type_range, allow_blank=True,
                             showErrorMessage=True, errorTitle="type",
                             error="Pick a type from the list (see Guide tab).")  # fmt: skip
    for dv, name in ((dv_label, "label"), (dv_cat, "category"), (dv_type, "type")):
        ws.add_data_validation(dv)
        dv.add(f"{col[name]}2:{col[name]}{n}")

    last = ws.cell(row=1, column=len(cols)).column_letter
    lab, cat = col["label"], col["category"]
    # A blank cell equals 0 in Excel, so test for "not blank" explicitly; accept 1 or "1".
    is1 = f'OR(${lab}2=1,${lab}2="1")'
    is0 = f'AND(${lab}2<>"",OR(${lab}2=0,${lab}2="0"))'
    bad = (
        f'OR(AND({is1},${cat}2="{NOT_UNFAVORABLE}"),'
        f'AND({is0},${cat}2<>"",${cat}2<>"{NOT_UNFAVORABLE}"))'
    )
    ws.conditional_formatting.add(f"A2:{last}{n}", FormulaRule(formula=[bad], fill=ERROR_FILL))
    ws.conditional_formatting.add(
        f"{lab}2:{lab}{n}", FormulaRule(formula=[is1], fill=POSITIVE_FILL)
    )

    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:{last}{n}"
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
