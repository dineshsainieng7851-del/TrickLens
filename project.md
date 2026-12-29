# TrickLens 🔍
### Detecting Unfavorable Financial Terms in E-commerce Terms & Conditions using Data Warehousing and Text Mining

**Subject:** CSS321 – Data Warehousing and Data Mining (Minor Project)
**Tagline:** An X-ray for the fine print. TrickLens finds the hidden fees, no-refund rules and auto-renew traps buried in shopping websites' Terms & Conditions.
**Cost:** ₹0. Every tool, dataset and hosting service in this plan is free.
**Deployment:** Vercel (web app + API) + Neon (serverless PostgreSQL data warehouse)

---

## Table of Contents
1. [Project Summary](#1-project-summary)
2. [Base Research Paper](#2-base-research-paper)
3. [Compliance with CSS321 Guidelines](#3-compliance-with-css321-guidelines)
4. [Problem Statement](#4-problem-statement)
5. [Research Questions](#5-research-questions)
6. [Novelty: What We Add Beyond the Paper](#6-novelty-what-we-add-beyond-the-paper)
7. [Taxonomy of Unfavorable Financial Terms](#7-taxonomy-of-unfavorable-financial-terms)
8. [System Architecture](#8-system-architecture)
9. [Requirements](#9-requirements)
10. [Free Tools and Services (Complete List)](#10-free-tools-and-services-complete-list)
11. [Datasets](#11-datasets)
12. [Phase-wise Plan](#12-phase-wise-plan)
13. [Labeling Workflow](#13-labeling-workflow)
14. [Data Warehouse Design](#14-data-warehouse-design)
15. [ETL Pipeline](#15-etl-pipeline)
16. [OLAP Queries](#16-olap-queries)
17. [Data Mining: Models](#17-data-mining-models)
18. [Evaluation Plan](#18-evaluation-plan)
19. [Topic Modeling / Clustering](#19-topic-modeling--clustering)
20. [Explainability](#20-explainability)
21. [TrickLens Web App](#21-tricklens-web-app)
22. [Deployment on Vercel + Neon](#22-deployment-on-vercel--neon)
23. [Functions Reference (Module by Module)](#23-functions-reference-module-by-module)
24. [Repository Structure](#24-repository-structure)
25. [Timeline Mapped to College Deadlines](#25-timeline-mapped-to-college-deadlines)
26. [Team Work Split](#26-team-work-split)
27. [Deliverables Checklist](#27-deliverables-checklist)
28. [Risks and Mitigations](#28-risks-and-mitigations)
29. [Viva Preparation](#29-viva-preparation)
30. [Literature Review Papers (15)](#30-literature-review-papers-15)

---

## 1. Project Summary

Online shops' Terms & Conditions (T&Cs) often hide clauses that cost customers money: hidden fees, auto-renewing subscriptions, strict no-refund policies, restocking fees, store-credit-only refunds, forced arbitration and class-action waivers. Almost nobody reads them.

The base paper (Tsai et al., WWW 2025) built a large dataset of shopping-site T&Cs and detected such clauses with a **fine-tuned GPT-4o**, which is paid and closed.

**TrickLens** reproduces and extends this work for free:
1. **Labels** a sample of T&C sentences using the paper's taxonomy (keyword pre-filter + manual labeling by the team).
2. **Detects** unfavorable financial terms with free models: keyword rules, TF-IDF + classic ML, and fine-tuned DistilBERT.
3. **Classifies** each flagged clause into its category (Purchase & Billing, Post-Purchase, Termination & Account Recovery, Legal).
4. **Explains** why a clause was flagged (important words).
5. **Stores** all terms, websites, popularity ranks and predictions in a **star-schema data warehouse** on Neon and answers questions with **OLAP**, e.g. *"Do less popular websites hide more unfavorable terms?"*
6. **Demos** everything in a web app on Vercel: paste T&C text and the risky clauses light up.

---

## 2. Base Research Paper

| Field | Details |
|---|---|
| Title | Harmful Terms and Where to Find Them: Measuring and Modeling Unfavorable Financial Terms and Conditions in Shopping Websites at Scale |
| Authors | Elisa Tsai, Neal Mangaokar, Boyuan Zheng, Haizhong Zheng, Atul Prakash (University of Michigan) |
| Venue | Proceedings of the ACM Web Conference 2025 (WWW '25), Sydney, Australia, 28 Apr – 2 May 2025 |
| Venue rank | **A\* conference** (WWW is listed as A\* in the CSS321 Annexure, Domains 3 and 4) |
| Year | 2025 |
| DOI | 10.1145/3696410.3714573 (https://doi.org/10.1145/3696410.3714573) |
| PDF | https://dl.acm.org/doi/pdf/10.1145/3696410.3714573 (backup: https://arxiv.org/pdf/2502.01798) |
| Dataset | ShopTC-100K: https://huggingface.co/datasets/eltsai/ShopTC-100K (MIT licence) |
| Pipeline code | TermMiner: https://github.com/eltsai/term_miner |

**What the paper does (in our own words):**
- **TermMiner:** collects T&Cs from shopping websites in the Tranco top-100K list, splits them into terms (sentences), and uses topic modeling to discover kinds of unfavorable terms.
- **ShopTC-100K:** about 1.8 million terms from roughly 8,000 shopping websites.
- **Taxonomy:** 22 types of unfavorable financial terms in 4 categories.
- **TermLens:** an LLM-based detector (fine-tuned GPT-4o performed best) delivered as a browser plugin.
- **Findings:** about 42% of shopping websites contain at least one unfavorable financial term; such terms are more common on less popular websites; existing scam-detection tools mostly do not flag them.

**Our relationship to the paper:** We reproduce its detection task with **free, open models** and **our own labeled sample**, then extend it with a data warehouse, OLAP analysis, explainability and a free deployed demo (Section 6).

---

## 3. Compliance with CSS321 Guidelines

| Guideline | Where covered |
|---|---|
| 2(a) Recent paper in data mining / data warehousing | Text mining, classification, topic modeling of 1.8M terms (Sec. 2, 17, 19) |
| 2(b) Q1 journal **or** A\* conference | WWW 2025 is A\* (Annexure lists it) |
| 2(e) 2024 onwards | 2025 |
| 3(a) Critical analysis of the paper | Sec. 29.1 + report chapter |
| 3(b) Star/snowflake schema, ETL, OLAP | Sec. 14, 15, 16 |
| 3(c) Reproducible or novel implementation | Sec. 17 (reproduction) + Sec. 6 (novelty) |
| 3(d) At least one baseline | Keyword rules, TF-IDF + NB/LR/SVM vs DistilBERT (Sec. 17–18) |
| 3(e) Strengths, limitations, future work | Sec. 29 + report |
| 4 Themes | (a) DW/ETL/OLAP, (b) preprocessing, (c) classification, (e) clustering, (i) text mining, (j) web mining |
| 6(a)(i) 10–15 paper literature review (MUST) | Sec. 30 |
| 9(b) Open-source tools | Sec. 10 |
| 9(c) Reproducible code, dataset source + licence | Sec. 11, 24 |
| 9(d) Notebook with markdown + SQL scripts (schema, loading, OLAP) | Sec. 24, 27 |
| Annexure: verify current rank | Screenshot from https://portal.core.edu.au/conf-ranks/ (search "WWW" / "The Web Conference") |

---

## 4. Problem Statement

Shopping websites' T&Cs contain clauses with direct financial consequences for customers, but they are long, legal and rarely read. Detecting these clauses automatically is possible with large commercial LLMs (as in the base paper), but such models are **paid, closed and not reproducible** by students, small regulators or consumer groups. In addition, there is **no analytical layer** that lets us ask aggregate questions about *where* and *how often* such clauses appear.

**Goal:** Build a free, reproducible system that (i) detects and categorises unfavorable financial terms in shopping T&Cs using open models, (ii) compares classic ML against transformer models, (iii) explains its decisions, and (iv) stores everything in a data warehouse for OLAP analysis of prevalence by website popularity and term category.

---

## 5. Research Questions

- **RQ1 (Reproduction):** How well do free models (keyword rules, TF-IDF + NB/LR/SVM, DistilBERT) detect unfavorable financial terms compared with the paper's reported results?
- **RQ2 (Category):** How accurately can free models assign the correct category (4 classes)?
- **RQ3 (Labeling):** How consistent are labels between two team annotators (agreement, Cohen's kappa)?
- **RQ4 (Warehouse / OLAP):** Using our warehouse, do less popular websites contain more unfavorable terms, as the paper found? Which categories dominate?
- **RQ5 (Explainability):** Which words drive the model's decisions, and do they match legal intuition?
- **RQ6 (Optional, India extension):** Do models trained on global shopping T&Cs work on T&Cs from Indian shopping websites?

---

## 6. Novelty: What We Add Beyond the Paper

| # | Novelty | Why it matters | In base paper? |
|---|---|---|---|
| **N1** | **Free, open-model reproduction** (TF-IDF + ML, DistilBERT) instead of fine-tuned GPT-4o | Anyone can run it at ₹0; shows how far small models get | ❌ (GPT-4o) |
| **N2** | **New labeled sample with measured inter-annotator agreement** | The public dataset has no labels; ours makes evaluation reproducible | ❌ |
| **N3** | **Analytics data warehouse (star schema on Neon) + OLAP** | Prevalence by popularity, category, type; core DWDM contribution | ❌ |
| **N4** | **Explainability** (LR coefficients + LIME on DistilBERT) | Shows *why* a clause is risky | ❌ |
| **N5** | **Free deployed demo** (Vercel + Neon) with in-browser or lightweight inference | Paper's tool depends on a paid backend | ❌ |
| *N6 (optional)* | **Indian T&C test set** (20–30 Indian shopping sites) | Market generalisation, unique local data | ❌ |

**One-line novelty for viva:** *"The paper needed a paid, fine-tuned GPT-4o. We built a free version with open models and our own labeled sample, and added a data warehouse with OLAP analysis and a free live demo."*

---

## 7. Taxonomy of Unfavorable Financial Terms

Use the paper's taxonomy: **4 categories, 22 types**. Copy the exact 22 type names and definitions from the paper's taxonomy table into `docs/labeling_guide.md` during Phase 1. Examples per category:

| Category | Example types | Example clause (illustrative) |
|---|---|---|
| **Purchase & Billing** | Hidden fees, auto-renewing subscriptions, retroactive price increases | "Your subscription renews automatically each month unless cancelled 30 days in advance." |
| **Post-Purchase** | No refunds, refund restrictions (store credit only), return shipping costs, restocking fees | "All sales are final. Refunds are issued as store credit only." |
| **Termination & Account Recovery** | Reactivation fees, loss of digital assets on termination/inactivity | "Unused balances are forfeited if the account is inactive for 12 months." |
| **Legal** | Forced arbitration, class-action waivers, fees for legal document requests | "You agree to resolve disputes through binding arbitration and waive class actions." |
| **Not Unfavorable** | Normal terms | "Orders usually ship within 2 business days." |

**Labels we store per sentence:**
- `label`: 1 = unfavorable, 0 = not unfavorable
- `category`: one of the 4 categories (or `None`)
- `term_type`: one of the 22 types (optional; use if time allows, otherwise category only)

---

## 8. System Architecture

```
 ┌─────────────────────────────────────────────────────────────────────┐
 │ DATA SOURCES (all free)                                             │
 │  ShopTC-100K (Hugging Face, MIT)   Tranco top-sites list (free)     │
 │  Our labeled sample                (Optional) Indian T&C test set   │
 └───────────────────────────────┬─────────────────────────────────────┘
                                 │
 ┌───────────────────────────────▼─────────────────────────────────────┐
 │ ETL (Python, Colab/local)                                           │
 │  extract → clean → split/dedupe → keyword filter → join Tranco rank │
 │  → assign popularity band → load to PostgreSQL                      │
 └───────┬──────────────────────────────┬──────────────────────────────┘
         │                              │
 ┌───────▼───────────────┐   ┌──────────▼───────────────────────────┐
 │ LABELING              │   │ DATA WAREHOUSE (Neon Postgres, free) │
 │ keyword filter →      │   │ star schema: fact_term_detection +   │
 │ manual labeling →     │   │ 6 dimensions, materialized views     │
 │ kappa                 │   │ OLAP queries                         │
 └───────┬───────────────┘   └──────────▲──────────────┬────────────┘
         │                              │ predictions  │ OLAP results
 ┌───────▼──────────────────────────────┴──┐           │
 │ MINING (Google Colab, free GPU)         │           │
 │ keyword rules, TF-IDF + NB/LR/SVM,      │           │
 │ DistilBERT, topic modeling, LIME        │           │
 │ exports: model JSON / ONNX              │           │
 └───────┬─────────────────────────────────┘           │
         │ model files                                 │
 ┌───────▼─────────────────────────────────────────────▼────────────┐
 │ TRICKLENS WEB APP (Vercel, free Hobby plan)                      │
 │ Next.js frontend + API routes                                    │
 │  /api/scan   → lightweight model (TF-IDF+LR weights in JSON)     │
 │  /api/stats  → OLAP results from Neon                            │
 │  optional: DistilBERT in the browser (transformers.js + ONNX)    │
 └──────────────────────────────────────────────────────────────────┘
```

---

## 9. Requirements

### 9.1 Functional requirements
| ID | Requirement |
|---|---|
| FR1 | Download and load a sample of ShopTC-100K (sentences + website domain) |
| FR2 | Clean text (whitespace, HTML remnants, unicode), drop duplicates and very short/long sentences |
| FR3 | Join each website to its Tranco popularity rank and assign a popularity band |
| FR4 | Keyword pre-filter to find candidate unfavorable terms + a random sample of normal terms |
| FR5 | Manual labeling of the pool with the taxonomy by the team |
| FR6 | Compute agreement between two annotators with Cohen's kappa |
| FR7 | Load all data into a PostgreSQL star schema through an ETL pipeline |
| FR8 | Train and evaluate at least 5 models (rules, NB, LR, SVM, DistilBERT) for binary detection |
| FR9 | Train category classifier (4 classes) |
| FR10 | Topic modeling / clustering of unfavorable terms |
| FR11 | Explain predictions (LR top words, LIME for DistilBERT) |
| FR12 | Write model predictions back to the warehouse as facts |
| FR13 | Run OLAP queries: roll-up, drill-down, slice, dice, cube, ranking |
| FR14 | Web app: paste T&C text → sentences split → each risky clause highlighted with category, confidence and reason words |
| FR15 | Web app: "Sample sites" mode showing pre-scanned websites from the warehouse |
| FR16 | Web app: dashboard with OLAP charts (prevalence by popularity band, category, type) |
| FR17 | (Optional) URL mode: fetch a T&C page server-side and scan it (best effort) |

### 9.2 Non-functional requirements
| ID | Requirement |
|---|---|
| NFR1 | **₹0 cost**: only free tiers and open-source software |
| NFR2 | Reproducible: fixed seeds (42), `requirements.txt`, documented steps |
| NFR3 | Scan of a typical T&C page (≈200 sentences) returns in < 3 s on Vercel |
| NFR4 | Warehouse sample fits Neon's free storage (see Sec. 22.3) |
| NFR5 | Dataset sources and licences cited |
| NFR6 | Works on desktop and mobile browsers |
| NFR7 | Notebook with markdown explanations for every step |

---

## 10. Free Tools and Services (Complete List)

| Purpose | Tool / Service | Cost |
|---|---|---|
| Language | Python 3.10+ | Free |
| Notebooks + GPU training | **Google Colab** (free T4 GPU) / Kaggle Notebooks | Free |
| Data handling | pandas, numpy, pyarrow | Free |
| Dataset download | Hugging Face `datasets` / direct CSV download | Free |
| Classic ML | scikit-learn | Free |
| Deep learning | PyTorch, Hugging Face `transformers` | Free |
| Imbalanced data | scikit-learn class weights (or `imbalanced-learn`) | Free |
| Topic modeling | BERTopic or scikit-learn (TF-IDF + KMeans / NMF) | Free |
| Sentence embeddings | `sentence-transformers` (all-MiniLM-L6-v2) | Free |
| Explainability | `lime`, LR coefficients | Free |
| Model export | `skl2onnx` / JSON export, `optimum` (ONNX for DistilBERT) | Free |
| Labeling sheet | Google Sheets / Label Studio Community | Free |
| Agreement metric | `sklearn.metrics.cohen_kappa_score` | Free |
| Local warehouse | PostgreSQL 16 (local install) | Free |
| Cloud warehouse | **Neon** serverless Postgres (Free plan) | Free |
| DB access (Python) | SQLAlchemy, psycopg2 | Free |
| DB access (web) | `@neondatabase/serverless` driver | Free |
| Popularity ranks | Tranco list (https://tranco-list.eu) | Free |
| Frontend | Next.js + React + Tailwind CSS | Free |
| Charts | Recharts | Free |
| In-browser model (optional) | transformers.js (ONNX) | Free |
| Hosting | **Vercel** Hobby plan | Free |
| Code hosting | GitHub | Free |
| Model hosting (optional) | Hugging Face Hub | Free |
| Diagrams | draw.io / Excalidraw | Free |
| Report | Jupyter → PDF, or Google Docs / LaTeX (Overleaf free) | Free |

> Free-tier limits can change. Check Vercel and Neon pricing pages before deployment and note the date you checked in the README.

---

## 11. Datasets

### 11.1 ShopTC-100K (primary)
- **Source:** https://huggingface.co/datasets/eltsai/ShopTC-100K
- **Licence:** MIT
- **Content:** ~1.83M sentences of T&Cs from ~7,800 shopping websites (Tranco top-100K). Columns: `url` (site domain), `paragraph` (one sanitised sentence). Four CSV split files.
- **Labels:** **none**. We create our own labeled sample (Section 13).
- **Working sample:** use 1 split file or a random sample of ~500–1,000 websites (~100k–250k sentences) for the warehouse and large-scale prediction.

### 11.2 Tranco list (popularity dimension)
- **Source:** https://tranco-list.eu (free download of a dated top-1M list; cite the list ID and date).
- **Use:** join `domain → rank`; create bands: Top 1K, 1K–10K, 10K–50K, 50K–100K, Not ranked.
- **Citation:** Le Pochat et al., "Tranco: A Research-Oriented Top Sites Ranking Hardened Against Manipulation", NDSS 2019.
- Note: the rank list date differs from the paper's; ranks are approximate. State this.

### 11.3 Our labeled set ("TrickLabel")
- Target: **~1,200 sentences** (≈600 keyword candidates + ≈600 random sentences), labeled for `label` and `category`.
- Split: 70% train / 15% validation / 15% test, stratified, seed 42. Test set is never used for tuning.

### 11.4 Optional: Indian T&C test set
- 20–30 Indian shopping websites' public T&C / refund / cancellation pages, copied manually.
- Split into sentences, label ~300 sentences, use **only for testing** (RQ6).

### 11.5 Data dictionary (unified format)
| Field | Type | Description |
|---|---|---|
| term_id | string | Unique ID (e.g., T_000001) |
| text | string | Sentence text |
| domain | string | Website domain |
| tranco_rank | int / null | Popularity rank |
| popularity_band | string | Top 1K / 1K–10K / 10K–50K / 50K–100K / Not ranked |
| source | string | ShopTC-100K / India |
| kw_candidate | bool | Matched the keyword filter |
| label / category | int / string | Human label (ground truth) |
| word_count | int | Length |

---

## 12. Phase-wise Plan

Each phase lists **Goal → Tasks → Requirements used → Functions built → Output → Done when**.

### Phase 0: Setup (29 Dec – 31 Dec)
- **Goal:** Ready workspace and full understanding of the paper.
- **Tasks:**
  - [ ] Create GitHub repo with the structure in Section 24
  - [ ] Create Colab notebook; install libraries
  - [ ] Install PostgreSQL locally; create free Neon project + database `tricklens`
  - [ ] Create free Vercel account linked to GitHub
  - [ ] Read the base paper fully; write a 1-page summary in your own words
  - [ ] Screenshot WWW's A\* rank from the CORE portal
- **Output:** repo, accounts, paper summary.
- **Done when:** everyone can run the starter notebook and connect to Neon.

### Phase 1: Data understanding + preprocessing (1 Jan – 7 Jan)
- **Goal:** Clean, analysed sample ready for labeling and ETL.
- **Requirements:** FR1, FR2, FR3, FR4
- **Tasks:**
  - [ ] Download one ShopTC-100K split; load with pandas
  - [ ] EDA: sentences per site, length histogram, top words, sites per TLD
  - [ ] Clean text; drop duplicates; drop sentences < 5 words or > 120 words
  - [ ] Download Tranco list; join ranks; create popularity bands
  - [ ] Write `docs/labeling_guide.md` with the paper's 22 types + examples
  - [ ] Build keyword filter (Section 13.2); create the 1,200-sentence labeling pool
- **Functions:** `load_shoptc()`, `clean_text()`, `split_and_filter()`, `load_tranco()`, `assign_popularity_band()`, `keyword_filter()`, `build_label_pool()`
- **Output:** `data/processed/clean_sample.parquet`, `data/label_pool.csv`, EDA plots.
- **Done when:** pool of ~1,200 sentences exists with domain + popularity band.

### Phase 2: Labeling (5 Jan – 14 Jan)
- **Goal:** High-quality labeled set.
- **Requirements:** FR5, FR6
- **Tasks:** see Section 13 (labeling guide → practice round → 2-person overlap set → split remainder → resolve disagreements → kappa)
- **Functions:** `export_label_sheet()`, `import_labels()`, `merge_annotators()`, `compute_kappa()`
- **Output:** `data/labeled/tricklabel_v1.csv`, `docs/labeling_report.md` (counts, kappa).
- **Done when:** every sentence has a final label; kappa reported.

### Phase 3: Data warehouse + ETL (8 Jan – 18 Jan)
- **Goal:** Star schema loaded locally and on Neon.
- **Requirements:** FR7, FR13 (first queries)
- **Tasks:**
  - [ ] Write `sql/01_schema.sql` (Section 14); run locally and on Neon
  - [ ] Write ETL script (Section 15) to load dimensions then facts
  - [ ] Load ground-truth labels as facts (model = `GroundTruth`)
  - [ ] Run first OLAP queries Q1–Q5
- **Functions:** `get_engine()`, `create_schema()`, `load_dim_website()`, `load_dim_category()`, `load_dim_term()`, `load_fact_ground_truth()`, `audit_counts()`
- **Output:** working warehouse, `sql/02_load.sql`, `sql/03_olap_queries.sql` (first version), `etl/etl_log.txt`.
- **Done when:** row counts match; OLAP queries return sensible results.

### Phase 4: Baselines (12 Jan – 20 Jan)
- **Goal:** Baseline results for the mid-term.
- **Requirements:** FR8 (baselines)
- **Tasks:**
  - [ ] Keyword-rule baseline (flag if keyword list matches)
  - [ ] TF-IDF + Multinomial NB, Logistic Regression, Linear SVM (class_weight="balanced")
  - [ ] 5-fold stratified CV on train set; final scores on test set
  - [ ] Confusion matrices; PR curves
- **Functions:** `rule_baseline()`, `build_tfidf()`, `train_classic_models()`, `cross_validate_models()`, `evaluate()`, `plot_confusion()`
- **Output:** results table v1, plots.
- **Done when:** baseline table complete.

### ⭐ Mid-term evaluation (21–28 Jan): show Phases 0–4 + literature review (Section 30)

### Phase 5: Deep learning + category model (29 Jan – 10 Feb)
- **Goal:** DistilBERT results and category classifier.
- **Requirements:** FR8, FR9
- **Tasks:**
  - [ ] Fine-tune DistilBERT (binary) on Colab GPU
  - [ ] Category classifier: LR (TF-IDF) and DistilBERT (4 classes + "None")
  - [ ] (Optional) zero-shot free LLM with vs without taxonomy in prompt (replicates paper's prompt finding on a small test subset)
  - [ ] Error analysis: 20 wrong predictions explained
- **Functions:** `tokenize_dataset()`, `train_distilbert()`, `predict_distilbert()`, `train_category_model()`, `error_analysis()`
- **Output:** models saved, results table v2.
- **Done when:** comparison table complete for binary and category tasks.

### Phase 6: Large-scale prediction + topic modeling + explainability (8 Feb – 20 Feb)
- **Goal:** Warehouse filled with predictions; topics; explanations.
- **Requirements:** FR10, FR11, FR12, FR13
- **Tasks:**
  - [ ] Run best model on the full working sample (100k+ sentences)
  - [ ] Write predictions to `fact_term_detection`
  - [ ] Topic modeling on predicted-unfavorable terms (Section 19)
  - [ ] LR top words per category; LIME on 10 examples
  - [ ] Run all OLAP queries Q1–Q10; create materialized views for the app
  - [ ] RQ4: prevalence by popularity band (replicate paper's finding)
  - [ ] (Optional) Indian test set evaluation (RQ6)
- **Functions:** `batch_predict()`, `load_fact_predictions()`, `run_topic_model()`, `explain_lr()`, `explain_lime()`, `refresh_materialized_views()`
- **Output:** OLAP results, charts, topic list.
- **Done when:** RQ1–RQ5 answered with numbers and plots.

### ⭐ Interim review (24–26 Feb): all experiments done, app v1 working locally

### Phase 7: TrickLens web app + deployment (16 Feb – 5 Mar)
- **Goal:** Live demo on Vercel + Neon.
- **Requirements:** FR14–FR17, NFR1, NFR3, NFR6
- **Tasks:**
  - [ ] Export LR model to JSON (vocabulary, idf, coefficients, category weights)
  - [ ] Build Next.js app: Landing, Scanner, Results, Sample Sites, Dashboard, About
  - [ ] API routes: `/api/scan`, `/api/stats`, `/api/sites`, `/api/health`
  - [ ] Connect to Neon with the serverless driver; read materialized views
  - [ ] (Optional) DistilBERT ONNX in browser with transformers.js
  - [ ] Deploy to Vercel; set env variable `DATABASE_URL`
  - [ ] Record a 2-minute demo video as backup
- **Functions:** see Section 23.6–23.7
- **Output:** live URL + video.
- **Done when:** demo works from a phone and a laptop.

### Phase 8: Report, notebook polish, viva prep (1 Mar – 14 Mar)
- **Tasks:**
  - [ ] Final notebook with markdown: problem → data → labeling → warehouse → models → results → OLAP → conclusions → future work
  - [ ] Final SQL scripts; README with setup, sources, licences
  - [ ] Optional PDF report
  - [ ] Viva Q&A practice (Section 29)
- **Done when:** submission folder complete by **15 Mar 2027**.

### ⭐ Final evaluation (15–22 Mar)

---

## 13. Labeling Workflow

### 13.1 Why
Only a small fraction of all terms are unfavorable, so random labeling finds very few positives. We use a keyword pre-filter to find candidates, then the team labels them by hand using the paper's taxonomy.

### 13.2 Keyword pre-filter (starting list; extend during EDA)
```
refund, non-refundable, no refund, store credit, final sale, all sales are final,
restocking, return shipping, auto-renew, automatically renew, recurring, subscription,
cancel, cancellation fee, termination fee, reactivation, inactive, forfeit, expire,
fee, surcharge, handling charge, price change, increase, arbitration, class action,
waive, jurisdiction, chargeback, liquidated damages, administrative fee
```

### 13.3 Steps
1. **Build pool:** ~600 keyword-matched sentences + ~600 random sentences (to include normal text and catch misses).
2. **Practice round:** everyone reads `docs/labeling_guide.md`, then the team labels 20 sentences together to align on definitions.
3. **Overlap set:** two team members independently label the **same 200 sentences** → compute Cohen's kappa (answers RQ3).
4. **Split the rest:** remaining ~1,000 sentences divided across the team.
5. **Hard cases:** unsure sentences and disagreements discussed together; decisions noted in the guide.
6. **Freeze** as `tricklabel_v1.csv`. Never change test labels after model training begins.

### 13.4 Labeling sheet columns
`id, text, domain, label (0/1), category, type (optional), annotator, notes`

---

## 14. Data Warehouse Design

### 14.1 Purpose
The warehouse stores every term, its website, popularity, ground-truth label and **every model's prediction**, so OLAP can answer business/regulatory questions (where are the traps?) and model-quality questions (where do models fail?).

### 14.2 Star schema

```
                         ┌─────────────────────┐
                         │ dim_website         │
                         │ website_id (PK)     │
                         │ domain              │
                         │ tld                 │
                         │ market              │
                         └─────────┬───────────┘
┌─────────────────────┐            │            ┌─────────────────────┐
│ dim_popularity      │  ┌─────────▼─────────┐  │ dim_category        │
│ popularity_id (PK)  ├──►fact_term_detection◄──┤ category_id (PK)    │
│ band_name           │  │ detection_id (PK) │  │ category_name       │
│ rank_min, rank_max  │  │ term_id (FK)      │  │ term_type           │
└─────────────────────┘  │ website_id (FK)   │  │ severity            │
                         │ popularity_id(FK) │  └─────────────────────┘
┌─────────────────────┐  │ true_category_id  │  ┌─────────────────────┐
│ dim_term            ├──► pred_category_id  ◄──┤ dim_model           │
│ term_id (PK)        │  │ model_id (FK)     │  │ model_id (PK)       │
│ text                │  │ date_id (FK)      │  │ model_name          │
│ word_count          │  │ true_label        │  │ model_family        │
│ kw_candidate        │  │ pred_label        │  │ params_millions     │
└─────────────────────┘  │ confidence        │  └─────────────────────┘
                         │ is_correct        │  ┌─────────────────────┐
                         │ is_labeled        ◄──┤ dim_date            │
                         └───────────────────┘  │ date_id, full_date  │
                                                │ month, quarter, year│
                                                └─────────────────────┘
```

- **Grain:** one row = one term scored by one model (ground truth stored as model `GroundTruth`).
- **Measures:** `pred_label`, `confidence`, `is_correct`, counts, rates.
- `is_labeled` separates the human-labeled sample (for accuracy) from large-scale predictions (for prevalence).
- **Snowflake variant (for viva):** `dim_category` could be split into `dim_category` + `dim_term_type`; we keep a star for simpler, faster OLAP.

### 14.3 DDL: `sql/01_schema.sql`
```sql
CREATE TABLE dim_website (
    website_id SERIAL PRIMARY KEY,
    domain     VARCHAR(255) UNIQUE NOT NULL,
    tld        VARCHAR(20),
    market     VARCHAR(20) DEFAULT 'Global'      -- Global / India
);

CREATE TABLE dim_popularity (
    popularity_id SERIAL PRIMARY KEY,
    band_name     VARCHAR(20) UNIQUE NOT NULL,   -- Top 1K, 1K-10K, 10K-50K, 50K-100K, Not ranked
    rank_min      INT,
    rank_max      INT
);

CREATE TABLE dim_category (
    category_id   SERIAL PRIMARY KEY,
    category_name VARCHAR(50) NOT NULL,          -- Purchase & Billing, ..., Not Unfavorable
    term_type     VARCHAR(80),                   -- one of 22 types, or NULL
    severity      SMALLINT,                      -- 0 none, 1 low, 2 medium, 3 high (our rating)
    UNIQUE (category_name, term_type)
);

CREATE TABLE dim_model (
    model_id        SERIAL PRIMARY KEY,
    model_name      VARCHAR(50) UNIQUE NOT NULL, -- GroundTruth, Rules, NB, LR, SVM, DistilBERT
    model_family    VARCHAR(10),                 -- Human, Rules, ML, DL
    params_millions NUMERIC(8,2)
);

CREATE TABLE dim_term (
    term_id      VARCHAR(20) PRIMARY KEY,
    text         TEXT NOT NULL,
    word_count   INT,
    kw_candidate BOOLEAN
);

CREATE TABLE dim_date (
    date_id   INT PRIMARY KEY,                   -- YYYYMMDD of the run
    full_date DATE,
    month     SMALLINT,
    quarter   SMALLINT,
    year      SMALLINT
);

CREATE TABLE fact_term_detection (
    detection_id     BIGSERIAL PRIMARY KEY,
    term_id          VARCHAR(20) REFERENCES dim_term(term_id),
    website_id       INT REFERENCES dim_website(website_id),
    popularity_id    INT REFERENCES dim_popularity(popularity_id),
    true_category_id INT REFERENCES dim_category(category_id),
    pred_category_id INT REFERENCES dim_category(category_id),
    model_id         INT REFERENCES dim_model(model_id),
    date_id          INT REFERENCES dim_date(date_id),
    true_label       SMALLINT,        -- NULL for unlabeled large-scale terms
    pred_label       SMALLINT,
    confidence       NUMERIC(5,4),
    is_correct       SMALLINT,        -- NULL when true_label is NULL
    is_labeled       BOOLEAN,
    UNIQUE (term_id, model_id)
);

CREATE INDEX idx_fact_model   ON fact_term_detection(model_id);
CREATE INDEX idx_fact_site    ON fact_term_detection(website_id);
CREATE INDEX idx_fact_pop     ON fact_term_detection(popularity_id);
CREATE INDEX idx_fact_predcat ON fact_term_detection(pred_category_id);
```

---

## 15. ETL Pipeline

**Script:** `etl/etl_pipeline.py` (Python + SQLAlchemy). SQL equivalents saved in `sql/02_load.sql`.

| Step | Details |
|---|---|
| **Extract** | ShopTC-100K CSV split(s); Tranco CSV; labeled CSV; predictions CSVs from notebooks |
| **Transform: clean** | Strip whitespace/HTML remnants, normalise unicode, remove exact duplicates (per site and global), drop < 5 or > 120 words |
| **Transform: enrich** | Extract domain + TLD; join Tranco rank; assign popularity band; compute word_count; keyword flag; generate `term_id` |
| **Transform: standardise** | Map category/type names to `dim_category` values; unknown → validation error |
| **Transform: validate** | Labels ∈ {0,1}; label = 0 ⇔ category = "Not Unfavorable"; no null keys; confidence ∈ [0,1] |
| **Load: dimensions** | `INSERT ... ON CONFLICT DO NOTHING` for website, popularity, category, model, term, date |
| **Load: facts** | Look up surrogate keys; insert one row per (term, model); bulk insert in batches of 5,000 |
| **Incremental load** | New model runs or new sites append only new (term_id, model_id) pairs; no rebuild |
| **Audit** | Row counts per table, rejected rows + reason → `etl/etl_log.txt` |
| **Targets** | Local PostgreSQL (full working sample) and Neon (demo-size sample, Sec. 22.3) via `DATABASE_URL` |

---

## 16. OLAP Queries

Saved in `sql/03_olap_queries.sql`. Each query labelled with its OLAP operation.

```sql
-- Q1 ROLL-UP: predicted unfavorable terms by category → type → total (best model)
SELECT c.category_name, c.term_type, COUNT(*) AS n
FROM fact_term_detection f
JOIN dim_category c ON f.pred_category_id = c.category_id
JOIN dim_model m    ON f.model_id = m.model_id
WHERE m.model_name = 'DistilBERT' AND f.pred_label = 1
GROUP BY ROLLUP (c.category_name, c.term_type)
ORDER BY c.category_name, n DESC;

-- Q2 RQ4: % of websites with ≥1 unfavorable term, by popularity band
WITH site_flags AS (
  SELECT f.website_id, f.popularity_id, MAX(f.pred_label) AS has_unfav
  FROM fact_term_detection f
  JOIN dim_model m ON f.model_id = m.model_id
  WHERE m.model_name = 'DistilBERT'
  GROUP BY f.website_id, f.popularity_id
)
SELECT p.band_name,
       COUNT(*) AS websites,
       SUM(has_unfav) AS websites_with_unfav,
       ROUND(100.0 * SUM(has_unfav) / COUNT(*), 1) AS pct_sites_with_unfav
FROM site_flags s JOIN dim_popularity p ON s.popularity_id = p.popularity_id
GROUP BY p.band_name, p.rank_min
ORDER BY p.rank_min NULLS LAST;

-- Q3 SLICE: Legal category only, top term types
SELECT c.term_type, COUNT(*) AS n
FROM fact_term_detection f
JOIN dim_category c ON f.pred_category_id = c.category_id
JOIN dim_model m    ON f.model_id = m.model_id
WHERE m.model_name = 'DistilBERT' AND f.pred_label = 1 AND c.category_name = 'Legal'
GROUP BY c.term_type ORDER BY n DESC;

-- Q4 DICE: Post-Purchase terms on low-popularity sites
SELECT c.term_type, COUNT(*) AS n
FROM fact_term_detection f
JOIN dim_category c   ON f.pred_category_id = c.category_id
JOIN dim_popularity p ON f.popularity_id = p.popularity_id
JOIN dim_model m      ON f.model_id = m.model_id
WHERE m.model_name = 'DistilBERT' AND f.pred_label = 1
  AND c.category_name = 'Post-Purchase' AND p.band_name IN ('50K-100K', 'Not ranked')
GROUP BY c.term_type ORDER BY n DESC;

-- Q5 DRILL-DOWN: popularity band → TLD → website
SELECT p.band_name, w.tld, w.domain,
       SUM(f.pred_label) AS unfav_terms, COUNT(*) AS total_terms,
       ROUND(100.0 * SUM(f.pred_label) / COUNT(*), 2) AS unfav_pct
FROM fact_term_detection f
JOIN dim_website w    ON f.website_id = w.website_id
JOIN dim_popularity p ON f.popularity_id = p.popularity_id
JOIN dim_model m      ON f.model_id = m.model_id
WHERE m.model_name = 'DistilBERT'
GROUP BY p.band_name, w.tld, w.domain
ORDER BY p.band_name, unfav_pct DESC;

-- Q6 CUBE / PIVOT: category × popularity band
SELECT c.category_name, p.band_name, COUNT(*) AS n
FROM fact_term_detection f
JOIN dim_category c   ON f.pred_category_id = c.category_id
JOIN dim_popularity p ON f.popularity_id = p.popularity_id
JOIN dim_model m      ON f.model_id = m.model_id
WHERE m.model_name = 'DistilBERT' AND f.pred_label = 1
GROUP BY CUBE (c.category_name, p.band_name);

-- Q7 MODEL QUALITY: accuracy and positive-class recall per model (labeled test terms)
SELECT m.model_name,
       ROUND(AVG(f.is_correct) * 100, 2) AS accuracy_pct,
       ROUND(100.0 * SUM(CASE WHEN f.true_label = 1 AND f.pred_label = 1 THEN 1 ELSE 0 END)
             / NULLIF(SUM(f.true_label), 0), 2) AS recall_pct
FROM fact_term_detection f
JOIN dim_model m ON f.model_id = m.model_id
WHERE f.is_labeled AND m.model_name NOT IN ('GroundTruth')
GROUP BY m.model_name ORDER BY recall_pct DESC;

-- Q8 WHERE MODELS FAIL: error rate by true category (best model)
SELECT c.category_name, ROUND(100 - AVG(f.is_correct) * 100, 2) AS error_pct, COUNT(*) AS n
FROM fact_term_detection f
JOIN dim_category c ON f.true_category_id = c.category_id
JOIN dim_model m    ON f.model_id = m.model_id
WHERE f.is_labeled AND m.model_name = 'DistilBERT'
GROUP BY c.category_name ORDER BY error_pct DESC;

-- Q9 RANKING: top 10 websites by severity-weighted unfavorable score
SELECT w.domain, SUM(c.severity) AS severity_score,
       RANK() OVER (ORDER BY SUM(c.severity) DESC) AS rnk
FROM fact_term_detection f
JOIN dim_category c ON f.pred_category_id = c.category_id
JOIN dim_website  w ON f.website_id = w.website_id
JOIN dim_model    m ON f.model_id = m.model_id
WHERE m.model_name = 'DistilBERT' AND f.pred_label = 1
GROUP BY w.domain ORDER BY rnk LIMIT 10;

-- Q10 MATERIALIZED VIEWS for the web app
CREATE MATERIALIZED VIEW mv_band_prevalence AS
SELECT p.band_name, p.rank_min,
       COUNT(DISTINCT f.website_id) AS websites,
       COUNT(DISTINCT f.website_id) FILTER (WHERE f.pred_label = 1) AS websites_with_unfav
FROM fact_term_detection f
JOIN dim_popularity p ON f.popularity_id = p.popularity_id
JOIN dim_model m      ON f.model_id = m.model_id
WHERE m.model_name = 'DistilBERT'
GROUP BY p.band_name, p.rank_min;

CREATE MATERIALIZED VIEW mv_category_counts AS
SELECT c.category_name, c.term_type, COUNT(*) AS n
FROM fact_term_detection f
JOIN dim_category c ON f.pred_category_id = c.category_id
JOIN dim_model m    ON f.model_id = m.model_id
WHERE m.model_name = 'DistilBERT' AND f.pred_label = 1
GROUP BY c.category_name, c.term_type;
```

> Prevalence numbers come from **model predictions**, so they include model errors. Report them next to the model's precision/recall.

---

## 17. Data Mining: Models

### 17.1 Tasks
1. **Binary detection:** unfavorable (1) vs not (0).
2. **Category classification:** Purchase & Billing / Post-Purchase / Termination & Account Recovery / Legal / Not Unfavorable.

### 17.2 Models
| Model | Family | Input | Role |
|---|---|---|---|
| Keyword rules | Rules | Keyword list | Baseline 0 (simplest) |
| Multinomial Naive Bayes | ML | TF-IDF (1–2 grams) | Baseline 1 |
| Logistic Regression | ML | TF-IDF (1–2 grams) | Baseline 2 + **deployed model** (small, explainable) |
| Linear SVM | ML | TF-IDF (1–2 grams) | Baseline 3 |
| **DistilBERT-base-uncased** | DL (transformer encoder) | Raw sentence | Main model |
| *(Optional)* LegalBERT / BERT-base | DL | Raw sentence | Domain comparison |
| *(Optional)* Free LLM zero-shot (taxonomy vs no taxonomy in prompt) | LLM | Prompt | Replicates paper's prompt finding on small test subset |

### 17.3 Settings (starting points)
| Setting | TF-IDF models | DistilBERT |
|---|---|---|
| Features | word 1–2 grams, min_df=2, max_features=30k, sublinear_tf | max_len 128 |
| Imbalance | `class_weight="balanced"` | weighted cross-entropy or oversample positives |
| Tuning | GridSearchCV over C / alpha | lr 2e-5, batch 16, epochs 3–4, weight decay 0.01 |
| Selection metric | Positive-class F1 | Positive-class F1 on validation |
| Seeds | 42 | 42 (report mean ± std over 3 seeds if time allows) |

---

## 18. Evaluation Plan

### 18.1 Metrics
- **Precision, Recall, F1 for the unfavorable class** (main metrics: data is imbalanced, accuracy alone is misleading)
- Macro-F1 (category task)
- PR-AUC and ROC-AUC
- **False positive rate** (the paper also reports this; a tool that flags normal terms annoys users)
- Confusion matrices
- Model size and inference time (justifies deploying LR)

### 18.2 Results table (fill during experiments)
| Model | Precision | Recall | F1 | FPR | PR-AUC | Size | ms / sentence |
|---|---|---|---|---|---|---|---|
| Keyword rules | | | | | | | |
| Naive Bayes | | | | | | | |
| Logistic Regression | | | | | | | |
| Linear SVM | | | | | | | |
| DistilBERT | | | | | | | |
| *Base paper (fine-tuned GPT-4o, reported)* | | | 94.6% | 2.3% | | | |

> Our numbers are on **our** labeled test set, so they are not directly comparable with the paper's. Explain this clearly.

### 18.3 Labeling quality (RQ3)
| Comparison | Agreement % | Cohen's κ |
|---|---|---|
| Annotator A vs Annotator B (200 overlap) | | |

### 18.4 Error analysis
- 20 misclassified sentences with reasons (legal wording, negation such as "we do **not** charge restocking fees", long sentences, ambiguous clauses)

---

## 19. Topic Modeling / Clustering

- **Goal:** discover groups of unfavorable terms automatically (as the paper did with topic modeling) and compare with the taxonomy. Covers guideline theme (e) clustering.
- **Method A (simple):** TF-IDF → NMF or KMeans (k = 8–15) → top words per cluster.
- **Method B (better):** sentence-transformers embeddings → BERTopic.
- **Evaluate:** coherence of top words; map each cluster to taxonomy categories; show a cluster × category table.

---

## 20. Explainability

- **Logistic Regression:** top positive/negative coefficients overall and per category (e.g., "non-refundable", "arbitration", "automatically renew").
- **DistilBERT:** LIME on 10 examples (5 correct, 5 wrong); fixed `random_state`.
- **In the app:** highlight the words that pushed the score up.
- Limitation: LIME is approximate; LR weights are exact but only linear.

---

## 21. TrickLens Web App

### 21.1 Pages
| Page | What it shows |
|---|---|
| **Landing** | Tagline, short animated "X-ray scan" hero, Try it button |
| **Scanner** | Paste T&C text (main mode); optional URL field (best effort) |
| **Results** | Each sentence: green (OK) or red (risky) with category badge, confidence bar, highlighted reason words; summary "Trick Score" (count of risky clauses by category + severity) |
| **Sample Sites** | Pre-scanned websites from the warehouse (always works, no live fetching) |
| **Dashboard** | OLAP charts from Neon: % sites with unfavorable terms by popularity band; category and type distribution; model comparison |
| **About** | Paper credit, dataset licences, team, how it works |

### 21.2 API routes (Next.js on Vercel)
| Route | Method | Input | Output |
|---|---|---|---|
| `/api/scan` | POST | `{ text: string }` (max ~50k chars) | sentences with `label`, `category`, `confidence`, `top_words` |
| `/api/stats` | GET | optional filters | OLAP results from materialized views |
| `/api/sites` | GET | `?limit=&band=` | list of pre-scanned sites + their flagged terms |
| `/api/health` | GET | none | `{ ok: true, db: "connected" }` |
| `/api/fetch` *(optional)* | POST | `{ url }` | extracted T&C text (respect site terms; fail gracefully) |

### 21.3 How `/api/scan` works (no Python on the server)
1. Split text into sentences (simple regex splitter).
2. Tokenise each sentence the same way as training (lowercase, word 1–2 grams).
3. Compute TF-IDF using `model.json` (vocabulary + idf).
4. Score with LR coefficients → probability (sigmoid) for binary; softmax for category.
5. Return top contributing words (coefficient × tf-idf value).

This keeps the serverless function tiny and fast, and fully free.

**Optional upgrade:** run the fine-tuned DistilBERT **in the user's browser** using transformers.js with a quantized ONNX export hosted on Hugging Face Hub. No server cost at all.

---

## 22. Deployment on Vercel + Neon

### 22.1 Neon (data warehouse)
1. Create a free Neon account → new project `tricklens` → database `tricklens`.
2. Copy the **pooled connection string** → save as `DATABASE_URL`.
3. Run `sql/01_schema.sql` in Neon's SQL editor.
4. Run ETL with `DATABASE_URL` pointing to Neon (demo-size sample, Sec. 22.3).
5. Create materialized views (Q10); refresh after each load: `REFRESH MATERIALIZED VIEW mv_band_prevalence;`
6. (Optional) Create a **read-only role** for the web app; app only reads views.

### 22.2 Vercel (web app + API)
1. Push `web/` (Next.js) to GitHub.
2. Import the repo in Vercel (free Hobby plan) → framework: Next.js.
3. Add environment variable `DATABASE_URL` (Neon read-only connection string).
4. Put `model.json` in `web/public/models/` or `web/lib/`.
5. Deploy → test `/api/health`, `/api/scan`, `/api/stats`.
6. Every `git push` redeploys automatically.

### 22.3 Free-tier sizing
- Neon's free plan has limited storage (about 0.5 GB per project at the time of writing; check before deploying).
- **Plan:** keep the full working sample in **local PostgreSQL**; load a **demo-size sample to Neon** (e.g., ~300 websites, ~50k terms, best-model predictions only + labeled set with all models). Store aggregated OLAP results as materialized views.
- Check row/byte size with: `SELECT pg_size_pretty(pg_database_size('tricklens'));`
- Neon free compute scales to zero when idle; the first query after idle can be slower. Hit `/api/health` before the demo.
- Vercel Hobby plan is for personal, non-commercial projects, which fits a college project.

### 22.4 Demo safety
- Sample Sites page works from the database even if live URL fetching fails.
- Keep a local version (`npm run dev` + local Postgres) and a 2-minute screen recording.

---

## 23. Functions Reference (Module by Module)

### 23.1 `src/data_prep.py`
| Function | Purpose |
|---|---|
| `load_shoptc(path, n_sites=None, seed=42) -> DataFrame` | Load ShopTC CSV split, optional site sampling |
| `clean_text(s: str) -> str` | Normalise whitespace, unicode, remove HTML remnants |
| `split_and_filter(df, min_words=5, max_words=120) -> DataFrame` | Length filter + dedupe |
| `load_tranco(path) -> DataFrame` | Load Tranco list (rank, domain) |
| `assign_popularity_band(rank) -> str` | Map rank → band |
| `keyword_filter(df, keywords) -> DataFrame` | Add `kw_candidate` flag |
| `build_label_pool(df, n_kw=600, n_rand=600, seed=42) -> DataFrame` | Create labeling pool |

### 23.2 `src/labeling.py`
| Function | Purpose |
|---|---|
| `export_label_sheet(pool, path)` | Write the labeling sheet (CSV for Google Sheets) |
| `import_labels(path) -> DataFrame` | Read and validate a labeled sheet |
| `merge_annotators(df_a, df_b) -> DataFrame` | Combine two annotators' labels, flag disagreements |
| `compute_kappa(a, b) -> float` | Cohen's kappa |
| `labeling_report(df) -> dict` | Counts per class, agreement stats |

### 23.3 `etl/etl_pipeline.py`
| Function | Purpose |
|---|---|
| `get_engine(url_env="DATABASE_URL")` | SQLAlchemy engine (local or Neon) |
| `create_schema(engine, sql_path)` | Run DDL |
| `load_dim_website(engine, df)` | Insert domains + TLD + market |
| `load_dim_popularity(engine)` | Insert fixed bands |
| `load_dim_category(engine, taxonomy)` | Insert categories/types + severity |
| `load_dim_model(engine, models)` | Insert model rows |
| `load_dim_term(engine, df)` | Insert terms |
| `load_dim_date(engine, run_date)` | Insert run date |
| `load_facts(engine, pred_df, model_name, is_labeled)` | Insert fact rows in batches |
| `refresh_views(engine)` | Refresh materialized views |
| `audit_counts(engine) -> dict` | Row counts for log |

### 23.4 `src/models_classic.py`
| Function | Purpose |
|---|---|
| `rule_baseline(texts, keywords) -> ndarray` | Keyword predictions |
| `build_tfidf(**params) -> TfidfVectorizer` | Feature extractor |
| `train_classic_models(X, y) -> dict` | Train NB, LR, SVM with class weights |
| `cross_validate_models(models, X, y, k=5) -> DataFrame` | Stratified CV scores |
| `evaluate(y_true, y_pred, y_prob=None) -> dict` | Precision, recall, F1, FPR, PR-AUC |
| `export_lr_to_json(vectorizer, model, path)` | Export vocabulary, idf, coefficients for the web app |

### 23.5 `src/models_dl.py`
| Function | Purpose |
|---|---|
| `tokenize_dataset(df, tokenizer, max_len=128)` | Prepare HF dataset |
| `train_distilbert(train_ds, val_ds, num_labels, class_weights)` | Fine-tune with Trainer |
| `predict_distilbert(model, texts, batch_size=64) -> DataFrame` | Labels + probabilities |
| `export_onnx(model_dir, out_dir)` | (Optional) ONNX export for browser inference |

### 23.6 `src/analysis.py`
| Function | Purpose |
|---|---|
| `batch_predict(model, df) -> DataFrame` | Large-scale prediction |
| `run_topic_model(texts, method="bertopic") -> DataFrame` | Topics + top words |
| `explain_lr(model, vectorizer, k=20) -> DataFrame` | Top words per class |
| `explain_lime(model_fn, text) -> list` | LIME word weights |
| `error_analysis(df) -> DataFrame` | Misclassified examples |

### 23.7 Web app (`web/`, TypeScript)
| Function / file | Purpose |
|---|---|
| `lib/splitSentences(text)` | Sentence splitter |
| `lib/vectorize(sentence, model)` | TF-IDF using exported vocabulary/idf |
| `lib/scoreSentence(vec, model)` | Binary probability + category + top words |
| `lib/db.ts` | Neon serverless client using `DATABASE_URL` |
| `app/api/scan/route.ts` | POST scan endpoint |
| `app/api/stats/route.ts` | GET OLAP results |
| `app/api/sites/route.ts` | GET pre-scanned sites |
| `app/api/health/route.ts` | Health check |
| `components/ClauseCard.tsx` | Highlighted clause with badge + confidence |
| `components/Charts.tsx` | Recharts dashboard charts |

---

## 24. Repository Structure

```
tricklens/
├── README.md                    # setup, run steps, sources, licences
├── requirements.txt
├── docs/
│   ├── paper_summary.md
│   ├── labeling_guide.md        # taxonomy (22 types) + examples
│   └── labeling_report.md       # counts + kappa
├── data/
│   ├── raw/                     # ShopTC split(s), Tranco list (not committed if large)
│   ├── processed/
│   └── labeled/tricklabel_v1.csv
├── notebooks/
│   ├── 01_eda_preprocessing.ipynb
│   ├── 02_labeling.ipynb
│   ├── 03_classic_models.ipynb
│   ├── 04_distilbert.ipynb
│   ├── 05_topics_explainability.ipynb
│   ├── 06_olap_analysis.ipynb
│   └── TrickLens_Final.ipynb    # combined submission notebook with markdown
├── src/                         # data_prep, labeling, models_classic, models_dl, analysis
├── etl/
│   ├── etl_pipeline.py
│   └── etl_log.txt
├── sql/
│   ├── 01_schema.sql
│   ├── 02_load.sql
│   └── 03_olap_queries.sql
├── models/                      # model.json (LR), links to HF Hub for DistilBERT
├── web/                         # Next.js app for Vercel
└── report/                      # optional PDF report, literature review table
```

---

## 25. Timeline Mapped to College Deadlines

| Dates | Phase / milestone | Must be done |
|---|---|---|
| **29 Dec 2026** | Topic submission | Form submitted with WWW 2025 paper |
| 29 Dec – 31 Dec | Phase 0 | Setup, paper summary, rank screenshot |
| 1 Jan – 7 Jan | Phase 1 | EDA, cleaning, Tranco join, labeling pool |
| 5 Jan – 14 Jan | Phase 2 | Labeled set + kappa |
| 8 Jan – 18 Jan | Phase 3 | Star schema + ETL on local + Neon |
| 12 Jan – 20 Jan | Phase 4 | Baseline results |
| **21 – 28 Jan 2027** | **Mid-term (50%)** | Literature review (15 papers), methodology, schema, ETL/preprocessing progress, baselines, viva |
| 29 Jan – 10 Feb | Phase 5 | DistilBERT + category model |
| 8 Feb – 20 Feb | Phase 6 | Large-scale predictions, OLAP, topics, explanations |
| 16 Feb – 23 Feb | Phase 7 (part 1) | App v1 running locally |
| **24 – 26 Feb 2027** | **Interim review (80%)** | All experiments + app demo |
| 27 Feb – 5 Mar | Phase 7 (part 2) | Deploy on Vercel + Neon, dashboard, video |
| 1 Mar – 14 Mar | Phase 8 | Final notebook, SQL, README, report, viva practice |
| **15 Mar 2027** | **Final submission** | Notebook + SQL scripts + code (+ optional PDF) |
| **15 – 22 Mar 2027** | **Final evaluation** | Demo + viva |

---

## 26. Team Work Split

*(Adjust for team size. Everyone must understand every part for the viva.)*

| Member | Owns | Shares |
|---|---|---|
| A: Data & Warehouse | EDA, cleaning, Tranco join, star schema, ETL, OLAP, Neon | Labeling verification |
| B: Mining | Baselines, DistilBERT, category model, topics, explainability, evaluation | Labeling (second annotator on overlap) |
| C: App & Report | Next.js app, API, Vercel deployment, dashboard, README, report | Literature review, labeling |

Literature review: ~5 papers each in the same table format (Section 30).

---

## 27. Deliverables Checklist

- [ ] `TrickLens_Final.ipynb` with markdown: problem statement → data → labeling → warehouse → models → results → OLAP → observations → conclusions → future work
- [ ] `sql/01_schema.sql`, `sql/02_load.sql`, `sql/03_olap_queries.sql`
- [ ] ETL script + log
- [ ] Labeled dataset + labeling guide + labeling report (kappa)
- [ ] Results tables, confusion matrices, PR curves, OLAP charts
- [ ] Literature review table (15 papers)
- [ ] Critical analysis of the base paper
- [ ] README: setup, dataset sources + licences (ShopTC-100K MIT; Tranco list ID/date)
- [ ] Live Vercel URL + local backup + demo video
- [ ] Optional PDF report

---

## 28. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Very few unfavorable sentences in random samples | Keyword pre-filter + random sample; positive-class F1; class weights |
| Labeling takes too long | Keyword pre-filter; split across team; start 5 Jan |
| Inconsistent labels | Labeling guide, practice round, overlap set with kappa |
| Our scores lower than paper's 94.6% F1 | Different labels and models; explain honestly; compare under same test set |
| Neon free storage too small | Demo-size sample on Neon, full sample local; store aggregates |
| Neon cold start during demo | Hit `/api/health` first; local backup + video |
| Vercel function too slow or too big | LR exported to JSON (tiny); DistilBERT only offline or in-browser |
| Live URL fetching blocked by sites | Paste-text mode + Sample Sites page from warehouse |
| Negation errors ("no restocking fee") | Include negation examples in labeled set; discuss in error analysis |
| Colab disconnects | Save checkpoints to Google Drive each epoch |

---

## 29. Viva Preparation

### 29.1 Critical analysis of the base paper
**Strengths**
- Very large real-world dataset (1.8M terms, thousands of sites) released publicly
- Clear taxonomy (4 categories, 22 types)
- Practical tool (browser plugin) and measurable societal findings

**Limitations (several addressed by us)**
- Best detector is a **paid, closed, fine-tuned GPT-4o** → N1 (free models)
- Annotated training set small and not part of the public dataset → N2 (our labeled set + agreement)
- No warehouse/analytical layer → N3
- Limited explanation of individual decisions → N4
- English, mostly global sites → N6 (optional India test)
- Sentence-level only; meaning can depend on neighbouring sentences → future work

### 29.2 Likely questions
| Question | Answer outline |
|---|---|
| What is an unfavorable financial term? | A T&C clause that can cost the customer money or remove a financial right, e.g., no refunds, auto-renewal, hidden fees, forced arbitration |
| Why not just use GPT-4o like the paper? | Paid and closed; we wanted a free, reproducible system; we measure the trade-off |
| Why DistilBERT? | Encoder transformer that understands context; smaller and faster than BERT; trains on free Colab |
| Why deploy Logistic Regression? | Tiny, fast, explainable, runs in a Vercel function for free; DistilBERT results are shown from the warehouse |
| Why F1/recall instead of accuracy? | Positives are rare; a model that says "not unfavorable" always would have high accuracy but be useless |
| What is Cohen's kappa? | Agreement between two labelers corrected for chance |
| How did you label? | Keyword filter → labeling guide → practice round → two annotators on a 200-sentence overlap set → kappa → split the rest |
| Explain your star schema | Fact = one term scored by one model; dimensions website, popularity, category, model, term, date |
| Why star not snowflake? | Fewer joins, faster OLAP, simple; data size small enough |
| Show roll-up/drill-down/slice/dice/cube | Q1, Q5, Q3, Q4, Q6 |
| What is ETL here? | Extract CSVs + Tranco → clean, enrich with rank/band, validate → load dims then facts, incrementally |
| Did you confirm "less popular sites are worse"? | Show Q2 chart with model precision/recall caveat |
| Limitations? | Our labels, sentence-level context, predicted prevalence includes errors, English only |
| Future work? | Paragraph-level context, multilingual/Indian languages, browser extension, combining with on-page dark-pattern detection |

### 29.3 Two-minute demo script
1. Paste a real T&C excerpt → Scan → 4–6 clauses light up with categories and reason words
2. Paste a normal sentence ("Orders ship within 2 days") → stays green
3. Open Sample Sites → one pre-scanned site with its flagged clauses
4. Open Dashboard → "% of sites with unfavorable terms by popularity band" + model comparison
5. One-line conclusion with your best F1 and the popularity finding

---

## 30. Literature Review Papers (15)

| # | Paper | Venue / Year | Why it is relevant |
|---|---|---|---|
| 1 | **Tsai et al., Harmful Terms and Where to Find Them** | WWW 2025 (A\*) | **Base paper** |
| 2 | Lippi et al., *CLAUDETTE: an automated detector of potentially unfair clauses in online terms of service* | Artificial Intelligence and Law, 2019 | Classic ML detection of unfair ToS clauses (closest prior task) |
| 3 | Chalkidis et al., *LexGLUE: A Benchmark Dataset for Legal Language Understanding in English* | ACL 2022 | Includes the UNFAIR-ToS task; legal-text transformer baselines |
| 4 | Harkous et al., *Polisis: Automated Analysis and Presentation of Privacy Policies Using Deep Learning* | USENIX Security 2018 | Deep learning over policy documents + user-facing tool |
| 5 | Mathur et al., *Dark Patterns at Scale: Findings from a Crawl of 11K Shopping Websites* | PACM HCI (CSCW) 2019 | Large-scale measurement of deceptive practices on shopping sites |
| 6 | Gray et al., *The Dark (Patterns) Side of UX Design* | CHI 2018 | Foundational taxonomy of deceptive design |
| 7 | Luguri & Strahilevitz, *Shining a Light on Dark Patterns* | Journal of Legal Analysis, 2021 | Evidence of consumer harm; legal angle |
| 8 | Yada et al., *Dark Patterns in E-commerce: A Dataset and its Baseline Evaluations* | IEEE BigData 2022 (arXiv 2211.06543) | Text classification of shopping-site manipulation with BERT/RoBERTa |
| 9 | Yada et al., *Why is the User Interface a Dark Pattern? Explainable Auto-Detection* | arXiv 2401.04119 (2023) | LIME/SHAP explanations for detection |
| 10 | Vedhapriyavadhana et al., *Detecting dark patterns in shopping websites – a multi-faceted approach using BERT* | Enterprise Information Systems, 2025 | BERT + browser extension for shopping sites |
| 11 | Shi et al., *50 Shades of Deceptive Patterns* (DPGuard) | WWW 2025 (A\*) | Multimodal LLM detection; same venue |
| 12 | Nayak et al., *Automatically Detecting Online Deceptive Patterns* (AutoBot) | ACM CCS 2025 (A\*) | Screenshot-based web detection; distilling LLMs into small models |
| 13 | Bitaab et al., *ScamNet: Explainable LLM-based Fraudulent Shopping Website Detection* | AAAI 2025 (A\*) | Explainable LLM detection for shopping sites |
| 14 | Bouhoula et al., *Automated Large-Scale Analysis of Cookie Notice Compliance* | USENIX Security 2024 (A\*) | Large-scale automated compliance measurement on the web |
| 15 | Li et al., *A Comprehensive Study on Dark Patterns* | arXiv 2412.09147 (2024) | Survey of taxonomies, tools and coverage gaps |

**Spares:** Le Pochat et al., *Tranco* (NDSS 2019, dataset citation); Kocyigit et al., *DeceptiLens* (FAccT 2025); Kran et al., *DarkBench* (ICLR 2025); Rossi & Parkin, *Regulatory Practitioner Views on Automated Detection of Deceptive Design Patterns* (CHI 2026).

> Verify each paper's venue and year when you download it, and replace any you cannot access.

**Literature review table format (one row per paper):**
`Authors & Year | Venue | Problem | Method | Dataset | Results | Limitations | Relevance to TrickLens`

---

*Base paper: E. Tsai, N. Mangaokar, B. Zheng, H. Zheng, A. Prakash (2025). Harmful Terms and Where to Find Them: Measuring and Modeling Unfavorable Financial Terms and Conditions in Shopping Websites at Scale. Proceedings of the ACM Web Conference 2025 (WWW '25). https://doi.org/10.1145/3696410.3714573*
