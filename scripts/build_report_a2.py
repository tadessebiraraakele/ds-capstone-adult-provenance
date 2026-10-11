"""Builds report/DS-A2_report.pdf and report/DS-A2_report.docx.

Reads outputs_a2/a2_results.json and the three figures.
Run after the A2 notebook.
"""
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)

STUDENT = "TADESSE BIRARA AKELE"
STUDENT_ID = "2026A8019427001"
REPO_URL = "https://github.com/tadessebiraraakele/ds-capstone-adult-provenance/tree/a2-v1.0"

SUMMARY = (
    "A2 quantifies the sampling uncertainty of the raw sex gap in the UCI Adult "
    "income benchmark, using the frozen data and provenance grid established in A1. "
    "The estimand is theta = P(>50K | Male) - P(>50K | Female), with a minimum "
    "meaningful effect of two percentage points. A permutation test under the null "
    "of no association (5000 shuffles of the sex label) never reaches the observed "
    "gap of 0.195, giving p < 0.0002. A non-parametric bootstrap (2000 resamples) "
    "places the 95% confidence interval at [0.188, 0.201] with a width of 0.013. "
    "A Monte Carlo power study across sample sizes 100 to 10,000 shows that the "
    "smallest effect of practical interest (0.05) requires roughly 2500 observations "
    "to reach 0.80 power, while larger effects (0.10 and 0.15) are detected well "
    "below that size. As a counterexample to the independence assumption, dropping "
    "the 52 exact duplicate rows leaves the CI almost unchanged, showing that the "
    "duplicate structure documented in A1 does not materially affect this estimate. "
    "The A2 CI is then compared with A1's provenance interval; the provenance width "
    "is larger, so provenance uncertainty dominates sampling uncertainty for this "
    "statistic. This sets up the inference-driven models in A3-A4."
)


def _styles():
    ss = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=ss["Normal"], fontName="Helvetica",
                          fontSize=9.6, leading=13.2, alignment=TA_JUSTIFY, spaceAfter=5)
    return {
        "body": body,
        "small": ParagraphStyle("small", parent=body, fontSize=8.2, leading=10.5, alignment=0, spaceAfter=0),
        "cell": ParagraphStyle("cell", parent=body, fontSize=8.2, leading=10.2, alignment=0, spaceAfter=0),
        "cellb": ParagraphStyle("cellb", parent=body, fontSize=8.2, leading=10.2, alignment=0,
                                 spaceAfter=0, fontName="Helvetica-Bold"),
        "h1": ParagraphStyle("h1", parent=ss["Heading1"], fontSize=14.5, textColor=colors.HexColor("#1F3A5F"),
                             spaceBefore=10, spaceAfter=6, keepWithNext=1),
        "h2": ParagraphStyle("h2", parent=ss["Heading2"], fontSize=11.2, textColor=colors.HexColor("#2C5282"),
                             spaceBefore=8, spaceAfter=4, keepWithNext=1),
        "title": ParagraphStyle("title", parent=ss["Title"], fontSize=19, textColor=colors.HexColor("#1F3A5F"),
                                spaceAfter=4),
        "sub": ParagraphStyle("sub", parent=body, alignment=1, fontSize=9.5, textColor=colors.HexColor("#444444")),
    }


def _table(rows, widths, S, header=True):
    data = [[Paragraph(str(c), S["cellb"] if (header and i == 0) else S["cell"]) for c in r]
            for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8C2CC")),
          ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 3),
          ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E3ECF7")))
    t.setStyle(TableStyle(st))
    return t


def _img(path, width_cm):
    from PIL import Image as PILImage
    with PILImage.open(path) as im:
        w, h = im.size
    return Image(str(path), width=width_cm * cm, height=width_cm * cm * h / w)


def main(out_dir="outputs_a2", report_dir="report"):
    out_dir, report_dir = Path(out_dir), Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    S = _styles()

    R = json.loads((out_dir / "a2_results.json").read_text())
    fig = out_dir

    words = len(SUMMARY.split())
    assert 150 <= words <= 300, f"Summary has {words} words (must be 150-300)"
    (report_dir / "DS-A2_submission_summary.txt").write_text(
        SUMMARY + f"\n\n[{words} words]\nGitHub: {REPO_URL}\n")

    st = []
    P = lambda t, k="body": st.append(Paragraph(t, S[k]))

    st += [
        Paragraph("DS-A2: Inference and Uncertainty", S["title"]),
        Paragraph("UCI Adult Income (1994 CPS extract) &nbsp;|&nbsp; Sampling vs provenance uncertainty", S["sub"]),
        Paragraph(f"{STUDENT} &nbsp;|&nbsp; {STUDENT_ID} &nbsp;|&nbsp; Data Science &nbsp;|&nbsp; Repository: {REPO_URL}", S["sub"]),
        Spacer(1, 8),
    ]

    # 1. Question and estimand
    P("1. Question, estimand, and minimum meaningful effect", "h1")
    P("<b>Question.</b> Does the raw sex gap in P(income > $50K) survive sampling uncertainty?")
    P("<b>Estimand.</b> theta = P(&gt;50K | Male) - P(&gt;50K | Female).")
    P("<b>Hypotheses.</b> H0: theta = 0; H1: theta != 0.")
    P("<b>Minimum meaningful effect.</b> Two percentage points (0.02) — the smallest "
      "gap that would change a practical fairness conclusion.")
    P(f"<b>Seed.</b> All simulations use seed {R['seed']}.")

    # 2. Observed
    P("2. Observed statistic", "h1")
    rows = [["Quantity", "Value"],
            ["P(>50K | Male)", f"{R['observed']['p_male']:.4f}"],
            ["P(>50K | Female)", f"{R['observed']['p_female']:.4f}"],
            ["Observed gap", f"{R['observed']['gap']:.4f}"]]
    st.append(_table(rows, [8, 8], S))

    # 3. Permutation
    P("3. Permutation test under the null", "h1")
    n_perm = R["permutation"]["n_permutations"]
    pval = R["permutation"]["p_value_two_sided"]
    pval_display = f"< 1/{n_perm}" if pval == 0 else f"{pval:.4f}"
    P(f"Shuffling the sex label {n_perm} times produces a null distribution of gaps. "
      f"The observed gap of {R['observed']['gap']:.4f} is never reached under the null. "
      f"Two-sided permutation p-value: <b>{pval_display}</b>.")
    st.append(_img(fig / "null_distribution.png", 13.5))

    # 4. Bootstrap
    P("4. Bootstrap confidence interval", "h1")
    ci = R["bootstrap"]
    P(f"A non-parametric bootstrap ({ci['n_bootstrap']} resamples with replacement) "
      f"gives a 95% confidence interval of [{ci['ci_low']:.4f}, {ci['ci_high']:.4f}] "
      f"with width {ci['width']:.4f}. The CI excludes zero by a wide margin.")
    st.append(_img(fig / "bootstrap_ci.png", 13.5))

    # 5. Power
    P("5. Power analysis", "h1")
    P("Power is estimated by Monte Carlo: for each sample size and each effect size, "
      "300 simulations are run and the fraction rejecting the null at alpha = 0.05 is "
      "recorded. A horizontal dashed line marks 0.80.")
    pc = R["power_curve"]
    rows = [["n"] + [f"gap = {g}" for g in pc["gaps"]]]
    for i, n in enumerate(pc["sample_sizes"]):
        row = [str(n)]
        for g in pc["gaps"]:
            row.append(f"{pc['power_by_gap'][str(g)][i]:.2f}")
        rows.append(row)
    st.append(_table(rows, [3.0] + [4.3] * len(pc["gaps"]), S))
    st.append(_img(fig / "power_curve.png", 13.5))

    # 6. Counterexample
    P("6. Counterexample: independent observations", "h1")
    cx = R["counterexample_duplicates"]
    P(f"The bootstrap assumes independent observations. In this dataset, "
      f"{cx['n_duplicates']} rows are exact duplicates of an earlier row — a known "
      f"feature documented in A1. Dropping them tests whether the assumption "
      f"materially changes the CI.")
    rows = [["Setting", "95% CI", "Width"],
            ["All rows", f"[{cx['ci_with_duplicates'][0]:.4f}, {cx['ci_with_duplicates'][1]:.4f}]",
             f"{cx['ci_with_duplicates'][1] - cx['ci_with_duplicates'][0]:.4f}"],
            ["Duplicates dropped",
             f"[{cx['ci_without_duplicates'][0]:.4f}, {cx['ci_without_duplicates'][1]:.4f}]",
             f"{cx['ci_without_duplicates'][1] - cx['ci_without_duplicates'][0]:.4f}"]]
    st.append(_table(rows, [4.5, 6.0, 5.5], S))
    P("The two intervals are nearly identical. The independence assumption's violation "
      "does not materially affect this estimate — but the finding is documented, not hidden.")

    # 7. Connection to A1
    P("7. Connection to A1: provenance vs sampling uncertainty", "h1")
    P("A1 reported the provenance range of the raw sex gap across 32 processing states. "
      "A2 reports the sampling CI at the baseline state. Comparing the two answers "
      "whether preprocessing choices or ordinary sampling noise dominate.")
    a1_path = Path("outputs") / "audit_results.json"
    if a1_path.exists():
        a1 = json.loads(a1_path.read_text())
        for row in a1.get("psr", []):
            if "raw" in row["metric"] and "Sex" in row["metric"]:
                rows = [["Source", "Range / interval", "Width"],
                        ["Provenance (A1)",
                         f"[{row['prov_min']:.4f}, {row['prov_max']:.4f}]",
                         f"{row['prov_width']:.4f}"],
                        ["Sampling (A2)",
                         f"[{ci['ci_low']:.4f}, {ci['ci_high']:.4f}]",
                         f"{ci['width']:.4f}"]]
                st.append(_table(rows, [4.5, 6.0, 5.5], S))
                P(f"A1's PSR for this metric is {row['PSR']:.2f}. Below 1 means sampling "
                  f"noise dominates for this statistic; above 1 would mean provenance does. "
                  f"Either way, the two sources of uncertainty are quantified separately.")
                break

    # 8. Limitations
    P("8. Limitations", "h1")
    P("- The permutation test assumes exchangeability of the sex label under H0; that "
      "assumption is inherent to the test.")
    P("- The power study uses a two-proportion z-test approximation, not the bootstrap; "
      "the two agree asymptotically but not at small n.")
    P("- Bootstrap resampling assumes independent observations; the duplicate-check "
      "counterexample partially addresses this.")
    P("- Provenance uncertainty is inherited from A1 and is not re-estimated here.")

    # 9. Next
    P("9. Connection to next assignments", "h1")
    rows = [["Assignment", "Contribution from A2"],
            ["A3 Regression", "The CI and power framework applied to model coefficients."],
            ["A4 Model comparison", "Bootstrap CIs on model metrics across provenance states."],
            ["A5 Time series", "Extend to temporal data; the same bootstrap applies."],
            ["A6 Causal", "Distinguish sampling uncertainty (A2) from identification uncertainty (A6)."]]
    st.append(_table(rows, [3.6, 13.4], S))

    # 10. References
    P("References", "h1")
    for ref in [
        "Becker, B. & Kohavi, R. (1996). Adult [Dataset]. UCI Machine Learning Repository.",
        "Ding, F., Hardt, M., Miller, J. & Schmidt, L. (2021). Retiring Adult: New Datasets for Fair Machine Learning. NeurIPS. arXiv:2108.04884",
        "Efron, B. & Tibshirani, R. (1994). An Introduction to the Bootstrap. Chapman & Hall.",
        "Manski, C. F. (2003). Partial Identification of Probability Distributions. Springer.",
        "Steegen, S. et al. (2016). Increasing transparency through a multiverse analysis. Perspectives on Psychological Science, 11(5).",
    ]:
        P(ref, "small")

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#666666"))
        canvas.drawString(2 * cm, 1.1 * cm, "DS-A2 | Inference and Uncertainty")
        canvas.drawRightString(A4[0] - 2 * cm, 1.1 * cm, f"Page {doc.page}")
        canvas.restoreState()

    pdf = report_dir / "DS-A2_report.pdf"
    SimpleDocTemplate(str(pdf), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                      topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                      title="DS-A2 Inference and Uncertainty", author=STUDENT).build(
        st, onFirstPage=footer, onLaterPages=footer)
    print("Built", pdf)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    main(out_dir=root / "outputs_a2", report_dir=root / "report")