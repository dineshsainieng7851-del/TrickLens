# Architecture — TrickLens

> High-level view: components, boundaries, data flow, technology choices.
> Detailed internals (schema, algorithms, API internals) live in [system_design.md](system_design.md).
> Source of truth for scope: [../project.md](../project.md).

## 1. One-paragraph summary

TrickLens detects **unfavorable financial terms** (hidden fees, auto-renewals, no-refund rules,
forced arbitration, …) in shopping-site Terms & Conditions. It reproduces the WWW 2025 paper
*"Harmful Terms and Where to Find Them"* (Tsai et al.) using **free, open models** instead of a
fine-tuned GPT-4o, adds a **star-schema data warehouse with OLAP**, **explainability**, and a
**free live demo** (Vercel + Neon). Total cost: ₹0. Course: CSS321 DWDM minor project.

## 2. Component map

```
 DATA SOURCES ──► OFFLINE PIPELINE (Python) ─────────────────► ARTIFACTS ──► ONLINE (Vercel)
                                                                              
 ShopTC-100K      src/data_prep.py   clean/split/dedupe/kw     model.json  ─► /api/scan (TS, no Python)
 (HF, MIT)        src/labeling.py    pool → sheets → kappa      (LR TF-IDF)   
 Tranco list      etl/etl_pipeline   dims → facts (batches)                    
 TrickLabel       src/models_*.py    rules/NB/LR/SVM/DistilBERT   ONNX (opt) ─► browser (transformers.js)
 India set (opt)  src/analysis.py    batch predict, topics, LIME              
                         │                                                    
                         ▼                                                    
              PostgreSQL star schema  ── local (full sample) ──┐              
                                       └─ Neon (demo sample) ──┴─ MVs ──► /api/stats, /api/sites
```

## 3. Layers and responsibilities

| Layer | Where it runs | Owns | Must NOT do |
|---|---|---|---|
| **Data prep** | Colab / local Python | Load ShopTC, clean, length-filter, dedupe, Tranco join, popularity band, keyword flag, label pool | Write to DB directly (ETL does that) |
| **Labeling** | Google Sheets + `src/labeling.py` | Export/import sheets, merge annotators, kappa, freeze `tricklabel_v1.csv` | Change test labels after training starts |
| **ETL** | Local Python (SQLAlchemy) | Validate → load dims → load facts → refresh MVs → audit log | Train models, contain business logic beyond mapping/validation |
| **Mining** | Colab (free T4) | Train/evaluate models, batch-predict, topic model, LIME, export model.json / ONNX | Read from Neon for training (use local files) |
| **Warehouse** | Local Postgres 16 + Neon | Star schema, indexes, OLAP SQL, materialized views | Hold the full 1.8M-term corpus on Neon (free-tier storage) |
| **Web app** | Vercel (Next.js, TS) | Scan text with LR-in-JSON, read MVs, render dashboard | Run Python, write to the DB, call paid APIs |

## 4. Key architectural decisions (summary — full log in [decisions.md](decisions.md))

1. **Deployed model = Logistic Regression exported to JSON**, scored in TypeScript. Tiny, exact,
   explainable, fits a serverless function. DistilBERT is the *analysis* model (warehouse facts),
   optionally in-browser via ONNX.
2. **Star schema** (not snowflake): one fact table `fact_term_detection`, grain = one term × one model.
   Ground truth stored as model `GroundTruth`.
3. **Two DB targets, same schema:** local Postgres holds the full working sample; Neon holds a
   demo-size sample + materialized views. Selected by `DATABASE_URL`.
4. **Web app is read-only** against the warehouse; it only reads materialized views.
5. **No live dependency for the demo:** Sample Sites page is served from the warehouse; URL fetch is optional.

## 5. Data flow (end to end)

1. `load_shoptc()` → `clean_text()` → `split_and_filter()` → `load_tranco()` + `assign_popularity_band()`
   → `keyword_filter()` → `data/processed/clean_sample.parquet`
2. `build_label_pool()` → `export_label_sheet()` → humans label → `import_labels()` →
   `merge_annotators()` → `compute_kappa()` → `data/labeled/tricklabel_v1.csv`
3. ETL: dims (website, popularity, category, model, term, date) → `load_facts(GroundTruth)`
4. Train baselines + DistilBERT on TrickLabel train/val; evaluate on test → `load_facts(<model>, is_labeled=True)`
5. `batch_predict()` best model on full working sample → `load_facts(<model>, is_labeled=False)`
6. `refresh_views()` → OLAP Q1–Q10 → charts
7. `export_lr_to_json()` → `web/` → deploy to Vercel; ETL demo sample → Neon

## 6. Technology stack

| Concern | Choice |
|---|---|
| Language (offline) | Python 3.10+ |
| Data | pandas, numpy, pyarrow (parquet) |
| Classic ML | scikit-learn (TfidfVectorizer, MultinomialNB, LogisticRegression, LinearSVC) |
| DL | PyTorch + HF transformers (`distilbert-base-uncased`), optional `optimum` → ONNX |
| Topics | TF-IDF + NMF/KMeans; optional sentence-transformers (all-MiniLM-L6-v2) + BERTopic |
| Explainability | LR coefficients, `lime` |
| DB | PostgreSQL 16 local; Neon serverless Postgres; SQLAlchemy + psycopg2 |
| Web | Next.js (App Router) + React + Tailwind + Recharts; `@neondatabase/serverless` |
| Hosting | Vercel Hobby, GitHub, (opt.) Hugging Face Hub for ONNX |

## 7. Trust boundaries & security

- `DATABASE_URL` only in Vercel env vars / local `.env` (gitignored). Web app uses a **read-only role**.
- `/api/scan` input capped (~50k chars); no persistence of user-pasted text.
- `/api/fetch` (optional) is an SSRF surface: allow only `http(s)`, block private IP ranges, timeout, size cap.
- Dataset licences cited: ShopTC-100K (MIT), Tranco (cite list ID + date).
