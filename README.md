# TrickLens 🔍

**An X-ray for the fine print.** TrickLens finds the hidden fees, no-refund rules and auto-renew traps
buried in shopping websites' Terms & Conditions.

CSS321 – Data Warehousing and Data Mining (Minor Project) · ₹0 cost · Vercel + Neon

## What it does

1. **Labels** a sample of T&C sentences using the base paper's taxonomy (keyword pre-filter + manual labeling).
2. **Detects** unfavorable financial terms with free models: keyword rules, TF-IDF + NB / LR / SVM, and fine-tuned DistilBERT.
3. **Classifies** each flagged clause: Purchase & Billing, Post-Purchase, Termination & Account Recovery, Legal.
4. **Explains** why a clause was flagged (LR coefficients, LIME).
5. **Stores** terms, websites, popularity ranks and predictions in a **star-schema data warehouse** and answers questions with **OLAP**.
6. **Demos** it in a web app: paste T&C text and the risky clauses light up.

## Base paper

Tsai, Mangaokar, Zheng, Zheng, Prakash. *Harmful Terms and Where to Find Them: Measuring and Modeling
Unfavorable Financial Terms and Conditions in Shopping Websites at Scale.* WWW '25 (A\*).
https://doi.org/10.1145/3696410.3714573

## Data

- [ShopTC-100K](https://huggingface.co/datasets/eltsai/ShopTC-100K) — MIT licence
- [Tranco](https://tranco-list.eu) top-sites list — list **`X8L4N`**, created 2026-12-28 (Le Pochat et al., NDSS 2019)

Get the data and build the cleaned corpus + labeling pool (≈4 min):

```powershell
python scripts/download_data.py
```
```powershell
python scripts/run_data_prep.py
```

## Quick start

```powershell
python -m venv .venv
```
```powershell
.venv\Scripts\Activate.ps1
```
```powershell
pip install -r requirements-dev.txt
```
```powershell
copy .env.example .env
```
```powershell
python scripts/check_setup.py
```

Full instructions (PostgreSQL, Neon, Colab, Vercel): [`docs/setup_guide.md`](docs/setup_guide.md).
On Colab, open [`notebooks/00_setup.ipynb`](notebooks/00_setup.ipynb).

## Repository layout

```
docs/        paper summary, setup guide, labeling guide (Phase 1)
data/        raw/ and processed/ (not committed), labeled/ (committed)
notebooks/   numbered notebooks, one per phase
src/         config, constants, data prep, labeling, models, analysis
etl/         ETL pipeline into the PostgreSQL star schema
sql/         schema, load and OLAP scripts
models/      exported model.json (large checkpoints not committed)
web/         Next.js app for Vercel (Phase 7)
scripts/     helper scripts (setup check)
tests/       pytest unit tests
report/      figures and report material
context/     design docs, roadmap and progress
```

## Documentation

- [`project.md`](project.md) — full project plan
- [`context/`](context/README.md) — architecture, system design, contracts, deployment, benchmarks, roadmap, progress

## Status

Phase 1 (data + preprocessing) done; Phase 2 (labeling) in progress — sheets are in
[`data/labeling/sheets/`](data/labeling/sheets/), how-to in [`docs/labeling_instructions.md`](docs/labeling_instructions.md).
Phase 3 (warehouse + ETL) runs locally: star schema, ETL and OLAP Q1–Q5 —
see [`docs/warehouse_guide.md`](docs/warehouse_guide.md) and [`docs/olap_results.md`](docs/olap_results.md).
See [`context/progress.md`](context/progress.md).
EDA results: [`docs/eda_findings.md`](docs/eda_findings.md). Labeling rules: [`docs/labeling_guide.md`](docs/labeling_guide.md).
