# Conventions — how we write code in TrickLens

## General
- **₹0 rule:** no paid APIs, services or datasets. Anything new must be free and open.
- **Reproducibility:** seed `42` everywhere (`random`, `numpy`, `torch`, sklearn `random_state`, HF `set_seed`).
  Pin versions in `requirements.txt` / `web/package-lock.json`.
- **Single sources of truth:** keyword list → `src/keywords.py`; category/band/model names →
  `src/constants.py` (mirrored in `web/lib/constants.ts`); exact strings in [api_contracts.md](api_contracts.md).
- **Never touch the test split** for tuning or threshold choice.
- Secrets only via env vars (`DATABASE_URL`). `.env` gitignored; `.env.example` committed.
- Large data (`data/raw/`, ShopTC CSVs, Tranco, model checkpoints) not committed; document download steps.

## Python (`src/`, `etl/`)
- Python 3.10+, type hints on public functions, docstrings (one line + args/returns).
- Function names exactly as in project.md §23 so docs, report and code agree.
- Pure functions in `src/` (DataFrame in → DataFrame out); I/O at the edges (notebooks, ETL CLI).
- `pathlib.Path` for paths; never hard-code `C:\…` or Colab `/content/…` — use a `ROOT` config.
- Logging via `logging`, not `print`, in ETL; audit lines go to `etl/etl_log.txt`.
- Tests with `pytest` under `tests/` for: `clean_text`, `assign_popularity_band`, `keyword_filter`,
  `import_labels` validation, `compute_kappa`, `export_lr_to_json` round-trip.
- Formatting: `black` + `ruff` (free).

## Notebooks
- Numbered `01_…` to `06_…`; each starts with a markdown cell: goal, inputs, outputs.
- Notebooks import from `src/` — no copy-pasted logic. Final `TrickLens_Final.ipynb` = narrative + calls.
- Clear outputs of heavy cells before committing, except final figures/tables.

## SQL (`sql/`)
- Lowercase snake_case identifiers; `dim_*`, `fact_*`, `mv_*` prefixes.
- Every OLAP query has a header comment: `-- Qn <OPERATION>: <question>`.
- Scripts idempotent where possible (`IF NOT EXISTS`, `ON CONFLICT`).

## Web (`web/`, TypeScript)
- Next.js App Router, TypeScript strict, Tailwind, Recharts.
- `lib/` pure logic (`splitSentences`, `vectorize`, `scoreSentence`) with unit tests (Vitest/Jest) incl. the Python parity fixture.
- API routes validate input and return JSON errors with proper status codes.
- App is read-only against the DB; only queries materialized views.
- Accessible colours: risky/OK states must not rely on red/green alone (icon + text label too).

## Git
- Remote: https://github.com/dineshsainieng7851-del/TrickLens, branch `main` (always deployable — Vercel auto-deploys).
- **Push cadence:** once at the end of each phase, as **4–6 commits** grouped by concern, e.g.
  1. `chore: …` scaffold / config / dependencies
  2. `feat(<module>): …` main code
  3. `test(<module>): …` tests
  4. `docs(notebooks): …` notebook / figures
  5. `docs(context): …` context docs, progress, benchmark updates
- Commit messages: Conventional Commits style, imperative, scoped — `feat(etl): load dim_term in batches`;
  short subject (≤ 72 chars) + a body explaining what and why when useful.
- **Authorship:** each team member commits under their own git identity only. No `Co-Authored-By`
  trailers or tool-attribution lines in commit messages or PR text.
- Tag phase ends: `phase-0`, `phase-1`, … (optional, useful for evaluations).

## Documentation
- Update the relevant `context/*.md` in the same change as the code it describes.
- Record non-obvious choices in [decisions.md](decisions.md); record status in [progress.md](progress.md).
