# DS-A1 | Data Provenance and Measurement Audit: step-by-step guide

**Capstone thread:** *Provenance-conditioned fairness intervals on the UCI Adult dataset.*
A1 freezes the data, audits it, defines the estimand, and builds the tools (provenance grid + PSR) that A2-A6 reuse.

> **Deadline check:** the assignment says 2026-09-30 16:30 Asia/Shanghai = **14:00 IST (India)** the same day. Confirm the time zone on the platform.

## What is in this folder
| Path | What it is |
|---|---|
| `notebooks/DS-A1_provenance_audit.ipynb` | The executable notebook (run top to bottom) |
| `notebooks/audit_source.py` | Same notebook as plain text (easier to diff in Git); `scripts/py_to_ipynb.py` rebuilds the .ipynb |
| `scripts/` | `build_report.py` (PDF), `build_report_docx.py` (Word), `lineage_fig.py`, `make_synthetic_adult.py` (offline dry run only) |
| `report/DS-A1_report.pdf` and `.docx` | The report in PDF and Word. **Both rebuilt automatically with your real numbers when the notebook finishes** (`python scripts/build_report_docx.py` for Word only) |
| `report/submission_summary.txt` | The 150-300 word platform summary |
| `docs/` | `data_card.md`, `data_dictionary.csv/.md`, `ai_use_log.md`, `draft_corrections.md`, `novelty_notes.md`, `capstone_roadmap.md` |
| `data/raw/` | Raw UCI files + `frozen_hashes.json` (created on first run) |
| `outputs/` | Tables, figures, `audit_results.json`, `data_card.json` (created by the notebook) |

## Part A: Set up (10 minutes)
> **Using Anaconda Prompt on Windows?** Follow `docs/GITHUB_AND_ANACONDA_GUIDE.md` (also as `.docx`). It replaces Parts A and D with exact Anaconda + Git + GitHub commands.

1. **Install Python 3.10+** from python.org (tick "Add Python to PATH" on Windows). Check: `python --version`.
2. **Unzip** this folder and open a terminal *inside* it (Windows: type `cmd` in the folder's address bar; Mac: right-click > New Terminal at Folder).
3. **Create a virtual environment** (an isolated toolbox so versions don't clash):
   - Windows: `python -m venv .venv` then `.venv\Scripts\activate`
   - Mac/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
4. **Install packages:** `pip install -r requirements.txt`
5. *(Optional, 1 minute)* prove your setup works with fake data: `bash tests/dry_run.sh` (Windows: use Git Bash or skip). Then delete `outputs_synthetic/`, `data/synthetic_raw/`, and re-run Part B to overwrite `report/`.

## Part B: Run the real audit (10 minutes)
6. Start Jupyter: `jupyter notebook` and open `notebooks/DS-A1_provenance_audit.ipynb` (or open it in VS Code).
7. **Kernel > Restart & Run All.** The first run downloads the UCI files and **freezes their SHA-256 hashes**.
   - If the download fails (firewall/network), open https://archive.ics.uci.edu/ml/machine-learning-databases/adult/ , save `adult.data`, `adult.test`, `adult.names` into `data/raw/`, and run again.
8. Read the printed tables. Things to look for and write down in your own words:
   - Do the published counts pass (48,842 / 32,561 / 16,281)?
   - How many duplicates? Do any have conflicting labels?
   - Is the income rate different for rows with missing `occupation`? (Missing is then *informative*.)
   - How much of the sex gap remains after adding covariates (M0 to M4)?
   - Which metrics have PSR > 1?
9. When the notebook ends, it builds `report/DS-A1_report.pdf` automatically. If not: `python scripts/build_report.py`.

## Part C: Make it yours (30-60 minutes): required for integrity
10. Open `scripts/build_report.py` and replace `STUDENT`, `STUDENT_ID`, `REPO_URL`; re-run `python scripts/build_report.py`.
11. Read `docs/draft_corrections.md`: it lists what was wrong in the original draft. Make sure you understand each item.
12. Edit `docs/ai_use_log.md` so that it states exactly what *you* did and verified. Open Ding et al. (2021, arXiv:2108.04884) and the UCI page and confirm the facts you cite.
13. Add one sentence with your real headline finding to the `SUMMARY` text inside `scripts/build_report.py` (must stay 150-300 words; the builder checks this and rewrites `report/submission_summary.txt`).
14. Read `docs/novelty_notes.md`; do a short literature search so you can state precisely what is new.

## Part D: GitHub and submit (15 minutes)
15. Create a new **public** (or as instructed) repository on github.com, e.g. `ds-capstone-adult-provenance`.
16. In the project folder:
    ```
    git init
    git add .
    git commit -m "DS-A1: provenance and measurement audit"
    git branch -M main
    git remote add origin https://github.com/<your-username>/ds-capstone-adult-provenance.git
    git push -u origin main
    git tag a1-v1.0
    git push origin a1-v1.0
    ```
17. Save your exact package versions for reproducibility: `pip freeze > requirements-lock.txt`, commit and push again (move the tag: `git tag -f a1-v1.0 && git push -f origin a1-v1.0`).
18. On https://learn.spaiq.ai upload the PDF, paste the summary, and paste the URL of tag `a1-v1.0` (`https://github.com/<you>/<repo>/releases/tag/a1-v1.0` or the tree URL).

## Troubleshooting
| Problem | Fix |
|---|---|
| `HASH MISMATCH` | Files changed since freezing. Re-download; delete `data/raw/frozen_hashes.json` **only** if you intentionally start over. |
| `ModuleNotFoundError` | Activate the venv, then `pip install -r requirements.txt`. |
| Download 403/timeout | Save the three files manually (step 7). |
| Notebook slow | Set `ADULT_N_BOOT=100` (environment variable) for a quick test; use 200+ for the final run. |
| PDF has `[Your Name]` | Edit constants in `scripts/build_report.py` (step 10). |

## Honest limits of this package
- The notebook was tested end to end on **synthetic** data in the exact UCI format (no internet in the build environment), so its logic is verified but the **real numbers are yours to generate**.
- The 32-state grid is an inner bound of all possible preprocessing histories.
- The sex-gap decomposition is descriptive, not causal.
