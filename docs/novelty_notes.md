# Novelty notes (for your PhD framing)

**Proposed model: Provenance-Aware Partial Identification with a Provenance-to-Sampling Ratio (PSR).**

1. Treat the unknown preprocessing history of a benchmark as a state pi in a set Pi.
2. Report Theta = {theta(pi)} and its range instead of a point value (partial identification: Manski, 2003).
3. Build Pi as a multiverse of documented processing choices (Steegen et al., 2016).
4. Compare provenance width with bootstrap sampling width: PSR = width(Theta) / width(95% CI). PSR > 1 => provenance dominates.
5. Apply to fairness metrics (demographic parity gap, later equal opportunity/calibration gaps) on Adult, then extend to the IPUMS reconstruction of Ding et al. (2021).

**What is and is not new (be honest with your professor):** multiverse analysis, partial identification and datasheets all exist.
The contribution you can defend is their combination for *benchmark fairness metrics*, plus PSR as a simple comparison of provenance vs sampling uncertainty.
**Before claiming novelty, do a 1-hour literature check:** search "multiverse fairness", "fairness under data preprocessing uncertainty",
"sensitivity of fairness metrics to preprocessing", "datasheets provenance uncertainty", and read Ding et al. (2021), Fabris et al. (2022).

**Ideas to extend in A2-A6 (pick one, do not do all):**
- A2: add IPUMS/Folktables reconstruction as a second data anchor; Bayesian model averaging over pi.
- A3/A4: logistic vs gradient boosting; report equal-opportunity gap intervals over Pi.
- A6: DAG with a selection node S (filter AGI>100); sensitivity bounds for selection.

**Alternative novel angles if your professor prefers something else:** Rashomon-set fairness intervals; conformal prediction with group-conditional coverage on Adult; benchmark-drift study from Adult (1994) to ACSIncome (2014-2018).
