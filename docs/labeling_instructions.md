# Labeling Instructions — Phase 2 (PT + DS)

Annotators: **PT** (Pranjal Tyagi) and **DS** (Dinesh Saini). Window: **5 → 14 Jan 2027**.
Rules for *what* label to give: [`labeling_guide.md`](labeling_guide.md). This page is *how*.

| Sheet | Rows | What |
|---|---|---|
| `data/labeling/sheets/practice_TEAM.xlsx` | 20 | labeled **together** in the practice round |
| `data/labeling/sheets/sheet_PT.xlsx` | 690 | PT: 200 overlap + 490 own |
| `data/labeling/sheets/sheet_DS.xlsx` | 690 | DS: 200 overlap + 490 own |

The 200 overlap sentences are in **both** sheets, mixed in and not marked. They measure our
agreement (Cohen's kappa, RQ3), so **don't discuss any sentence until both sheets are done.**
Effort: ~15 s per sentence → about 3 hours each, in several sittings.

---

## Step 0 — Get the files
```powershell
git pull
```

## Step 1 — Practice round (together, ~30 min, by 5 Jan)
1. Both read `docs/labeling_guide.md`.
2. Open `practice_TEAM.xlsx`, label the 20 rows together. Settle the open rules
   (guide §4 rules 6–7 and the §6 severity table) and write rulings in guide §8.
3. Save it as `data/labeling/filled/practice_TEAM.xlsx`.

## Step 2 — Label your own sheet (alone)
1. Copy your blank sheet into `filled/`, keeping the same name:
   ```powershell
   copy data\labeling\sheets\sheet_PT.xlsx data\labeling\filled\sheet_PT.xlsx
   ```
2. Fill `label`, `category`, `type` from the dropdowns; `notes` when useful. Pick from the
   dropdowns, don't type. A row turns **red** if label and category contradict each other.
   A `label 0` row may leave category blank (it becomes *Not Unfavorable*).
3. The **Guide** tab lists every type with a one-line meaning.
4. Unsure after 30 s → best guess + write `unsure` in notes. Never leave a row empty.
5. **Google Sheets instead of Excel?** File → Import → upload the `.xlsx` (dropdowns survive) →
   when done, File → Download → Microsoft Excel (.xlsx) → save into `data/labeling/filled/`.

Check progress and errors any time:
```powershell
python scripts/labeling.py check
```

## Step 3 — Agreement + review (together, when both sheets are 100%)
```powershell
python scripts/labeling.py review
```
- Prints agreement and kappa (saved to `data/labeling/agreement.json`) and writes
  `data/labeling/review.csv` with every disagreement and every `unsure` row.
- Discuss each row; fill `final_label`, `final_category`, `final_type` (type code like `PP2`)
  and a short `resolution_note`. New general rulings → labeling guide §8.

## Step 4 — Freeze
```powershell
python scripts/labeling.py freeze
```
Writes `data/labeled/tricklabel_v1.csv` (with a stratified 70/15/15 split, seed 42) and
`docs/labeling_report.md`. It refuses to run while any review row is unresolved, and never
overwrites a frozen file. After this, test labels never change; corrections go to a v2.

## Step 5 — Commit (end of Phase 2)
Commit the filled sheets, `review.csv`, `agreement.json`, `tricklabel_v1.csv` and the report.

---

**Rules of thumb**
- Label the sentence as written, alone. Don't open the website.
- Don't look at the other person's sheet before Step 3.
- Take breaks — quality drops after ~150 rows in a row.
