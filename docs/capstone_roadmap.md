# Capstone roadmap: how A1 feeds A2-A6

| Assignment | Deliverable | Reuses from A1 |
|---|---|---|
| A2 Inference | Interval estimates for theta(pi); provenance versus sampling width | Frozen data, the grid `Pi`, PSR code, bootstrap function |
| A3 Regression | Logistic baseline with intervals across `pi` | Missing-value and duplicate handling justified by the A1 sensitivity table |
| A4 Model comparison | Models compared on provenance-conditioned metrics | Group base rates, leakage screen, sex and race slices |
| A5 Time series | Cross-sectional limit; repeated-year extension | Out-of-scope claim: no statements about the current population |
| A6 Causal | DAG with provenance and selection nodes | Sex-gap decomposition (mediators), provenance-gap list |

Each assignment is tagged in Git (`a1-v1.0`, `a2-v1.0`, ...).
