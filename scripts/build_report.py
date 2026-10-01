"""Builds report/DS-A1_report.pdf (+ submission_summary.txt, data_dictionary.csv).

Run after the notebook:   python scripts/build_report.py
If outputs/audit_results.json does not exist yet, result sections show 'not computed yet' notes.
"""
import json
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
                                KeepTogether)

STUDENT = "TADESSE BIRARA AKELE"
STUDENT_ID = "2026A8019427001"
REPO_URL = "https://github.com/ucastadesse2026-cpu/provenance-aware-fairness-audit/tree/a1-v1.0"

DATA_DICT = [
    ("age", "int", "Age in years", "None", "17-90 (90 may be top-coded)"),
    ("workclass", "categorical", "Employment type", "'?' (~5.6% in train)", "8 levels"),
    ("fnlwgt", "int", "Final sampling weight (people the row represents)", "None", "> 1"),
    ("education", "categorical", "Highest education level (label)", "None", "16 levels"),
    ("education-num", "int", "Ordinal code of education (1:1 with education)", "None", "1-16"),
    ("marital-status", "categorical", "Marital status", "None", "7 levels"),
    ("occupation", "categorical", "Occupation group", "'?' (~5.7% in train)", "14 levels"),
    ("relationship", "categorical", "Household relationship (Husband/Wife encode sex)", "None", "6 levels"),
    ("race", "categorical", "Race", "None", "5 levels"),
    ("sex", "categorical", "Sex recorded (binary in this file)", "None", "Male, Female"),
    ("capital-gain", "int", "Capital gains", "None", "0-99999 (99999 = suspected top-code)"),
    ("capital-loss", "int", "Capital losses", "None", "0-4356"),
    ("hours-per-week", "int", "Usual weekly hours worked", "None", "1-99"),
    ("native-country", "categorical", "Country of origin", "'?' (~1.8% in train)", "41 levels"),
    ("income", "categorical", "TARGET: income class", "None", "<=50K, >50K"),
]

SUMMARY = (
    "This project audits the UCI Adult Income dataset, a 1994 U.S. Current Population Survey extract released through UCI in 1996, "
    "to decide which questions it can and cannot support. The raw files are frozen with SHA-256 hashes, and a provenance lineage is "
    "documented from the CPS ASEC through the undocumented UCI preprocessing to the released files. The audit covers schema, range, "
    "missingness, duplicate, anomaly and leakage checks, all coded in a notebook that runs top to bottom with fixed seeds. The "
    "measurement counterexample examines the sex gap in the over-50K rate. Rather than assuming a cause, I test how much of the raw "
    "gap remains after accounting for hours worked, education, relationship status and occupation, and I treat the result as "
    "descriptive, not causal. A prohibited-claims list rules out causal education-to-income statements, claims about today's "
    "population, normative judgments about individuals, exact fairness metrics and population representativeness. The novel "
    "element is a provenance-conditioned estimand, theta(pi), where pi is the unknown preprocessing state. Because pi cannot be "
    "identified, I report the range of each statistic across 32 documented processing states and compare that provenance interval "
    "with the bootstrap sampling interval through a Provenance-to-Sampling Ratio (PSR). A PSR above 1 means provenance uncertainty "
    "outweighs sampling noise. This sets up inference on the interval (A2), provenance-aware models and metrics (A3-A4), the "
    "cross-sectional limit (A5) and a causal DAG with provenance nodes (A6)."
)

REFERENCES = [
    "Becker, B. & Kohavi, R. (1996). Adult [Dataset]. UCI Machine Learning Repository. https://archive.ics.uci.edu/dataset/2/adult",
    "Ding, F., Hardt, M., Miller, J. & Schmidt, L. (2021). Retiring Adult: New Datasets for Fair Machine Learning. NeurIPS. arXiv:2108.04884",
    "Le Quy, T., Roy, A., Iosifidis, V., Zhang, W. & Ntoutsi, E. (2022). A survey on datasets for fairness-aware machine learning. WIREs Data Mining and Knowledge Discovery. arXiv:2110.00530",
    "Manski, C. F. (2003). Partial Identification of Probability Distributions. Springer.",
    "Steegen, S., Tuerlinckx, F., Gelman, A. & Vanpaemel, W. (2016). Increasing transparency through a multiverse analysis. Perspectives on Psychological Science, 11(5).",
    "Gebru, T. et al. (2021). Datasheets for datasets. Communications of the ACM, 64(12).",
    "Fabris, A., Messina, S., Silvello, G. & Susto, G. A. (2022). Algorithmic fairness datasets: the story so far. Data Mining and Knowledge Discovery.",
    "Barocas, S., Hardt, M. & Narayanan, A. (2023). Fairness and Machine Learning: Limitations and Opportunities. MIT Press.",
]


def clean_detail(check):
    """Readable detail text for the schema/range table (avoids raw pandas reprs)."""
    name, d = check["check"], check["detail"]
    if name.startswith("Column names"):
        return "all 15 columns present, in the documented order" if check["passed"] else d
    if name.startswith("Label has"):
        return "classes: <=50K, >50K" if check["passed"] else d
    return d


def top_drivers(R):
    best = {}
    for a in R.get("attribution", []):
        if a["metric"] not in best or a["mean_abs_change"] > best[a["metric"]][1]:
            best[a["metric"]] = (a["dimension"], a["mean_abs_change"])
    return "; ".join(f"{m}: {d} ({v:.3f})" for m, (d, v) in best.items()) or "n/a"


def _styles():
    ss = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=ss["Normal"], fontName="Helvetica", fontSize=9.6, leading=13.2, alignment=TA_JUSTIFY,
                          spaceAfter=5)
    return {
        "body": body,
        "small": ParagraphStyle("small", parent=body, fontSize=8.2, leading=10.5, alignment=0, spaceAfter=0),
        "cell": ParagraphStyle("cell", parent=body, fontSize=8.2, leading=10.2, alignment=0, spaceAfter=0),
        "cellb": ParagraphStyle("cellb", parent=body, fontSize=8.2, leading=10.2, alignment=0, spaceAfter=0, fontName="Helvetica-Bold"),
        "h1": ParagraphStyle("h1", parent=ss["Heading1"], fontSize=14.5, textColor=colors.HexColor("#1F3A5F"), spaceBefore=10, spaceAfter=6, keepWithNext=1),
        "h2": ParagraphStyle("h2", parent=ss["Heading2"], fontSize=11.2, textColor=colors.HexColor("#2C5282"), spaceBefore=8, spaceAfter=4, keepWithNext=1),
        "title": ParagraphStyle("title", parent=ss["Title"], fontSize=19, textColor=colors.HexColor("#1F3A5F"), spaceAfter=4),
        "sub": ParagraphStyle("sub", parent=body, alignment=1, fontSize=9.5, textColor=colors.HexColor("#444444")),
        "note": ParagraphStyle("note", parent=body, fontSize=8.8, backColor=colors.HexColor("#FFF6DD"), borderPadding=5,
                               leading=12, spaceBefore=4, spaceAfter=8),
    }


def _table(rows, widths, S, header=True, font=8.2):
    data = [[Paragraph(str(c).replace("<=", "&lt;="), S["cellb"] if (header and i == 0) else S["cell"]) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8C2CC")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E3ECF7")))
    t.setStyle(TableStyle(st))
    return t


def _df_rows(records, cols, fmt=None):
    fmt = fmt or {}
    rows = [cols]
    for r in records:
        rows.append([fmt.get(c, lambda v: v)(r.get(c, "")) if not isinstance(r.get(c, ""), float) else fmt.get(c, lambda v: f"{v:.4f}")(r[c])
                     for c in cols])
    return rows


def _img(path, width_cm):
    from PIL import Image as PILImage
    with PILImage.open(path) as im:
        w, h = im.size
    return Image(str(path), width=width_cm * cm, height=width_cm * cm * h / w)


def main(out_dir="outputs", report_dir="report"):
    out_dir, report_dir = Path(out_dir), Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    S = _styles()
    res_path = out_dir / "audit_results.json"
    R = json.loads(res_path.read_text()) if res_path.exists() else None
    fig = out_dir / "figures"
    if not (fig / "provenance_lineage.png").exists():
        sys.path.insert(0, str(Path(__file__).parent))
        from lineage_fig import draw_lineage
        fig.mkdir(parents=True, exist_ok=True)
        draw_lineage(fig / "provenance_lineage.png")

    words = len(SUMMARY.split())
    assert 150 <= words <= 300, f"Summary has {words} words (must be 150-300)"
    (report_dir / "submission_summary.txt").write_text(SUMMARY + f"\n\n[{words} words]\nGitHub: {REPO_URL}\n")

    st = []
    P = lambda t, k="body": st.append(Paragraph(t, S[k]))
    st += [Paragraph("DS-A1: Data Provenance and Measurement Audit", S["title"]),
           Paragraph("UCI Adult Income (1994 CPS extract) &nbsp;|&nbsp; Capstone thread: provenance-conditioned fairness intervals", S["sub"]),
           Paragraph(f"{STUDENT} &nbsp;|&nbsp; {STUDENT_ID} &nbsp;|&nbsp; Data Science &nbsp;|&nbsp; Repository: {REPO_URL}", S["sub"]),
           Spacer(1, 8)]
    if R is None:
        P("<b>Status: results not computed yet.</b> Run <i>notebooks/DS-A1_provenance_audit.ipynb</i> top to bottom, then "
          "run <i>python scripts/build_report.py</i> again. Sections 4-6 will then fill with your real numbers.", "note")

    # 1
    P("1. Dataset selection and version freezing", "h1")
    P("<b>Dataset.</b> The UCI Adult Income dataset (also called Census Income) was donated to the UCI repository in 1996 by Ronny Kohavi "
      "and Barry Becker. It is a subset of the 1994 U.S. Current Population Survey (CPS) and is used to predict whether a person earns "
      "more than $50,000 a year. The release has 48,842 rows (32,561 in the training file, 16,281 in the test file) and 14 features plus the label.")
    P("<b>Why this dataset.</b> It is among the most used benchmarks in fairness research, which makes an audit of its provenance useful to "
      "many downstream papers; Ding et al. (2021) describe it as appearing in hundreds of papers. It is small enough to audit fully and "
      "rich enough to expose measurement problems (weights, proxies, missingness, arbitrary threshold).")
    P("<b>Freezing protocol.</b> Both raw files are hashed with SHA-256 on first download; later runs verify the hashes and stop if anything changed. "
      "This guarantees that assignments A2-A6 run on identical bytes.")
    if R:
        rows = [["File", "SHA-256"]] + [[k, v] for k, v in R["sha256_files"].items()]
        rows.append(["Combined fingerprint", R["sha256_combined"]])
        st.append(_table(rows, [3.6, 13.4], S))
        P(f"Frozen (UTC): {R['frozen_utc']}.", "small")
    else:
        P("Hashes will appear here after the notebook is run.", "small")

    # 2
    P("2. Stakeholder, population, sample, unit, target and estimand", "h1")
    rows = [["Component", "Definition"],
            ["Stakeholder", "Fairness auditors and policy analysts who use Adult as a benchmark for income-prediction and fairness claims."],
            ["Target population (source)", "1994 U.S. civilian non-institutional population, age 17+, that satisfied the donor-reported filter: "
             "AAGE>16, AGI>100, AFNLWGT>1 and HRSWK>0 (that is, working positive hours with adjusted gross income above $100)."],
            ["Sample (this file)", "48,842 released records (train + test). The 32,561/16,281 division is a modelling split, not a different sample."],
            ["Unit", "One person (survey respondent)."],
            ["Target", "Y = 1 if income > $50,000, else 0 (income binarised by the donors; continuous income is not released)."],
            ["Standard estimand", "theta = P(Y = 1 | X) for features X (age, education, occupation, sex, race, hours, ...)."],
            ["Provenance-conditioned estimand", "theta(pi) = P_pi(Y = 1 | X), where pi is the unknown processing state that produced the file; "
             "reported as the set {theta(pi) : pi in Pi} (Section 6)."]]
    st.append(_table(rows, [4.2, 12.8], S))
    P("<b>Sampling design note.</b> The file carries survey weights (fnlwgt). Unweighted statistics describe the file; weighted statistics "
      "describe the surveyed population. Both are reported wherever it matters. The UCI documentation does not give a full description of the "
      "stratification, so population claims remain provisional.", "body")

    # 3
    P("3. Data-generating process and provenance lineage", "h1")
    st.append(_img(fig / "provenance_lineage.png", 13.5))
    P("<b>Critical provenance gaps.</b> (i) UCI names no CPS variables; Ding et al. (2021) reconstructed Adult from IPUMS CPS 1994 ASEC and "
      "matched 13 of the 15 attributes exactly, confirming that the phrase '1994 Census database' does not identify the source product. "
      "(ii) Recoding and anonymisation are undocumented. (iii) Only the donor-reported filter is known. (iv) The $50K cut-off is a convention. "
      "These gaps create epistemic uncertainty that flows into every statistic computed from the file.")

    # 4
    P("4. Schema, range, missingness, duplicate, anomaly and leakage checks", "h1")
    if R:
        P("4.1 Schema and range", "h2")
        rows = [["Check", "Passed", "Detail"]] + [[c["check"], "yes" if c["passed"] else "NO", clean_detail(c)[:110]] for c in R["checks"]["schema_range"]]
        st.append(_table(rows, [7.0, 1.6, 8.4], S))
        P("4.2 Missingness", "h2")
        rows = [["Column", "Missing %", "P(>50K) if missing", "P(>50K) if observed"]]
        for r in R["missingness_vs_target"]:
            rows.append([r["column"], f"{R['missingness_pct'].get(r['column'], 0):.2f}", f"{r['rate_>50K_if_missing']:.3f}", f"{r['rate_>50K_if_observed']:.3f}"])
        st.append(_table(rows, [4.5, 3.0, 4.75, 4.75], S))
        P("If the two income rates differ, missingness is informative about the target, so dropping or imputing rows is not neutral. "
          "Rows with '?' are kept as NaN in A1; the decision is deferred to A3 with a sensitivity analysis (it is also one axis of the provenance grid).", "small")
        P("4.3 Duplicates", "h2")
        d = R["duplicates"]
        P(f"Exact duplicate rows: {d['combined']} in the combined file ({d['train']} in train, {d['test']} in test). Feature-identical groups with conflicting "
          f"labels: {d['conflicting_label_groups']}. Distinct rows found in both train and test: {d['train_test_overlap_rows']}. "
          "Duplicates are flagged, not removed; removal is one axis of the provenance grid.")
        P("4.4 Anomalies", "h2")
        rows = [["Anomaly", "Rows"]] + [[k, v] for k, v in R["anomalies"].items()]
        st.append(_table(rows, [11, 3], S))
        P("4.5 Leakage", "h2")
        top = R["leakage_screen"][:4]
        P("Single-feature screen (5-fold CV AUC, shallow tree), top features: " + "; ".join(f"{t['feature']} = {t['single_feature_AUC']:.3f}" for t in top) +
          ". No feature approaching AUC 0.90 indicates no obvious direct target leakage." if top[0]["single_feature_AUC"] < 0.9 else
          "A feature exceeds AUC 0.90 in the single-feature screen; investigate before modelling.")
    else:
        P("Run the notebook to populate this section (schema and range table, missingness by target, duplicates, anomalies, leakage screen).", "small")
    rows = [["Leakage type", "Risk", "Mitigation"],
            ["Target leakage", "Low (single-feature screen, see 4.5)", "No feature directly encodes income; re-check after any feature engineering."],
            ["Train-test contamination", "Medium", "Duplicates can cross the split; deduplicate before splitting in A3; fix and log the split seed."],
            ["Provenance / selection", "High, untestable", "AGI>100 and undocumented steps may select on income-related variables; handled through the provenance grid."],
            ["Temporal", "n/a", "Cross-sectional 1994 snapshot."]]
    st.append(_table(rows, [3.8, 3.6, 9.6], S))

    # 5
    P("5. Bias / measurement counterexample and prohibited claims", "h1")
    P("<b>Naive reading:</b> 'Being female lowers income.' <b>Why it is not safe:</b> in this file the values Husband and Wife of the variable "
      "relationship are almost fully determined by sex, and hours worked, occupation and education differ between groups. A raw gap therefore mixes "
      "differences in measured covariates with everything unmeasured. We do not assume the size of each part; we estimate it with nested models and "
      "report the average marginal effect of sex at each step. The result is descriptive, not causal, because covariates such as occupation may themselves be "
      "shaped by sex-related processes (mediators).")
    if R:
        rows = [["Model", "Male-Female gap in P(>50K)", "Share of raw gap remaining"]]
        for r in R["sex_gap_decomposition"]:
            rows.append([r["model"], f"{r['AME_male_minus_female']:.3f}", f"{r['share_of_raw_gap_remaining']:.0%}"])
        st.append(_table(rows, [7.5, 4.8, 4.7], S))
        st.append(Spacer(1, 4))
        st.append(_img(fig / "sex_gap_decomposition.png", 11.5))
    P("<b>Prohibited claims</b> (this dataset cannot support them):", "body")
    rows = [["#", "Claim", "Why it is prohibited"],
            ["1", "Education is a causal determinant of income.", "Ability, family background and local labour markets are unobserved; no identification strategy."],
            ["2", "This describes the current U.S. income distribution.", "Data are from 1994; tax law, wages and labour markets have changed."],
            ["3", "A predicted <=50K means low individual value.", "Normative judgment, not a statistical conclusion; the threshold is a convention."],
            ["4", "Fairness metrics computed here are exact.", "Metrics depend on undocumented preprocessing; only intervals are defensible (Section 6)."],
            ["5", "The data represent a defined real population without qualification.", "Filtering and design are incompletely documented; use weights and state the filter."],
            ["6", "Group differences show discrimination (or its absence).", "Descriptive gaps cannot separate discrimination from mediating structure."]]
    st.append(_table(rows, [0.8, 6.4, 9.8], S))

    # 6
    P("6. Provenance-conditioned estimand (novel element)", "h1")
    P("<b>Idea.</b> Benchmarks are usually treated as fixed objects. Here the file is treated as the output of an unknown processing state pi. "
      "The parameter of interest becomes theta(pi), and because pi is not identified from the data, the defensible object is the <b>set</b> "
      "Theta = {theta(pi) : pi in Pi} and its range [theta_min, theta_max], a partially identified parameter in the sense of Manski (2003). "
      "Enumerating Pi as a grid of processing choices follows the multiverse-analysis logic of Steegen et al. (2016).")
    rows = [["Dimension", "Level A", "Level B", "Why it is open"],
            ["scope", "train + test", "train only", "Which release represents the source"],
            ["missing", "keep rows", "drop rows with '?'", "Mechanism behind '?' undocumented"],
            ["dups", "keep", "drop exact duplicates", "Unknown if duplicates are real people"],
            ["topcode", "keep capital-gain = 99999", "drop them", "99999 appears top-coded"],
            ["weight", "unweighted", "fnlwgt-weighted", "Survey design implies weights for population claims"]]
    st.append(_table(rows, [2.4, 4.2, 4.2, 6.2], S))
    P("The 2^5 = 32 states are a finite, documented subset of what could have happened, so the interval is an <b>inner bound</b> of the true "
      "identified set. <b>Provenance-to-Sampling Ratio:</b> PSR = (theta_max - theta_min) / width of the 95% bootstrap CI at the baseline state; "
      "PSR > 1 means provenance uncertainty exceeds sampling noise.")
    if R:
        rows = [["Metric", "Baseline", "Provenance range", "Bootstrap 95% CI", "PSR"]]
        for r in R["psr"]:
            rows.append([r["metric"], f"{r['baseline']:.3f}", f"[{r['prov_min']:.3f}, {r['prov_max']:.3f}]",
                         f"[{r['boot_lo']:.3f}, {r['boot_hi']:.3f}]", f"{r['PSR']:.1f}"])
        st.append(_table(rows, [5.0, 2.2, 4.0, 4.0, 1.8], S))
        P("*Adjusted for age, hours-per-week and education-num (logistic AME).", "small")
        st.append(_img(fig / "provenance_multiverse.png", 16.5))
        P(f"Bootstrap replicates: {R.get('n_boot', 'n/a')}. Largest single driver of each metric across the grid (mean absolute change when that choice is flipped): {top_drivers(R)}. Full table: outputs/tables/provenance_attribution.csv.", "small")
    P("<b>Limitations.</b> Pi is not exhaustive; the bootstrap is computed at one baseline state; adjusted gaps are descriptive; the "
      "novelty is the combination (partial identification + multiverse + PSR) applied to benchmark fairness metrics, so a literature check "
      "for closest prior work is part of A2.")

    # 7
    P("7. Connection to the next assignments", "h1")
    rows = [["Assignment", "Contribution from A1"],
            ["A2 Inference", "Bootstrap and interval estimation for theta(pi); quantify provenance width versus sampling width; extend Pi with the IPUMS reconstruction."],
            ["A3 Regression", "Logistic baseline with intervals across pi; residuals by provenance stratum; decide missing/duplicate handling using the A1 sensitivity results."],
            ["A4 Model comparison", "Compare models on provenance-conditioned metrics; calibration and error rates by demographic slice."],
            ["A5 Time series", "Adult is cross-sectional; plan an extension with repeated CPS/ACS years (folktables) to study temporal stability."],
            ["A6 Causal", "DAG with provenance nodes (selection node for the filter); sensitivity analysis for unobserved selection."]]
    st.append(_table(rows, [3.6, 13.4], S))

    P("References", "h1")
    for r in REFERENCES:
        P(r, "small")

    st.append(PageBreak())
    P("Appendix A. Data dictionary", "h1")
    st.append(_table([["Column", "Type", "Description", "Missing encoding", "Value range"]] + [list(r) for r in DATA_DICT], [2.6, 1.9, 5.7, 3.0, 3.8], S))
    P("Appendix B. Source, license and AI-use documentation", "h1")
    P("Source: https://archive.ics.uci.edu/dataset/2/adult. License: CC BY 4.0 as listed on the UCI page (re-check when you download). "
      "The AI-use and independent-verification log is in docs/ai_use_log.md; the data card is in docs/data_card.md and outputs/data_card.json.")

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#666666"))
        canvas.drawString(2 * cm, 1.1 * cm, "DS-A1 | Data Provenance and Measurement Audit")
        canvas.drawRightString(A4[0] - 2 * cm, 1.1 * cm, f"Page {doc.page}")
        canvas.restoreState()

    pdf = report_dir / "DS-A1_report.pdf"
    SimpleDocTemplate(str(pdf), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                      title="DS-A1 Data Provenance and Measurement Audit", author=STUDENT).build(st, onFirstPage=footer, onLaterPages=footer)

    # data dictionary as CSV
    import csv
    docs = out_dir.parent / "docs" if (out_dir.parent / "docs").exists() else report_dir
    with open(docs / "data_dictionary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["column", "type", "description", "missing_encoding", "value_range"])
        w.writerows(DATA_DICT)
    print("Built", pdf)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    main(out_dir=root / "outputs", report_dir=root / "report")
