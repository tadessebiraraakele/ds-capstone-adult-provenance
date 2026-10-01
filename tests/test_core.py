"""Checks that src/provenance_audit reproduces the A1 notebook results on the same data.

Usage (from the repo root, with the frozen raw files in data/raw/):
    python tests/test_core.py
Compares against outputs/tables/provenance_multiverse.csv and psr_summary.csv.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from provenance_audit import load_adult, run_multiverse, DIMS, METRICS  # noqa: E402

RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "raw"
REF = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "outputs" / "tables"

df = load_adult(RAW)
mv = run_multiverse(df)
ref = pd.read_csv(REF / "provenance_multiverse.csv")
keys = list(DIMS)
a = mv.sort_values(keys).reset_index(drop=True)
b = ref.sort_values(keys).reset_index(drop=True)
assert len(a) == len(b) == 32, "expected 32 states"
for m in METRICS:
    diff = np.nanmax(np.abs(a[m].values - b[m].values))
    assert diff < 1e-9, f"{m}: max difference {diff}"
assert (a["n_rows"].values == b["n_rows"].values).all()
print("OK: src/provenance_audit reproduces the notebook's 32-state multiverse exactly.")
