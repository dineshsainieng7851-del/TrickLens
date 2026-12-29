"""Run the OLAP queries in sql/03_olap_queries.sql and save the results.

python -m etl.olap                 # all queries -> docs/olap_results.md
python -m etl.olap --only q2_band_prevalence
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
import time

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

from etl.etl_pipeline import MissingDatabaseURL, get_engine, read_sql_blocks
from src.config import DOCS_DIR, SQL_DIR

OLAP_SQL = SQL_DIR / "03_olap_queries.sql"
RESULTS_MD = DOCS_DIR / "olap_results.md"


def olap_queries() -> dict[str, tuple[str, str]]:
    """name -> (title from the first comment line, SQL)."""
    out = {}
    for name, sql in read_sql_blocks(OLAP_SQL).items():
        if name == "head":
            continue
        first = next((ln for ln in sql.splitlines() if ln.startswith("--")), f"-- {name}")
        out[name] = (first.lstrip("- ").strip(), sql)
    return out


def run_olap_queries(engine: Engine, only: list[str] | None = None) -> dict[str, dict]:
    """Run each query; returns name -> {title, frame, ms}."""
    results = {}
    with engine.connect() as conn:
        best = conn.exec_driver_sql(
            "SELECT value FROM app_config WHERE key = 'best_model'"
        ).scalar()
        for name, (title, sql) in olap_queries().items():
            if only and name not in only:
                continue
            t0 = time.perf_counter()
            frame = pd.read_sql_query(text(sql), conn)
            results[name] = {"title": title, "frame": frame,
                             "ms": round((time.perf_counter() - t0) * 1000)}  # fmt: skip
    results["_meta"] = {"best_model": best}
    return results


def results_markdown(results: dict[str, dict], max_rows: int = 40) -> str:
    meta = results.get("_meta", {})
    lines = [
        "# OLAP results",
        "",
        f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} by `python -m etl.olap` from "
        f"`sql/03_olap_queries.sql`. Best model: **{meta.get('best_model')}**.",
        "",
        "Generated file: re-run the command after each load instead of editing it.",
        "",
    ]
    for name, r in results.items():
        if name.startswith("_"):
            continue
        df = r["frame"]
        lines += [f"## {r['title']}", "", f"`{name}` · {len(df)} rows · {r['ms']} ms", ""]
        shown = df.head(max_rows)
        lines.append(shown.to_markdown(index=False) if len(shown) else "_no rows_")
        if len(df) > max_rows:
            lines.append(f"\n_... {len(df) - max_rows} more rows_")
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run TrickLens OLAP queries")
    parser.add_argument("--env", default="DATABASE_URL")
    parser.add_argument("--only", nargs="*", help="query names, e.g. q2_band_prevalence")
    parser.add_argument("--no-save", action="store_true", help="print only")
    args = parser.parse_args(argv)
    try:
        results = run_olap_queries(get_engine(args.env), args.only)
    except MissingDatabaseURL as exc:
        print(f"[FAIL] {exc}")
        return 1
    for name, r in results.items():
        if not name.startswith("_"):
            print(f"\n=== {r['title']}  ({r['ms']} ms)")
            print(r["frame"].head(15).to_string(index=False))
    if not args.no_save:
        RESULTS_MD.write_text(results_markdown(results), encoding="utf-8")
        print(f"\nsaved -> {RESULTS_MD.relative_to(DOCS_DIR.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
