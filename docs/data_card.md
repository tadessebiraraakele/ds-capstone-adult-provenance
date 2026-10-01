# Data Card: UCI Adult Income (Census Income)

| Property | Value |
|---|---|
| Name | Adult (also called Census Income) |
| Source | UCI Machine Learning Repository, https://archive.ics.uci.edu/dataset/2/adult |
| Donors | Ronny Kohavi and Barry Becker (Silicon Graphics); extraction from the 1994 Census database is credited to Becker in `adult.names` |
| Released | 1996 (single static release) |
| License | CC BY 4.0 as listed on the UCI page |
| Files frozen | `adult.data`, `adult.test`, `adult.names` (raw, unmodified) |
| SHA-256 and freeze date | `data/raw/frozen_hashes.json` and `outputs/audit_results.json` |
| Records | 48,842 = 32,561 (train file) + 16,281 (test file) |
| Features | 14 (6 numeric, 8 categorical) plus binary label `income` (`<=50K`, `>50K`) |
| Task | Predict whether income exceeds $50,000 per year |
| Weights | `fnlwgt` is the survey final weight. Unweighted results describe the file; weighted results describe the surveyed population |
| Missing values | `?` in `workclass`, `occupation`, `native-country`; measured shares in `outputs/tables/missingness.csv` |
| Donor-reported filter | AAGE>16, AGI>100, AFNLWGT>1, HRSWK>0 |
| Known limitations | 1994 data; binary sex; coarse race categories; income binarised at a fixed threshold; undocumented recoding; duplicates; possible top-coding (age 90, capital-gain 99999) |
| Provenance gaps | UCI names no CPS variables (Ding et al., 2021 needed a reconstruction to identify the source); recoding and anonymisation undocumented; sampling stratification not fully documented |
| Intended use | Provenance audit, sensitivity of fairness metrics to preprocessing, methodological research |
| Out-of-scope uses | Causal claims about education and income; statements about today's population; normative valuation of individuals; treating fairness metrics as exact; unqualified representativeness claims |
| Card maintainer | Tadesse Birara Akele |
