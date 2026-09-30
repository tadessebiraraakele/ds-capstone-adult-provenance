# AI-Use and Independent-Verification Log (DS-A1)

> **Integrity note:** this file must describe what YOU actually did. Edit the last two columns after you personally check each item.
> Delete any row you did not use. Do not claim a verification you did not perform.

| # | AI tool | Task | Output used | Advice accepted | Advice rejected / changed | Independent verification (fill in) |
|---|---|---|---|---|---|---|
| 1 | Claude (Anthropic) | Reviewed my draft of A1 and proposed a cleaner structure | Report outline, notebook skeleton | Section order; adding computed (not assumed) numbers | Hard-coded expected counts in the draft (replaced by computed checks) | [ ] I ran the notebook and compared counts with the UCI documentation |
| 2 | Claude | Novel element: provenance states + multiverse + Provenance-to-Sampling Ratio | Section 6 and notebook Section 5 | Finite grid of 32 states; PSR diagnostic | Claim that the interval identifies the true set (rewritten as an inner bound) | [ ] I read Manski (2003, ch. 1-2) and Steegen et al. (2016) and checked the wording |
| 3 | Claude | Fact-check of draft claims | `draft_corrections.md` | Replaced "over 300 fairness papers" with wording supported by Ding et al. (2021); population definition tightened | Unsourced 'Bayesian network' and 'reversed bias' claims (removed) | [ ] I opened Ding et al. (arXiv:2108.04884) and confirmed the 13/15 match and 'hundreds of papers' wording |
| 4 | Claude | Code for hashing, checks, decomposition, bootstrap | Notebook | Nested-model AME decomposition | Any causal reading of the decomposition | [ ] I ran the notebook top to bottom and read every cell |
| 5 | Claude | Report and data-card drafting | PDF, docs | Structure and tables | Placeholder author/repo fields (I filled them) | [ ] I proofread the PDF against my own results |

**Verification protocol I followed (edit to match reality):** primary sources first (UCI page, the Ding et al. paper); every number in the
report comes from `outputs/audit_results.json`; every literature claim has a reference I opened.
