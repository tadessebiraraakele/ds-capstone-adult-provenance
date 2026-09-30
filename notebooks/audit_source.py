# %% [markdown]
# # DS-A1 | Data Provenance and Measurement Audit
# **Dataset:** UCI Adult Income (1994 CPS extract) &nbsp;|&nbsp; **Course:** Data Science &nbsp;|&nbsp; **Capstone thread:** Provenance-conditioned fairness intervals
#
# **How to use this notebook:** run it top to bottom (Kernel > Restart & Run All). Every result that goes into your report is
# saved to `outputs/` automatically. Nothing here is hard-coded from memory: counts, percentages and gaps are all *computed*.
#
# **Novel element (your PhD angle):** the unknown preprocessing history of the dataset is treated as a *provenance state* `pi`.
# Instead of one number per statistic, we report the **range across plausible states** and compare it with ordinary
# sampling uncertainty through a **Provenance-to-Sampling Ratio (PSR)**.

# %% [markdown]
# ## 0. Setup

# %%
import os, sys, json, hashlib, platform, itertools, urllib.request, zipfile, io
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import cross_val_predict, StratifiedKFold
from sklearn.metrics import roc_auc_score

SEED = 20260930
np.random.seed(SEED)
pd.set_option("display.width", 140, "display.max_columns", 30)

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
RAW_DIR = Path(os.environ.get("ADULT_RAW_DIR", ROOT / "data" / "raw"))
OUT = Path(os.environ.get("ADULT_OUT_DIR", ROOT / "outputs"))
FIG, TAB = OUT / "figures", OUT / "tables"
for p in (RAW_DIR, FIG, TAB):
    p.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "scripts"))

R = {"seed": SEED, "python": platform.python_version(), "pandas": pd.__version__, "checks": {}}  # results store
print("Project root:", ROOT, "| raw data:", RAW_DIR, "| outputs:", OUT)

# %% [markdown]
# ## 1. Dataset selection and version freezing
# We freeze the **two raw files exactly as released by UCI** (`adult.data`, `adult.test`) using SHA-256.
# The first run downloads the files and records their hashes in `frozen_hashes.json`; every later run *verifies* them.
# If a hash ever changes, the notebook stops, so A2-A6 can never silently run on different data.

# %%
BASE = "https://archive.ics.uci.edu/ml/machine-learning-databases/adult/"
ZIP_FALLBACK = "https://archive.ics.uci.edu/static/public/2/adult.zip"
NEEDED = ["adult.data", "adult.test", "adult.names"]


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


missing_files = [n for n in NEEDED if not (RAW_DIR / n).exists()]
if missing_files:
    try:
        for n in missing_files:
            urllib.request.urlretrieve(BASE + n, RAW_DIR / n)
    except Exception as e1:
        try:
            with urllib.request.urlopen(ZIP_FALLBACK, timeout=60) as r:
                zipfile.ZipFile(io.BytesIO(r.read())).extractall(RAW_DIR)
        except Exception as e2:
            raise FileNotFoundError(
                f"Could not download automatically ({e1} / {e2}).\n"
                f"Manual fix: open {BASE} in your browser, save adult.data, adult.test and adult.names into {RAW_DIR}, "
                "then re-run this cell.")

hashes = {n: sha256_file(RAW_DIR / n) for n in NEEDED if (RAW_DIR / n).exists()}
registry = RAW_DIR / "frozen_hashes.json"
if registry.exists():
    frozen = json.loads(registry.read_text())
    bad = [n for n in hashes if hashes[n] != frozen["sha256"].get(n)]
    assert not bad, f"HASH MISMATCH for {bad}: data changed since freezing!"
    print("Hash check: PASSED (files identical to the frozen version)")
else:
    frozen = {"sha256": hashes, "frozen_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "source": BASE, "note": "Commit this file to GitHub."}
    registry.write_text(json.dumps(frozen, indent=2))
    print("First run: hashes frozen and saved to", registry)

DATA_HASH = hashlib.sha256("".join(f"{k}:{hashes[k]}" for k in sorted(hashes)).encode()).hexdigest()
R["sha256_files"], R["sha256_combined"], R["frozen_utc"] = hashes, DATA_HASH, frozen["frozen_utc"]
for k, v in hashes.items():
    print(f"  {k:12s} {v}")
print("Combined dataset fingerprint:", DATA_HASH)

# %% [markdown]
# ## 2. Load the data and define the schema
# Raw-file quirks handled here: no header row, `", "` separators, `?` for missing, `adult.test` has a junk first line and
# labels end with a full stop (`<=50K.`).

# %%
COLS = ["age", "workclass", "fnlwgt", "education", "education-num", "marital-status", "occupation",
        "relationship", "race", "sex", "capital-gain", "capital-loss", "hours-per-week", "native-country", "income"]
FEATURES = COLS[:-1]
CAT_COLS = ["workclass", "education", "marital-status", "occupation", "relationship", "race", "sex", "native-country"]
NUM_COLS = ["age", "fnlwgt", "education-num", "capital-gain", "capital-loss", "hours-per-week"]
MISS_COLS = ["workclass", "occupation", "native-country"]


def read_adult(path, split):
    d = pd.read_csv(path, header=None, names=COLS, skipinitialspace=True, na_values=["?"],
                    skiprows=1 if split == "test" else 0)
    d["income"] = d["income"].astype(str).str.strip().str.rstrip(".")
    d["split"] = split
    return d


df = pd.concat([read_adult(RAW_DIR / "adult.data", "train"), read_adult(RAW_DIR / "adult.test", "test")],
               ignore_index=True)
print("Shape:", df.shape)
print(df["split"].value_counts().to_string())
df.head()

# %% [markdown]
# ## 3. Schema, range, missingness, duplicate, anomaly and leakage checks

# %% [markdown]
# ### 3.1 Schema and range validation

# %%
checks = []


def add_check(name, ok, detail):
    checks.append({"check": name, "passed": bool(ok), "detail": detail})


add_check("Column names/order match UCI documentation", list(df.columns[:15]) == COLS, str(list(df.columns[:15])))
add_check("Numeric columns are numeric", all(pd.api.types.is_numeric_dtype(df[c]) for c in NUM_COLS), "")
add_check("Label has exactly two classes", set(df["income"].unique()) == {"<=50K", ">50K"}, str(df["income"].unique()))
add_check("Published counts: 48,842 total", len(df) == 48842, f"observed {len(df):,}")
add_check("Published counts: 32,561 train / 16,281 test",
          (df["split"] == "train").sum() == 32561 and (df["split"] == "test").sum() == 16281,
          f"observed {(df['split'] == 'train').sum():,} / {(df['split'] == 'test').sum():,}")

RANGES = {"age": (17, 90), "fnlwgt": (2, np.inf), "hours-per-week": (1, 99), "capital-gain": (0, 99999),
          "capital-loss": (0, 4356), "education-num": (1, 16)}
range_rows = []
for c, (lo, hi) in RANGES.items():
    omin, omax = df[c].min(), df[c].max()
    n_out = int(((df[c] < lo) | (df[c] > hi)).sum())
    range_rows.append({"feature": c, "expected": f"{lo} to {hi}", "observed_min": omin, "observed_max": omax,
                       "rows_outside": n_out})
    add_check(f"Range: {c}", n_out == 0, f"observed {omin} to {omax}; {n_out} rows outside")
range_df = pd.DataFrame(range_rows)
display(range_df)
checks_df = pd.DataFrame(checks)
display(checks_df)
range_df.to_csv(TAB / "range_checks.csv", index=False)
checks_df.to_csv(TAB / "schema_checks.csv", index=False)
R["checks"]["schema_range"] = checks

# %% [markdown]
# ### 3.2 Missingness
# Missing values are kept as `NaN` in A1 (no imputation yet). We also ask: *is missingness related to the target?*
# If the income rate differs between missing and non-missing rows, the data are not missing completely at random (MCAR).

# %%
miss = pd.DataFrame({"missing_n": df[FEATURES].isna().sum(),
                     "missing_pct": (df[FEATURES].isna().mean() * 100).round(2)})
miss = miss[miss.missing_n > 0]
display(miss)

mar_rows = []
for c in MISS_COLS:
    m = df[c].isna()
    mar_rows.append({"column": c, "rate_>50K_if_missing": (df.loc[m, "income"] == ">50K").mean(),
                     "rate_>50K_if_observed": (df.loc[~m, "income"] == ">50K").mean(),
                     "share_missing_train": df.loc[df.split == "train", c].isna().mean(),
                     "share_missing_test": df.loc[df.split == "test", c].isna().mean()})
mar_df = pd.DataFrame(mar_rows).round(4)
display(mar_df)
print("Rows with at least one missing value:", int(df[MISS_COLS].isna().any(axis=1).sum()))
miss.to_csv(TAB / "missingness.csv")
mar_df.to_csv(TAB / "missingness_vs_target.csv", index=False)
R["missingness_pct"] = miss["missing_pct"].to_dict()
R["missingness_vs_target"] = mar_df.to_dict(orient="records")

# %% [markdown]
# ### 3.3 Duplicates
# Exact duplicates can be legitimate (different people with identical discretised attributes) or artefacts.
# We count them, check whether duplicates carry *conflicting* labels, and check train/test overlap.

# %%
dup_all = int(df.duplicated(subset=COLS).sum())
dup_train = int(df[df.split == "train"].duplicated(subset=COLS).sum())
dup_test = int(df[df.split == "test"].duplicated(subset=COLS).sum())
grp = df.groupby(FEATURES, dropna=False)["income"].nunique()
conflicting = int((grp > 1).sum())
tr = df[df.split == "train"].drop_duplicates(subset=COLS)[COLS]
te = df[df.split == "test"].drop_duplicates(subset=COLS)[COLS]
overlap = int(len(tr.merge(te, on=COLS, how="inner")))
print(f"Exact duplicate rows (combined 48,842): {dup_all}")
print(f"  within train file: {dup_train} | within test file: {dup_test}")
print(f"Feature-identical groups with CONFLICTING labels: {conflicting}")
print(f"Distinct rows appearing in BOTH train and test: {overlap}")
R["duplicates"] = {"combined": dup_all, "train": dup_train, "test": dup_test,
                   "conflicting_label_groups": conflicting, "train_test_overlap_rows": overlap}

# %% [markdown]
# ### 3.4 Anomalies and measurement red flags

# %%
anom = {}
anom["age_below_17"] = int((df["age"] < 17).sum())
anom["age_equals_90 (top-code?)"] = int((df["age"] == 90).sum())
anom["capital_gain_equals_99999 (top-code?)"] = int((df["capital-gain"] == 99999).sum())
anom["hours_equals_99"] = int((df["hours-per-week"] == 99).sum())
anom["capital_gain_and_loss_both_positive"] = int(((df["capital-gain"] > 0) & (df["capital-loss"] > 0)).sum())
e2n = df.groupby("education")["education-num"].nunique()
n2e = df.groupby("education-num")["education"].nunique()
anom["education->education-num inconsistent"] = int((e2n > 1).sum())
anom["education-num->education inconsistent"] = int((n2e > 1).sum())
anom["Husband recorded as Female"] = int(((df["relationship"] == "Husband") & (df["sex"] == "Female")).sum())
anom["Wife recorded as Male"] = int(((df["relationship"] == "Wife") & (df["sex"] == "Male")).sum())
anom_df = pd.DataFrame({"anomaly": list(anom), "rows": list(anom.values())})
display(anom_df)
anom_df.to_csv(TAB / "anomalies.csv", index=False)
R["anomalies"] = anom

print("\nRelationship x Sex (shows why 'relationship' can act as a proxy for sex):")
rel_sex = pd.crosstab(df["relationship"], df["sex"])
display(rel_sex)
rel_sex.to_csv(TAB / "relationship_by_sex.csv")

print("Redundancy: 'education' and 'education-num' encode the same information (keep only one in models).")

# %% [markdown]
# ### 3.5 Target distribution and group base rates
# Unweighted rates describe the *file*; `fnlwgt`-weighted rates describe the *surveyed population* (Section 2 of the report).

# %%
y_all = (df["income"] == ">50K").astype(int)
w_all = df["fnlwgt"].astype(float)


def rate(mask, weighted=False):
    return float(np.average(y_all[mask], weights=w_all[mask])) if weighted else float(y_all[mask].mean())


rows = [{"group": "ALL", "n": len(df), "rate_unweighted": rate(slice(None)), "rate_weighted": rate(slice(None), True)}]
for col in ["sex", "race"]:
    for g in sorted(df[col].dropna().unique()):
        m = df[col] == g
        rows.append({"group": f"{col}={g}", "n": int(m.sum()), "rate_unweighted": rate(m), "rate_weighted": rate(m, True)})
for s in ["train", "test"]:
    m = df["split"] == s
    rows.append({"group": f"split={s}", "n": int(m.sum()), "rate_unweighted": rate(m), "rate_weighted": rate(m, True)})
base = pd.DataFrame(rows).round(4)
display(base)
base.to_csv(TAB / "target_base_rates.csv", index=False)
R["base_rates"] = base.to_dict(orient="records")

# %% [markdown]
# ### 3.6 Leakage assessment
# (a) *Target leakage screen:* how well can each feature **alone** predict the label (5-fold CV AUC, shallow tree)?
# A single feature with AUC near 1 would be suspicious. (b) *Train-test contamination:* overlap computed above.
# (c) *Provenance/selection risk* cannot be tested from the file, only documented (the `AGI>100` filter).

# %%
skf = StratifiedKFold(5, shuffle=True, random_state=SEED)
leak = []
for c in FEATURES:
    x = df[[c]].copy()
    x[c] = x[c].astype(float) if pd.api.types.is_numeric_dtype(x[c]) else x[c].fillna("Missing").astype("category").cat.codes
    p = cross_val_predict(DecisionTreeClassifier(max_depth=4, min_samples_leaf=50, random_state=SEED),
                          x, y_all, cv=skf, method="predict_proba")[:, 1]
    leak.append({"feature": c, "single_feature_AUC": roc_auc_score(y_all, p)})
leak_df = pd.DataFrame(leak).sort_values("single_feature_AUC", ascending=False).round(3)
leak_df["flag"] = np.where(leak_df["single_feature_AUC"] > 0.90, "SUSPICIOUS", "ok")
display(leak_df)
leak_df.to_csv(TAB / "leakage_screen.csv", index=False)
R["leakage_screen"] = leak_df.to_dict(orient="records")

# %% [markdown]
# ## 4. Bias / measurement counterexample: the sex gap in the `>50K` rate
# **Naive reading:** "being female lowers income." **Our test:** how much of the raw gap remains when we compare people
# with similar age, hours, education, relationship status and occupation?
# We fit nested logistic models and report the **average marginal effect (AME)** of sex: the average change in predicted
# `P(>50K)` when the sex flag is switched from Female to Male, holding the other covariates fixed.
#
# *Interpretation guardrail:* this is a **descriptive decomposition, not a causal estimate**. Variables such as occupation and
# hours may themselves be shaped by sex-related processes (they are *mediators*), so "adjusting them away" does not prove
# the gap is harmless. It shows the gap is **not a single, direct measurable effect of the sex label**.

# %%
def sex_ame(d, num, cat, w=None):
    """Average marginal effect of Male vs Female on P(income>50K) with chosen covariates."""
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


SPECS = [
    ("M0  sex only (= raw gap)", [], []),
    ("M1  + age, hours-per-week", ["age", "hours-per-week"], []),
    ("M2  + education-num", ["age", "hours-per-week", "education-num"], []),
    ("M3  + relationship", ["age", "hours-per-week", "education-num"], ["relationship"]),
    ("M4  + occupation, workclass", ["age", "hours-per-week", "education-num"], ["relationship", "occupation", "workclass"]),
]
rows = [{"model": name, "AME_male_minus_female": sex_ame(df, num, cat)} for name, num, cat in SPECS]
gap_df = pd.DataFrame(rows)
raw = gap_df["AME_male_minus_female"].iloc[0]
gap_df["share_of_raw_gap_remaining"] = gap_df["AME_male_minus_female"] / raw
gap_df = gap_df.round(4)
display(gap_df)
gap_df.to_csv(TAB / "sex_gap_decomposition.csv", index=False)
R["sex_gap_decomposition"] = gap_df.to_dict(orient="records")

fig, ax = plt.subplots(figsize=(9, 3.6))
ax.barh(gap_df["model"][::-1], gap_df["AME_male_minus_female"][::-1], color="#4C78A8")
ax.set_xlabel("Male - Female gap in P(income > $50K)")
ax.set_title("Sex gap as covariates are added (descriptive, not causal)", fontsize=10)
plt.tight_layout()
plt.savefig(FIG / "sex_gap_decomposition.png", dpi=160)
plt.show()

# %% [markdown]
# ## 5. Novel element: provenance-conditioned estimand and the multiverse
#
# **Standard estimand:** `theta = P(income > $50K | X)`.
#
# **Provenance-conditioned estimand:** `theta(pi) = P_pi(income > $50K | X)` where `pi` is the unknown *processing state* that
# produced the file we analyse. Because `pi` is not identified by the data, the object we can defend is the **set**
# `Theta = { theta(pi) : pi in Pi }` and its range `[theta_min, theta_max]` (a partially identified parameter in the sense of Manski).
#
# **Enumerated states `Pi` (2^5 = 32):** each dimension is a choice that documentation leaves open or that changes what the
# file represents.
#
# | Dimension | Level A | Level B | Why it is open |
# |---|---|---|---|
# | `scope` | train + test files | train file only | Which released subset represents the source data |
# | `missing` | keep rows (`NaN`) | drop rows with any `?` | Mechanism behind `?` is undocumented |
# | `dups` | keep duplicates | drop exact duplicates | Unknown whether duplicates are real people |
# | `topcode` | keep `capital-gain = 99999` | drop those rows | 99999 looks top-coded; meaning undocumented |
# | `weight` | unweighted | `fnlwgt`-weighted | Sample design says weights are needed for population claims |
#
# **Honesty note:** the 32 states are a *finite, documented* subset of everything that could have happened, so the interval is an
# **inner bound** on the true identified set. Extending `Pi` (e.g. the IPUMS reconstruction of Ding et al., 2021) is a natural A2+ step.
#
# **Diagnostic - Provenance-to-Sampling Ratio (PSR):**
# `PSR = (theta_max - theta_min) / width of the 95% bootstrap CI at the baseline state`.
# `PSR > 1` means provenance uncertainty is larger than ordinary sampling noise.

# %%
DIMS = {"scope": ["both", "train"], "missing": ["keep", "drop"], "dups": ["keep", "drop"],
        "topcode": ["keep", "drop"], "weight": ["unweighted", "fnlwgt"]}
BASELINE = {"scope": "both", "missing": "keep", "dups": "keep", "topcode": "keep", "weight": "unweighted"}
METRICS = {"p_gt50k": "Overall P(>50K)", "sex_gap_raw": "Sex gap (M-F), raw",
           "race_gap_raw": "Race gap (White-Black), raw", "sex_gap_adj": "Sex gap (M-F), adjusted*"}
ADJ_NUM = ["age", "hours-per-week", "education-num"]


def apply_state(d, s):
    if s["scope"] == "train":
        d = d[d["split"] == "train"]
    if s["missing"] == "drop":
        d = d.dropna(subset=MISS_COLS)
    if s["dups"] == "drop":
        d = d.drop_duplicates(subset=COLS)
    if s["topcode"] == "drop":
        d = d[d["capital-gain"] != 99999]
    return d


def metrics(d, weighted):
    y = (d["income"] == ">50K").astype(int).values
    w = d["fnlwgt"].astype(float).values if weighted else np.ones(len(d))

    def grp(col, val):
        m = (d[col] == val).values
        return float(np.average(y[m], weights=w[m])) if m.any() else np.nan

    return {"p_gt50k": float(np.average(y, weights=w)),
            "sex_gap_raw": grp("sex", "Male") - grp("sex", "Female"),
            "race_gap_raw": grp("race", "White") - grp("race", "Black"),
            "sex_gap_adj": sex_ame(d, ADJ_NUM, [], w if weighted else None)}


rows = []
for combo in itertools.product(*DIMS.values()):
    s = dict(zip(DIMS, combo))
    d = apply_state(df, s)
    rows.append({**s, "n_rows": len(d), **metrics(d, s["weight"] == "fnlwgt")})
mv = pd.DataFrame(rows)
display(mv.round(4).head(8))
mv.to_csv(TAB / "provenance_multiverse.csv", index=False)
print(f"{len(mv)} provenance states evaluated.")

# %%
# Bootstrap sampling uncertainty at the BASELINE state (95% percentile CI)
N_BOOT = int(os.environ.get("ADULT_N_BOOT", 200))
base_df = apply_state(df, BASELINE).reset_index(drop=True)
rng = np.random.default_rng(SEED)
boot = []
for _ in range(N_BOOT):
    idx = rng.integers(0, len(base_df), len(base_df))
    boot.append(metrics(base_df.iloc[idx], False))
boot = pd.DataFrame(boot)
base_metrics = metrics(base_df, False)

psr_rows = []
for m, label in METRICS.items():
    lo, hi = np.nanpercentile(boot[m], [2.5, 97.5])
    pmin, pmax = mv[m].min(), mv[m].max()
    psr_rows.append({"metric": label, "baseline": base_metrics[m], "prov_min": pmin, "prov_max": pmax,
                     "prov_width": pmax - pmin, "boot_lo": lo, "boot_hi": hi, "boot_width": hi - lo,
                     "PSR": (pmax - pmin) / (hi - lo)})
psr = pd.DataFrame(psr_rows)
display(psr.round(4))
psr.to_csv(TAB / "psr_summary.csv", index=False)
R["psr"] = psr.to_dict(orient="records")
R["n_boot"] = N_BOOT
for r in psr_rows:
    verdict = "provenance uncertainty DOMINATES sampling noise" if r["PSR"] > 1 else "sampling noise dominates"
    print(f"{r['metric']:32s} PSR = {r['PSR']:.1f}  -> {verdict}")

# %%
# Which processing choice moves each metric the most? (mean |change| when flipping one dimension, others held fixed)
attr_rows = []
for m, label in METRICS.items():
    for dim, levels in DIMS.items():
        others = [k for k in DIMS if k != dim]
        pv = mv.pivot_table(index=others, columns=dim, values=m)
        attr_rows.append({"metric": label, "dimension": dim,
                          "mean_abs_change": float((pv[levels[0]] - pv[levels[1]]).abs().mean())})
attr = pd.DataFrame(attr_rows)
attr_wide = attr.pivot(index="dimension", columns="metric", values="mean_abs_change").round(4)
display(attr_wide)
attr.to_csv(TAB / "provenance_attribution.csv", index=False)
R["attribution"] = attr.to_dict(orient="records")

# %%
fig, axes = plt.subplots(1, 4, figsize=(16, 6.2))
for ax, (m, label), row in zip(axes, METRICS.items(), psr_rows):
    t = mv.sort_values(m).reset_index(drop=True)
    ax.axvspan(row["boot_lo"], row["boot_hi"], color="#F58518", alpha=0.35, label="95% bootstrap CI (baseline)")
    ax.scatter(t[m], range(len(t)), s=22, color="#4C78A8", label="32 provenance states")
    ax.axvline(row["baseline"], color="k", lw=1, ls="--", label="baseline")
    ax.set_title(f"{label}\nPSR = {row['PSR']:.1f}", fontsize=10)
    ax.set_yticks([])
    ax.set_xlabel("estimate")
axes[0].legend(fontsize=7, loc="lower right")
fig.suptitle("Provenance interval vs sampling interval (*adjusted for age, hours, education)", y=1.01)
plt.tight_layout()
plt.savefig(FIG / "provenance_multiverse.png", dpi=160, bbox_inches="tight")
plt.show()

# %% [markdown]
# ## 6. Lineage diagram, bias plot and frozen metadata

# %%
from lineage_fig import draw_lineage
draw_lineage(FIG / "provenance_lineage.png")

fig, axes = plt.subplots(1, 2, figsize=(12, 4))
for ax, col in zip(axes, ["sex", "race"]):
    t = base[base["group"].str.startswith(col + "=")].copy()
    t["group"] = t["group"].str.replace(col + "=", "", regex=False)
    t.plot(x="group", y=["rate_unweighted", "rate_weighted"], kind="bar", ax=ax, rot=30)
    ax.set_title(f"P(income > $50K) by {col}")
    ax.set_ylabel("rate")
plt.tight_layout()
plt.savefig(FIG / "bias_by_group.png", dpi=160)
plt.show()

# %%
PROVENANCE_GAPS = {
    "CPS_variable_mapping": "UCI names no CPS variables; Ding et al. (2021) matched 13 of 15 attributes exactly in an IPUMS reconstruction",
    "Anonymization_and_recoding": "Not documented by the donors",
    "Filtering_criteria": "Only the donor-reported rule is known: AAGE>16, AGI>100, AFNLWGT>1, HRSWK>0",
    "Sampling_design": "Weights (fnlwgt) exist, but the exact stratification is not documented in the UCI files",
    "Income_threshold": "$50K cut-off is a 1994 convention, not a natural boundary",
}
R["provenance_gaps"] = PROVENANCE_GAPS
card = {"dataset": "UCI Adult Income (Census Income)", "source": "https://archive.ics.uci.edu/dataset/2/adult",
        "license": "CC BY 4.0 (verify on the UCI page)", "sha256_combined": DATA_HASH, "sha256_files": hashes,
        "rows_total": int(len(df)), "rows_train": int((df.split == "train").sum()), "rows_test": int((df.split == "test").sum()),
        "n_features": 14, "target": "income > 50K", "positive_rate_unweighted": float(y_all.mean()),
        "positive_rate_fnlwgt_weighted": float(np.average(y_all, weights=w_all)),
        "provenance_gaps": PROVENANCE_GAPS, "frozen_utc": frozen["frozen_utc"]}
(OUT / "data_card.json").write_text(json.dumps(card, indent=2))
(OUT / "audit_results.json").write_text(json.dumps(R, indent=2, default=str))
print("Saved:", sorted(p.name for p in OUT.iterdir()))

# %% [markdown]
# ## 7. Build the PDF and Word reports from these results (optional one-click)

# %%
try:
    import importlib, build_report, build_report_docx
    importlib.reload(build_report)
    importlib.reload(build_report_docx)
    # dry runs (ADULT_OUT_DIR set) write reports next to their own outputs, never over your real report/
    REPORT_DIR = (OUT / "report") if "ADULT_OUT_DIR" in os.environ else (ROOT / "report")
    build_report.main(out_dir=OUT, report_dir=REPORT_DIR)
    build_report_docx.main(out_dir=OUT, report_dir=REPORT_DIR)
except Exception as e:
    print("Reports not built automatically (", e, "). Run:  python scripts/build_report.py  and  python scripts/build_report_docx.py")

# %% [markdown]
# ## 8. Final checklist before you submit
# - [ ] Notebook ran top to bottom with no errors (Restart & Run All)
# - [ ] `data/raw/frozen_hashes.json` exists and is committed to GitHub
# - [ ] `outputs/` contains tables, figures, `audit_results.json`, `data_card.json`
# - [ ] `report/DS-A1_report.pdf` and `report/DS-A1_report.docx` regenerated *after* the real run
# - [ ] `docs/ai_use_log.md` edited so it states only what you personally did and verified
# - [ ] GitHub tag `a1-v1.0` pushed and the URL pasted into the platform summary
