#!/usr/bin/env bash
# Smoke test with FAKE data in the UCI file format (Mac/Linux). Numbers from this run are meaningless.
set -e
cd "$(dirname "$0")/.."
python scripts/make_synthetic_adult.py data/synthetic_raw
cd notebooks
ADULT_RAW_DIR=../data/synthetic_raw ADULT_OUT_DIR=../outputs_synthetic ADULT_N_BOOT=20 \
  jupyter nbconvert --to notebook --execute DS-A1_provenance_audit.ipynb --output dry_run_executed.ipynb
echo "Smoke test OK. Fake outputs are only in outputs_synthetic/ (safe to delete with data/synthetic_raw/)."
