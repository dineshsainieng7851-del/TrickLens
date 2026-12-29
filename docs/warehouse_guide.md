# Warehouse guide (Phase 3)

How to build the TrickLens star schema, load it, and run the OLAP queries. The same commands work
against a local PostgreSQL 16 or Neon; only the connection string changes.

## 1. Pick a database

| Option | When | `DATABASE_URL` |
|---|---|---|
| **Zero-install local** (pgserver) | No PostgreSQL installed yet | `python scripts/local_pg.py start` prints it |
| **Local PostgreSQL 16** | Installed per [`setup_guide.md`](setup_guide.md) §3 | `postgresql://postgres:<pw>@localhost:5432/tricklens` |
| **Neon** (hosted, for the web app) | Demo sample only | Neon *direct* (non-pooler) string in `.env` as `DATABASE_URL_ADMIN` |

With pgserver you can skip `.env` and prefix any command with `python scripts/local_pg.py run --`
(it sets `DATABASE_URL` for that command). Stop the server with `python scripts/local_pg.py stop`.

## 2. Build the inputs

```powershell
python scripts/run_data_prep.py
```
```powershell
python scripts/predict_rules.py
```

The first writes `data/processed/clean_sample.parquet` (Phase 1). The second writes
`predictions_Rules.parquet`, the keyword-rule baseline. Later phases add more
`predictions_<Model>.parquet` files, and `data/labeled/tricklabel_v1.csv` appears after labeling.
The ETL picks up whatever exists.

## 3. Load

```powershell
python -m etl.etl_pipeline --load --reset
```

- `--reset` drops and recreates every table. Leave it out for an **incremental** load, where rows
  already present are skipped and a re-run inserts 0.
- `--replace` reloads each model's facts, which is what you want after retraining a model.
- `--best-model LR` overrides which model the OLAP queries and the app use. By default the ETL
  picks DistilBERT > LR > SVM > NB > Rules, whichever exists.
- Each run appends row counts, rejected rows with reasons, the run time and the database size to
  [`etl/etl_log.txt`](../etl/etl_log.txt).

For Neon, load the **demo sample**: 60 sites per popularity band with all their sentences, plus
every labeled sentence (decision D-16):

```powershell
python -m etl.etl_pipeline --load --demo --env DATABASE_URL_ADMIN
```

Other actions:

| Action | Command |
|---|---|
| Create the schema only | `python -m etl.etl_pipeline --schema` |
| Refresh the materialized views | `python -m etl.etl_pipeline --refresh` |
| Show row counts | `python -m etl.etl_pipeline --audit` |
| Test the connection | `python -m etl.etl_pipeline --check` |

## 4. OLAP queries

```powershell
python -m etl.olap
```

This runs every query in [`sql/03_olap_queries.sql`](../sql/03_olap_queries.sql) (Q1 roll-up, Q2
prevalence by band, Q3 slice, Q4 dice, Q5 drill-down) and saves the tables to
[`olap_results.md`](olap_results.md). Use `--only q2_band_prevalence` for a single query.

The queries read `v_fact_best`, the facts of `app_config.best_model`, so they never need editing
when the best model changes.

## 5. Doing it by hand (psql / Neon SQL editor)

1. Run `sql/01_schema.sql`.
2. Run the `staging` block of `sql/02_load.sql`.
3. `\copy` the staged CSVs.
4. Run the `load_*` blocks.
5. Run `sql/04_materialized_views.sql`.

The fixed dimension rows (bands, the 28 category/type rows, models) come from `src/constants.py`
and `src/taxonomy.py`, so the Python ETL is the easier route.

## 6. Schema at a glance

```
dim_website ─┐                      ┌─ dim_category (pred)
dim_popularity ─┤                   ├─ dim_category (true)
dim_term ───────┼── fact_term_detection ──┼─ dim_model
dim_date ───────┘   (term × model)        └─ app_config.best_model → v_fact_best → mv_* views
```

- The fact table's grain is one sentence on one website, scored by one model. Human labels are
  stored as the model `GroundTruth`.
- `dim_category` has 28 rows: 5 category-level rows and 23 term types.
- `dim_term.label_split` (train/val/test) keeps model-quality views on the test split only.
- `dim_website.full_coverage` keeps partly loaded sites out of the prevalence numbers.
