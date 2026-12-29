"""Labeling workflow for TrickLabel (project.md §13, §23.2).

pool --assign_annotators--> who labels what (practice / overlap / single)
     --export_label_sheet--> one Excel sheet per annotator (dropdowns, hidden pool info)
filled sheets --import_labels--> validated labels
     --merge_annotators + compute_kappa--> agreement on the overlap set (RQ3)
     --build_review--> disagreements + "unsure" rows for the team to resolve
     --finalize_labels + make_splits--> data/labeled/tricklabel_v1.csv (frozen)
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score
from sklearn.model_selection import train_test_split

from src.config import SEED
from src.constants import CATEGORIES, NOT_UNFAVORABLE, SPLIT_RATIOS
from src.taxonomy import PAPER_CATEGORY_NAMES, TERM_TYPES, TYPE_BY_CODE, TYPE_BY_NAME

PRACTICE = "practice"
OVERLAP = "overlap"
SINGLE = "single"
TEAM = "TEAM"

SHEET_COLUMNS = ["id", "text", "domain", "label", "category", "type", "annotator", "notes"]
TYPE_CHOICES = [f"{t.code} · {t.name}" for t in TERM_TYPES]  # dropdown text in sheets

_CATEGORY_LOOKUP = {c.lower(): c for c in CATEGORIES}
_CATEGORY_LOOKUP.update({paper.lower(): ours for ours, paper in PAPER_CATEGORY_NAMES.items()})
_CODE_RX = re.compile(r"^\s*([A-Z]{2}\d{1,2})\b")


class LabelValidationError(ValueError):
    """Raised by ``import_labels`` with every problem found, one per line."""


# --------------------------------------------------------------------------------------
# Assignment + sheets
# --------------------------------------------------------------------------------------


def assign_annotators(
    pool: pd.DataFrame,
    annotators: list[str],
    overlap_pair: tuple[str, str] | None = None,
    n_practice: int = 20,
    seed: int = SEED,
) -> pd.DataFrame:
    """Decide who labels each pool row.

    - ``n_practice`` non-overlap rows (half keyword, half random) are labeled together (``TEAM``).
    - Rows with ``overlap=True`` go to BOTH annotators in ``overlap_pair`` (default: first two).
    - The remaining rows are dealt so every annotator ends with roughly the same total load.

    Returns one row per (term_id, annotator) with column ``role``.
    """
    if len(annotators) < 2:
        raise ValueError("need at least two annotators for the overlap set")
    if len(set(annotators)) != len(annotators):
        raise ValueError("annotator initials must be unique")
    pair = overlap_pair or (annotators[0], annotators[1])
    if not set(pair) <= set(annotators):
        raise ValueError(f"overlap pair {pair} must be among annotators {annotators}")

    rng = np.random.default_rng(seed)
    rest = pool[~pool["overlap"]]
    practice_ids: list[str] = []
    for source, k in (("keyword", n_practice // 2), ("random", n_practice - n_practice // 2)):
        ids = rest.loc[rest["pool_source"] == source, "term_id"].to_numpy()
        practice_ids += list(rng.choice(ids, size=min(k, len(ids)), replace=False))

    rows = [{"term_id": t, "annotator": TEAM, "role": PRACTICE} for t in practice_ids]
    for t in pool.loc[pool["overlap"], "term_id"]:
        rows += [{"term_id": t, "annotator": a, "role": OVERLAP} for a in pair]

    single = rest.loc[~rest["term_id"].isin(practice_ids), "term_id"].to_numpy()
    single = single[rng.permutation(len(single))]
    load = {a: (int(pool["overlap"].sum()) if a in pair else 0) for a in annotators}
    for t in single:  # greedy: next row to whoever currently has the least work
        a = min(annotators, key=lambda x: (load[x], annotators.index(x)))
        rows.append({"term_id": t, "annotator": a, "role": SINGLE})
        load[a] += 1
    return pd.DataFrame(rows)


def sheet_rows(pool: pd.DataFrame, assignment: pd.DataFrame, annotator: str) -> pd.DataFrame:
    """Rows for one annotator's sheet, in a shuffled-but-stable order, label columns empty."""
    ids = assignment.loc[assignment["annotator"] == annotator, "term_id"]
    rows = pool[pool["term_id"].isin(ids)].sort_values("term_id")
    rows = rows.sample(frac=1.0, random_state=SEED)  # overlap rows not grouped together
    return pd.DataFrame(
        {
            "id": rows["term_id"].to_numpy(),
            "text": rows["text"].to_numpy(),
            "domain": rows["domain"].to_numpy(),
            "label": "",
            "category": "",
            "type": "",
            "annotator": annotator,
            "notes": "",
        }
    )


def export_label_sheet(rows: pd.DataFrame, path: str | Path) -> Path:
    """Write a labeling sheet: ``.xlsx`` (dropdowns, guide tab) or ``.csv`` (for Google Sheets).

    The sheet never shows ``pool_source`` or keyword matches, so annotators aren't biased.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix.lower() == ".csv":
        rows[SHEET_COLUMNS].to_csv(path, index=False, encoding="utf-8-sig")
        return path
    from src.label_sheet import write_xlsx

    write_xlsx(rows[SHEET_COLUMNS], path)
    return path


# --------------------------------------------------------------------------------------
# Import + validation
# --------------------------------------------------------------------------------------


def _norm_label(v) -> int | None:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    s = str(v).strip().lower()
    if s in {"1", "1.0", "yes", "y", "true"}:
        return 1
    if s in {"0", "0.0", "no", "n", "false"}:
        return 0
    return -1  # invalid marker


def _norm_category(v) -> str | None:
    if v is None or (isinstance(v, float) and np.isnan(v)) or str(v).strip() == "":
        return None
    s = re.sub(r"\s+", " ", str(v).strip().lower()).replace(" and ", " & ")
    return _CATEGORY_LOOKUP.get(s) or _CATEGORY_LOOKUP.get(str(v).strip().lower()) or f"?{v}"


def _norm_type(v) -> str | None:
    if v is None or (isinstance(v, float) and np.isnan(v)) or str(v).strip() == "":
        return None
    s = str(v).strip()
    m = _CODE_RX.match(s.upper())
    if m and m.group(1) in TYPE_BY_CODE:
        return m.group(1)
    if s in TYPE_BY_NAME:
        return TYPE_BY_NAME[s].code
    return f"?{v}"


def normalise_labels(df: pd.DataFrame) -> pd.DataFrame:
    """Normalise raw sheet values: label -> 0/1, category -> canonical name, type -> code.

    A blank category with label 0 becomes "Not Unfavorable". Invalid values are kept with a
    leading "?" (or label -1) so ``validate_labels`` can report them.
    """
    out = df.copy()
    out["id"] = out["id"].astype(str).str.strip()
    out["label"] = pd.array(out["label"].map(_norm_label).tolist(), dtype="Int64")
    out["category"] = out["category"].map(_norm_category)
    out["type"] = out["type"].map(_norm_type)
    out["annotator"] = out["annotator"].astype(str).str.strip()
    out["notes"] = out["notes"].fillna("").astype(str).str.strip()
    blank_neg = (out["label"] == 0) & out["category"].isna()
    out.loc[blank_neg, "category"] = NOT_UNFAVORABLE
    return out


def validate_labels(df: pd.DataFrame, require_type: bool = False) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for normalised labels. Errors block import."""
    errors: list[str] = []
    warnings: list[str] = []
    dup = df["id"][df["id"].duplicated()]
    if len(dup):
        errors.append(f"duplicate ids: {', '.join(dup.unique()[:10])}")
    for r in df.itertuples(index=False):
        where = f"id {r.id}"
        if pd.isna(r.label):
            errors.append(f"{where}: label is empty")
            continue
        if r.label == -1:
            errors.append(f"{where}: label must be 0 or 1")
            continue
        if r.category is None or pd.isna(r.category):
            errors.append(f"{where}: category is empty")
            continue
        if r.category.startswith("?"):
            errors.append(f"{where}: unknown category {r.category[1:]!r}")
            continue
        if r.label == 0 and r.category != NOT_UNFAVORABLE:
            errors.append(f"{where}: label 0 needs category '{NOT_UNFAVORABLE}'")
        if r.label == 1 and r.category == NOT_UNFAVORABLE:
            errors.append(f"{where}: label 1 cannot have category '{NOT_UNFAVORABLE}'")
        if r.type is not None and not pd.isna(r.type):
            if r.type.startswith("?"):
                errors.append(f"{where}: unknown type {r.type[1:]!r}")
            elif r.label == 0:
                errors.append(f"{where}: type given but label is 0")
            elif TYPE_BY_CODE[r.type].category != r.category:
                errors.append(
                    f"{where}: type {r.type} belongs to '{TYPE_BY_CODE[r.type].category}', "
                    f"not '{r.category}'"
                )
        elif r.label == 1:
            (errors if require_type else warnings).append(f"{where}: label 1 without a type")
    return errors, warnings


def read_sheet(path: str | Path) -> pd.DataFrame:
    """Read a filled sheet (.xlsx from Excel/Google Sheets, or .csv)."""
    path = Path(path)
    if path.suffix.lower() in {".xlsx", ".xlsm"}:
        df = pd.read_excel(path, sheet_name=0, dtype=str)
    else:
        df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = [c for c in SHEET_COLUMNS if c not in df.columns]
    if missing:
        raise LabelValidationError(f"{path.name}: missing columns {missing}")
    df = df[SHEET_COLUMNS].replace({"": None})
    return df[df["id"].notna()]


def import_labels(path: str | Path, require_type: bool = False) -> pd.DataFrame:
    """Read + normalise + validate one sheet. Raises ``LabelValidationError`` listing all errors."""
    df = normalise_labels(read_sheet(path))
    errors, warnings = validate_labels(df, require_type=require_type)
    if errors:
        head = f"{Path(path).name}: {len(errors)} problem(s)"
        raise LabelValidationError("\n".join([head, *errors[:50]]))
    df.attrs["warnings"] = warnings
    return df


# --------------------------------------------------------------------------------------
# Agreement
# --------------------------------------------------------------------------------------


def compute_kappa(a, b) -> float:
    """Cohen's kappa between two label sequences (1.0 if both are constant and identical)."""
    a, b = list(a), list(b)
    if len(a) != len(b) or not a:
        raise ValueError("need two non-empty sequences of equal length")
    if len(set(a) | set(b)) == 1:
        return 1.0
    return float(cohen_kappa_score(a, b))


def merge_annotators(df_a: pd.DataFrame, df_b: pd.DataFrame) -> pd.DataFrame:
    """Join two annotators' labels on ``id`` (rows both labeled) and flag disagreements."""
    a = df_a[["id", "label", "category", "type", "annotator", "notes"]]
    b = df_b[["id", "label", "category", "type", "annotator", "notes"]]
    m = a.merge(b, on="id", suffixes=("_a", "_b"))
    m["agree_label"] = m["label_a"] == m["label_b"]
    m["agree_category"] = m["category_a"] == m["category_b"]
    both_pos = (m["label_a"] == 1) & (m["label_b"] == 1)
    m["agree_type"] = np.where(both_pos, m["type_a"].fillna("") == m["type_b"].fillna(""), np.nan)
    return m


def agreement_stats(merged: pd.DataFrame) -> dict:
    """Percent agreement + Cohen's kappa for label and category (and type on joint positives)."""
    stats = {
        "n": int(len(merged)),
        "annotators": (
            [merged["annotator_a"].iloc[0], merged["annotator_b"].iloc[0]] if len(merged) else []
        ),
        "label_agreement_pct": round(100 * merged["agree_label"].mean(), 1),
        "label_kappa": round(compute_kappa(merged["label_a"], merged["label_b"]), 3),
        "category_agreement_pct": round(100 * merged["agree_category"].mean(), 1),
        "category_kappa": round(compute_kappa(merged["category_a"], merged["category_b"]), 3),
    }
    pos = merged[(merged["label_a"] == 1) & (merged["label_b"] == 1)]
    typed = pos[pos["type_a"].notna() & pos["type_b"].notna()]
    stats["joint_positives"] = int(len(pos))
    if len(typed):
        stats["type_agreement_pct_on_joint_positives"] = round(
            100 * (typed["type_a"] == typed["type_b"]).mean(), 1
        )
    return stats


def interpret_kappa(k: float) -> str:
    """Landis & Koch (1977) wording."""
    for limit, word in ((0.0, "poor"), (0.2, "slight"), (0.4, "fair"), (0.6, "moderate"),
                        (0.8, "substantial")):  # fmt: skip
        if k <= limit:
            return word
    return "almost perfect"


# --------------------------------------------------------------------------------------
# Review + freeze
# --------------------------------------------------------------------------------------

REVIEW_COLUMNS = [
    "id", "text", "reason", "label_a", "category_a", "type_a", "annotator_a", "notes_a",
    "label_b", "category_b", "type_b", "annotator_b", "notes_b",
    "final_label", "final_category", "final_type", "resolution_note",
]  # fmt: skip


def build_review(merged: pd.DataFrame, singles: pd.DataFrame, pool: pd.DataFrame) -> pd.DataFrame:
    """Rows the team must discuss: overlap disagreements + any row with "unsure" in notes.

    ``final_*`` columns are pre-filled when there is nothing to decide (agreeing overlap rows
    flagged unsure), and left empty for real disagreements.
    """
    text = pool.set_index("term_id")["text"]
    rows = []
    unsure = lambda s: "unsure" in str(s).lower()  # noqa: E731
    for r in merged.itertuples(index=False):
        reasons = []
        if not (r.agree_label and r.agree_category):
            reasons.append("disagreement")
        elif r.type_a != r.type_b and r.label_a == 1:
            reasons.append("type disagreement")
        if unsure(r.notes_a) or unsure(r.notes_b):
            reasons.append("unsure")
        if reasons:
            agreed = r.agree_label and r.agree_category
            rows.append(
                {
                    "id": r.id, "text": text.get(r.id, ""), "reason": " + ".join(reasons),
                    "label_a": r.label_a, "category_a": r.category_a, "type_a": r.type_a,
                    "annotator_a": r.annotator_a, "notes_a": r.notes_a,
                    "label_b": r.label_b, "category_b": r.category_b, "type_b": r.type_b,
                    "annotator_b": r.annotator_b, "notes_b": r.notes_b,
                    "final_label": r.label_a if agreed else None,
                    "final_category": r.category_a if agreed else None,
                    "final_type": r.type_a if agreed and r.type_a == r.type_b else None,
                    "resolution_note": "",
                }
            )  # fmt: skip
    for r in singles[singles["notes"].map(unsure)].itertuples(index=False):
        rows.append(
            {
                "id": r.id, "text": text.get(r.id, ""), "reason": "unsure",
                "label_a": r.label, "category_a": r.category, "type_a": r.type,
                "annotator_a": r.annotator, "notes_a": r.notes,
                "final_label": None, "final_category": None, "final_type": None,
                "resolution_note": "",
            }
        )  # fmt: skip
    return pd.DataFrame(rows, columns=REVIEW_COLUMNS).astype(object)


def apply_review(base: pd.DataFrame, review: pd.DataFrame) -> pd.DataFrame:
    """Overwrite ``base`` labels (id, label, category, type) with resolved review rows.

    Every review row must have a final label + category; otherwise raises.
    """
    rv = review.rename(
        columns={"final_label": "label", "final_category": "category", "final_type": "type"}
    )[["id", "label", "category", "type"]]
    rv = rv.assign(notes="", annotator="REVIEW")
    rv = normalise_labels(rv)
    unresolved = rv[rv["label"].isna() | rv["category"].isna()]["id"].tolist()
    if unresolved:
        raise LabelValidationError(
            f"{len(unresolved)} review row(s) not resolved yet: {', '.join(unresolved[:15])}"
        )
    errors, _ = validate_labels(rv)
    if errors:
        raise LabelValidationError("review file:\n" + "\n".join(errors[:50]))
    out = base.set_index("id")
    upd = rv.set_index("id")[["label", "category", "type"]]
    out.loc[upd.index, ["label", "category", "type"]] = upd
    out.loc[upd.index, "resolved_in_review"] = True
    return out.reset_index()


def make_splits(df: pd.DataFrame, seed: int = SEED, min_per_class: int = 10) -> pd.Series:
    """Stratified 70/15/15 split. Stratify on category; fall back to label if a category is
    too small to split (fewer than ``min_per_class`` rows)."""
    strat = df["category"]
    if strat.value_counts().min() < min_per_class:
        strat = df["label"]
    test_size = SPLIT_RATIOS["test"]
    val_size = SPLIT_RATIOS["val"] / (1 - test_size)
    idx = np.arange(len(df))
    trval, test = train_test_split(idx, test_size=test_size, stratify=strat, random_state=seed)
    train, val = train_test_split(
        trval, test_size=val_size, stratify=strat.iloc[trval], random_state=seed
    )
    split = pd.Series("train", index=df.index)
    split.iloc[val] = "val"
    split.iloc[test] = "test"
    return split


def finalize_labels(
    pool: pd.DataFrame,
    labels: pd.DataFrame,
    roles: pd.DataFrame,
    seed: int = SEED,
) -> pd.DataFrame:
    """Combine pool metadata + one final label per term + split -> TrickLabel v1 frame.

    ``labels``: one row per id (overlap rows already merged/resolved). ``roles``: term_id ->
    role/annotators. Raises if any pool row has no label.
    """
    missing = sorted(set(pool["term_id"]) - set(labels["id"]))
    if missing:
        raise LabelValidationError(
            f"{len(missing)} pool row(s) have no label yet: {', '.join(missing[:15])}"
        )
    lab = labels.rename(columns={"id": "term_id", "type": "term_type"})
    keep = ["term_id", "label", "category", "term_type", "resolved_in_review"]
    lab = lab.reindex(columns=keep)
    lab["resolved_in_review"] = lab["resolved_in_review"].fillna(False).astype(bool)
    out = pool.merge(lab, on="term_id", how="inner").merge(roles, on="term_id", how="left")
    out["label"] = out["label"].astype(int)
    out["split"] = make_splits(out, seed=seed).to_numpy()
    cols = [
        "term_id", "text", "domain", "tranco_rank", "popularity_band", "word_count",
        "kw_candidate", "pool_source", "overlap", "label", "category", "term_type",
        "role", "annotators", "resolved_in_review", "split",
    ]  # fmt: skip
    return out[cols].sort_values("term_id").reset_index(drop=True)


def labeling_report(df: pd.DataFrame, agreement: dict | None = None) -> dict:
    """Counts per class/category/split/source + agreement stats (for docs/labeling_report.md)."""
    rep = {
        "rows": int(len(df)),
        "positives": int(df["label"].sum()),
        "positive_rate_pct": round(100 * df["label"].mean(), 1),
        "by_category": df["category"].value_counts().to_dict(),
        "by_type": df["term_type"].dropna().value_counts().to_dict(),
        "by_split": df.groupby("split")["label"].agg(["count", "sum"]).to_dict("index"),
        "positive_rate_by_source_pct": (df.groupby("pool_source")["label"].mean() * 100)
        .round(1)
        .to_dict(),
        "resolved_in_review": int(df["resolved_in_review"].sum()),
    }
    if agreement:
        rep["agreement"] = agreement
    return rep
