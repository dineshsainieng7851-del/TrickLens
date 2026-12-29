# Decision Log (lightweight ADRs)

> Format: `D-<n> · date · status` — context → decision → consequences. Newest at the bottom.
> Status: Accepted / Proposed / Superseded by D-x.

### D-1 · 2026-12-29 · Accepted — Reproduce with free open models
Context: base paper's best detector is fine-tuned GPT-4o (paid, closed). Decision: rules, TF-IDF + NB/LR/SVM,
DistilBERT. Consequence: lower ceiling than GPT-4o is expected; we measure and explain the trade-off (RQ1).

### D-2 · 2026-12-29 · Accepted — Star schema, grain = term × model
Context: need OLAP over prevalence and model quality. Decision: one fact `fact_term_detection`, 6 dims,
ground truth as model `GroundTruth`. Consequence: simple joins; ground truth duplicated per model row as `true_label`.
Snowflake variant (split `dim_term_type`) mentioned only for viva.

### D-3 · 2026-12-29 · Accepted — Deploy LR as JSON, not DistilBERT
Context: Vercel serverless, no Python, NFR3 < 3 s. Decision: export TF-IDF vocab/idf + LR weights to
`model.json`, score in TS. DistilBERT used offline for warehouse facts; optional in-browser ONNX.
Consequence: need exact TF-IDF parity (open_issues #7); UI must label which model is shown (#12).

### D-4 · 2026-12-29 · Accepted — Full sample local, demo sample on Neon
Context: Neon free storage ~0.5 GB. Decision: local Postgres holds full working sample; Neon holds ~300 sites /
~50k terms + labeled set + MVs. Consequence: report numbers come from local; dashboard shows demo sample — say so.

### D-5 · 2026-12-29 · Accepted — Keyword pre-filter + random sample for labeling
Context: positives are rare. Decision: ~600 keyword + ~600 random, 200-row overlap for κ.
Consequence: pool bias for the keyword baseline (open_issues #5) — report random-only subset metrics.

### D-7 · 2026-12-29 · Accepted — Split requirements; minimum-version pins
Context: Colab ships its own torch/CUDA; exact pins would force heavy reinstalls there. Decision:
`requirements.txt` (core, `>=` with major caps), `requirements-dl.txt` (GPU phases), `requirements-dev.txt`.
Consequence: record the exact versions used for final results (`pip freeze > report/env_freeze.txt`) in Phase 8.

### D-8 · 2026-12-29 · Accepted — Commit labeled data and model.json, not raw data
Context: raw ShopTC/Tranco files are large and re-downloadable; labeled set is our own work and small.
Decision: gitignore `data/raw`, `data/processed`, checkpoints; commit `data/labeled/` and `models/*.json`.

### D-6 · 2026-12-29 · Proposed — Fix NULL term_type uniqueness
See open_issues #1–#2. Proposal: `UNIQUE NULLS NOT DISTINCT` + 5 category-level rows. Decide in Phase 3.
