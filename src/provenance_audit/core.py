"""Core functions of the DS-A1 provenance audit, extracted from the notebook so later assignments can import them.

The notebook (notebooks/DS-A1_provenance_audit.ipynb) remains the A1 record; this module reproduces the same logic.
tests/test_core.py checks that both give identical results on the same data.
"""
from __future__ import annotations

import itertools
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

COLS = ["age", "workclass", "fnlwgt", "education", "education-num", "marital-status", "occupation",
        "relationship", "race", "sex", "capital-gain", "capital-loss", "hours-per-week", "native-country", "income"]
FEATURES = COLS[:-1]
CAT_COLS = ["workclass", "education", "marital-status", "occupation", "relationship", "race", "sex", "native-country"]
NUM_COLS = ["age", "fnlwgt", "education-num", "capital-gain", "capital-loss", "hours-per-week"]
MISS_COLS = ["workclass", "occupation", "native-country"]

# Provenance / handling grid (2^5 = 32 states). Extend DIMS in A2 to add new provenance dimensions.
DIMS = {"scope": ["both", "train"], "missing": ["keep", "drop"], "dups": ["keep", "drop"],
        "topcode": ["keep", "drop"], "weight": ["unweighted", "fnlwgt"]}
BASELINE = {"scope": "both", "missing": "keep", "dups": "keep", "topcode": "keep", "weight": "unweighted"}
METRICS = {"p_gt50k": "Overall P(>50K)", "sex_gap_raw": "Sex gap (M-F), raw",
           "race_gap_raw": "Race gap (White-Black), raw", "sex_gap_adj": "Sex gap (M-F), adjusted*"}
ADJ_NUM = ["age", "hours-per-week", "education-num"]


def load_adult(raw_dir) -> pd.DataFrame:
    """Load the frozen raw UCI files (adult.data + adult.test) with a `split` column."""
    raw_dir = Path(raw_dir)

    def read(path, split):
        d = pd.read_csv(path, header=None, names=COLS, skipinitialspace=True, na_values=["?"],
                        skiprows=1 if split == "test" else 0)
        d["income"] = d["income"].astype(str).str.strip().str.rstrip(".")
        d["split"] = split
        return d

    return pd.concat([read(raw_dir / "adult.data", "train"), read(raw_dir / "adult.test", "test")], ignore_index=True)


def apply_state(d: pd.DataFrame, s: dict) -> pd.DataFrame:
    if s["scope"] == "train":
        d = d[d["split"] == "train"]
    if s["missing"] == "drop":
        d = d.dropna(subset=MISS_COLS)
    if s["dups"] == "drop":
        d = d.drop_duplicates(subset=COLS)
    if s["topcode"] == "drop":
        d = d[d["capital-gain"] != 99999]
    return d


def sex_ame(d, num, cat, w=None, seed=None) -> float:
    """Average marginal effect of Male vs Female on P(income>50K) (descriptive, not causal)."""
    X = pd.DataFrame({"male": (d["sex"] == "Male").astype(float).values})
    for c in num:
        X[c] = d[c].astype(float).values
    if cat:
        dm = pd.get_dummies(d[cat].fillna("Missing").astype(str), drop_first=True).astype(float).reset_index(drop=True)
        X = pd.concat([X, dm], axis=1)
    X.columns = [str(c) for c in X.columns]
    y = (d["income"] == ">50K").astype(int).values
    w = np.ones(len(d)) if w is None else np.asarray(w, float) / np.mean(w)
    sc = StandardScaler().fit(X)
    mdl = LogisticRegression(penalty=None, max_iter=5000).fit(sc.transform(X), y, sample_weight=w)
    X1, X0 = X.copy(), X.copy()
    X1["male"], X0["male"] = 1.0, 0.0
    return float(np.average(mdl.predict_proba(sc.transform(X1))[:, 1] - mdl.predict_proba(sc.transform(X0))[:, 1], weights=w))


def state_metrics(d: pd.DataFrame, weighted: bool) -> dict:
    y = (d["income"] == ">50K").astype(int).values
    w = d["fnlwgt"].astype(float).values if weighted else np.ones(len(d))

    def grp(col, val):
        m = (d[col] == val).values
        return float(np.average(y[m], weights=w[m])) if m.any() else np.nan

    return {"p_gt50k": float(np.average(y, weights=w)),
            "sex_gap_raw": grp("sex", "Male") - grp("sex", "Female"),
            "race_gap_raw": grp("race", "White") - grp("race", "Black"),
            "sex_gap_adj": sex_ame(d, ADJ_NUM, [], w if weighted else None)}


def run_multiverse(df: pd.DataFrame, dims: dict | None = None) -> pd.DataFrame:
    dims = dims or DIMS
    rows = []
    for combo in itertools.product(*dims.values()):
        s = dict(zip(dims, combo))
        d = apply_state(df, s)
        rows.append({**s, "n_rows": len(d), **state_metrics(d, s.get("weight") == "fnlwgt")})
    return pd.DataFrame(rows)


def bootstrap_baseline(df: pd.DataFrame, n_boot: int = 200, seed: int = 20260930, state: dict | None = None):
    base_df = apply_state(df, state or BASELINE).reset_index(drop=True)
    rng = np.random.default_rng(seed)
    boot = [state_metrics(base_df.iloc[rng.integers(0, len(base_df), len(base_df))], False) for _ in range(n_boot)]
    return pd.DataFrame(boot), state_metrics(base_df, False)


def psr_table(mv: pd.DataFrame, boot: pd.DataFrame, base_metrics: dict) -> pd.DataFrame:
    rows = []
    for m, label in METRICS.items():
        lo, hi = np.nanpercentile(boot[m], [2.5, 97.5])
        pmin, pmax = mv[m].min(), mv[m].max()
        rows.append({"metric": label, "baseline": base_metrics[m], "prov_min": pmin, "prov_max": pmax,
                     "prov_width": pmax - pmin, "boot_lo": lo, "boot_hi": hi, "boot_width": hi - lo,
                     "PSR": (pmax - pmin) / (hi - lo)})
    return pd.DataFrame(rows)
