# AI-Use and Verification Log (DS-A1)

Generative AI (Claude, Anthropic) was used as an assistant for this assignment. The table states what it was used for and what the author did to check the output. "Not done" means the author did not perform that check.

| # | Task | AI contribution | Kept / changed | Verification by the author |
|---|---|---|---|---|
| 1 | Structure of the report and notebook | Proposed the outline and a notebook skeleton | Outline kept; hard-coded expected counts in the early draft were replaced by computed checks | Done: ran the notebook on the real UCI files and compared counts with the UCI documentation |
| 2 | Novel element | Suggested the provenance-conditioned estimand, a 32-state processing grid and the PSR diagnostic | Kept; the claim that the interval identifies the true set was rewritten as an inner bound | Not done: Manski (2003) and Steegen et al. (2016) were not read independently; wording relies on the AI's description |
| 3 | Fact-check of draft claims | Flagged unsupported statements (paper counts, duplicate count, population definition) | "Over 300 fairness papers" replaced by wording supported by Ding et al. (2021); population definition tightened; unsourced "Bayesian network" and "reversed bias" claims removed | Done: opened Ding et al. (arXiv:2108.04884) and confirmed the 13/15 attribute match and the "hundreds of papers" wording |
| 4 | Code | Generated the hashing, audit, decomposition, multiverse and bootstrap code | Kept; any causal reading of the decomposition rejected (descriptive only) | Partly done: notebook executed end to end; cells were not independently re-derived one by one |
| 5 | Report and documentation drafting | Drafted the PDF, Word and data-card text | Name, ID and repository URL added by the author | Done: proofread the PDF against the author's own results |

All quantitative results in the report come from running the code in this repository on the frozen UCI files.
