# System Design — TrickLens

> Detailed internals. Read [architecture.md](architecture.md) first for the big picture.
> Interfaces/IO shapes are in [api_contracts.md](api_contracts.md).

---

## 1. Taxonomy & label model

- 4 categories + "Not Unfavorable": **Purchase & Billing**, **Post-Purchase**,
  **Termination & Account Recovery**, **Legal**, **Not Unfavorable**.
- 23 term types, names exactly as in the paper's Table 2 (text says 22; see D-9), codes PB1–PB6,
  PP1–PP10, TA1–TA3, LG1–LG4 in `src/taxonomy.py`; definitions in `docs/labeling_guide.md`.
- Per sentence: `label` ∈ {0,1}; `category` ∈ the 5 values; `term_type` optional.
- Invariant: `label = 0 ⇔ category = "Not Unfavorable"`.

## 2. Data preparation (`src/data_prep.py`)

| Step | Rule |
|---|---|
| Load | ShopTC-100K split CSV, columns `url`, `paragraph` (verified). Rows are **paragraphs**. Optional site sampling by `n_sites`, seed 42 |
| Clean | ftfy (mojibake) → HTML unescape + tag strip → NFKC → straight quotes → drop invisible/control chars → collapse whitespace |
| Split | `split_sentences()` regex on `.!?` + space + capital/digit/quote, protecting abbreviations (e.g., Inc., U.S.) |
| Filter | Keep 5 ≤ word_count ≤ 120; keep `is_english()` |
| Dedupe | Per site (paragraphs, then sentences by `text_hash`). Global dedupe only in the labeling pool (D-10) |
| Domain | Normalise `url` → registrable domain (lowercase, strip `www.`, scheme, path); `tld` = last label |
| Tranco | Join on domain → `tranco_rank` (nullable) |
| Band | `Top 1K` (1–1,000), `1K-10K` (1,001–10,000), `10K-50K` (10,001–50,000), `50K-100K` (50,001–100,000), `Not ranked` (null or >100K) |
| Keyword | `kw_candidate` = any keyword from list (case-insensitive, word-boundary regex) |
| IDs | `term_id = "T_" + zero-padded 6–7 digit` sequence, stable across runs (assign after dedupe, sorted by domain+original index) |

Keyword list (starting point, extend during EDA): see project.md §13.2. Store it in
`src/keywords.py` (single source used by `keyword_filter()` **and** `rule_baseline()`).

## 3. Labeling (`src/labeling.py`)

- Pool: ~600 `kw_candidate` + ~600 random non-candidates → 1,200 rows, shuffled, seed 42.
- Overlap set: 200 sentences labeled independently by 2 annotators → Cohen's κ (binary label and category).
- Sheet columns: `id, text, domain, label, category, type, annotator, notes`.
- `import_labels()` validates: label ∈ {0,1}, category in allowed set, invariant above, no blank ids.
- Split: stratified 70/15/15 on `category` (fallback to `label` if a class is too small), seed 42.
  Write split column into `tricklabel_v1.csv` so every notebook uses the identical split.
- **Freeze rule:** after first model training, `tricklabel_v1.csv` test rows never change. Fixes go to `v2` with a changelog.

## 4. Warehouse (star schema)

DDL: project.md §14.3 → `sql/01_schema.sql`. Summary:

| Table | Key | Notes |
|---|---|---|
| `dim_website` | `website_id` SERIAL, `domain` UNIQUE | `tld`, `market` (Global / India) |
| `dim_popularity` | `popularity_id`, `band_name` UNIQUE | 5 fixed rows with `rank_min/max` |
| `dim_category` | `category_id`, UNIQUE(category_name, term_type) | `severity` 0–3 (our rating) |
| `dim_model` | `model_id`, `model_name` UNIQUE | GroundTruth, Rules, NB, LR, SVM, DistilBERT |
| `dim_term` | `term_id` VARCHAR PK | `text`, `word_count`, `kw_candidate` |
| `dim_date` | `date_id` INT (YYYYMMDD) | month/quarter/year |
| `fact_term_detection` | `detection_id` BIGSERIAL, UNIQUE(term_id, model_id) | true/pred label & category, confidence, is_correct, is_labeled |

**Grain:** one term × one model. `is_labeled` separates accuracy rows from prevalence rows.

⚠️ Known schema issues to fix when writing `01_schema.sql` — see [open_issues.md](open_issues.md) #1–#3
(NULL `term_type` breaks the UNIQUE/ON CONFLICT dedupe; category-only predictions need category-level rows).

Indexes: model_id, website_id, popularity_id, pred_category_id (+ consider composite
`(model_id, pred_label)` since nearly every OLAP query filters on both).

## 5. ETL (`etl/etl_pipeline.py`)

Order: `create_schema` → `load_dim_popularity` → `load_dim_category` → `load_dim_model` →
`load_dim_date` → `load_dim_website` → `load_dim_term` → `load_facts` (per model) → `refresh_views` → `audit_counts`.

- Dims: `INSERT … ON CONFLICT DO NOTHING`; then read back surrogate keys into dicts.
- Facts: map natural keys → surrogate keys in pandas; reject rows with missing keys (log reason);
  bulk insert in batches of 5,000 (`psycopg2.extras.execute_values` or `COPY` for speed);
  `ON CONFLICT (term_id, model_id) DO NOTHING` → incremental by construction.
- `is_correct = (pred_label = true_label)` only when `true_label` is not null.
- Validation failures never silently drop: count + reason → `etl/etl_log.txt`.
- Target chosen by `DATABASE_URL` env var. Neon load = demo-size subset (see [deployment.md](deployment.md)).

## 6. Mining pipeline

### 6.1 Classic (`src/models_classic.py`)
- TF-IDF: word 1–2 grams, `min_df=2`, `max_features=30000`, `sublinear_tf=True`, lowercase.
  **Pin `token_pattern`, `norm='l2'`, `smooth_idf=True`, `stop_words=None`** explicitly — the TS
  re-implementation must match exactly (see §7).
- Models: MultinomialNB (tune alpha), LogisticRegression (`class_weight="balanced"`, tune C,
  `solver="liblinear"` or `lbfgs`), LinearSVC (`class_weight="balanced"`, tune C).
- Selection: positive-class F1 via 5-fold stratified CV on train; final numbers once on test.
- Category model: multinomial LR over 5 classes (incl. Not Unfavorable).

### 6.2 DistilBERT (`src/models_dl.py`)
- `distilbert-base-uncased`, max_len 128, lr 2e-5, batch 16, 3–4 epochs, wd 0.01, seed 42.
- Imbalance: weighted CE (custom Trainer `compute_loss`) or oversample positives.
- Early-stop / best checkpoint on val positive-F1. Checkpoints to Google Drive each epoch.
- Binary + 5-class heads (two fine-tunes, or binary then category).

### 6.3 Analysis (`src/analysis.py`)
- `batch_predict` on full working sample (100k+ sentences), GPU batch 64, fp16.
- Topics: Method A TF-IDF → NMF/KMeans (k 8–15); Method B MiniLM embeddings → BERTopic.
  Output cluster × category table.
- Explainability: LR top ± coefficients overall & per class; LIME on 10 DistilBERT examples
  (5 correct, 5 wrong), fixed `random_state`.

## 7. `/api/scan` scoring algorithm (TypeScript, no Python)

Must reproduce sklearn `TfidfVectorizer` + `LogisticRegression.predict_proba` exactly:

1. `splitSentences(text)`: regex split on `(?<=[.!?])\s+(?=[A-Z0-9"“(])` + newlines; drop < 5 words; cap 1,000 sentences.
2. Preprocess like training: same `clean_text` rules → lowercase.
3. Tokenise with the **same regex** as sklearn's default `token_pattern` `(?u)\b\w\w+\b`
   (JS: `/\b[\p{L}\p{N}_]{2,}\b/gu`) — single-char tokens are dropped.
4. n-grams: unigrams + bigrams formed from adjacent **kept** tokens, joined by a single space.
5. tf → `1 + ln(tf)` (sublinear) for terms present in `vocab`; × `idf[j]`; L2-normalise.
6. Binary: `p = sigmoid(w·x + b)`; flag if `p ≥ threshold` (threshold stored in model.json, chosen on val).
7. Category (only if flagged): `softmax(W·x + b)` over the 5 classes; if argmax = Not Unfavorable, show next-best non-None.
8. Reason words: top-k features by `w_j · x_j` (positive contributions), map index → n-gram.
9. **Parity test:** a fixture of ~50 sentences with Python probabilities committed to `web/tests/`;
   TS must match within 1e-6.

Model is loaded once at module scope (cold start only), not per request.

## 8. Web app

Pages: Landing, Scanner, Results, Sample Sites, Dashboard, About.
API routes: `/api/scan` (POST), `/api/stats` (GET), `/api/sites` (GET), `/api/health` (GET), `/api/fetch` (opt).
Shapes in [api_contracts.md](api_contracts.md).

- **Trick Score:** Σ severity of flagged clauses + counts by category (severity from `dim_category`, mirrored in model.json).
- Labels in UI must say which model produced them: Scanner = LR (live); Dashboard/Sample Sites = DistilBERT (precomputed).
- Mobile-first layout (NFR6).

## 9. Failure handling

| Failure | Behaviour |
|---|---|
| Neon cold start | `/api/health` warms it; client shows skeletons; 10 s timeout then friendly error |
| Neon down | Dashboard falls back to a static JSON snapshot of MVs bundled at build time |
| Text too long | 413 with message; client pre-validates length |
| No sentences found | 200 with empty list + hint |
| URL fetch blocked | Error message + suggest paste mode / Sample Sites |
