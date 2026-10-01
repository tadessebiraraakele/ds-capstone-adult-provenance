# Data Provenance and Measurement Audit of the UCI Adult Income Dataset

Assignment DS-A1 of a Data Science capstone. The project audits the UCI Adult (Census Income) dataset, a 1994 U.S. Current Population Survey extract, and asks what the file can and cannot support. It then treats the dataset's undocumented preprocessing history as a source of measurable uncertainty.

**Author:** Tadesse Birara Akele (Wollo University)

## What the project does

1. **Freezes the data.** The raw UCI files are hashed with SHA-256 (`data/raw/frozen_hashes.json`); every later run verifies the hashes and stops if a file changed.
2. **Audits the data.** Schema, range, missingness (including its relation to the target), duplicates, anomalies and a leakage screen are all computed, not assumed.
3. **Tests a measurement counterexample.** The sex gap in the `>50K` rate is decomposed with nested logistic models (average marginal effects). The result is descriptive, not causal.
4. **Introduces a provenance-conditioned estimand.** The unknown processing state `pi` of the file is enumerated as a grid of 32 documented choices (release scope, missing rows, duplicates, top-coded capital gains, survey weights). Each statistic is reported as a range over the grid and compared with its bootstrap sampling interval through a **Provenance-to-Sampling Ratio (PSR)**. PSR above 1 means provenance uncertainty exceeds sampling noise.

Method details, limitations and what is and is not new are in [`docs/methodology_notes.md`](docs/methodology_notes.md).

## Headline results (run of 2026-09-30, from `outputs/audit_results.json`)

| Item | Result |
|---|---|
| Records | 48,842 (32,561 train file, 16,281 test file) |
| Missing values | workclass 5.73%, occupation 5.75%, native-country 1.75% |
| P(>50K) when workclass is missing vs observed | 0.095 vs 0.248, so missingness is informative |
| Exact duplicate rows | 52 in the combined file |
| Sex gap (Male minus Female) in P(>50K) | 0.195 raw, 0.077 after age, hours, education, relationship, occupation and workclass (40% of the raw gap remains) |
| PSR: overall rate / raw sex gap / raw race gap / adjusted sex gap | 1.9 / 0.9 / 0.6 / 0.8 |

Only the overall positive rate has a provenance range wider than its sampling interval. The gap statistics are more sensitive to sampling noise than to the 32 processing choices considered. The grid is a finite subset of possible histories, so these ranges are inner bounds.

## Repository layout

| Path | Content |
|---|---|
| `notebooks/DS-A1_provenance_audit.ipynb` | Executed audit notebook |
| `notebooks/audit_source.py` | The same notebook as plain text (`scripts/py_to_ipynb.py` rebuilds the `.ipynb`) |
| `src/provenance_audit/` | Reusable core (loading, processing states, metrics, multiverse, bootstrap, PSR) for A2-A6 |
| `scripts/` | Report builders (PDF and Word), lineage figure, notebook converter, synthetic-data generator for smoke tests |
| `tests/` | `test_core.py` (the core module reproduces the notebook's results exactly) and `dry_run.sh` (smoke test on fake data) |
| `report/` | `DS-A1_report.pdf`, `DS-A1_report.docx`, `submission_summary.txt` |
| `outputs/` | Tables (`tables/`), figures (`figures/`), `audit_results.json`, `data_card.json` |
| `docs/` | Data card, data dictionary, methodology notes, AI-use log, capstone roadmap |
| `data/raw/` | `frozen_hashes.json` (the raw files are downloaded on first run and not committed) |
| `environment.yml`, `requirements.txt` | Software environment |

## Reproducing the results

```bash
conda env create -f environment.yml        # or: pip install -r requirements.txt
conda activate ds-capstone
cd notebooks
jupyter nbconvert --to notebook --execute --inplace DS-A1_provenance_audit.ipynb
```

The first run downloads `adult.data`, `adult.test` and `adult.names` from the UCI repository and records their hashes. If the automatic download is blocked, save the three files from <https://archive.ics.uci.edu/dataset/2/adult> into `data/raw/` and run again. Fixed seed: `20260930`. Set `ADULT_N_BOOT` to change the number of bootstrap replicates (default 200).

`scripts/make_synthetic_adult.py` writes fake data in the UCI file format for smoke-testing the pipeline (`tests/dry_run.sh`). Its numbers are meaningless and are never used in the report.

## Data source and license

UCI Machine Learning Repository, Adult dataset (Becker and Kohavi, 1996), listed under CC BY 4.0: <https://archive.ics.uci.edu/dataset/2/adult>. The code in this repository is released under the MIT License (see `LICENSE`).

## Using the core module in later assignments

```python
import sys; sys.path.insert(0, "../src")      # from a notebook inside notebooks/
from provenance_audit import load_adult, run_multiverse, bootstrap_baseline, psr_table, DIMS
df = load_adult("../data/raw")
mv = run_multiverse(df)                          # 32 states x 4 metrics
```

New provenance dimensions are added by extending `DIMS` and `apply_state`. Run `python tests/test_core.py` to confirm the module still reproduces the A1 results.

## Limitations

- 1994 data. No statement about the current U.S. income distribution is supported.
- The 32-state grid is not exhaustive; the bootstrap is computed at one baseline state.
- The sex-gap decomposition is descriptive. Covariates such as occupation and hours can be mediators, so adjusting for them does not identify a causal effect.
- Fairness and gap statistics computed from this file should be read as intervals, not exact values.

## Selected references

Ding, F., Hardt, M., Miller, J. & Schmidt, L. (2021). *Retiring Adult: New Datasets for Fair Machine Learning.* NeurIPS. arXiv:2108.04884.
Manski, C. F. (2003). *Partial Identification of Probability Distributions.* Springer.
Steegen, S., Tuerlinckx, F., Gelman, A. & Vanpaemel, W. (2016). Increasing transparency through a multiverse analysis. *Perspectives on Psychological Science, 11*(5).
The full list is in `report/DS-A1_report.pdf`.
