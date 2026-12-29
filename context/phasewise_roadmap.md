# Phase-wise Roadmap — TrickLens

> Execution plan derived from project.md §12 and §25. Tick boxes here as work lands and log
> notable events in [progress.md](progress.md). Phases overlap on purpose.
> Today's date at creation: **29 Dec 2026** (Phase 0 starts today).

Legend: `FR`/`NFR` = requirement IDs from project.md §9. 👤 = needs a human (accounts, labeling).

---

## Phase 0 — Setup · 29 Dec → 31 Dec 2026
**Goal:** workspace ready, paper understood.
- [x] Create repo skeleton (project.md §24) + `README.md`, `.gitignore`, `.env.example`, `requirements.txt`
- [x] `git init`, push to GitHub
- [x] Starter Colab notebook that installs libs and connects to `DATABASE_URL` (`notebooks/00_setup.ipynb`)
- [x] `src/config.py`, `src/constants.py`, `etl.get_engine()`, `scripts/check_setup.py`, unit tests
- [x] `docs/setup_guide.md` (manual steps) + `docs/paper_summary.md` template
- [ ] Install PostgreSQL 16 locally; create DB `tricklens` 👤
- [ ] Neon free project + DB `tricklens` 👤
- [ ] Vercel account linked to GitHub 👤
- [ ] `docs/paper_summary.md` (1 page, own words) 👤 read paper
- [ ] Screenshot WWW A* rank from CORE portal 👤
**Exit:** everyone runs starter notebook and connects to Neon.

## Phase 1 — Data understanding + preprocessing · 1 → 7 Jan 2027 · FR1–FR4
- [x] Download one ShopTC-100K split; verify columns (`url`, `paragraph`) — `scripts/download_data.py`
- [x] `src/data_prep.py`: `load_shoptc`, `clean_text`, `split_and_filter`, `load_tranco`, `assign_popularity_band`, `keyword_filter`, `build_label_pool` (+ `split_sentences`, `is_english`, `add_tranco`, `assign_term_ids`, `prepare_corpus`)
- [x] `src/keywords.py` (single keyword list), `src/taxonomy.py` (23 types from Table 2)
- [x] Unit tests for data prep, keywords, taxonomy
- [x] EDA notebook `01_eda_preprocessing.ipynb` + `report/figures/eda_*.png` + `docs/eda_findings.md`
- [x] Download Tranco list `X8L4N` (2026-12-28); recorded in constants + README
- [x] `docs/labeling_guide.md` with the paper's exact type names + examples + decision rules
- [x] `data/processed/clean_sample.parquet` (407,266 sentences), `data/label_pool.csv` (1,200)
- [ ] 👤 Team reviews labeling guide rules 6–7 + severity table in the practice round
**Exit:** pool exists with domain + popularity band.

## Phase 2 — Labeling · 5 → 14 Jan 2027 · FR5–FR6
- [x] `src/labeling.py`: `export_label_sheet`, `import_labels`, `merge_annotators`, `compute_kappa`, `labeling_report` (+ `assign_annotators`, `build_review`, `apply_review`, `make_splits`, `finalize_labels`)
- [x] Excel sheets with dropdowns + Guide tab (`src/label_sheet.py`); CLI `scripts/labeling.py sheets|check|review|freeze`
- [x] Sheets generated for PT + DS (690 each) + 20-row practice sheet; `docs/labeling_instructions.md`
- [x] Stratified 70/15/15 split (seed 42) → `split` column (built into `freeze`)
- [ ] Practice round: 20 sentences together; settle guide rules 6–7 + severity 👤
- [ ] Overlap set: 200 sentences, PT and DS independently 👤
- [ ] Remaining 980 split PT/DS (490 each) 👤
- [ ] `review` → resolve `review.csv` together 👤
- [ ] `freeze` → `data/labeled/tricklabel_v1.csv` + `docs/labeling_report.md`; κ into benchmark.md
**Exit:** every sentence labeled; κ reported.

## Phase 3 — Warehouse + ETL · 8 → 18 Jan 2027 · FR7, FR13
- [x] `sql/01_schema.sql` (with fixes from open_issues.md #1–#3, #10; D-6, D-15–D-17)
- [x] Seed rows: `dim_popularity` (5 bands), `dim_category` (5 category rows + 23 types + severity), `dim_model`
- [x] `etl/etl_pipeline.py` (all functions in project.md §23.3) + CLI `--load [--demo] [--reset] [--replace] --env`
- [x] Rule baseline predictions as first model facts (`scripts/predict_rules.py`)
- [ ] Load ground truth as model `GroundTruth` — code + tests done; runs automatically once `tricklabel_v1.csv` exists
- [x] `sql/02_load.sql` SQL equivalents; `etl/etl_log.txt` audit
- [x] `sql/03_olap_queries.sql` Q1–Q5 v1 (`python -m etl.olap` → `docs/olap_results.md`)
- [x] Run on local (pgserver PG 16)
- [ ] Run on Neon 👤 (create project, then `--load --demo --env DATABASE_URL_ADMIN`)
**Exit:** row counts match; OLAP results sensible.

## Phase 4 — Baselines · 12 → 20 Jan 2027 · FR8
- [ ] `src/models_classic.py`: `rule_baseline`, `build_tfidf`, `train_classic_models`, `cross_validate_models`, `evaluate`, `plot_confusion`
- [ ] 5-fold stratified CV on train; GridSearch C/alpha
- [ ] Test-set scores; confusion matrices; PR curves → `report/figures/`
- [ ] Fill benchmark.md §2 (rows 1–4) + §5
- [ ] Load baseline predictions on labeled set into facts
**Exit:** baseline table complete.

## ⭐ Mid-term (50%) · 21 → 28 Jan 2027
Show Phases 0–4 + 15-paper literature review (project.md §30) + methodology + schema + viva.
- [ ] Literature review table (8 columns) — ~5 papers per member 👤
- [ ] Mid-term slides

## Phase 5 — Deep learning + category model · 29 Jan → 10 Feb 2027 · FR8–FR9
- [ ] `src/models_dl.py`: `tokenize_dataset`, `train_distilbert`, `predict_distilbert`
- [ ] Binary DistilBERT on Colab T4 (checkpoints to Drive)
- [ ] Category model: LR + DistilBERT (5 classes)
- [ ] (opt) free LLM zero-shot with vs without taxonomy
- [ ] `error_analysis` — 20 errors explained
- [ ] benchmark.md §2 + §3 v2
**Exit:** comparison table for binary + category.

## Phase 6 — Scale prediction, topics, explainability · 8 → 20 Feb 2027 · FR10–FR13
- [ ] `src/analysis.py`: `batch_predict`, `run_topic_model`, `explain_lr`, `explain_lime`, `error_analysis`
- [ ] Best model on full working sample → `load_facts(is_labeled=False)`
- [ ] Topic modeling on predicted-unfavorable; cluster × category table
- [ ] LR top words per category; LIME on 10 examples
- [ ] OLAP Q1–Q10 + materialized views; RQ4 chart
- [ ] (opt) India test set (RQ6)
**Exit:** RQ1–RQ5 answered with numbers + plots.

## Phase 7a — App v1 local · 16 → 23 Feb 2027 · FR14–FR16
- [ ] `export_lr_to_json` + parity fixture
- [ ] Next.js app scaffold in `web/` (Tailwind, Recharts)
- [ ] `lib/splitSentences`, `lib/vectorize`, `lib/scoreSentence`, `lib/db.ts`
- [ ] Routes: `/api/scan`, `/api/stats`, `/api/sites`, `/api/health`
- [ ] Pages: Landing, Scanner, Results, Sample Sites, Dashboard, About
- [ ] Parity test (TS vs Python) passing

## ⭐ Interim (80%) · 24 → 26 Feb 2027 — all experiments + app demo locally

## Phase 7b — Deploy · 27 Feb → 5 Mar 2027 · NFR1, NFR3, NFR6, (FR17 opt)
- [ ] Neon demo sample + read-only role + MVs (deployment.md)
- [ ] Vercel deploy; env vars; smoke tests
- [ ] (opt) DistilBERT ONNX in browser via transformers.js
- [ ] (opt) `/api/fetch` with SSRF guards
- [ ] Performance checklist (performance_review.md A3)
- [ ] 2-minute demo video 👤
**Exit:** demo works on phone + laptop.

## Phase 8 — Report, polish, viva · 1 → 14 Mar 2027
- [ ] `TrickLens_Final.ipynb` (problem → data → labeling → warehouse → models → results → OLAP → conclusions → future work)
- [ ] Final SQL scripts; README (setup, sources, licences, free-tier check date)
- [ ] (opt) PDF report
- [ ] Viva practice (project.md §29) 👤
**Exit:** submission folder complete by **15 Mar 2027**.

## ⭐ Final evaluation · 15 → 22 Mar 2027 — demo + viva

---

## Critical path

`label_pool` → **labeling (human, slowest)** → `tricklabel_v1` → baselines → DistilBERT → batch predict → OLAP/MVs → app dashboard → deploy.
Schema/ETL and web scaffolding can proceed in parallel with labeling using GroundTruth / dummy data.
