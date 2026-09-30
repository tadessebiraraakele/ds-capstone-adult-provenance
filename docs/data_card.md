# Data Card: UCI Adult Income (Census Income)

| Property | Value |
|---|---|
| Name | Adult (a.k.a. Census Income) |
| Source | UCI Machine Learning Repository, https://archive.ics.uci.edu/dataset/2/adult |
| Donors | Ronny Kohavi and Barry Becker (Silicon Graphics); extraction from the 1994 Census database is credited to Becker in `adult.names` |
| Released | 1996 (single static release) |
| License | CC BY 4.0 as listed on the UCI page. **Re-check on the page on the day you download.** |
| Files frozen | `adult.data`, `adult.test`, `adult.names` (raw, unmodified) |
| SHA-256 | Recorded automatically in `data/raw/frozen_hashes.json` and `outputs/audit_results.json` on first run |
| Download date (UTC) | Recorded automatically (`frozen_utc`) |
| Records | 48,842 total = 32,561 (train file) + 16,281 (test file) |
| Features | 14 (6 numeric, 8 categorical) + binary label `income` (`<=50K`, `>50K`) |
| Task | Predict whether income exceeds $50,000/year |
| Weights | `fnlwgt` = survey final weight; unweighted results describe the file, weighted results the surveyed population |
| Missing values | `?` in `workclass`, `occupation`, `native-country` (about 5.6%, 5.7%, 1.8% in the train file; measured values in `outputs/tables/missingness.csv`) |
| Known filter (donor-reported) | AAGE>16, AGI>100, AFNLWGT>1, HRSWK>0 |
| Known limitations | 1994 data; binary sex; coarse race categories; income binarised at an arbitrary threshold; undocumented recoding; duplicates; possible top-coding (age 90, capital-gain 99999) |
| Provenance gaps | UCI names no CPS variables (Ding et al., 2021 needed a reconstruction to identify the source); recoding/anonymisation undocumented; sampling stratification not fully documented |
| Intended use here | Provenance audit; fairness-metric sensitivity; methodological research |
| Prohibited uses | Causal claims education -> income; statements about today's population; normative valuation of individuals; treating fairness metrics as exact; unqualified representativeness claims |
| Maintainer of this card | TADESSE BIRARA AKELE, DS-A1 |
