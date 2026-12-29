# Progress Log

> Running status of the project. Update at the end of every work session.
> Current phase: **Phase 2 — Labeling** (team) · Phases 1 and 3 (local) done early.

## Status snapshot

| Phase | Window | Status |
|---|---|---|
| 0 Setup | 29–31 Dec 2026 | 🟡 in progress |
| 1 Data + preprocessing | 1–7 Jan 2027 | 🟢 done early (29 Dec) — team to review labeling guide |
| 2 Labeling | 5–14 Jan 2027 | 🟡 tooling + sheets ready; PT + DS to label |
| 3 Warehouse + ETL | 8–18 Jan 2027 | 🟢 local done early (29 Dec); Neon + GroundTruth load wait on Neon account / labels |
| 4 Baselines | 12–20 Jan 2027 | ⚪ |
| ⭐ Mid-term | 21–28 Jan 2027 | ⚪ |
| 5 DistilBERT + category | 29 Jan–10 Feb 2027 | ⚪ |
| 6 Scale, topics, XAI | 8–20 Feb 2027 | ⚪ |
| ⭐ Interim | 24–26 Feb 2027 | ⚪ |
| 7 App + deploy | 16 Feb–5 Mar 2027 | ⚪ |
| 8 Report + viva | 1–14 Mar 2027 | ⚪ |
| ⭐ Final | 15–22 Mar 2027 | ⚪ |

## Facts to fill once known

| Item | Value |
|---|---|
| GitHub repo URL | https://github.com/dineshsainieng7851-del/TrickLens (`main`, has 1 initial commit) |
| Neon project / region | |
| Vercel URL | |
| Tranco list ID + date | `X8L4N`, created 2026-12-28 (window 2026-11-29 → 2026-12-28) |
| ShopTC split used | `sanitized_split1.csv` (523,760 rows, 1,979 sites) → 407,266 sentences, 1,967 sites |
| Free-tier limits checked on | |
| Team members → roles (A Data & Warehouse / B Mining / C App & Report) | Annotators: PT (Pranjal Tyagi), DS (Dinesh Saini); roles TBD |

## Log (newest first)

### 2026-12-29 — Phase 3 warehouse + ETL
- `sql/01_schema.sql` star schema (6 dims + fact + `app_config`, `v_fact_best`, `v_fact_wide`), `sql/02_load.sql` (staging → dims → facts, reject report), `sql/03_olap_queries.sql` Q1–Q5, `sql/04_materialized_views.sql` (4 views for the app).
- `etl/etl_pipeline.py`: COPY-based loads, incremental (ON CONFLICT, no-op updates skipped), `--replace` per model, validation with reject reasons, Neon demo sample (D-16), audit log `etl/etl_log.txt`. `etl/olap.py` → `docs/olap_results.md`.
- `src/models_classic.py`: keyword `rule_baseline` + category mapping; `scripts/predict_rules.py` → 61,292 of 407,266 sentences flagged (15.0%).
- Local full load: 1,967 sites, 407,266 terms + Rules facts in 1.0 min, 0 rejects, 186 MB; re-run inserts 0. OLAP queries 0.1–1.0 s.
- No local PostgreSQL install yet → `pgserver` (PG 16.2 via pip) for tests + `scripts/local_pg.py` (D-18).
- Tests: 90 passing (22 new warehouse tests on a real PG 16, incl. demo load, test-split-only model quality, constraints).
- Finding: keyword Rules flag *more* on popular sites — confounded by T&C length (open issue #21).
- **Waiting on:** Neon project (team) → `--load --demo`; labels → GroundTruth facts load automatically.

### 2026-12-29 — Phase 2 labeling tooling
- `src/labeling.py` (assign, normalise/validate, kappa, review, splits, freeze), `src/label_sheet.py` (Excel sheets: dropdowns, Guide tab, red rows on contradictions), CLI `scripts/labeling.py sheets|check|review|freeze`.
- Two annotators (PT, DS): 20 practice rows together, 200 overlap rows each, 490 own each → 690 per person. Overlap rows mixed in and unmarked.
- Tests: 68 passing, including a simulated end-to-end run (fill → check → review → resolve → freeze).
- **Waiting on PT + DS:** practice round, labeling (~3 h each), review, freeze. See `docs/labeling_instructions.md`.

### 2026-12-29 — Phase 1 data + preprocessing
- Verified the paper (arXiv 2502.01798): Table 2 lists **23** named types (text says 22); best model fine-tuned GPT-4o F1 94.6 / FPR 2.3 (Table 4); 42.06% of sites have ≥1 non-legal unfavorable term (§5.2); authors annotated 489 terms, **no agreement score reported**.
- Data reality: paragraphs not sentences, 60% duplicate rows, mojibake, non-English text → sentence splitting, ftfy, English filter, per-site dedupe (D-10, D-11).
- Outputs: `clean_sample.parquet` (407,266 sentences, 1,967 sites, 15.0% keyword candidates), `data/label_pool.csv` (1,200 rows, 636 sites, 200 overlap), 7 EDA figures, `docs/eda_findings.md`, `docs/labeling_guide.md`.
- Tests: 55 passing. Pipeline runtime ≈ 3.4 min on a laptop.
- **Team to do:** practice round on the labeling guide (confirm rules 6–7 + severity), then start Phase 2 labeling on 5 Jan.

### 2026-12-29 — Phase 0 scaffold
- Repo skeleton per project.md §24; `.gitignore` (data/raw, processed, checkpoints, .env ignored; labeled data + model.json committed), `.gitattributes` (LF), `.env.example`, `pyproject.toml` (pytest/black/ruff).
- Requirements split: `requirements.txt` (core), `requirements-dl.txt` (Colab GPU phases), `requirements-dev.txt`.
- Code: `src/config.py` (paths, SEED=42, `set_seed`, `load_env`), `src/constants.py` (categories, bands, models — exact strings), `etl/etl_pipeline.py` (`get_engine`, `check_connection`, `--check` CLI), `scripts/check_setup.py`.
- Tests: constants, config, ETL connection helpers.
- `notebooks/00_setup.ipynb` (Colab + local; reads `DATABASE_URL` from Colab Secrets).
- Docs: `docs/setup_guide.md`, `docs/paper_summary.md` (template — team fills after reading paper).
- **Still manual (team):** install local PostgreSQL 16, create Neon project, Vercel account, read paper + fill summary, CORE A* screenshot → `report/figures/core_rank_www.png`.

### 2026-12-29
- Analysed `project.md`; created `context/` docs (architecture, system design, deployment, benchmark,
  performance review, roadmap, contracts, conventions, decisions, open issues, progress).
- Found 17 plan gaps → `context/open_issues.md` (notably NULL term_type uniqueness, keyword pool bias, TF-IDF parity).
- Folder is not yet a git repo; no code yet.
