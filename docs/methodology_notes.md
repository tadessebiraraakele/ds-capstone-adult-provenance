# Methodology notes

## Provenance-aware partial identification with a Provenance-to-Sampling Ratio (PSR)

1. The unknown preprocessing history of a benchmark file is treated as a state `pi` in a set `Pi`.
2. For a statistic `theta`, the object reported is the set `Theta = {theta(pi) : pi in Pi}` and its range, instead of a single value (partial identification, Manski, 2003).
3. `Pi` is built as a grid of documented processing choices (multiverse analysis, Steegen et al., 2016): release scope, treatment of rows with missing values, exact duplicates, top-coded capital gains, and survey weighting (2^5 = 32 states).
4. Provenance width is compared with sampling width: `PSR = (theta_max - theta_min) / width of the 95% bootstrap CI at the baseline state`. `PSR > 1` means provenance uncertainty is larger than ordinary sampling noise.
5. The statistics evaluated in A1 are the overall positive rate, the raw sex and race gaps, and a covariate-adjusted sex gap (average marginal effect from a logistic model).

## Scope and novelty

Multiverse analysis, partial identification and datasheets are established. The contribution here is their combination for benchmark fairness metrics, together with PSR as a simple comparison of provenance and sampling uncertainty. Closest prior work is to be checked as part of A2 (dataset-critique literature: Ding et al. 2021; Fabris et al. 2022; Le Quy et al. 2022; and work on the sensitivity of fairness metrics to preprocessing).

## Limitations

- `Pi` is a finite subset of possible histories, so ranges are inner bounds of the true identified set.
- The bootstrap interval is computed at one baseline state (unweighted, full release).
- The adjusted sex gap is descriptive; covariates such as occupation may be mediators.

## Planned extensions

- A2: add the IPUMS/Folktables reconstruction of Adult as a second data anchor; interval estimation for `theta(pi)`.
- A3-A4: logistic and boosted models; equal-opportunity and calibration gaps as intervals over `Pi`.
- A6: causal DAG with a selection node for the `AGI>100` filter; sensitivity bounds for selection.
