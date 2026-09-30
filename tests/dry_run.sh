#!/usr/bin/env bash
# Offline dry run with FAKE data (Mac/Linux). Windows users: see docs/GITHUB_AND_ANACONDA_GUIDE (Part 4b).
set -e
cd "$(dirname "$0")/.."
python scripts/make_synthetic_adult.py data/synthetic_raw
cd notebooks
ADULT_RAW_DIR=../data/synthetic_raw ADULT_OUT_DIR=../outputs_synthetic ADULT_N_BOOT=20 \
  jupyter nbconvert --to notebook --execute DS-A1_provenance_audit.ipynb --output dry_run_executed.ipynb
echo "Dry run OK. Fake outputs (incl. fake reports) are ONLY in outputs_synthetic/. Delete it and data/synthetic_raw/."
