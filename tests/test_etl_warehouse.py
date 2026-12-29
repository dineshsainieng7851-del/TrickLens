"""Warehouse + ETL tests against a real throwaway PostgreSQL 16 (pgserver, no install needed).

Skipped automatically when pgserver is not installed (pip install -r requirements-dev.txt).
"""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from etl import etl_pipeline as etl
from etl.olap import olap_queries, results_markdown, run_olap_queries
from src.constants import BAND_NAMES, CATEGORIES, MODELS
from src.taxonomy import TERM_TYPES

pgserver = pytest.importorskip("pgserver")

RUN_DATE = dt.date(2027, 1, 10)


@pytest.fixture(scope="module")
def engine(tmp_path_factory):
    srv = pgserver.get_server(tmp_path_factory.mktemp("pg"), cleanup_mode="stop")
    eng = create_engine(etl._normalise_url(srv.get_uri()), future=True)
    yield eng
    eng.dispose()


def make_corpus() -> pd.DataFrame:
    """4 sites x 5 sentences, one site per band (+ an adult domain for the demo filter)."""
    sites = [
        ("bigshop.com", "com", 500, "Top 1K"),
        ("midshop.in", "in", 20_000, "10K-50K"),
        ("tinyshop.co.uk", "co.uk", None, "Not ranked"),
        ("xxxshop.com", "com", None, "Not ranked"),
    ]
    texts = [
        "All sales are final and no refunds will be given.",
        "Your subscription renews automatically every month.",
        "You waive your right to participate in a class action.",
        "Orders usually ship within two business days.",
        "Contact our support team with any questions.",
    ]
    rows, n = [], 0
    for domain, tld, rank, band in sites:
        for t in texts:
            n += 1
            rows.append(
                {"term_id": f"T_{n:07d}", "text": t, "domain": domain, "tld": tld,
                 "tranco_rank": rank, "popularity_band": band, "word_count": len(t.split()),
                 "text_hash": f"{hash(t) & 0xFFFFFFFFFFFF:016x}"[:16]}
            )  # fmt: skip
    corpus = pd.DataFrame(rows)
    corpus["tranco_rank"] = corpus["tranco_rank"].astype("Int64")
    from src.keywords import match_keywords

    corpus["kw_matches"] = corpus["text"].map(lambda s: "|".join(match_keywords(s)))
    corpus["kw_candidate"] = corpus["kw_matches"] != ""
    return corpus


def make_labels(corpus: pd.DataFrame) -> pd.DataFrame:
    """Label the bigshop + midshop sentences (10 rows): test split = midshop."""
    truth = {0: (1, "Post-Purchase", "PP2"), 1: (1, "Purchase & Billing", "PB1"),
             2: (1, "Legal", "LG3"), 3: (0, "Not Unfavorable", None),
             4: (0, "Not Unfavorable", None)}  # fmt: skip
    rows = []
    for i, r in corpus[corpus["domain"].isin(["bigshop.com", "midshop.in"])].iterrows():
        lab, cat, code = truth[i % 5]
        split = "test" if r["domain"] == "midshop.in" else "train"
        rows.append({"term_id": r["term_id"], "label": lab, "category": cat,
                     "term_type": code, "split": split})  # fmt: skip
    return pd.DataFrame(rows)


@pytest.fixture(scope="module")
def loaded(engine):
    from src.models_classic import rule_predictions

    corpus = make_corpus()
    labels = make_labels(corpus)
    preds = {"Rules": rule_predictions(corpus)}
    summary = etl.run_etl(engine, corpus, labels, preds, reset=True, run_date=RUN_DATE,
                          log=lambda *_: None)  # fmt: skip
    return {"corpus": corpus, "labels": labels, "preds": preds, "summary": summary}


def scalar(engine, sql, **params):
    with engine.connect() as conn:
        return conn.execute(text(sql), params).scalar()


# ------------------------------------------------------------------------------- pure helpers


def test_read_sql_blocks_splits_named_blocks():
    blocks = etl.read_sql_blocks(etl.LOAD_SQL)
    for name in ("staging", "load_dim_website", "load_dim_term", "fact_rejects", "load_facts"):
        assert name in blocks and blocks[name].strip()
    assert set(olap_queries()) >= {"q1_rollup", "q2_band_prevalence", "q3_slice_legal",
                                   "q4_dice_postpurchase_lowpop", "q5a_drill_band"}  # fmt: skip


def test_category_rows_have_every_category_and_type():
    rows = etl.category_rows()
    assert len(rows) == len(CATEGORIES) + len(TERM_TYPES) == 28
    cat_level = [r for r in rows if r["term_type"] is None]
    assert {r["category_name"] for r in cat_level} == set(CATEGORIES)
    assert [r for r in rows if r["category_name"] == "Not Unfavorable"][0]["severity"] == 0


def test_validate_predictions_flags_each_problem():
    pred = pd.DataFrame(
        {"term_id": ["a", "b", "b", "c", "d", "e", "f", "g"],
         "pred_label": [1, 0, 0, 2, 1, 0, 1, 1],
         "pred_category": ["Legal", "Not Unfavorable", "Not Unfavorable", "Legal", "Bogus",
                           "Legal", "Not Unfavorable", "Legal"],
         "pred_type": ["LG3", None, None, None, None, None, None, "PP2"],
         "confidence": [0.9, 0.1, 0.1, 0.5, 0.5, 0.5, 1.5, 0.5]}
    )  # fmt: skip
    ok, rej = etl.validate_predictions(pred)
    assert list(ok["term_id"]) == ["a", "b"]
    assert dict(zip(rej["term_id"], rej["reason"], strict=True)) == {
        "b": "duplicate term_id",
        "c": "pred_label not 0/1",
        "d": "unknown category",
        "e": "label 0 with unfavorable category",
        "f": "confidence outside [0,1]",
        "g": "type code unknown or not in category",
    }


def test_validate_predictions_requires_columns():
    with pytest.raises(etl.ETLValidationError):
        etl.validate_predictions(pd.DataFrame({"term_id": ["a"]}))


def test_select_demo_sample_skips_adult_sites_and_keeps_labeled_terms():
    corpus = make_corpus()
    labeled = {corpus.loc[corpus["domain"] == "xxxshop.com", "term_id"].iloc[0]}
    terms, full = etl.select_demo_sample(corpus, labeled, sites_per_band=10)
    assert "xxxshop.com" not in full
    assert full == {"bigshop.com", "midshop.in", "tinyshop.co.uk"}
    assert labeled <= set(terms["term_id"])  # labeled term kept, its site not full coverage
    assert (terms["domain"] == "xxxshop.com").sum() == 1


def test_choose_best_model_prefers_distilbert():
    assert etl.choose_best_model(["Rules", "LR", "DistilBERT"]) == "DistilBERT"
    assert etl.choose_best_model(["Rules"]) == "Rules"


# ------------------------------------------------------------------------------- database


def test_schema_is_idempotent(engine, loaded):
    etl.create_schema(engine)  # second run must not fail or drop data
    assert scalar(engine, "SELECT COUNT(*) FROM fact_term_detection") > 0


def test_dimension_counts(engine, loaded):
    t = loaded["summary"]["audit"]["tables"]
    assert t["dim_popularity"] == len(BAND_NAMES)
    assert t["dim_category"] == 28
    assert t["dim_model"] == len(MODELS)
    assert t["dim_website"] == 4
    assert t["dim_term"] == 20
    assert t["dim_date"] == 1


def test_facts_per_model_and_ground_truth(engine, loaded):
    per_model = loaded["summary"]["audit"]["facts_per_model"]
    assert per_model["GroundTruth"] == {"facts": 10, "labeled": 10, "pred_unfavorable": 6}
    assert per_model["Rules"]["facts"] == 20
    assert per_model["Rules"]["labeled"] == 10
    gt = loaded["summary"]["facts"][0]
    assert gt["model"] == "GroundTruth" and gt["rejected"] == 0
    # ground truth is always correct, has no confidence
    assert scalar(engine, "SELECT MIN(is_correct) FROM v_fact_wide WHERE model_name='GroundTruth'")
    assert (
        scalar(engine, "SELECT COUNT(confidence) FROM v_fact_wide WHERE model_name='GroundTruth'")
        == 0
    )  # noqa: E501


def test_unlabeled_facts_have_no_truth(engine, loaded):
    n = scalar(
        engine,
        "SELECT COUNT(*) FROM v_fact_wide WHERE model_name='Rules' AND NOT is_labeled "
        "AND (true_label IS NOT NULL OR is_correct IS NOT NULL OR true_category IS NOT NULL)",
    )
    assert n == 0


def test_category_type_resolution(engine, loaded):
    row = pd.read_sql_query(
        text(
            "SELECT pred_category, pred_type FROM v_fact_wide WHERE model_name='GroundTruth' "
            "AND text LIKE 'You waive%' LIMIT 1"
        ),
        engine,
    ).iloc[0]
    assert (row["pred_category"], row["pred_type"]) == (
        "Legal",
        "Forced Waiver of Class Action Rights",
    )


def test_reload_is_incremental(engine, loaded):
    r = etl.load_facts(engine, loaded["preds"]["Rules"], "Rules", loaded["corpus"],
                       loaded["labels"], RUN_DATE)  # fmt: skip
    assert r["inserted"] == 0 and r["already_present"] == 20


def test_replace_reloads_model(engine, loaded):
    r = etl.load_facts(engine, loaded["preds"]["Rules"], "Rules", loaded["corpus"],
                       loaded["labels"], RUN_DATE, replace=True)  # fmt: skip
    assert r["inserted"] == 20
    assert scalar(engine, "SELECT COUNT(*) FROM v_fact_wide WHERE model_name='Rules'") == 20


def test_rejects_unknown_terms_with_reason(engine, loaded):
    pred = pd.DataFrame({"term_id": ["T_9999999"], "pred_label": [1],
                         "pred_category": ["Legal"], "pred_type": [None],
                         "confidence": [0.7]})  # fmt: skip
    r = etl.load_facts(engine, pred, "LR", loaded["corpus"], None, RUN_DATE)
    assert r["inserted"] == 0
    assert r["reject_reasons"] == {"term not in loaded corpus": 1}


def test_fact_check_constraint_blocks_inconsistent_is_correct(engine, loaded):
    with pytest.raises(IntegrityError), engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO fact_term_detection (term_id, website_id, popularity_id, model_id, "
            "date_id, true_label, pred_label, is_correct, is_labeled) "
            "SELECT 'T_0000020', 1, 1, model_id, :d, 1, 0, 1, TRUE FROM dim_model "
            "WHERE model_name = 'SVM'"
        ), {"d": etl.date_id_of(RUN_DATE)})  # fmt: skip


def test_band_prevalence_view(engine, loaded):
    mv = pd.read_sql_query("SELECT * FROM mv_band_prevalence ORDER BY sort_order", engine)
    assert list(mv["band_name"]) == ["Top 1K", "10K-50K", "Not ranked"]
    not_ranked = mv[mv["band_name"] == "Not ranked"].iloc[0]
    assert not_ranked["websites"] == 2  # tinyshop + xxxshop, both full coverage in a full load
    assert (mv["pct_sites_with_unfav"] == 100).all()  # every site has the trap sentences


def test_model_quality_uses_test_split_only(engine, loaded):
    q = pd.read_sql_query("SELECT * FROM mv_model_quality", engine).set_index("model_name")
    assert "GroundTruth" not in q.index
    rules = q.loc["Rules"]
    assert rules["n"] == 5  # only midshop.in is in the test split
    assert rules["tp"] + rules["fp"] + rules["fn"] + rules["tn"] == 5


def test_best_model_switch_moves_views(engine, loaded):
    etl.set_best_model(engine, "LR")
    try:
        assert scalar(engine, "SELECT COUNT(*) FROM v_fact_best") == 0  # LR has no facts
    finally:
        etl.set_best_model(engine, "Rules")
    assert scalar(engine, "SELECT COUNT(*) FROM v_fact_best") == 20
    with pytest.raises(ValueError):
        etl.set_best_model(engine, "GroundTruth")


def test_olap_queries_all_run(engine, loaded):
    res = run_olap_queries(engine)
    assert res["_meta"]["best_model"] == "Rules"
    q1 = res["q1_rollup"]["frame"]
    total = q1.loc[q1["category"] == "(all categories)", "n"].iloc[0]
    assert total == scalar(engine, "SELECT SUM(pred_label) FROM v_fact_best")
    q2 = res["q2_band_prevalence"]["frame"]
    assert list(q2["band_name"]) == ["Top 1K", "10K-50K", "Not ranked"]
    assert len(res["q3_slice_legal"]["frame"]) >= 1
    md = results_markdown(res)
    assert "## Q1 ROLL-UP" in md and "Best model: **Rules**" in md


def test_demo_load_marks_partial_sites(engine):
    corpus = make_corpus()
    labels = make_labels(corpus)
    from src.models_classic import rule_predictions

    # demo with 0 sites per band: only labeled terms are loaded, none full coverage
    orig = etl.select_demo_sample
    etl.select_demo_sample = lambda c, ids: orig(c, ids, sites_per_band=0)
    try:
        s = etl.run_etl(engine, corpus, labels, {"Rules": rule_predictions(corpus)}, demo=True,
                        reset=True, run_date=RUN_DATE, log=lambda *_: None)  # fmt: skip
    finally:
        etl.select_demo_sample = orig
    assert s["audit"]["tables"]["dim_term"] == 10
    assert scalar(engine, "SELECT COUNT(*) FROM dim_website WHERE full_coverage") == 0
    assert scalar(engine, "SELECT COUNT(*) FROM mv_band_prevalence") == 0


def test_rule_category_priority():
    from src.models_classic import rule_category

    assert rule_category([]) == ("Not Unfavorable", None)
    assert rule_category(["fee", "restocking"]) == ("Post-Purchase", "PP10")
    assert rule_category(["waive", "class action"]) == ("Legal", "LG3")
    assert rule_category(["fee"]) == ("Purchase & Billing", None)


def test_rule_baseline_matches_keyword_filter():
    from src.models_classic import rule_baseline

    out = rule_baseline(["All sales are final.", "Hello there friend."])
    assert out.tolist() == [1, 0] and out.dtype == np.int8
