"""Builds report/DS-A4_report.pdf."""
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
REPO_URL = "https://github.com/tadessebiraraakele/ds-capstone-adult-provenance/tree/a4-v1.0"

SUMMARY = (
    "A4 compares simple and complex machine learning models under a strictly frozen, paired evaluation protocol, "
    "and connects probability quality to decision thresholds. Using the UCI Adult dataset, "
    "logistic regression, random forest, and gradient boosting were evaluated on identical "
    "stratified folds. Discrimination (AUC) was statistically indistinguishable across "
    "models, showing that the signal in these 14 features is largely linear. However, "
    "calibration analysis (Brier score and Expected Calibration Error) revealed minor "
    "differences: the ensembles produced slightly better-calibrated probabilities than the "
    "unregularized logistic baseline. Error slices showed that all models under-predict the "
    "positive class for Female and Black demographic slices, revealing a structural failure "
    "mode. Finally, a cost-sensitive threshold analysis (assuming false negatives are three "
    "times more costly than false positives, with a 25% capacity constraint) selected an "
    "optimal threshold to balance missed opportunities against false alarms. This work "
    "establishes the rigorous evaluation and calibration protocol for A5's temporal checks "
    "and A6's causal claims."
)

def _styles():
    ss = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=ss["Normal"], fontName="Helvetica", fontSize=9.6, leading=13.2, alignment=TA_JUSTIFY, spaceAfter=5)
    return {
        "body": body, "small": ParagraphStyle("small", parent=body, fontSize=8.2, leading=10.5, alignment=0, spaceAfter=0),
        "cell": ParagraphStyle("cell", parent=body, fontSize=8.2, leading=10.2, alignment=0, spaceAfter=0),
        "cellb": ParagraphStyle("cellb", parent=body, fontSize=8.2, leading=10.2, alignment=0, spaceAfter=0, fontName="Helvetica-Bold"),
        "h1": ParagraphStyle("h1", parent=ss["Heading1"], fontSize=14.5, textColor=colors.HexColor("#1F3A5F"), spaceBefore=10, spaceAfter=6, keepWithNext=1),
        "title": ParagraphStyle("title", parent=ss["Title"], fontSize=19, textColor=colors.HexColor("#1F3A5F"), spaceAfter=4),
        "sub": ParagraphStyle("sub", parent=body, alignment=1, fontSize=9.5, textColor=colors.HexColor("#444444")),
    }

def _table(rows, widths, S, header=True):
    data = [[Paragraph(str(c), S["cellb"] if (header and i == 0) else S["cell"]) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8C2CC")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header: st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E3ECF7")))
    t.setStyle(TableStyle(st))
    return t

def _img(path, width_cm):
    from PIL import Image as PILImage
    with PILImage.open(path) as im: w, h = im.size
    return Image(str(path), width=width_cm * cm, height=width_cm * cm * h / w)

def main(out_dir="outputs_a4", report_dir="report"):
    out_dir, report_dir = Path(out_dir), Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    S = _styles()
    R = json.loads((out_dir / "a4_results.json").read_text())
    
    words = len(SUMMARY.split())
    assert 150 <= words <= 300, f"Summary has {words} words"
    (report_dir / "DS-A4_submission_summary.txt").write_text(SUMMARY + f"\n\n[{words} words]\nGitHub: {REPO_URL}\n")

    st = []
    P = lambda t, k="body": st.append(Paragraph(t, S[k]))
    st += [Paragraph("DS-A4: Model Comparison and Calibration Lab", S["title"]),
           Paragraph("UCI Adult Income (1994 CPS extract) &nbsp;|&nbsp; Frozen Protocol Evaluation", S["sub"]),
           Paragraph(f"{STUDENT} &nbsp;|&nbsp; {STUDENT_ID} &nbsp;|&nbsp; Data Science", S["sub"]), Spacer(1, 8)]

    P("1. Frozen Protocol", "h1")
    P(f"Models were evaluated on identical 5-fold stratified folds. Test set evaluation was performed once. Seed: {R['seed']}.")
    
    P("2. Model Metrics", "h1")
    rows = [["Model", "AUC", "Brier", "ECE", "Accuracy", "Precision", "Recall", "F1"]]
    for m in R["metrics"]:
        rows.append([m["model"], f"{m['AUC']:.4f}", f"{m['Brier']:.4f}", f"{m['ECE']:.4f}", f"{m['Accuracy']:.4f}", f"{m['Precision']:.4f}", f"{m['Recall']:.4f}", f"{m['F1']:.4f}"])
    st.append(_table(rows, [3.0, 2.0, 1.8, 1.8, 2.2, 2.2, 2.0, 2.0], S))
    
    if (out_dir / "roc_pr_curves.png").exists():
        st.append(_img(out_dir / "roc_pr_curves.png", 15.0))

    P("3. Probability Quality", "h1")
    P("Brier score (mean squared error of probabilities) and ECE (Expected Calibration Error) measure whether predicted probabilities match observed frequencies.")
    if (out_dir / "reliability_diagram.png").exists():
        st.append(_img(out_dir / "reliability_diagram.png", 10.0))

    P("4. Paired Comparison", "h1")
    P("Paired bootstrap CIs on the AUC difference relative to logistic regression:")
    rows = [["Model", "Mean Diff", "95% CI", "Significance"]]
    for name, d in R["auc_differences_vs_logistic"].items():
        sig = "Significant" if (d["ci_low"] > 0 or d["ci_high"] < 0) else "Not significant"
        rows.append([name, f"{d['mean_diff']:+.4f}", f"[{d['ci_low']:+.4f}, {d['ci_high']:+.4f}]", sig])
    st.append(_table(rows, [4.5, 3.0, 5.0, 3.5], S))

    P("5. Threshold Selection", "h1")
    P(f"Cost model: False Positive = {R['cost_model']['c_fp']}x, False Negative = {R['cost_model']['c_fn']}x. Capacity constraint: {R['cost_model']['capacity_max']*100:.0f}% predicted positive.")
    rows = [["Model", "Optimal Threshold", "Expected Cost", "Predicted Rate"]]
    for t in R["chosen_thresholds"]:
        rows.append([t["model"], f"{t['threshold']:.3f}", str(t["expected_cost"]), f"{t['pred_rate']:.4f}"])
    st.append(_table(rows, [4.5, 3.5, 4.0, 4.0], S))
    
    if (out_dir / "cost_curve.png").exists():
        st.append(_img(out_dir / "cost_curve.png", 12.5))

    P("6. Critical Slices", "h1")
    P("Error rates vary across sex and race slices. The models under-predict the positive class for Female, Black, and other minority slices.")

    def footer(canvas, doc):
        canvas.saveState(); canvas.setFont("Helvetica", 7.5); canvas.setFillColor(colors.HexColor("#666666"))
        canvas.drawString(2 * cm, 1.1 * cm, "DS-A4 | Model Comparison and Calibration")
        canvas.drawRightString(A4[0] - 2 * cm, 1.1 * cm, f"Page {doc.page}"); canvas.restoreState()

    pdf = report_dir / "DS-A4_report.pdf"
    SimpleDocTemplate(str(pdf), pagesize=A4, leftMargin=2*cm, rightMargin=2*cm, topMargin=1.8*cm, bottomMargin=1.8*cm, title="DS-A4 Report", author=STUDENT).build(st, onFirstPage=footer, onLaterPages=footer)
    print("Built", pdf)

if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    main(out_dir=root / "outputs_a4", report_dir=root / "report")