"""Builds report/DS-A6_report.pdf."""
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
REPO_URL = "https://github.com/tadessebiraraakele/ds-capstone-adult-provenance/tree/a6-v1.0"

SUMMARY = (
    "A6 shifts the focus from standard prediction to formal causal inference, posing the intervention question: "
    "does attaining a Bachelor's degree actually cause an increase in the probability of earning over $50,000? "
    "A Directed Acyclic Graph is drawn to explicitly separate observed confounders, such as age, sex, and race, "
    "from unobserved confounders like ability and family wealth, as well as post-treatment mediators "
    "such as occupation. Using Inverse Probability Weighting on the observed confounders, the estimated Average "
    "Treatment Effect is positive and substantial. However, an E-value sensitivity analysis reveals "
    "that an unmeasured confounder would only need a modest risk-ratio association with both education "
    "and income to fully explain away the observed effect. We conclude that without a natural experiment, "
    "the data supports a strong association but cannot definitively prove a causal effect of "
    "education itself. This memo documents the responsible-use boundaries of this claim and "
    "explains why policy decisions based on this dataset alone would be premature."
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

def main(out_dir="outputs_a6", report_dir="report"):
    out_dir, report_dir = Path(out_dir), Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    S = _styles()
    R = json.loads((out_dir / "a6_results.json").read_text())
    
    words = len(SUMMARY.split())
    assert 150 <= words <= 300, f"Summary has {words} words"
    (report_dir / "DS-A6_submission_summary.txt").write_text(SUMMARY + f"\n\n[{words} words]\nGitHub: {REPO_URL}\n")

    st = []
    P = lambda t, k="body": st.append(Paragraph(t, S[k]))
    st += [Paragraph("DS-A6: Causal Claim and Sensitivity Analysis", S["title"]),
           Paragraph("UCI Adult (1994 CPS extract) &nbsp;|&nbsp; IPW and E-value Analysis", S["sub"]),
           Paragraph(f"{STUDENT} &nbsp;|&nbsp; {STUDENT_ID} &nbsp;|&nbsp; Data Science", S["sub"]), Spacer(1, 8)]

    P("1. Intervention Question and Estimand", "h1")
    P("<b>Treatment:</b> Attainment of Bachelor's degree or higher (vs. High School).")
    P("<b>Outcome:</b> Income > $50K.")
    P("<b>Estimand:</b> ATE = E[Y(1) - Y(0)].")

    P("2. DAG and Assumptions", "h1")
    P("Confounders adjusted for: Age, Sex, Race, Marital Status, Hours Worked.")
    P("Unobserved confounders: Ability, Family Wealth.")
    P("Mediators (not adjusted for): Occupation, Workclass.")
    P("Assumption: Conditional Ignorability given observed covariates.")

    P("3. Estimation Results", "h1")
    rows = [["Metric", "Value"],
            ["Naive Difference in Means", f"{R['naive_diff']:.4f}"],
            ["IPW ATE Estimate", f"{R['ate_ipw']:.4f}"],
            ["Risk Ratio", f"{R['risk_ratio']:.2f}"],
            ["E-value", f"{R['e_value']:.2f}"]]
    st.append(_table(rows, [8.0, 8.0], S))

    if (out_dir / "love_plot.png").exists():
        st.append(_img(out_dir / "love_plot.png", 10.0))

    P("4. Sensitivity Analysis", "h1")
    P(f"The E-value of <b>{R['e_value']:.2f}</b> means that an unmeasured confounder would need a risk-ratio association of at least {R['e_value']:.2f} with both education and income to explain away the effect. Given the strong correlation between family wealth and education, the effect is highly vulnerable to unmeasured confounding.")

    P("5. Responsible-Decision Memo", "h1")
    P("<b>Supported:</b> Under the assumption of no unmeasured confounding, education has a positive causal effect.")
    P("<b>Not Supported:</b> This data cannot prove that education itself causes higher income, nor should it be used to blame individuals without degrees.")
    P("<b>Next Steps:</b> A true policy recommendation requires a natural experiment (e.g., college admission lotteries) to control for unobserved ability.")

    def footer(canvas, doc):
        canvas.saveState(); canvas.setFont("Helvetica", 7.5); canvas.setFillColor(colors.HexColor("#666666"))
        canvas.drawString(2 * cm, 1.1 * cm, "DS-A6 | Causal Claim and Sensitivity")
        canvas.drawRightString(A4[0] - 2 * cm, 1.1 * cm, f"Page {doc.page}"); canvas.restoreState()

    pdf = report_dir / "DS-A6_report.pdf"
    SimpleDocTemplate(str(pdf), pagesize=A4, leftMargin=2*cm, rightMargin=2*cm, topMargin=1.8*cm, bottomMargin=1.8*cm, title="DS-A6 Report", author=STUDENT).build(st, onFirstPage=footer, onLaterPages=footer)
    print("Built", pdf)

if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    main(out_dir=root / "outputs_a6", report_dir=root / "report")