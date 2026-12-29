# Contracts — files, model export, HTTP APIs

> Every interface between modules. If you change a shape, update it here first.

## 1. Data files

### `data/processed/clean_sample.parquet`
| Column | Type | Notes |
|---|---|---|
| term_id | str | `T_0000001` stable |
| text | str | cleaned sentence |
| domain | str | normalised registrable domain |
| tld | str | |
| tranco_rank | Int64 (nullable) | |
| popularity_band | str | `Top 1K` / `1K-10K` / `10K-50K` / `50K-100K` / `Not ranked` |
| source | str | `ShopTC-100K` / `India` |
| kw_candidate | bool | |
| kw_matches | str | `|`-joined matched keyword labels (`src/keywords.py`), empty if none |
| word_count | int | 5–120 |
| text_hash | str | blake2b-64 of lowercase text (dedupe / leakage checks) |
| para_idx, sent_idx | int | row in the raw CSV + sentence position (traceability) |

Corpus is deduplicated **per site**; the same text can appear on several sites (D-10).

### `data/label_pool.csv`
`term_id, text, domain, tranco_rank, popularity_band, kw_candidate, kw_matches, word_count, pool_source (keyword|random), overlap (bool)`

### Label sheets (Phase 2)
`id, text, domain, label, category, type, annotator, notes` (`id` = term_id; `type` = code like `PP2`;
`pool_source` and `kw_matches` hidden from annotators)

### `data/labeled/tricklabel_v1.csv` (frozen, written by `scripts/labeling.py freeze`)
`term_id, text, domain, tranco_rank, popularity_band, word_count, kw_candidate, pool_source, overlap,
label (0/1), category, term_type (code e.g. PP2, nullable), role (practice|overlap|single),
annotators (e.g. DS+PT), resolved_in_review (bool), split (train|val|test)`

### `data/labeling/` (committed)
`assignment.csv` (term_id, annotator, role) · `sheets/` blank · `filled/` completed sheets ·
`review.csv` (disagreements + unsure, with `final_*` columns) · `agreement.json` (κ)

### Predictions file (notebooks → ETL)
`data/processed/predictions_<Model>.parquet` (or `.csv`), `<Model>` ∈ `dim_model.model_name` (not GroundTruth).
Columns: `term_id, pred_label (0/1), pred_category (exact category string), pred_type (type code e.g. PP2,
nullable), confidence (0–1, nullable)`. The run date is the ETL run date. The ETL rejects with a reason (logged):
duplicate/missing term_id, label not 0/1, unknown category, label↔category contradiction, type not in its
category, confidence outside [0,1], term not in the loaded corpus.

### Warehouse objects (sql/01_schema.sql, 04_materialized_views.sql)
- Tables: `dim_website (… full_coverage)`, `dim_popularity (… sort_order)`, `dim_category (… type_code,
  is_unfavorable)`, `dim_model`, `dim_term (… label_split)`, `dim_date`, `fact_term_detection`, `app_config`.
- `app_config.best_model` = model the OLAP queries / app use (`Rules` until Phase 6).
- Views: `v_fact_best` (facts of best model), `v_fact_wide` (all names resolved).
- Materialized views read by the web app: `mv_band_prevalence`, `mv_category_counts`, `mv_site_summary`,
  `mv_model_quality` (test split only). Refresh: `python -m etl.etl_pipeline --refresh`.

## 2. Allowed category values (exact strings)

```
Purchase & Billing
Post-Purchase
Termination & Account Recovery
Legal
Not Unfavorable
```
Popularity bands (exact): `Top 1K`, `1K-10K`, `10K-50K`, `50K-100K`, `Not ranked`.
Model names (exact): `GroundTruth`, `Rules`, `NB`, `LR`, `SVM`, `DistilBERT` (+ optional `LegalBERT`, `LLM-ZeroShot`, `LLM-ZeroShot-Tax`).

## 3. `model.json` (LR export for the web app)

```jsonc
{
  "version": "lr-v1",                 // bump on every re-export
  "created": "2027-02-16",
  "tfidf": {
    "lowercase": true,
    "token_pattern": "(?u)\\b\\w\\w+\\b",
    "ngram_range": [1, 2],
    "sublinear_tf": true,
    "norm": "l2",
    "vocab": ["refund", "non refundable", ...],   // index = feature id
    "idf":   [3.21, 5.87, ...]                    // same length as vocab
  },
  "binary": {
    "coef": [0.12, 2.41, ...],                    // length = vocab
    "intercept": -1.73,
    "threshold": 0.50                             // chosen on validation
  },
  "category": {
    "classes": ["Legal", "Not Unfavorable", "Post-Purchase", "Purchase & Billing", "Termination & Account Recovery"],
    "coef": [[...], ...],                         // classes × vocab (may be sparse: {idx: w})
    "intercept": [ ... ]
  },
  "severity": { "Purchase & Billing": 2, "Post-Purchase": 2, "Termination & Account Recovery": 2, "Legal": 3, "Not Unfavorable": 0 },
  "metrics": { "test_f1": null, "test_fpr": null }
}
```
Note: sklearn orders `classes_` alphabetically — export `classes` from `model.classes_`, never hand-write.

## 4. HTTP API (Next.js on Vercel)

### `POST /api/scan`
Request: `{ "text": string }` — max `SCAN_MAX_CHARS` (default 50,000).
Response 200:
```json
{
  "model": "lr-v1",
  "sentences": [
    {
      "index": 0,
      "text": "All sales are final.",
      "label": 1,
      "confidence": 0.93,
      "category": "Post-Purchase",
      "category_confidence": 0.81,
      "top_words": [{ "term": "sales are", "weight": 0.42 }, { "term": "final", "weight": 0.37 }]
    }
  ],
  "summary": {
    "total": 12, "flagged": 3,
    "by_category": { "Post-Purchase": 2, "Legal": 1 },
    "trick_score": 7
  }
}
```
Errors: `400 {error:"text required"}`, `413 {error:"text too long", max: 50000}`.

### `GET /api/stats?view=band|category|models`
- `band` → rows of `mv_band_prevalence`: `{band_name, rank_min, websites, websites_with_unfav, pct}`
- `category` → `mv_category_counts`: `{category_name, term_type, n}`
- `models` → model comparison on labeled set: `{model_name, precision, recall, f1, fpr}`
Response: `{ "view": "...", "model": "DistilBERT", "rows": [...], "generated_at": "..." }`

### `GET /api/sites?limit=20&band=10K-50K`
`{ "sites": [{ "domain", "band", "total_terms", "flagged_terms", "trick_score", "flagged": [{ "text", "category", "confidence" }] }] }`

### `GET /api/health`
`{ "ok": true, "db": "connected" | "error", "model": "lr-v1" }`

### `POST /api/fetch` (optional)
Request `{ "url": string }` → `{ "text": string, "source_url": string }` or `{ error }`. SSRF guards required (open_issues.md #15).
