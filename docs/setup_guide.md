# Setup Guide (Phase 0)

Every team member does sections 1–3. One person does 4–6 and shares access.
**Done when:** `python scripts/check_setup.py` prints *All required checks passed* on your machine
and `notebooks/00_setup.ipynb` connects to Neon on Colab.

---

## 1. Get the code

```powershell
git clone https://github.com/dineshsainieng7851-del/TrickLens.git
```
```powershell
cd TrickLens
```

Set your own git identity once (commits must show your name):
```powershell
git config --global user.name "Your Name"
```
```powershell
git config --global user.email "the-email-on-your-github-account@example.com"
```

## 2. Python environment (Python 3.10+)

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
pytest
```

Deep-learning packages (`requirements-dl.txt`) are only needed on Colab from Phase 5.

## 3. Local PostgreSQL 16

> No time to install yet? `python scripts/local_pg.py start` runs a throwaway PostgreSQL 16 from pip
> (`pgserver`, in `requirements-dev.txt`). See [`warehouse_guide.md`](warehouse_guide.md) §1.

1. Download the Windows installer from https://www.postgresql.org/download/windows/ (EDB installer, free).
2. Install with default port **5432**; remember the `postgres` password; tick *Command Line Tools*.
3. Add `C:\Program Files\PostgreSQL\16\bin` to PATH if `psql --version` doesn't work in a new terminal.
4. Create the database:
   ```powershell
   psql -U postgres -c "CREATE DATABASE tricklens;"
   ```
5. Copy `.env.example` → `.env` and set:
   `DATABASE_URL=postgresql://postgres:<password>@localhost:5432/tricklens`
6. Check:
   ```powershell
   python scripts/check_setup.py
   ```

## 4. Neon (cloud warehouse, free plan)

1. Sign up at https://neon.tech → **New project** `tricklens`, Postgres 16+, region closest to India (e.g. Singapore).
2. Create database `tricklens` (or rename the default).
3. Dashboard → **Connect** → copy two connection strings: the **direct** one (for the ETL, which uses
   COPY and creates views) and the **pooled** one (host contains `-pooler`, for the web app later).
4. Share it with teammates privately (never in git, chat groups that are public, or notebooks).
5. Test from your machine: put the direct string in `.env` as `DATABASE_URL_ADMIN` and run
   ```powershell
   python -m etl.etl_pipeline --check --env DATABASE_URL_ADMIN
   ```
6. Note the free-plan storage limit and today's date in `context/progress.md` ("Free-tier limits checked on").

The read-only role for the web app is created later (Phase 7, see `context/deployment.md`).

## 5. Google Colab

1. Open https://colab.research.google.com → *GitHub* tab → paste the repo URL → open `notebooks/00_setup.ipynb`.
2. 🔑 **Secrets** (left sidebar) → add `DATABASE_URL` = Neon pooled string → enable *Notebook access*.
3. Run all cells. Every check should say `[ OK ]`.
4. For later GPU work: *Runtime → Change runtime type → T4 GPU*, then run `!python scripts/check_setup.py --dl`.

## 6. Vercel

1. Sign up at https://vercel.com with **Continue with GitHub** (Hobby plan, free).
2. Make sure the account can see the TrickLens repo (repo owner may need to grant access).
3. Don't import the project yet — the Next.js app arrives in Phase 7.

## 7. Paper + rank evidence

1. Download the base paper: https://dl.acm.org/doi/pdf/10.1145/3696410.3714573 (backup https://arxiv.org/pdf/2502.01798).
2. Write `docs/paper_summary.md` in your own words (template is in the file).
3. CORE rank screenshot: https://portal.core.edu.au/conf-ranks/ → search "World Wide Web" / "The Web Conference"
   → screenshot showing rank **A\*** → save as `report/figures/core_rank_www.png`.
