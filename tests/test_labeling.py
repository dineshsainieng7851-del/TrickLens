import numpy as np
import pandas as pd
import pytest

from src import labeling as lb
from src.constants import NOT_UNFAVORABLE


def make_pool(n=200, n_overlap=40, seed=0):
    rng = np.random.default_rng(seed)
    src = np.array(["keyword"] * (n // 2) + ["random"] * (n - n // 2))
    overlap = np.zeros(n, dtype=bool)
    overlap[rng.choice(n // 2, n_overlap // 2, replace=False)] = True
    overlap[n // 2 + rng.choice(n - n // 2, n_overlap - n_overlap // 2, replace=False)] = True
    return pd.DataFrame(
        {
            "term_id": [f"T_{i:07d}" for i in range(1, n + 1)],
            "text": [f"Sentence number {i} about refunds and fees." for i in range(n)],
            "domain": [f"site{i % 17}.com" for i in range(n)],
            "tranco_rank": pd.array([None] * n, dtype="Int64"),
            "popularity_band": "Not ranked",
            "word_count": 7,
            "kw_candidate": src == "keyword",
            "kw_matches": "",
            "pool_source": src,
            "overlap": overlap,
        }
    )


def sheet(ids, labels, cats, types=None, annotator="A", notes=None):
    n = len(ids)
    return pd.DataFrame(
        {
            "id": ids, "text": "x", "domain": "d", "label": labels, "category": cats,
            "type": types or [None] * n, "annotator": annotator, "notes": notes or [""] * n,
        }
    )  # fmt: skip


# ---------------- assignment ----------------


def test_assign_annotators_roles_and_balance():
    pool = make_pool()
    asg = lb.assign_annotators(pool, ["A", "B", "C"], n_practice=20)
    assert (asg["role"] == lb.PRACTICE).sum() == 20
    ov = asg[asg["role"] == lb.OVERLAP]
    assert set(ov["annotator"]) == {"A", "B"}
    assert ov.groupby("term_id").size().eq(2).all()
    assert ov["term_id"].nunique() == pool["overlap"].sum()
    # every pool row covered exactly once outside the overlap set
    non_ov = asg[asg["role"] != lb.OVERLAP]
    assert set(non_ov["term_id"]) | set(ov["term_id"]) == set(pool["term_id"])
    assert non_ov["term_id"].is_unique
    load = asg[asg["annotator"] != lb.TEAM].groupby("annotator").size()
    assert load.max() - load.min() <= 1
    practice = pool[pool["term_id"].isin(asg.loc[asg["role"] == lb.PRACTICE, "term_id"])]
    assert not practice["overlap"].any()
    assert practice["pool_source"].value_counts().to_dict() == {"keyword": 10, "random": 10}


def test_assign_annotators_rejects_bad_input():
    pool = make_pool()
    with pytest.raises(ValueError):
        lb.assign_annotators(pool, ["A"])
    with pytest.raises(ValueError):
        lb.assign_annotators(pool, ["A", "A"])
    with pytest.raises(ValueError):
        lb.assign_annotators(pool, ["A", "B"], overlap_pair=("A", "Z"))


def test_sheet_rows_hide_pool_info_and_are_blank():
    pool = make_pool()
    asg = lb.assign_annotators(pool, ["A", "B"])
    rows = lb.sheet_rows(pool, asg, "A")
    assert list(rows.columns) == lb.SHEET_COLUMNS
    assert "pool_source" not in rows.columns and "kw_matches" not in rows.columns
    assert (rows["label"] == "").all()
    assert len(rows) == (asg["annotator"] == "A").sum()


# ---------------- normalise + validate ----------------


def test_normalise_accepts_dropdown_text_codes_and_paper_names():
    df = lb.normalise_labels(
        sheet(
            ["1", "2", "3", "4"],
            ["1", 1.0, "0", "yes"],
            ["Post-Purchase", "legal terms", None, "Purchase and Billing"],
            ["PP2 · No Refund For Purchase", "lg3", None, "Immediate Automatic Subscription"],
        )
    )
    assert df["label"].tolist() == [1, 1, 0, 1]
    assert df["category"].tolist() == ["Post-Purchase", "Legal", NOT_UNFAVORABLE,
                                       "Purchase & Billing"]  # fmt: skip
    assert df["type"].tolist() == ["PP2", "LG3", None, "PB1"]


def test_validate_catches_every_problem():
    df = lb.normalise_labels(
        sheet(
            ["a", "b", "c", "d", "e", "f", "f"],
            ["1", "0", "2", None, "1", "1", "0"],
            [NOT_UNFAVORABLE, "Legal", "Legal", "Legal", "Legal", "Gibberish", None],
            [None, None, None, None, "PP2", None, None],
        )
    )
    errors, _ = lb.validate_labels(df)
    text = "\n".join(errors)
    assert "duplicate ids: f" in text
    assert "id a: label 1 cannot have category" in text
    assert "id b: label 0 needs category" in text
    assert "id c: label must be 0 or 1" in text
    assert "id d: label is empty" in text
    assert "id e: type PP2 belongs to 'Post-Purchase'" in text
    assert "unknown category 'Gibberish'" in text


def test_validate_missing_type_is_warning_unless_required():
    df = lb.normalise_labels(sheet(["a"], ["1"], ["Legal"]))
    errors, warnings = lb.validate_labels(df)
    assert not errors and warnings
    errors, _ = lb.validate_labels(df, require_type=True)
    assert errors


# ---------------- agreement ----------------


def test_compute_kappa_known_values():
    assert lb.compute_kappa([1, 0, 1, 0], [1, 0, 1, 0]) == pytest.approx(1.0)
    assert lb.compute_kappa([0, 0, 0], [0, 0, 0]) == 1.0
    # 2x2 table [[20,5],[10,15]]: po=.70, pe=.50 -> kappa .40
    a = [1] * 25 + [0] * 25
    b = [1] * 20 + [0] * 5 + [1] * 10 + [0] * 15
    assert lb.compute_kappa(a, b) == pytest.approx(0.4)
    with pytest.raises(ValueError):
        lb.compute_kappa([1], [1, 0])


def test_merge_and_agreement_stats():
    ids = ["1", "2", "3", "4"]
    a = lb.normalise_labels(sheet(ids, ["1", "1", "0", "0"],
                                  ["Legal", "Post-Purchase", None, None],
                                  ["LG3", "PP2", None, None], "A"))  # fmt: skip
    b = lb.normalise_labels(sheet(ids, ["1", "0", "0", "1"],
                                  ["Legal", None, None, "Legal"],
                                  ["LG2", None, None, None], "B"))  # fmt: skip
    m = lb.merge_annotators(a, b)
    s = lb.agreement_stats(m)
    assert s["n"] == 4 and s["annotators"] == ["A", "B"]
    assert s["label_agreement_pct"] == 50.0
    assert s["joint_positives"] == 1
    assert s["type_agreement_pct_on_joint_positives"] == 0.0
    assert lb.interpret_kappa(0.85) == "almost perfect"
    assert lb.interpret_kappa(0.5) == "moderate"


# ---------------- review / freeze ----------------


def test_build_and_apply_review():
    pool = make_pool(10, 4)
    ids = pool["term_id"].tolist()[:3]
    a = lb.normalise_labels(sheet(ids, ["1", "0", "1"], ["Legal", None, "Legal"],
                                  ["LG3", None, "LG3"], "A", ["", "", "unsure"]))  # fmt: skip
    b = lb.normalise_labels(sheet(ids, ["1", "1", "1"], ["Legal", "Post-Purchase", "Legal"],
                                  ["LG3", "PP2", "LG3"], "B"))  # fmt: skip
    single = lb.normalise_labels(sheet([pool["term_id"].iloc[5]], ["0"], [None], None, "C",
                                       ["UNSURE about this"]))  # fmt: skip
    review = lb.build_review(lb.merge_annotators(a, b), single, pool)
    reasons = dict(zip(review["id"], review["reason"], strict=True))
    assert reasons[ids[1]] == "disagreement"
    assert reasons[ids[2]] == "unsure"
    assert reasons[pool["term_id"].iloc[5]] == "unsure"
    assert ids[0] not in reasons

    with pytest.raises(lb.LabelValidationError, match="not resolved"):
        lb.apply_review(a, review)

    review.loc[review["id"] == ids[1], ["final_label", "final_category", "final_type"]] = [
        "1", "Post-Purchase", "PP2",
    ]  # fmt: skip
    review.loc[review["id"] == pool["term_id"].iloc[5], ["final_label", "final_category"]] = [
        "0", NOT_UNFAVORABLE,
    ]  # fmt: skip
    base = pd.concat([a, single], ignore_index=True)
    out = lb.apply_review(base, review).set_index("id")
    assert out.loc[ids[1], "label"] == 1 and out.loc[ids[1], "type"] == "PP2"
    assert out.loc[ids[1], "resolved_in_review"]


def test_make_splits_ratios_and_stratification():
    df = pd.DataFrame(
        {
            "label": [1] * 300 + [0] * 700,
            "category": ["Legal"] * 150 + ["Post-Purchase"] * 150 + [NOT_UNFAVORABLE] * 700,
        }
    )
    s = lb.make_splits(df)
    counts = s.value_counts()
    assert counts["train"] == 700 and counts["val"] == 150 and counts["test"] == 150
    for split in ("train", "val", "test"):
        rate = df.loc[s == split, "label"].mean()
        assert abs(rate - 0.3) < 0.02
    assert s.equals(lb.make_splits(df))  # deterministic


def test_finalize_requires_every_row():
    pool = make_pool(10, 4)
    labels = lb.normalise_labels(sheet(pool["term_id"].tolist()[:9], ["0"] * 9, [None] * 9))
    roles = pd.DataFrame({"term_id": pool["term_id"], "role": "single", "annotators": "A"})
    with pytest.raises(lb.LabelValidationError, match="no label yet"):
        lb.finalize_labels(pool, labels, roles)


def test_xlsx_round_trip(tmp_path):
    pool = make_pool(30, 6)
    asg = lb.assign_annotators(pool, ["A", "B"], n_practice=4)
    rows = lb.sheet_rows(pool, asg, "A")
    path = lb.export_label_sheet(rows, tmp_path / "sheet_A.xlsx")

    from openpyxl import load_workbook

    wb = load_workbook(path)
    ws = wb["Labels"]
    assert [c.value for c in ws[1]] == lb.SHEET_COLUMNS
    assert "Guide" in wb.sheetnames
    assert len(ws.data_validations.dataValidation) == 3
    ws["D2"], ws["E2"], ws["F2"] = 1, "Post-Purchase", "PP2 · No Refund For Purchase"
    ws["D3"] = 0
    wb.save(path)

    back = lb.read_sheet(path)
    assert len(back) == len(rows)
    done = lb.normalise_labels(back.iloc[:2])
    assert done["label"].tolist() == [1, 0]
    assert done["type"].tolist() == ["PP2", None]
    assert done["category"].tolist() == ["Post-Purchase", NOT_UNFAVORABLE]
