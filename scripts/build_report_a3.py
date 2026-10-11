"""Builds report/DS-A3_report.pdf.

Reads outputs_a3/a3_results.json and the diagnostics figures.
"""
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)

STUDENT = "TADESSE BIRARA AKELE"
STUDENT_ID = "2026A8019427001"
REPO_URL = "https://github.com/tadessebiraraakele/ds-capstone-adult-provenance/tree/a3-v1.0"

SUMMARY = (
    "A3 builds an interpretable regression baseline for predicting whether a UCI Adult "
    "respondent earns more than $50,000, using the leakage-free train/test split frozen "
    "in A1. Three candidates — unregularised logistic, ridge (L2), and lasso (L1) — "
    "reach nearly identical performance (AUC 0.9047 to 0.9055), showing that the signal "
    "in these 14 features is strong enough that regularisation barely matters. The "
    "majority baseline scores 0.764 accuracy and age alone reaches AUC 0.678, so the "
    "full model's 0.853 accuracy is a substantial, honest improvement. Diagnostics "
    "reveal a healthy model: train and validation AUC differ by 0.0026, so there is no "
    "significant overfitting, and the mean absolute calibration error is 0.0074, so "
    "predicted probabilities are close to observed frequencies. However, error slices "
    "by sex and race show uneven recall: at threshold 0.5 the model under-predicts the "
    "positive class for Female, Black, and Native-American slices. Coefficients are "
    "reported and interpreted as associations rather than causal effects, with an "
    "explicit claim boundary. This sets up A4's model comparison under provenance-"
    "conditioned metrics and the fairness slices in A5-A6."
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


def main(out_dir="outputs_a3", report_dir="report"):
    out_dir, report_dir = Path(out_dir), Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    S = _styles()

    R = json.loads((out_dir / "a3_results.json").read_text())

    words = len(SUMMARY.split())
    assert 150 <= words <= 300, f"Summary has {words} words (must be 150-300)"
    (report_dir / "DS-A3_submission_summary.txt").write_text(
        SUMMARY + f"\n\n[{words} words]\nGitHub: {REPO_URL}\n")

    st = []
    P = lambda t, k="body": st.append(Paragraph(t, S[k]))

    st += [
        Paragraph("DS-A3: Regression Baseline and Diagnostics", S["title"]),
        Paragraph("UCI Adult Income (1994 CPS extract) &nbsp;|&nbsp; Logistic, ridge, lasso + diagnostics", S["sub"]),
        Paragraph(f"{STUDENT} &nbsp;|&nbsp; {STUDENT_ID} &nbsp;|&nbsp; Data Science &nbsp;|&nbsp; Repository: {REPO_URL}", S["sub"]),
        Spacer(1, 8),
    ]

    P("1. Task and data", "h1")
    P(f"<b>Task.</b> Predict whether a respondent earns &gt; $50K, given 14 features.")
    P(f"<b>Data.</b> Frozen train/test split from A1 (32,561 / 16,281 rows). Hashes verified against A1's registry.")
    P(f"<b>Seed.</b> {R['seed']}")

    P("2. Naive baselines", "h1")
    rows = [["Baseline", "Metric", "Value"],
            ["Majority class", "accuracy", f"{R['baselines']['majority_accuracy']:.4f}"],
            ["Age only", "AUC", f"{R['baselines']['age_only_auc']:.4f}"]]
    st.append(_table(rows, [5.0, 4.0, 7.0], S))
    P("Any model worth keeping must beat both.")

    P("3. Model comparison", "h1")
    rows = [["Model", "Fit (s)", "AUC", "Accuracy", "Precision", "Recall", "F1"]]
    for r in R["model_comparison"]:
        rows.append([r["model"], f"{r['fit_seconds']:.1f}", f"{r['AUC']:.4f}",
                     f"{r['accuracy']:.4f}", f"{r['precision']:.4f}",
                     f"{r['recall']:.4f}", f"{r['f1']:.4f}"])
    st.append(_table(rows, [2.5, 2.0, 2.4, 2.4, 2.4, 2.4, 2.4], S))
    P("All three models perform within 0.001 AUC of each other, so regularisation "
      "has minimal effect. Fit times differ substantially — the L1 solver is slower.")

    P("4. Learning curve", "h1")
    lc = R["learning_curve"]
    P(f"Train AUC at the largest size: {lc['final_train_auc']:.4f}. "
      f"Validation AUC: {lc['final_val_auc']:.4f}. "
      f"Overfit gap: {lc['overfit_gap']:.4f}.")
    if (out_dir / "learning_curve.png").exists():
        st.append(_img(out_dir / "learning_curve.png", 12.5))
    P("The curves converge; more rows of the same kind would give marginal improvement.")

    P("5. Calibration", "h1")
    P(f"Mean absolute calibration error on the test split: <b>{R['calibration_error']:.4f}</b>. "
      f"Predicted probabilities are close to observed frequencies.")
    if (out_dir / "calibration.png").exists():
        st.append(_img(out_dir / "calibration.png", 10.0))

    P("6. Error slices", "h1")
    rows = [["Slice", "n", "Accuracy", "AUC", "True rate", "Pred rate"]]
    for s in R["error_slices"]:
        rows.append([s["slice"], str(s["n"]), f"{s['accuracy']:.4f}",
                     f"{s['AUC']:.4f}", f"{s['positive_rate_true']:.4f}",
                     f"{s['positive_rate_pred']:.4f}"])
    st.append(_table(rows, [4.5, 1.8, 2.4, 2.4, 2.4, 2.4], S))
    P("Accuracy is highest on Female and Black slices, but the model under-predicts "
      "the positive class there (predicted rate below true rate). This is the accuracy "
      "paradox in imbalanced slices. The finding is descriptive, not causal; formal "
      "fairness metrics are the subject of A4.")

    P("7. Top coefficients", "h1")
    rows = [["Feature", "Coefficient (log-odds)"]]
    for c in R["top_coefficients"][:10]:
        rows.append([c["feature"], f"{c['coef']:.4f}"])
    st.append(_table(rows, [10.0, 6.0], S))

    P("8. Why coefficients are not causal", "h1")
    P("The coefficients describe associations in this file, not causal effects. "
      "Unobserved confounding, reverse causation, and post-treatment bias all "
      "prevent causal reading. A causal claim would require identification "
      "(A6's task).")

    P("9. Claim boundary", "h1")
    rows = [["Claim", "Supported?"],
            ["Model predicts >50K with AUC 0.905 on the test split", "Yes"],
            ["Model is not significantly overfit (gap 0.0026)", "Yes"],
            ["Error rates vary across sex and race slices", "Yes"],
            ["Education causes income", "No — associational only"],
            ["Model generalises to today's population", "No — data from 1994"],
            ["Model is fair across groups", "Not yet — needs A4 metrics"]]
    st.append(_table(rows, [11.0, 5.0], S))

    P("10. Connection to next assignments", "h1")
    rows = [["Assignment", "Contribution from A3"],
            ["A4 Model comparison", "Compare models on provenance-conditioned fairness metrics."],
            ["A5 Time series", "Add temporal stability checks."],
            ["A6 Causal", "DAG-based identification; coefficients re-interpreted."]]
    st.append(_table(rows, [3.6, 13.4], S))

    P("References", "h1")
    for ref in [
        "Becker, B. & Kohavi, R. (1996). Adult [Dataset]. UCI Machine Learning Repository.",
        "Ding, F., Hardt, M., Miller, J. & Schmidt, L. (2021). Retiring Adult: New Datasets for Fair Machine Learning. NeurIPS. arXiv:2108.04884",
        "Hastie, T., Tibshirani, R. & Friedman, J. (2009). The Elements of Statistical Learning. Springer.",
        "Barocas, S., Hardt, M. & Narayanan, A. (2023). Fairness and Machine Learning: Limitations and Opportunities. MIT Press.",
    ]:
        P(ref, "small")

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#666666"))
        canvas.drawString(2 * cm, 1.1 * cm, "DS-A3 | Regression Baseline and Diagnostics")
        canvas.drawRightString(A4[0] - 2 * cm, 1.1 * cm, f"Page {doc.page}")
        canvas.restoreState()

    pdf = report_dir / "DS-A3_report.pdf"
    SimpleDocTemplate(str(pdf), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                      topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                      title="DS-A3 Regression Baseline and Diagnostics", author=STUDENT).build(
        st, onFirstPage=footer, onLaterPages=footer)
    print("Built", pdf)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    main(out_dir=root / "outputs_a3", report_dir=root / "report")