"""Writes SYNTHETIC files in the exact UCI Adult raw format (adult.data / adult.test).

PURPOSE: smoke-test the pipeline offline. These numbers are FAKE and are never reported.
Usage:  python scripts/make_synthetic_adult.py data/synthetic_raw
        ADULT_RAW_DIR=data/synthetic_raw ADULT_OUT_DIR=outputs_synthetic jupyter nbconvert --execute ...
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(1)
N_TRAIN, N_TEST = 32561, 16281
N = N_TRAIN + N_TEST

EDU = [("Preschool", 1), ("1st-4th", 2), ("5th-6th", 3), ("7th-8th", 4), ("9th", 5), ("10th", 6),
       ("11th", 7), ("12th", 8), ("HS-grad", 9), ("Some-college", 10), ("Assoc-voc", 11),
       ("Assoc-acdm", 12), ("Bachelors", 13), ("Masters", 14), ("Prof-school", 15), ("Doctorate", 16)]
WORK = ["Private", "Self-emp-not-inc", "Self-emp-inc", "Federal-gov", "Local-gov", "State-gov",
        "Without-pay", "Never-worked"]
OCC = ["Tech-support", "Craft-repair", "Other-service", "Sales", "Exec-managerial", "Prof-specialty",
       "Handlers-cleaners", "Machine-op-inspct", "Adm-clerical", "Farming-fishing",
       "Transport-moving", "Priv-house-serv", "Protective-serv", "Armed-Forces"]
MARITAL = ["Married-civ-spouse", "Divorced", "Never-married", "Separated", "Widowed",
           "Married-spouse-absent", "Married-AF-spouse"]
RACE = ["White", "Black", "Asian-Pac-Islander", "Amer-Indian-Eskimo", "Other"]
COUNTRY = ["United-States", "Mexico", "Philippines", "Germany", "India", "Canada", "England"]

age = np.clip(rng.gamma(9, 4.3, N).astype(int) + 17, 17, 90)
sex = rng.choice(["Male", "Female"], N, p=[0.67, 0.33])
edu_idx = rng.choice(len(EDU), N, p=np.array([1, 2, 3, 5, 4, 6, 8, 3, 32, 22, 4, 3, 16, 5, 2, 1]) / 117)
edu = [EDU[i][0] for i in edu_idx]
edu_num = [EDU[i][1] for i in edu_idx]
hours = np.clip(rng.normal(40, 11, N).astype(int), 1, 99)
marital = np.where(rng.random(N) < 0.47, "Married-civ-spouse", rng.choice(MARITAL[1:], N))
rel = np.where(marital == "Married-civ-spouse", np.where(sex == "Male", "Husband", "Wife"),
               rng.choice(["Not-in-family", "Own-child", "Unmarried", "Other-relative"], N))
occ = rng.choice(OCC, N)
work = rng.choice(WORK, N, p=[0.70, 0.08, 0.04, 0.03, 0.06, 0.04, 0.025, 0.025])
race = rng.choice(RACE, N, p=[0.855, 0.096, 0.03, 0.01, 0.009])
country = rng.choice(COUNTRY, N, p=[0.9, 0.03, 0.02, 0.015, 0.015, 0.01, 0.01])
cg = np.where(rng.random(N) < 0.08, rng.integers(114, 99999, N), 0)
cg = np.where(rng.random(N) < 0.005, 99999, cg)
cl = np.where(rng.random(N) < 0.047, rng.integers(155, 4356, N), 0)
fnl = rng.integers(20000, 400000, N)

z = (-9.0 + 0.045 * age + 0.30 * np.array(edu_num) + 0.03 * hours + 0.9 * (sex == "Male")
     + 1.3 * (rel == "Husband") + 1.3 * (rel == "Wife") + 0.0002 * cg + rng.normal(0, 0.6, N))
income = np.where(1 / (1 + np.exp(-z)) > rng.random(N), ">50K", "<=50K")

df = pd.DataFrame({"age": age, "workclass": work, "fnlwgt": fnl, "education": edu, "education-num": edu_num,
                   "marital-status": marital, "occupation": occ, "relationship": rel, "race": race, "sex": sex,
                   "capital-gain": cg, "capital-loss": cl, "hours-per-week": hours,
                   "native-country": country, "income": income})
for col, p in [("workclass", 0.056), ("occupation", 0.057), ("native-country", 0.018)]:
    df.loc[rng.random(N) < p, col] = "?"
dups = df.sample(40, random_state=2)
df.iloc[-40:] = dups.values  # inject exact duplicates

out = Path(sys.argv[1] if len(sys.argv) > 1 else "data/synthetic_raw")
out.mkdir(parents=True, exist_ok=True)
train, test = df.iloc[:N_TRAIN], df.iloc[N_TRAIN:].copy()
train.to_csv(out / "adult.data", header=False, index=False, sep=",")
test["income"] = test["income"] + "."
with open(out / "adult.test", "w") as f:
    f.write("|1x3 Cross validator\n")
    test.to_csv(f, header=False, index=False, sep=",")
(out / "adult.names").write_text("SYNTHETIC STUB - not the real UCI documentation\n")
print(f"Synthetic files written to {out} (FAKE DATA - for dry runs only)")
