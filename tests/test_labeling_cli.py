"""End-to-end run of scripts/labeling.py in a temporary project root (simulated annotators)."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

from tests.test_labeling import make_pool

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "labeling.py"


def run(root: Path, *args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "TRICKLENS_ROOT": str(root), "PYTHONIOENCODING": "utf-8"}
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], cwd=REPO, env=env, capture_output=True, text=True
    )


def fill(path: Path, decide) -> None:
    """Fill every row of a sheet: decide(term_id) -> (label, category, type, notes)."""
    wb = load_workbook(path)
    ws = wb["Labels"]
    for row in ws.iter_rows(min_row=2):
        label, cat, typ, notes = decide(row[0].value)
        row[3].value, row[4].value, row[5].value, row[7].value = label, cat, typ, notes
    wb.save(path)


def test_full_labeling_workflow(tmp_path):
    pool = make_pool(n=120, n_overlap=20)
    (tmp_path / "data").mkdir()
    pool.to_csv(tmp_path / "data" / "label_pool.csv", index=False)
    kw = dict(zip(pool["term_id"], pool["kw_candidate"], strict=True))
    overlap_ids = sorted(pool.loc[pool["overlap"], "term_id"])
    flip = set(overlap_ids[:3])  # annotator B disagrees on 3 overlap rows

    def truth(tid):
        if kw[tid]:
            return 1, "Post-Purchase", "PP2 · No Refund For Purchase", ""
        return 0, "Not Unfavorable", None, ""

    def annotator_b(tid):
        if tid in flip:
            lab = 1 - truth(tid)[0]
            return (1, "Legal", "LG3", "") if lab else (0, None, None, "")
        return truth(tid)

    r = run(tmp_path, "sheets", "--annotators", "A", "B", "C", "--practice", "10")
    assert r.returncode == 0, r.stderr + r.stdout
    sheets = tmp_path / "data" / "labeling" / "sheets"
    assert {p.name for p in sheets.iterdir()} == {
        "practice_TEAM.xlsx", "sheet_A.xlsx", "sheet_B.xlsx", "sheet_C.xlsx",
    }  # fmt: skip
    assert run(tmp_path, "sheets", "--annotators", "A", "B").returncode == 1  # no overwrite

    filled = tmp_path / "data" / "labeling" / "filled"
    for name in ("practice_TEAM", "sheet_A", "sheet_B", "sheet_C"):
        target = filled / f"{name}.xlsx"
        target.write_bytes((sheets / f"{name}.xlsx").read_bytes())
        fill(target, annotator_b if name == "sheet_B" else truth)

    r = run(tmp_path, "check")
    assert r.returncode == 0, r.stdout
    assert "100%" in r.stdout

    r = run(tmp_path, "freeze")
    assert r.returncode == 1 and "review" in r.stdout  # disagreements must be resolved first

    r = run(tmp_path, "review")
    assert r.returncode == 0, r.stderr + r.stdout
    agreement = json.loads((tmp_path / "data" / "labeling" / "agreement.json").read_text())
    assert agreement["n"] == 20
    assert agreement["label_agreement_pct"] == 85.0
    review_path = tmp_path / "data" / "labeling" / "review.csv"
    review = pd.read_csv(review_path, dtype=str, keep_default_na=False)
    assert set(review["id"]) == flip

    r = run(tmp_path, "freeze")
    assert r.returncode == 1 and "not resolved" in r.stdout

    for i, tid in enumerate(review["id"]):  # team adopts annotator A's labels
        lab, cat, typ, _ = truth(tid)
        review.loc[i, ["final_label", "final_category", "final_type"]] = [
            str(lab), cat, (typ or "").split(" ")[0],
        ]  # fmt: skip
    review.to_csv(review_path, index=False)

    r = run(tmp_path, "freeze")
    assert r.returncode == 0, r.stderr + r.stdout
    final = pd.read_csv(tmp_path / "data" / "labeled" / "tricklabel_v1.csv")
    assert len(final) == 120 and final["term_id"].is_unique
    assert (final["label"] == final["kw_candidate"].astype(int)).all()
    assert final.loc[final["term_id"].isin(flip), "resolved_in_review"].all()
    assert final["split"].value_counts().to_dict() == {"train": 84, "val": 18, "test": 18}
    assert final.loc[final["overlap"], "annotators"].eq("A+B").all()
    report = (tmp_path / "docs" / "labeling_report.md").read_text(encoding="utf-8")
    assert "A vs B" in report and "85.0%" in report

    assert run(tmp_path, "freeze").returncode == 1  # frozen file is never overwritten
