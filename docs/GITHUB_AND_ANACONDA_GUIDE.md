# DS-A1 Capstone: Anaconda + Git + GitHub, step by step

For Windows with **Anaconda Prompt** already installed. Type the commands exactly as shown (one line at a time, press Enter after each). Text in CAPITALS such as YOUR-USERNAME is something you replace. Lines starting with `REM` are comments; you do not need to type them.

> **Note:** Deadline reminder: 2026-09-30 16:30 Asia/Shanghai = 14:00 IST. Do Parts 1 to 4 first (they create your real results), and push to GitHub (Parts 7 to 9) before uploading.


## Part 0. Before you start (5 minutes)

- Create a free GitHub account at https://github.com/signup and verify your e-mail address.
- Unzip `DS-A1_capstone_package.zip` (right-click > Extract All) to a short path with no spaces, for example `D:\Projects\DS-A1_capstone` or `C:\Users\YOU\DS-A1_capstone`.
- Open **Anaconda Prompt** from the Start menu. The word `(base)` should appear at the start of the line.


## Part 1. Go to the project folder

```bat
REM Switch drive if needed (D: example) and go to the folder. /d changes drive and folder together.
cd /d D:\Projects\DS-A1_capstone
dir
```

`dir` must list README.md, notebooks, scripts, docs, data and so on. If it does not, you are in the wrong folder. Tip: in File Explorer, click the address bar, copy the path, and paste it after `cd /d `.


## Part 2. Create the Anaconda environment

An environment is an isolated toolbox for this project, so package versions never clash with other work.

```bat
conda create -n ds-capstone python=3.12 -y
conda activate ds-capstone
conda install -y numpy pandas scikit-learn matplotlib pillow jupyter nbformat nbconvert ipykernel
pip install reportlab python-docx
python -m ipykernel install --user --name ds-capstone --display-name "Python (ds-capstone)"
python -c "import pandas, sklearn, matplotlib, reportlab, docx; print('ALL OK')"
```

Expected last line: `ALL OK`. The prompt should now start with `(ds-capstone)`. **Every time you open a new Anaconda Prompt**, run `conda activate ds-capstone` and `cd /d` to the folder again.


## Part 3. Install and configure Git

```bat
git --version
```

If you see a version number, skip the next line. If Windows says git is not recognized, install it inside the environment:

```bat
conda install -y git
```

Tell Git who you are (use the same e-mail as your GitHub account; the name appears on your commits):

```bat
git config --global user.name "Your Full Name"
git config --global user.email "you@example.com"
git config --global init.defaultBranch main
git config --global --list
```


## Part 4. Run the audit (creates your real results)


### 4a. Real run

```bat
cd notebooks
jupyter nbconvert --to notebook --execute --inplace DS-A1_provenance_audit.ipynb
cd ..
```

This downloads the UCI files, freezes the SHA-256 hashes, runs every check, and builds `report\DS-A1_report.pdf` and `report\DS-A1_report.docx` with your real numbers. It takes a few minutes. Alternatively run `jupyter notebook`, open the notebook, choose the kernel **Python (ds-capstone)**, and use *Kernel > Restart & Run All*, which lets you read each table as it appears.

- If the download fails with 403 or a timeout, open https://archive.ics.uci.edu/ml/machine-learning-databases/adult/ in your browser, save `adult.data`, `adult.test`, `adult.names` into `data\raw\`, and run 4a again.
- Check that these now exist: `data\raw\frozen_hashes.json`, `outputs\audit_results.json`, `outputs\tables\`, `outputs\figures\`.
- Check with `dir outputs` and `dir report`.


### 4b. Optional: 1-minute dry run with FAKE data (only to test your setup)

```bat
python scripts\make_synthetic_adult.py data\synthetic_raw
cd notebooks
set ADULT_RAW_DIR=..\data\synthetic_raw
set ADULT_OUT_DIR=..\outputs_synthetic
set ADULT_N_BOOT=20
jupyter nbconvert --to notebook --execute DS-A1_provenance_audit.ipynb --output dry_run_executed.ipynb
set ADULT_RAW_DIR=
set ADULT_OUT_DIR=
set ADULT_N_BOOT=
cd ..
rmdir /s /q outputs_synthetic
rmdir /s /q data\synthetic_raw
del notebooks\dry_run_executed.ipynb
```

> **Note:** The three `set X=` lines with nothing after the equals sign clear the variables. If you skip them, your next real run would read the fake data. Fake outputs go only to outputs_synthetic, never to your real report folder. Never submit numbers from a dry run.


## Part 5. Create the empty repository on GitHub (in the browser)

- Sign in at https://github.com and click the **+** at the top right, then **New repository**.
- Repository name: `ds-capstone-adult-provenance` (letters, numbers and hyphens only).
- Description (optional): `DS capstone: provenance-conditioned fairness intervals on UCI Adult`.
- Choose **Public**, unless your course says private. If private, add your instructor as a collaborator (Settings > Collaborators).
- **Do NOT tick** Add a README, Add .gitignore or Choose a license (the project already has them; ticking them causes a push error later).
- Click **Create repository**. Keep the page open; the URL looks like `https://github.com/YOUR-USERNAME/ds-capstone-adult-provenance`.


## Part 6. Personalise before you commit

```bat
notepad scripts\build_report.py
```

- Replace `STUDENT`, `STUDENT_ID` and `REPO_URL` near the top. Set `REPO_URL` to `https://github.com/YOUR-USERNAME/ds-capstone-adult-provenance/tree/a1-v1.0` (this address is already known from Part 5, and it will work once you tag in Part 9). Optionally add one sentence with your real headline finding to `SUMMARY` (keep it 150 to 300 words; the script checks).
- Edit `docs\ai_use_log.md` so it says only what you personally did and verified (`notepad docs\ai_use_log.md`).

```bat
python scripts\build_report.py
python scripts\build_report_docx.py
conda env export --no-builds > environment.yml
```

The last line saves your exact package versions so anyone (including you in A2 to A6) can recreate the environment. Open the PDF and Word file and read them once.


## Part 7. Turn the folder into a Git repository and commit

```bat
git init
git branch -M main
git add .
git status
```

`git status` lists what will be saved. Check that you see `data/raw/frozen_hashes.json` but **not** `adult.data` or `adult.test` (they are ignored on purpose; the hashes prove their identity). Check also that no `.venv` or `outputs_synthetic` folder appears. Then:

```bat
git commit -m "DS-A1: data provenance and measurement audit"
git log --oneline
```

> **Note:** If Git says 'Author identity unknown', repeat Part 3 (git config user.name and user.email).


## Part 8. Connect to GitHub and push (choose ONE login method)


### Method A (recommended): GitHub CLI, browser login, no passwords

```bat
conda install -y gh --channel conda-forge
gh auth login
```

Answer the prompts: **GitHub.com** > **HTTPS** > **Yes** (authenticate Git with your GitHub credentials) > **Login with a web browser**. Copy the 8-character code shown, press Enter, paste it in the browser page, and click Authorize. Then:

```bat
git remote add origin https://github.com/YOUR-USERNAME/ds-capstone-adult-provenance.git
git push -u origin main
```


### Method B: Personal access token (if Method A fails)

- GitHub > your avatar > **Settings** > **Developer settings** > **Personal access tokens** > **Tokens (classic)** > **Generate new token (classic)**.
- Note: `ds-capstone`; Expiration: 30 days; tick the scope **repo**; click Generate and **copy the token now** (it is shown only once).

```bat
git remote add origin https://github.com/YOUR-USERNAME/ds-capstone-adult-provenance.git
git push -u origin main
```

When asked for **Username**, type your GitHub username. When asked for **Password**, paste the token (nothing appears while pasting; that is normal) and press Enter. Your normal GitHub password does not work for pushing.

Refresh the GitHub page: your files should appear.


## Part 9. Tag the submission version and get the URL

```bat
git tag -a a1-v1.0 -m "DS-A1 submission"
git push origin a1-v1.0
```

Your stable URL for the platform (commit-pinned by the tag):

```bat
https://github.com/YOUR-USERNAME/ds-capstone-adult-provenance/tree/a1-v1.0
```

- Optional release page: `gh release create a1-v1.0 --title "DS-A1 submission" --notes "Frozen A1 deliverables"` (URL ends with `/releases/tag/a1-v1.0`).
- `REPO_URL` was already set in Part 6, so nothing has to change after tagging.

> **Note:** Order matters. If you change any file after tagging, the tag no longer points to the final version. Fix: `git add .`, `git commit -m "Final A1"`, `git tag -f -a a1-v1.0 -m "DS-A1 submission"`, `git push origin main`, `git push -f origin a1-v1.0`.


## Part 10. Verify like your instructor would

- Open a private/incognito browser window and paste the tag URL. You should see the files without logging in (if the repo is public).
- Confirm that these are present: `notebooks/DS-A1_provenance_audit.ipynb` (with outputs shown), `report/DS-A1_report.pdf`, `report/DS-A1_report.docx`, `docs/`, `data/raw/frozen_hashes.json`, `environment.yml`, `README.md`.
- Click the notebook on GitHub: tables and figures should render.
- Upload the PDF, paste the 150 to 300 word summary and the tag URL on https://learn.spaiq.ai.


## Part 11. Everyday commands for A2 to A6

| Goal | Command |
|---|---|
| Start a work session | conda activate ds-capstone  then  cd /d D:\Projects\DS-A1_capstone |
| See what changed | git status |
| Save your work | git add .  then  git commit -m "short message" |
| Upload to GitHub | git push |
| Tag assignment 2 | git tag -a a2-v1.0 -m "DS-A2 submission"  then  git push origin a2-v1.0 |
| Open notebook | jupyter notebook |
| Leave the environment | conda deactivate |
| Recreate the environment elsewhere | conda env create -f environment.yml |

Keep one repository for the whole capstone: one folder per assignment (for example `A2/`) or continue in the same structure, and tag each submission (`a2-v1.0`, `a3-v1.0`, ...).


## Troubleshooting

| Message or problem | Fix |
|---|---|
| 'conda' is not recognized | You are not in Anaconda Prompt. Open it from the Start menu. |
| 'git' is not recognized | conda activate ds-capstone, then conda install -y git. |
| Unable to create environment / slow solving | conda update -n base conda, then retry; or conda create -n ds-capstone python=3.11 -y. |
| ModuleNotFoundError: No module named ... | You are not in the environment. Run conda activate ds-capstone, then pip install reportlab python-docx. |
| HASH MISMATCH in the notebook | Files changed since freezing. Re-download them. Delete data\raw\frozen_hashes.json only if you deliberately start over. |
| Download 403 / timeout | Save the three UCI files manually into data\raw (Part 4a). |
| error: remote origin already exists | git remote set-url origin https://github.com/YOUR-USERNAME/ds-capstone-adult-provenance.git |
| src refspec main does not match any | You have not committed yet. Run git add . then git commit -m "msg", then push. |
| rejected ... fetch first / non-fast-forward | The GitHub repo was created with a README. Run git pull origin main --allow-unrelated-histories --no-edit, then git push -u origin main. |
| Authentication failed / Support for password authentication was removed | Use Method A or a personal access token as the password (Part 8). |
| warning: LF will be replaced by CRLF | Harmless on Windows. Ignore it. |
| Committed raw data by mistake | git rm -r --cached data/raw  then  git add data/raw/frozen_hashes.json -f  then commit and push. |
| Notebook cannot find kernel | python -m ipykernel install --user --name ds-capstone, then choose it in Kernel > Change kernel. |
| PDF or Word still says [Your Name] | Edit STUDENT, STUDENT_ID, REPO_URL in scripts\build_report.py and rerun both build scripts. |
