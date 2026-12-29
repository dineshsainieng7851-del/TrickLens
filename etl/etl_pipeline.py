"""ETL pipeline for the TrickLens warehouse (project.md §15, §23.3).

Extract  data/processed/clean_sample.parquet (Phase 1), data/labeled/tricklabel_v1.csv (Phase 2,
         optional), data/processed/predictions_<Model>.parquet (one file per model)
Transform validate predictions/labels, map names to dimension keys, choose the Neon demo sample
Load     dimensions first (ON CONFLICT), then facts per model via COPY -> staging -> INSERT SELECT
         (sql/02_load.sql), then refresh materialized views (sql/04_materialized_views.sql)
Audit    row counts + rejected rows with reasons -> etl/etl_log.txt

Usage:
    python -m etl.etl_pipeline --check                       # test DATABASE_URL
    python -m etl.etl_pipeline --load                        # full working sample (local Postgres)
    python -m etl.etl_pipeline --load --demo --env DATABASE_URL_ADMIN   # demo sample -> Neon
    python -m etl.etl_pipeline --load --replace              # reload models that were retrained
    python -m etl.etl_pipeline --refresh | --audit
"""

from __future__ import annotations

import argparse
import datetime as dt
import io
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine

from src.config import ETL_DIR, LABELED_DIR, PROCESSED_DIR, SEED, SQL_DIR, load_env
from src.constants import (
    BAND_NAMES,
    CATEGORIES,
    GROUND_TRUTH,
    MARKET_GLOBAL,
    MODEL_NAMES,
    MODELS,
    NOT_UNFAVORABLE,
    POPULARITY_BANDS,
)
from src.taxonomy import CATEGORY_SEVERITY, TERM_TYPES, TYPE_BY_CODE

SCHEMA_SQL = SQL_DIR / "01_schema.sql"
LOAD_SQL = SQL_DIR / "02_load.sql"
VIEWS_SQL = SQL_DIR / "04_materialized_views.sql"
LOG_PATH = ETL_DIR / "etl_log.txt"
CORPUS_PATH = PROCESSED_DIR / "clean_sample.parquet"
LABELS_PATH = LABELED_DIR / "tricklabel_v1.csv"

# Preference order when choosing app_config.best_model automatically (best first).
BEST_MODEL_PRIORITY = ("DistilBERT", "LR", "SVM", "NB", "Rules")

# Conservative domain blocklist for the PUBLIC demo sample only (open issue #18).
ADULT_DOMAIN_RX = re.compile(
    r"porn|sex|xxx|adult|nsfw|hentai|rule34|escort|cams?\b|horny|nude|fetish|erotic|milf|"
    r"onlyfans|xvideo|xhamster|redtube|brazzers|hookup|stripchat|chaturbate"
)

ALL_TABLES = (
    "fact_term_detection", "dim_term", "dim_website", "dim_popularity", "dim_category",
    "dim_model", "dim_date", "app_config", "stg_sites", "stg_terms", "stg_facts",
)  # fmt: skip
ALL_MVIEWS = ("mv_band_prevalence", "mv_category_counts", "mv_site_summary", "mv_model_quality")


class MissingDatabaseURL(RuntimeError):
    """Raised when the requested database URL environment variable is not set."""


class ETLValidationError(ValueError):
    """Input data that cannot be loaded at all (e.g. missing columns)."""


# ======================================================================================
# Connection
# ======================================================================================


def _normalise_url(url: str) -> str:
    """Make a Postgres URL usable by SQLAlchemy + psycopg2.

    Neon/Heroku-style ``postgres://`` and bare ``postgresql://`` URLs are mapped to
    ``postgresql+psycopg2://``. Other drivers given explicitly are left unchanged.
    """
    url = url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://") :]
    return url


def redact_url(url: str) -> str:
    """Return the URL with the password hidden, safe to print or log."""
    parts = urlsplit(url)
    if parts.password:
        netloc = parts.netloc.replace(f":{parts.password}@", ":****@")
        return parts._replace(netloc=netloc).geturl()
    return url


def get_engine(url_env: str = "DATABASE_URL", echo: bool = False) -> Engine:
    """Create a SQLAlchemy engine from the URL stored in env var ``url_env``.

    Loads ``.env`` from the repo root first (real env vars win). The same code
    targets local PostgreSQL or Neon depending on the URL.
    """
    load_env()
    url = os.environ.get(url_env, "").strip()
    if not url:
        raise MissingDatabaseURL(
            f"{url_env} is not set. Copy .env.example to .env and fill it in "
            f"(or set it in Colab secrets)."
        )
    return create_engine(_normalise_url(url), echo=echo, pool_pre_ping=True, future=True)


def check_connection(engine: Engine) -> dict:
    """Run a trivial query and return server info: version, database, user."""
    with engine.connect() as conn:
        row = conn.execute(text("SELECT version(), current_database(), current_user")).one()
    return {"version": row[0], "database": row[1], "user": row[2]}


# ======================================================================================
# SQL helpers
# ======================================================================================


def read_sql_blocks(path: Path) -> dict[str, str]:
    """Split a .sql file on ``-- name: <block>`` lines. Text before the first marker -> "head"."""
    blocks: dict[str, str] = {}
    name, buf = "head", []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^--\s*name:\s*(\w+)\s*$", line)
        if m:
            blocks[name] = "\n".join(buf).strip()
            name, buf = m.group(1), []
        else:
            buf.append(line)
    blocks[name] = "\n".join(buf).strip()
    return {k: v for k, v in blocks.items() if v}


def _exec_script(conn: Connection, sql: str) -> None:
    """Run a multi-statement SQL script (no bind parameters, so '%' needs no escaping)."""
    with conn.connection.driver_connection.cursor() as cur:
        cur.execute(sql)


def _copy_df(conn: Connection, df: pd.DataFrame, table: str) -> int:
    """Bulk-load ``df`` into ``table`` with COPY (columns = df columns). Returns rows copied."""
    if df.empty:
        return 0
    buf = io.StringIO()
    df.to_csv(buf, index=False, header=False)
    buf.seek(0)
    cols = ", ".join(df.columns)
    raw = conn.connection.driver_connection
    with raw.cursor() as cur:
        cur.copy_expert(f"COPY {table} ({cols}) FROM STDIN WITH (FORMAT csv)", buf)
    return len(df)


def date_id_of(day: dt.date) -> int:
    return day.year * 10_000 + day.month * 100 + day.day


# ======================================================================================
# Schema + fixed dimensions
# ======================================================================================


def create_schema(engine: Engine, sql_path: Path = SCHEMA_SQL, reset: bool = False) -> None:
    """Create tables/views (idempotent). ``reset=True`` drops everything first."""
    with engine.begin() as conn:
        if reset:
            for mv in ALL_MVIEWS:
                conn.exec_driver_sql(f"DROP MATERIALIZED VIEW IF EXISTS {mv} CASCADE")
            conn.exec_driver_sql("DROP VIEW IF EXISTS v_fact_best, v_fact_wide CASCADE")
            for t in ALL_TABLES:
                conn.exec_driver_sql(f"DROP TABLE IF EXISTS {t} CASCADE")
        _exec_script(conn, sql_path.read_text(encoding="utf-8"))


def load_dim_popularity(engine: Engine) -> int:
    rows = [
        {"band_name": b.name, "rank_min": b.rank_min, "rank_max": b.rank_max, "sort_order": i}
        for i, b in enumerate(POPULARITY_BANDS, start=1)
    ]
    sql = text(
        "INSERT INTO dim_popularity (band_name, rank_min, rank_max, sort_order) "
        "VALUES (:band_name, :rank_min, :rank_max, :sort_order) "
        "ON CONFLICT (band_name) DO UPDATE SET rank_min = EXCLUDED.rank_min, "
        "rank_max = EXCLUDED.rank_max, sort_order = EXCLUDED.sort_order"
    )
    with engine.begin() as conn:
        conn.execute(sql, rows)
    return len(rows)


def category_rows(taxonomy=TERM_TYPES) -> list[dict]:
    """5 category-level rows (term_type NULL) + one row per term type."""
    rows = [
        {"category_name": c, "term_type": None, "type_code": None,
         "severity": CATEGORY_SEVERITY[c], "is_unfavorable": c != NOT_UNFAVORABLE}
        for c in CATEGORIES
    ]  # fmt: skip
    rows += [
        {"category_name": t.category, "term_type": t.name, "type_code": t.code,
         "severity": t.severity, "is_unfavorable": True}
        for t in taxonomy
    ]  # fmt: skip
    return rows


def load_dim_category(engine: Engine, taxonomy=TERM_TYPES) -> int:
    rows = category_rows(taxonomy)
    sql = text(
        "INSERT INTO dim_category (category_name, term_type, type_code, severity, is_unfavorable) "
        "VALUES (:category_name, :term_type, :type_code, :severity, :is_unfavorable) "
        "ON CONFLICT ON CONSTRAINT uq_category_type DO UPDATE SET "
        "type_code = EXCLUDED.type_code, severity = EXCLUDED.severity, "
        "is_unfavorable = EXCLUDED.is_unfavorable"
    )
    with engine.begin() as conn:
        conn.execute(sql, rows)
    return len(rows)


def load_dim_model(engine: Engine, models=MODELS) -> int:
    rows = [
        {"model_name": m.name, "model_family": m.family, "params_millions": m.params_millions}
        for m in models
    ]
    sql = text(
        "INSERT INTO dim_model (model_name, model_family, params_millions) "
        "VALUES (:model_name, :model_family, :params_millions) "
        "ON CONFLICT (model_name) DO UPDATE SET model_family = EXCLUDED.model_family, "
        "params_millions = EXCLUDED.params_millions"
    )
    with engine.begin() as conn:
        conn.execute(sql, rows)
    return len(rows)


def load_dim_date(engine: Engine, run_date: dt.date) -> int:
    row = {
        "date_id": date_id_of(run_date), "full_date": run_date, "month": run_date.month,
        "quarter": (run_date.month - 1) // 3 + 1, "year": run_date.year,
    }  # fmt: skip
    sql = text(
        "INSERT INTO dim_date (date_id, full_date, month, quarter, year) "
        "VALUES (:date_id, :full_date, :month, :quarter, :year) ON CONFLICT (date_id) DO NOTHING"
    )
    with engine.begin() as conn:
        conn.execute(sql, row)
    return row["date_id"]


def set_best_model(engine: Engine, model_name: str) -> None:
    if model_name not in MODEL_NAMES or model_name == GROUND_TRUTH:
        raise ValueError(f"best model must be one of {MODEL_NAMES[1:]}")
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO app_config (key, value) VALUES ('best_model', :v) "
                "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value"
            ),
            {"v": model_name},
        )


def choose_best_model(available: list[str]) -> str:
    for name in BEST_MODEL_PRIORITY:
        if name in available:
            return name
    raise ValueError("no predictions available to choose a best model from")


# ======================================================================================
# Corpus dimensions (website, term)
# ======================================================================================


def _stage(conn: Connection) -> dict[str, str]:
    blocks = read_sql_blocks(LOAD_SQL)
    _exec_script(conn, blocks["staging"])
    return blocks


def site_frame(corpus: pd.DataFrame, full_coverage: set[str] | None = None) -> pd.DataFrame:
    """One row per website. ``full_coverage`` = domains whose every sentence is loaded."""
    sites = corpus.drop_duplicates("domain")[["domain", "tld", "tranco_rank"]].copy()
    sites["market"] = corpus.get("market", pd.Series(MARKET_GLOBAL, index=corpus.index))
    sites["market"] = sites["market"].fillna(MARKET_GLOBAL)
    sites["tranco_rank"] = sites["tranco_rank"].astype("Int64")
    cov = full_coverage if full_coverage is not None else set(sites["domain"])
    sites["full_coverage"] = sites["domain"].isin(cov)
    return sites[["domain", "tld", "market", "tranco_rank", "full_coverage"]]


def load_dim_website(engine: Engine, sites: pd.DataFrame) -> int:
    """Insert/refresh websites from ``site_frame`` output."""
    with engine.begin() as conn:
        blocks = _stage(conn)
        _copy_df(conn, sites, "stg_sites")
        conn.exec_driver_sql(blocks["load_dim_website"])
    return len(sites)


def term_frame(corpus: pd.DataFrame, labels: pd.DataFrame | None = None) -> pd.DataFrame:
    """Rows for dim_term; ``label_split`` filled for labeled terms."""
    terms = corpus[["term_id", "text", "word_count", "kw_candidate", "text_hash"]].copy()
    if labels is not None and len(labels):
        terms = terms.merge(labels[["term_id", "split"]], on="term_id", how="left")
        terms = terms.rename(columns={"split": "label_split"})
    else:
        terms["label_split"] = None
    terms["word_count"] = terms["word_count"].astype("Int64")
    return terms


def load_dim_term(engine: Engine, terms: pd.DataFrame, batch_size: int = 100_000) -> int:
    """Insert terms (COPY in batches). Existing terms only get their label_split updated."""
    n = 0
    for start in range(0, len(terms), batch_size):
        chunk = terms.iloc[start : start + batch_size]
        with engine.begin() as conn:
            blocks = _stage(conn)
            n += _copy_df(conn, chunk, "stg_terms")
            conn.exec_driver_sql(blocks["load_dim_term"])
    return n


# ======================================================================================
# Facts
# ======================================================================================

PRED_COLUMNS = ["term_id", "pred_label", "pred_category", "pred_type", "confidence"]


def validate_predictions(pred: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split predictions into (valid, rejected-with-reason). Never silently drops rows."""
    missing = [c for c in ("term_id", "pred_label") if c not in pred.columns]
    if missing:
        raise ETLValidationError(f"predictions missing columns {missing}")
    p = pred.copy()
    for col in ("pred_category", "pred_type", "confidence"):
        if col not in p.columns:
            p[col] = None
    p["pred_type"] = p["pred_type"].where(p["pred_type"].notna(), None)
    p["pred_category"] = p["pred_category"].where(p["pred_category"].notna(), None)

    reason = pd.Series("", index=p.index, dtype=object)

    def flag(mask, why):
        reason[mask & (reason == "")] = why

    flag(p["term_id"].isna(), "missing term_id")
    flag(p["term_id"].duplicated(keep="first"), "duplicate term_id")
    flag(~p["pred_label"].isin([0, 1]), "pred_label not 0/1")
    conf = pd.to_numeric(p["confidence"], errors="coerce")
    flag(conf.notna() & ((conf < 0) | (conf > 1)), "confidence outside [0,1]")
    flag(p["pred_category"].notna() & ~p["pred_category"].isin(CATEGORIES), "unknown category")
    unfav_cat = p["pred_category"].notna() & (p["pred_category"] != NOT_UNFAVORABLE)
    flag((p["pred_label"] == 0) & unfav_cat, "label 0 with unfavorable category")
    flag((p["pred_label"] == 1) & (p["pred_category"] == NOT_UNFAVORABLE),
         "label 1 with category Not Unfavorable")  # fmt: skip
    type_cat = p["pred_type"].map(lambda t: TYPE_BY_CODE[t].category if t in TYPE_BY_CODE else None)
    bad_type = p["pred_type"].notna() & (type_cat.isna() | (type_cat != p["pred_category"]))
    flag(bad_type, "type code unknown or not in category")

    p["confidence"] = conf
    ok = p[reason == ""].copy()
    rejected = p[reason != ""].assign(reason=reason[reason != ""])
    return ok, rejected


def labels_to_truth(labels: pd.DataFrame) -> pd.DataFrame:
    """tricklabel_v1 -> columns term_id, true_label, true_category, true_type_code."""
    return labels.rename(
        columns={"label": "true_label", "category": "true_category", "term_type": "true_type_code"}
    )[["term_id", "true_label", "true_category", "true_type_code"]]


def fact_frame(
    pred: pd.DataFrame,
    model_name: str,
    corpus: pd.DataFrame,
    labels: pd.DataFrame | None,
    date_id: int,
) -> pd.DataFrame:
    """Join validated predictions with term->site info and ground truth -> stg_facts rows."""
    f = pred.merge(corpus[["term_id", "domain", "popularity_band"]], on="term_id", how="inner")
    if labels is not None and len(labels):
        f = f.merge(labels_to_truth(labels), on="term_id", how="left")
    else:
        f[["true_label", "true_category", "true_type_code"]] = None
    out = pd.DataFrame(
        {
            "term_id": f["term_id"],
            "domain": f["domain"],
            "band_name": f["popularity_band"],
            "model_name": model_name,
            "date_id": date_id,
            "true_label": pd.array(f["true_label"], dtype="Int64"),
            "true_category": f["true_category"],
            "true_type_code": f["true_type_code"],
            "pred_label": pd.array(f["pred_label"], dtype="Int64"),
            "pred_category": f["pred_category"],
            "pred_type_code": f["pred_type"],
            "confidence": f["confidence"].round(4),
        }
    )
    return out


def load_facts(
    engine: Engine,
    pred: pd.DataFrame,
    model_name: str,
    corpus: pd.DataFrame,
    labels: pd.DataFrame | None = None,
    run_date: dt.date | None = None,
    replace: bool = False,
    batch_size: int = 100_000,
) -> dict:
    """Validate + load one model's predictions as facts. Returns counts for the audit log.

    Incremental by default: (term_id, model) pairs already in the warehouse are skipped.
    ``replace=True`` deletes the model's existing facts first (after retraining).
    """
    if model_name not in MODEL_NAMES:
        raise ETLValidationError(f"unknown model {model_name!r}; add it to src/constants.MODELS")
    run_date = run_date or dt.date.today()
    date_id = load_dim_date(engine, run_date)
    ok, rejected = validate_predictions(pred)
    staged = fact_frame(ok, model_name, corpus, labels, date_id)
    not_in_corpus = len(ok) - len(staged)

    blocks = read_sql_blocks(LOAD_SQL)
    with engine.begin() as conn:
        before = conn.execute(
            text(
                "SELECT COUNT(*) FROM fact_term_detection f JOIN dim_model m USING (model_id) "
                "WHERE m.model_name = :m"
            ),
            {"m": model_name},
        ).scalar_one()
        if replace:
            conn.execute(text(blocks["delete_model_facts"]), {"model_name": model_name})
            before = 0
    sql_rejects: list[tuple[str, str]] = []
    for start in range(0, len(staged), batch_size):
        chunk = staged.iloc[start : start + batch_size]
        with engine.begin() as conn:
            _stage(conn)
            _copy_df(conn, chunk, "stg_facts")
            sql_rejects += [tuple(r) for r in conn.exec_driver_sql(blocks["fact_rejects"])]
            conn.exec_driver_sql(blocks["load_facts"])
    with engine.begin() as conn:
        after = conn.execute(
            text(
                "SELECT COUNT(*) FROM fact_term_detection f JOIN dim_model m USING (model_id) "
                "WHERE m.model_name = :m"
            ),
            {"m": model_name},
        ).scalar_one()
    reasons = rejected["reason"].value_counts().to_dict() if len(rejected) else {}
    for _, why in sql_rejects:
        reasons[why] = reasons.get(why, 0) + 1
    if not_in_corpus:
        reasons["term not in loaded corpus"] = not_in_corpus
    return {
        "model": model_name,
        "input_rows": len(pred),
        "inserted": int(after - before),
        "already_present": int(len(staged) - len(sql_rejects) - (after - before)),
        "rejected": int(sum(reasons.values())),
        "reject_reasons": reasons,
    }


def load_fact_ground_truth(
    engine: Engine, labels: pd.DataFrame, corpus: pd.DataFrame, run_date: dt.date | None = None
) -> dict:
    """Human labels stored as facts of model 'GroundTruth' (pred = true, confidence NULL)."""
    pred = pd.DataFrame(
        {
            "term_id": labels["term_id"],
            "pred_label": labels["label"].astype(int),
            "pred_category": labels["category"],
            "pred_type": labels["term_type"].where(labels["term_type"].notna(), None),
            "confidence": np.nan,
        }
    )
    return load_facts(engine, pred, GROUND_TRUTH, corpus, labels, run_date, replace=True)


# ======================================================================================
# Views, audit, demo sample
# ======================================================================================


def refresh_views(engine: Engine) -> None:
    """Create the materialized views if missing, then refresh them all."""
    blocks = read_sql_blocks(VIEWS_SQL)
    with engine.begin() as conn:
        _exec_script(conn, blocks["head"])
        _exec_script(conn, blocks["refresh"])


def audit_counts(engine: Engine) -> dict:
    blocks = read_sql_blocks(LOAD_SQL)
    with engine.connect() as conn:
        tables = {r[0]: int(r[1]) for r in conn.exec_driver_sql(blocks["audit_counts"])}
        models = {
            r[0]: {"facts": int(r[1]), "labeled": int(r[2]), "pred_unfavorable": int(r[3])}
            for r in conn.exec_driver_sql(blocks["facts_per_model"])
        }
        best = conn.exec_driver_sql(
            "SELECT value FROM app_config WHERE key = 'best_model'"
        ).scalar()
        size = conn.exec_driver_sql("SELECT pg_size_pretty(pg_database_size(current_database()))")
    return {"tables": tables, "facts_per_model": models, "best_model": best,
            "database_size": size.scalar()}  # fmt: skip


def select_demo_sample(
    corpus: pd.DataFrame,
    labeled_ids: set[str] | None = None,
    sites_per_band: int = 60,
    max_site_terms: int = 2_000,
    seed: int = SEED,
) -> tuple[pd.DataFrame, set[str]]:
    """Demo-size subset for Neon's free tier (decision D-4, D-16).

    ``sites_per_band`` websites per popularity band with ALL their sentences (full coverage),
    skipping adult domains and very large sites; plus every labeled sentence (its site is
    loaded without full coverage). Returns (terms, full-coverage domains).
    """
    per_site = corpus.groupby("domain").agg(
        n=("term_id", "size"), band=("popularity_band", "first")
    )
    ok = per_site[(per_site["n"] <= max_site_terms) & ~per_site.index.str.contains(ADULT_DOMAIN_RX)]
    rng = np.random.default_rng(seed)
    chosen: set[str] = set()
    for band in BAND_NAMES:
        sites = ok.index[ok["band"] == band].to_numpy()
        k = min(sites_per_band, len(sites))
        chosen |= set(rng.choice(sites, size=k, replace=False)) if k else set()
    keep = corpus["domain"].isin(chosen)
    if labeled_ids:
        keep |= corpus["term_id"].isin(labeled_ids)
    return corpus[keep].copy(), chosen


# ======================================================================================
# Orchestration
# ======================================================================================


def discover_predictions(folder: Path = PROCESSED_DIR) -> dict[str, Path]:
    """predictions_<Model>.parquet|csv files whose model is known."""
    found = {}
    for path in sorted(folder.glob("predictions_*")):
        name = path.stem.removeprefix("predictions_")
        if name in MODEL_NAMES and name != GROUND_TRUTH and path.suffix in {".parquet", ".csv"}:
            found[name] = path
    return found


def read_frame(path: Path) -> pd.DataFrame:
    return pd.read_parquet(path) if path.suffix == ".parquet" else pd.read_csv(path)


def write_log(lines: list[str]) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n\n")


def run_etl(
    engine: Engine,
    corpus: pd.DataFrame,
    labels: pd.DataFrame | None,
    predictions: dict[str, pd.DataFrame],
    demo: bool = False,
    reset: bool = False,
    replace: bool = False,
    best_model: str | None = None,
    run_date: dt.date | None = None,
    log=print,
) -> dict:
    """Full load. Returns a summary dict (also written to etl/etl_log.txt by the CLI)."""
    t0 = time.perf_counter()
    run_date = run_date or dt.date.today()
    create_schema(engine, reset=reset)
    load_dim_popularity(engine)
    load_dim_category(engine)
    load_dim_model(engine)
    load_dim_date(engine, run_date)

    labeled_ids = set(labels["term_id"]) if labels is not None else set()
    if demo:
        corpus, full = select_demo_sample(corpus, labeled_ids)
        log(f"demo sample: {len(corpus):,} terms, {len(full)} full-coverage sites")
    else:
        full = set(corpus["domain"])
    best = best_model or (choose_best_model(list(predictions)) if predictions else "Rules")

    log(f"loading {corpus['domain'].nunique():,} websites, {len(corpus):,} terms ...")
    load_dim_website(engine, site_frame(corpus, full))
    load_dim_term(engine, term_frame(corpus, labels))

    results = []
    if labels is not None and len(labels):
        results.append(load_fact_ground_truth(engine, labels, corpus, run_date))
    for name, pred in predictions.items():
        if demo and name != best:  # demo: non-best models only on the labeled terms
            pred = pred[pred["term_id"].isin(labeled_ids)]
        log(f"loading facts for {name}: {len(pred):,} predictions ...")
        results.append(load_facts(engine, pred, name, corpus, labels, run_date, replace=replace))

    set_best_model(engine, best)
    refresh_views(engine)
    audit = audit_counts(engine)
    return {"facts": results, "audit": audit, "best_model": best, "demo": demo,
            "seconds": round(time.perf_counter() - t0, 1)}  # fmt: skip


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TrickLens ETL")
    act = parser.add_mutually_exclusive_group(required=True)
    act.add_argument("--check", action="store_true", help="test the database connection")
    act.add_argument("--load", action="store_true", help="run the full ETL")
    act.add_argument("--schema", action="store_true", help="only create the schema")
    act.add_argument("--refresh", action="store_true", help="only refresh materialized views")
    act.add_argument("--audit", action="store_true", help="print row counts")
    parser.add_argument("--env", default="DATABASE_URL", help="env var holding the DB URL")
    parser.add_argument("--demo", action="store_true", help="load the Neon demo-size sample")
    parser.add_argument("--reset", action="store_true", help="drop and recreate all tables")
    parser.add_argument("--replace", action="store_true", help="reload facts of each model")
    parser.add_argument("--best-model", choices=[m for m in MODEL_NAMES if m != GROUND_TRUTH])
    args = parser.parse_args(argv)

    try:
        engine = get_engine(args.env)
        if args.check:
            info = check_connection(engine)
            print(f"[OK] connected to '{info['database']}' as '{info['user']}'")
            print(f"     {info['version'].split(',')[0]}")
            print(f"     url: {redact_url(engine.url.render_as_string(hide_password=False))}")
            return 0
        if args.schema:
            create_schema(engine, reset=args.reset)
            print("[OK] schema ready")
            return 0
        if args.refresh:
            refresh_views(engine)
            print("[OK] materialized views refreshed")
            return 0
        if args.audit:
            import json

            print(json.dumps(audit_counts(engine), indent=2))
            return 0

        corpus = pd.read_parquet(CORPUS_PATH)
        labels = pd.read_csv(LABELS_PATH) if LABELS_PATH.exists() else None
        preds = {name: read_frame(p) for name, p in discover_predictions().items()}
        print(f"inputs: corpus {len(corpus):,} | labels {0 if labels is None else len(labels)} "
              f"| predictions {list(preds) or 'none'}")  # fmt: skip
        summary = run_etl(engine, corpus, labels, preds, demo=args.demo, reset=args.reset,
                          replace=args.replace, best_model=args.best_model)  # fmt: skip
    except MissingDatabaseURL as exc:
        print(f"[FAIL] {exc}")
        return 1

    host = urlsplit(engine.url.render_as_string()).hostname
    lines = [f"=== ETL run {dt.datetime.now():%Y-%m-%d %H:%M:%S} target={host} "
             f"demo={summary['demo']} best_model={summary['best_model']} "
             f"seconds={summary['seconds']}"]  # fmt: skip
    lines += [f"  {t:22s} {n:>10,}" for t, n in summary["audit"]["tables"].items()]
    for r in summary["facts"]:
        lines.append(f"  facts {r['model']:12s} inserted={r['inserted']:,} "
                     f"already_present={r['already_present']:,} rejected={r['rejected']:,} "
                     f"{r['reject_reasons'] or ''}")  # fmt: skip
    lines.append(f"  database size: {summary['audit']['database_size']}")
    write_log(lines)
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
