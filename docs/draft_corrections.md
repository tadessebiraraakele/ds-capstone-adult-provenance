# Corrections and upgrades to the original DS-A1 draft

These are the issues found when the draft was fact-checked and how the package fixes them.

| # | Draft statement | Issue | Fix in this package |
|---|---|---|---|
| 1 | "24 exact duplicate rows" for the full 48,842 records | This number is usually quoted for the *training file* only, and hard-coding an expected count is fragile. | The notebook **computes** duplicates for train, test and combined, checks label conflicts and train/test overlap. Report whatever you measure. |
| 2 | "Over 300 fairness papers" | No source given; could not be verified. | Uses the verifiable wording of Ding et al. (2021): the dataset has appeared in hundreds of papers. |
| 3 | Empty citation slots (" .") | Unfinished citations; a marker of unchecked AI text. | Real reference list; you must still open each source. |
| 4 | Population "with positive income" | The donor filter also requires HRSWK>0, so the population is people working positive hours with AGI>100. | Definition rewritten in Section 2. |
| 5 | "Sample = 32,561" | That is only the training file; the released sample is 48,842. | Sample defined as 48,842; split described as a modelling split. |
| 6 | "Stratified sampling with 51 state-level samples" | Over-specific; the UCI files do not document the design in that detail. | Softened: weights exist, stratification not fully documented. |
| 7 | "Gender gap is a measurement artifact" / Bayesian-network and "reversed bias" claims | Mediation is not the same as measurement artifact; sources were not named. | Replaced by an explicit, reproducible nested-model decomposition, labelled descriptive, not causal. |
| 8 | theta_provenance = P(Y | X, provenance_state) treated as a conditional probability | pi is not observed, so conditioning on it is not estimable. | Defined as a family theta(pi), reported as a set / interval (partial identification), with PSR. |
| 9 | "Provenance leakage: High" | It is a selection risk, not classic leakage, and cannot be tested from the file. | Renamed "Provenance / selection", handled by the provenance grid. |
| 10 | Summary claims findings (e.g. "gap is partly a measurement artifact") before any analysis ran | Claims must follow the results. | Summary states the design and hypotheses; add one sentence with your real numbers after running. |
| 11 | fnlwgt typed as float | It is an integer in the raw file. | Dictionary corrected. |
