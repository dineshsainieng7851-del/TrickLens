"""Phase 2 labeling workflow, one command per step (see docs/labeling_instructions.md).

    python scripts/labeling.py sheets --annotators PT DS AB      # 1. make the sheets
    python scripts/labeling.py check                             # 2. validate filled sheets
    python scripts/labeling.py review                            # 3. kappa + review file
    python scripts/labeling.py freeze                            # 4. tricklabel_v1.csv

Folders (all under data/labeling/, committed so the annotation is reproducible):
    sheets/   blank sheets to hand out        filled/   completed sheets go here
    assignment.csv   who labels what          review.csv   rows to discuss + resolve
    agreement.json   kappa results
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import labeling as lb  # noqa: E402
from src.config import DATA_DIR, DOCS_DIR, LABELED_DIR, SEED  # noqa: E402

LABELING_DIR = DATA_DIR / "labeling"
SHEETS_DIR = LABELING_DIR / "sheets"
FILLED_DIR = LABELING_DIR / "filled"
ASSIGNMENT = LABELING_DIR / "assignment.csv"
REVIEW = LABELING_DIR / "review.csv"
AGREEMENT = LABELING_DIR / "agreement.json"
POOL = DATA_DIR / "label_pool.csv"
FROZEN = LABELED_DIR / "tricklabel_v1.csv"
REPORT = DOCS_DIR / "labeling_report.md"


def load_pool() -> pd.DataFrame:
    return pd.read_csv(POOL, dtype={"term_id": str}, encoding="utf-8")


def load_assignment() -> pd.DataFrame:
    if not ASSIGNMENT.exists():
        raise SystemExit("no assignment yet - run: python scripts/labeling.py sheets ...")
    return pd.read_csv(ASSIGNMENT, dtype=str)


# ------------------------------------------------------------------ 1. sheets


def cmd_sheets(args) -> int:
    if ASSIGNMENT.exists() and not args.force:
        print(f"{ASSIGNMENT} exists - labeling may already have started. Use --force to redo.")
        return 1
    pool = load_pool()
    overlap = tuple(args.overlap) if args.overlap else None
    assignment = lb.assign_annotators(pool, args.annotators, overlap, args.practice, SEED)
    LABELING_DIR.mkdir(parents=True, exist_ok=True)
    FILLED_DIR.mkdir(parents=True, exist_ok=True)
    (FILLED_DIR / ".gitkeep").touch()
    assignment.to_csv(ASSIGNMENT, index=False)

    ext = args.format
    for who in [lb.TEAM, *args.annotators]:
        rows = lb.sheet_rows(pool, assignment, who)
        name = "practice_TEAM" if who == lb.TEAM else f"sheet_{who}"
        path = lb.export_label_sheet(rows, SHEETS_DIR / f"{name}.{ext}")
        roles = assignment[assignment["annotator"] == who]["role"].value_counts().to_dict()
        print(f"  {path.relative_to(DATA_DIR.parent)}  {len(rows):4d} rows  {roles}")
    print(f"\nassignment -> {ASSIGNMENT.relative_to(DATA_DIR.parent)}")
    return 0


# ------------------------------------------------------------------ helpers


def read_filled(strict: bool) -> tuple[pd.DataFrame, list[str]]:
    """Import every sheet in filled/. strict=False -> skip empty rows, collect errors."""
    frames, problems = [], []
    files = sorted(p for p in FILLED_DIR.glob("*") if p.suffix.lower() in {".xlsx", ".csv"})
    if not files:
        raise SystemExit(f"no filled sheets in {FILLED_DIR} - save completed sheets there")
    for path in files:
        raw = lb.read_sheet(path)
        done = raw[raw["label"].notna() | raw["category"].notna()]
        if not strict:
            print(f"  {path.name}: {len(done)}/{len(raw)} rows labeled")
            raw = done
        df = lb.normalise_labels(raw)
        errors, warnings = lb.validate_labels(df)
        problems += [f"{path.name}: {e}" for e in errors]
        for w in warnings[:5]:
            print(f"    warn: {w}")
        if len(warnings) > 5:
            print(f"    warn: ... {len(warnings) - 5} more rows with label 1 and no type")
        frames.append(df.assign(source_file=path.name))
    return pd.concat(frames, ignore_index=True), problems


def check_against_assignment(labels: pd.DataFrame, assignment: pd.DataFrame) -> list[str]:
    issues = []
    got = set(zip(labels["id"], labels["annotator"], strict=True))
    want = set(zip(assignment["term_id"], assignment["annotator"], strict=True))
    missing, extra = want - got, got - want
    for who in sorted({a for _, a in missing}):
        ids = sorted(t for t, a in missing if a == who)
        issues.append(f"{who}: {len(ids)} assigned row(s) not labeled, e.g. {', '.join(ids[:5])}")
    if extra:
        issues.append(f"{len(extra)} labeled row(s) not in the assignment (wrong annotator?)")
    return issues


def overlap_frames(labels: pd.DataFrame, assignment: pd.DataFrame):
    ov = assignment[assignment["role"] == lb.OVERLAP]
    pair = list(dict.fromkeys(ov["annotator"]))
    if len(pair) != 2:
        raise SystemExit(f"expected 2 overlap annotators, found {pair}")
    ids = set(ov["term_id"])
    a = labels[(labels["annotator"] == pair[0]) & labels["id"].isin(ids)]
    b = labels[(labels["annotator"] == pair[1]) & labels["id"].isin(ids)]
    return a, b


# ------------------------------------------------------------------ 2. check


def cmd_check(args) -> int:
    assignment = load_assignment()
    labels, problems = read_filled(strict=False)
    total = assignment.groupby("annotator").size()
    done = labels.groupby("annotator").size().reindex(total.index).fillna(0).astype(int)
    print("\nprogress:")
    for who in total.index:
        print(f"  {who:6s} {done[who]:4d}/{total[who]:4d}  ({100 * done[who] / total[who]:.0f}%)")
    if problems:
        print(f"\n{len(problems)} problem(s) to fix:")
        for p in problems[:60]:
            print("  -", p)
        return 1
    print("\nno validation errors in labeled rows.")
    return 0


# ------------------------------------------------------------------ 3. review


def cmd_review(args) -> int:
    assignment = load_assignment()
    labels, problems = read_filled(strict=True)
    problems += check_against_assignment(labels, assignment)
    if problems:
        print("fix these first (python scripts/labeling.py check):")
        for p in problems[:60]:
            print("  -", p)
        return 1
    a, b = overlap_frames(labels, assignment)
    merged = lb.merge_annotators(a, b)
    stats = lb.agreement_stats(merged)
    stats["label_kappa_interpretation"] = lb.interpret_kappa(stats["label_kappa"])
    stats["category_kappa_interpretation"] = lb.interpret_kappa(stats["category_kappa"])
    AGREEMENT.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps(stats, indent=2))

    singles_ids = set(assignment.loc[assignment["role"] == lb.SINGLE, "term_id"])
    singles = labels[labels["id"].isin(singles_ids)]
    review = lb.build_review(merged, singles, load_pool())
    if REVIEW.exists() and not args.force:
        print(f"\n{REVIEW} exists (may hold resolutions). Use --force to overwrite.")
        return 1
    review.to_csv(REVIEW, index=False, encoding="utf-8-sig")
    todo = review["final_label"].isna().sum()
    print(f"\nreview file: {REVIEW.relative_to(DATA_DIR.parent)} - {len(review)} rows, "
          f"{todo} need a final_label/final_category")  # fmt: skip
    return 0


# ------------------------------------------------------------------ 4. freeze


def cmd_freeze(args) -> int:
    if FROZEN.exists() and not args.force:
        print(f"{FROZEN} is frozen. Changes after training starts go to v2 (see labeling guide).")
        return 1
    assignment = load_assignment()
    labels, problems = read_filled(strict=True)
    problems += check_against_assignment(labels, assignment)
    if problems:
        print("fix these first:")
        for p in problems[:60]:
            print("  -", p)
        return 1
    a, b = overlap_frames(labels, assignment)
    overlap_ids = set(a["id"])
    base = pd.concat([labels[~labels["id"].isin(overlap_ids)], a], ignore_index=True)
    base = base.drop_duplicates("id")
    if REVIEW.exists():
        review = pd.read_csv(REVIEW, dtype=str, keep_default_na=False, encoding="utf-8-sig")
        review = review.replace({"": None})
        if len(review):
            base = lb.apply_review(base, review)
    elif not lb.merge_annotators(a, b)[["agree_label", "agree_category"]].all().all():
        print("overlap disagreements exist - run `review` and resolve review.csv first")
        return 1

    roles = (
        assignment.groupby("term_id")
        .agg(role=("role", "first"), annotators=("annotator", lambda s: "+".join(sorted(s))))
        .reset_index()
    )
    final = lb.finalize_labels(load_pool(), base, roles, seed=SEED)
    LABELED_DIR.mkdir(parents=True, exist_ok=True)
    final.to_csv(FROZEN, index=False, encoding="utf-8")

    agreement = json.loads(AGREEMENT.read_text(encoding="utf-8")) if AGREEMENT.exists() else None
    report = lb.labeling_report(final, agreement)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(render_report(report), encoding="utf-8")
    print(json.dumps(report, indent=2, default=str))
    print(f"\nfrozen -> {FROZEN.relative_to(DATA_DIR.parent)}; report -> {REPORT.name}")
    return 0


def render_report(rep: dict) -> str:
    lines = [
        "# Labeling Report — TrickLabel v1",
        "",
        "Generated by `python scripts/labeling.py freeze`. Do not edit by hand.",
        "",
        f"- Rows: **{rep['rows']}** · unfavorable: **{rep['positives']}** "
        f"({rep['positive_rate_pct']}%) · resolved in review: {rep['resolved_in_review']}",
        "- Unfavorable rate by pool half: "
        + ", ".join(f"{k} {v}%" for k, v in rep["positive_rate_by_source_pct"].items()),
        "",
        "## Agreement on the overlap set (RQ3)",
        "",
    ]
    ag = rep.get("agreement")
    if ag:
        lines += [
            "| Set | n | Label agreement | Label κ | Category agreement | Category κ |",
            "|---|---|---|---|---|---|",
            f"| {' vs '.join(ag['annotators'])} | {ag['n']} | {ag['label_agreement_pct']}% | "
            f"{ag['label_kappa']} ({ag['label_kappa_interpretation']}) | "
            f"{ag['category_agreement_pct']}% | {ag['category_kappa']} "
            f"({ag['category_kappa_interpretation']}) |",
            "",
            f"Joint positives: {ag['joint_positives']}; type agreement on them: "
            f"{ag.get('type_agreement_pct_on_joint_positives', 'n/a')}%.",
        ]
    else:
        lines.append("_No agreement file found._")
    lines += ["", "## Categories", "", "| Category | Rows |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in rep["by_category"].items()]
    lines += ["", "## Types (label 1)", "", "| Type | Rows |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in rep["by_type"].items()]
    lines += ["", "## Splits (stratified, seed 42)", "", "| Split | Rows | Unfavorable |",
              "|---|---|---|"]  # fmt: skip
    lines += [f"| {k} | {v['count']} | {v['sum']} |" for k, v in rep["by_split"].items()]
    return "\n".join(lines) + "\n"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sheets", help="assign rows and write blank sheets")
    s.add_argument("--annotators", nargs="+", required=True, help="initials, e.g. PT DS AB")
    s.add_argument("--overlap", nargs=2, help="the two overlap annotators (default: first two)")
    s.add_argument("--practice", type=int, default=20)
    s.add_argument("--format", choices=["xlsx", "csv"], default="xlsx")
    s.add_argument("--force", action="store_true")
    sub.add_parser("check", help="validate filled sheets + show progress")
    r = sub.add_parser("review", help="kappa on overlap + write review.csv")
    r.add_argument("--force", action="store_true")
    f = sub.add_parser("freeze", help="write data/labeled/tricklabel_v1.csv + report")
    f.add_argument("--force", action="store_true")
    args = p.parse_args()
    commands = {"sheets": cmd_sheets, "check": cmd_check, "review": cmd_review,
                "freeze": cmd_freeze}  # fmt: skip
    try:
        return commands[args.cmd](args)
    except lb.LabelValidationError as exc:
        print(f"[stopped] {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
