# EDA Findings — Phase 1 (ShopTC-100K split 1)

Numbers from `docs/prep_stats.json` (produced by `scripts/run_data_prep.py`, seed 42).
Figures: `report/figures/eda_*.png`. Notebook: `notebooks/01_eda_preprocessing.ipynb`.

## Inputs
- ShopTC-100K `sanitized_split1.csv` — 523,760 rows, 1,979 websites, columns `url`, `paragraph` (verified).
- Tranco list `X8L4N`, created 2026-12-28 (30-day window 2026-11-29 → 2026-12-28), top 1M, pay-level domains.

## What the raw data is really like
| Finding | Number | Handling |
|---|---|---|
| Rows are paragraphs, not sentences | median 37 words, max 15,998 | `split_sentences()` |
| Exact duplicate rows within a site | 315,810 of 523,760 (60.3%) | per-site dedupe before + after splitting |
| Mojibake (UTF-8 read as cp1252) | present (e.g. `â€™`, `Ð¿`) | `ftfy` in `clean_text()`; 16 suspicious strings remain of 407k |
| Non-English text | 33,414 sentences dropped | `is_english()` stopword/ASCII heuristic |
| One site dominates | quickbooks.com = 7,889 sentences (1.9%) | per-site cap in the labeling pool |

## Pipeline funnel
| Step | Rows |
|---|---|
| Raw paragraphs | 523,760 |
| After per-site paragraph dedupe | 207,950 |
| Sentences after splitting | 599,090 |
| After length filter (5–120 words) | 539,343 |
| After English filter | 505,929 |
| **After per-site sentence dedupe (final)** | **407,266** sentences, 1,967 websites |
| Unique texts across all sites | 316,858 |

## Corpus profile
- Median 23 words per sentence; median 110 sentences per website.
- Websites per band: Top 1K 21 · 1K-10K 144 · 10K-50K 623 · 50K-100K 621 · Not ranked 558.
- **Not ranked = 28%**: ShopTC was built from an older Tranco top-100K; popularity has drifted. State this caveat next to every popularity result (RQ4).
- Keyword candidates: 61,292 sentences (15.0%). Top keywords: fee 13,483 · arbitration 11,531 · refund 9,747 · cancel 8,651 · subscription 7,919.
- Keyword rate by band: 16.2% / 16.7% / 15.4% / 14.5% / 14.2% (Top 1K → Not ranked). This is keyword frequency, **not** unfavorable-term prevalence.

## Labeling pool (`data/label_pool.csv`)
- 1,200 rows = 600 keyword + 600 random; 636 websites; max 5 per site per half; globally deduplicated.
- 200 overlap rows (100 + 100) for double annotation.
- The random half contains 76 keyword candidates (12.7%), close to the corpus rate (15%) as expected for an unbiased sample.

## Consequences for later phases
1. The TS sentence splitter in the web app must mirror `split_sentences()` (open issue #16).
2. The keyword filter is broad (high recall, low precision) — the rule baseline will show many false positives.
3. The corpus contains some non-shopping and adult domains (it inherits the paper's GPT-4o shopping filter); exclude adult domains from the public demo sample (open issue #18).
4. Cap sentences per site in the Neon demo sample too.
