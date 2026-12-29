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

### D-9 · 2026-12-29 · Accepted — Keep all 23 term types from Table 2
Context: paper text says "22 types", Table 2 prints 23 named rows (23rd = catch-all "Other Legal Unfavorable
Financial Term"). Decision: keep all 23 with codes PB1–PB6, PP1–PP10, TA1–TA3, LG1–LG4 (`src/taxonomy.py`).
Consequence: `dim_category` gets 23 type rows + category-level rows; mention the discrepancy in the report.

### D-10 · 2026-12-29 · Accepted — Dedupe per site in the corpus, globally only in the labeling pool
Context: plan said "dedupe per site and global". Global dedupe would delete a template sentence from every site
but the first, breaking "% of sites with ≥1 unfavorable term". Decision: corpus dedupes per site (`text_hash`
kept); labeling pool dedupes globally (no double labeling, no train/test leakage).

### D-11 · 2026-12-29 · Accepted — Sentence-split paragraphs; repair mojibake; English-only
Context: ShopTC rows are paragraphs, contain mojibake and some non-English text. Decision: regex
`split_sentences()` (simple enough to mirror in TS), `ftfy` for mojibake, straight quotes everywhere,
stopword/ASCII `is_english()` heuristic (no extra dependency). Consequence: the web app splitter must match.

### D-12 · 2026-12-29 · Accepted — Working sample = all of ShopTC split 1
Context: plan suggested 500–1,000 sites / 100k–250k sentences. Split 1 gives 1,967 sites / 407k sentences,
processed in ~3.4 min locally. Decision: use all of split 1 locally (more sites per popularity band for RQ4);
Neon gets a capped demo subset (D-4). Revisit if DistilBERT batch prediction on Colab is too slow.

### D-13 · 2026-12-29 · Accepted — Random half of the pool drawn from the whole corpus
Decision: the 600 random sentences are sampled from all sentences (keyword candidates included), not only
non-candidates, so the random half is an unbiased corpus sample for measuring filter misses and pool bias.

### D-14 · 2026-12-29 · Accepted — Two annotators, Excel sheets, unmarked overlap
Context: team labels with two people (PT, DS). Decision: both label the 200 overlap rows; 980 remaining
rows split 490/490; 20 practice rows labeled together count as consensus labels. Sheets are Excel files
with dropdowns (also import into Google Sheets); overlap rows are mixed in and unmarked to keep the two
labelings independent. Pool provenance (`pool_source`, `kw_matches`) is hidden from annotators.
Freeze refuses to run with unresolved review rows and never overwrites `tricklabel_v1.csv`.

### D-6 · 2026-12-29 · Proposed — Fix NULL term_type uniqueness
See open_issues #1–#2. Proposal: `UNIQUE NULLS NOT DISTINCT` + 5 category-level rows. Decide in Phase 3.
