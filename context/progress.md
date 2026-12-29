# Progress Log

> Running status of the project. Update at the end of every work session.
> Current phase: **Phase 0 — Setup** (29 Dec → 31 Dec 2026).

## Status snapshot

| Phase | Window | Status |
|---|---|---|
| 0 Setup | 29–31 Dec 2026 | 🟡 in progress |
| 1 Data + preprocessing | 1–7 Jan 2027 | ⚪ not started |
| 2 Labeling | 5–14 Jan 2027 | ⚪ |
| 3 Warehouse + ETL | 8–18 Jan 2027 | ⚪ |
| 4 Baselines | 12–20 Jan 2027 | ⚪ |
| ⭐ Mid-term | 21–28 Jan 2027 | ⚪ |
| 5 DistilBERT + category | 29 Jan–10 Feb 2027 | ⚪ |
| 6 Scale, topics, XAI | 8–20 Feb 2027 | ⚪ |
| ⭐ Interim | 24–26 Feb 2027 | ⚪ |
| 7 App + deploy | 16 Feb–5 Mar 2027 | ⚪ |
| 8 Report + viva | 1–14 Mar 2027 | ⚪ |
| ⭐ Final | 15–22 Mar 2027 | ⚪ |

## Facts to fill once known

| Item | Value |
|---|---|
| GitHub repo URL | https://github.com/dineshsainieng7851-del/TrickLens (`main`, has 1 initial commit) |
| Neon project / region | |
| Vercel URL | |
| Tranco list ID + date | |
| ShopTC split used | |
| Free-tier limits checked on | |
| Team members → roles (A Data & Warehouse / B Mining / C App & Report) | |

## Log (newest first)

### 2026-12-29 — Phase 0 scaffold
- Repo skeleton per project.md §24; `.gitignore` (data/raw, processed, checkpoints, .env ignored; labeled data + model.json committed), `.gitattributes` (LF), `.env.example`, `pyproject.toml` (pytest/black/ruff).
- Requirements split: `requirements.txt` (core), `requirements-dl.txt` (Colab GPU phases), `requirements-dev.txt`.
- Code: `src/config.py` (paths, SEED=42, `set_seed`, `load_env`), `src/constants.py` (categories, bands, models — exact strings), `etl/etl_pipeline.py` (`get_engine`, `check_connection`, `--check` CLI), `scripts/check_setup.py`.
- Tests: constants, config, ETL connection helpers.
- `notebooks/00_setup.ipynb` (Colab + local; reads `DATABASE_URL` from Colab Secrets).
- Docs: `docs/setup_guide.md`, `docs/paper_summary.md` (template — team fills after reading paper).
- **Still manual (team):** install local PostgreSQL 16, create Neon project, Vercel account, read paper + fill summary, CORE A* screenshot → `report/figures/core_rank_www.png`.

### 2026-12-29
- Analysed `project.md`; created `context/` docs (architecture, system design, deployment, benchmark,
  performance review, roadmap, contracts, conventions, decisions, open issues, progress).
- Found 17 plan gaps → `context/open_issues.md` (notably NULL term_type uniqueness, keyword pool bias, TF-IDF parity).
- Folder is not yet a git repo; no code yet.
