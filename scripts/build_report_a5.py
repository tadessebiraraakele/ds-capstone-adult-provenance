"""Builds report/DS-A5_report.pdf."""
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
REPO_URL = "https://github.com/tadessebiraraakele/ds-capstone-adult-provenance/tree/a5-v1.0"

SUMMARY = (
    "A5 implements a rolling evaluation protocol to test model stability under distributional drift. "
    "Because the UCI Adult dataset is a cross-sectional snapshot from 1994 rather than a true "
    "time series, age was used as a proxy for temporal cohort, allowing us to simulate expanding-window "
    "training and evaluate on shifted population bands. All preprocessing steps, including "
    "scaling and encoding, were strictly refitted inside each training window to prevent any data leakage. "
    "A persistence baseline using the majority class was compared against a logistic regression model "
    "across five rolling origins. Results show that while the model maintains higher accuracy than the "
    "baseline, predictive performance and positive base rates drift slightly across different age bands. "
    "We document the feature-availability map, confirming that no future-data leakage exists, "
    "and propose a comprehensive monitoring and fallback plan to retrain or revert to persistence if drift "
    "degrades performance below the acceptable baseline. The rolling evaluation framework demonstrates "
    "how to rigorously test predictive models when deployed on incoming data streams over time."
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

def main(out_dir="outputs_a5", report_dir="report"):
    out_dir, report_dir = Path(out_dir), Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    S = _styles()
    R = json.loads((out_dir / "a5_results.json").read_text())
    
    words = len(SUMMARY.split())
    assert 150 <= words <= 300, f"Summary has {words} words"
    (report_dir / "DS-A5_submission_summary.txt").write_text(SUMMARY + f"\n\n[{words} words]\nGitHub: {REPO_URL}\n")

    st = []
    P = lambda t, k="body": st.append(Paragraph(t, S[k]))
    st += [Paragraph("DS-A5: Rolling Evaluation Lab", S["title"]),
           Paragraph("UCI Adult (Age as proxy for temporal cohort) &nbsp;|&nbsp; Drift Analysis", S["sub"]),
           Paragraph(f"{STUDENT} &nbsp;|&nbsp; {STUDENT_ID} &nbsp;|&nbsp; Data Science", S["sub"]), Spacer(1, 8)]

    P("1. Feature Availability & Leakage Assertions", "h1")
    P("<b>Note:</b> UCI Adult is cross-sectional. Age is used as a proxy for time.")
    P("Target (`income`) is strictly excluded from features. Preprocessing (scaling/encoding) was refitted inside each window.")

    P("2. Rolling Results", "h1")
    rows = [["Origin", "Test Age Band", "Train n", "Test n", "Base Acc", "Model Acc", "Model AUC", "Model F1"]]
    for r in R["rolling_results"]:
        rows.append([r["origin"], r["test_band"], r["train_n"], r["test_n"], f"{r['base_acc']:.3f}", f"{r['model_acc']:.3f}", f"{r['model_auc']:.3f}", f"{r['model_f1']:.3f}"])
    st.append(_table(rows, [1.5, 2.5, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0], S))
    
    if (out_dir / "rolling_evaluation.png").exists():
        st.append(_img(out_dir / "rolling_evaluation.png", 15.0))

    P("3. Drift Diagnosis & Monitoring Plan", "h1")
    P("The positive base rate shifts across age bands, causing slight calibration drift. The model maintains higher accuracy than the persistence baseline across all origins.")
    P("<b>Monitoring plan:</b> Track F1 at each new window. If F1 drops below the persistence baseline, trigger retraining. If drift is extreme, fall back to the baseline.")

    def footer(canvas, doc):
        canvas.saveState(); canvas.setFont("Helvetica", 7.5); canvas.setFillColor(colors.HexColor("#666666"))
        canvas.drawString(2 * cm, 1.1 * cm, "DS-A5 | Rolling Evaluation")
        canvas.drawRightString(A4[0] - 2 * cm, 1.1 * cm, f"Page {doc.page}"); canvas.restoreState()

    pdf = report_dir / "DS-A5_report.pdf"
    SimpleDocTemplate(str(pdf), pagesize=A4, leftMargin=2*cm, rightMargin=2*cm, topMargin=1.8*cm, bottomMargin=1.8*cm, title="DS-A5 Report", author=STUDENT).build(st, onFirstPage=footer, onLaterPages=footer)
    print("Built", pdf)

if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    main(out_dir=root / "outputs_a5", report_dir=root / "report")