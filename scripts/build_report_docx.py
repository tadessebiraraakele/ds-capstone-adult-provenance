"""Builds report/DS-A1_report.docx (Word version of the PDF report).

Edit STUDENT / STUDENT_ID / REPO_URL / SUMMARY in scripts/build_report.py - this file reuses them.
Run after the notebook:   python scripts/build_report_docx.py
"""
import json
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).parent))
import build_report as BR  # shared constants: STUDENT, REPO_URL, SUMMARY, DATA_DICT, REFERENCES

NAVY, BLUE = RGBColor(0x1F, 0x3A, 0x5F), RGBColor(0x2C, 0x52, 0x82)


def _shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def _rich(par, text, size=None, bold=False, italic=False):
    """Tiny <b>/<i> markup -> Word runs."""
    text = text.replace("&nbsp;", " ").replace("&lt;", "<").replace("&gt;", ">")
    b, i = bold, italic
    for tok in re.split(r"(</?[bi]>)", text):
        if tok == "<b>": b = True
        elif tok == "</b>": b = bold
        elif tok == "<i>": i = True
        elif tok == "</i>": i = italic
        elif tok:
            r = par.add_run(tok)
            r.bold, r.italic = b, i
            if size:
                r.font.size = Pt(size)
    return par


def _page_field(par):
    for kind, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        r = par.add_run()
        if kind:
            f = OxmlElement("w:fldChar")
            f.set(qn("w:fldCharType"), kind)
            r._r.append(f)
        else:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = txt
            r._r.append(it)
        r.font.size = Pt(8)


def build(out_dir="outputs", report_dir="report"):
    out_dir, report_dir = Path(out_dir), Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    res = out_dir / "audit_results.json"
    R = json.loads(res.read_text()) if res.exists() else None
    fig = out_dir / "figures"
    if not (fig / "provenance_lineage.png").exists():
        from lineage_fig import draw_lineage
        fig.mkdir(parents=True, exist_ok=True)
        draw_lineage(fig / "provenance_lineage.png")

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.0)
    sec.top_margin = sec.bottom_margin = Cm(2.0)
    W = 17.0  # usable width in cm

    st = doc.styles
    st["Normal"].font.name = "Calibri"
    st["Normal"].element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    st["Normal"].font.size = Pt(10.5)
    st["Normal"].paragraph_format.space_after = Pt(6)
    st["Normal"].paragraph_format.line_spacing = 1.12
    for name, size, col in (("Heading 1", 15, NAVY), ("Heading 2", 12, BLUE), ("Title", 22, NAVY)):
        s = st[name]
        s.font.name, s.font.size, s.font.color.rgb, s.font.bold = "Calibri", Pt(size), col, True
        s.element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
        s.element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    st["Heading 1"].paragraph_format.space_before = Pt(14)
    st["Heading 2"].paragraph_format.space_before = Pt(8)

    # footer
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("DS-A1 | Data Provenance and Measurement Audit  |  Page ")
    r.font.size = Pt(8)
    _page_field(fp)

    def P(text, small=False, note=False, center=False):
        p = doc.add_paragraph()
        _rich(p, text, size=9 if small else None)
        if center:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if note:
            p.paragraph_format.left_indent = Cm(0.3)
            pPr = p._p.get_or_add_pPr()
            shd = OxmlElement("w:shd")
            shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "FFF6DD")
            pPr.append(shd)
        return p

    def H1(t): doc.add_heading(t, level=1)
    def H2(t): doc.add_heading(t, level=2)

    def T(rows, widths):
        tbl = doc.add_table(rows=len(rows), cols=len(rows[0]))
        tbl.style = "Table Grid"
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        scale = W / sum(widths)
        for ci, wd in enumerate(widths):
            tbl.columns[ci].width = Cm(wd * scale)
        for ri, row in enumerate(rows):
            for ci, val in enumerate(row):
                c = tbl.cell(ri, ci)
                c.width = Cm(widths[ci] * scale)
                p = c.paragraphs[0]
                p.paragraph_format.space_after = Pt(1)
                p.paragraph_format.line_spacing = 1.0
                _rich(p, str(val), size=8.5, bold=(ri == 0))
                if ri == 0:
                    _shade(c, "E3ECF7")
        doc.add_paragraph().paragraph_format.space_after = Pt(2)
        return tbl

    def IMG(path, width_cm):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(path), width=Cm(width_cm))

    # ---- title block
    t = doc.add_paragraph("DS-A1: Data Provenance and Measurement Audit", style="Title")
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    P("UCI Adult Income (1994 CPS extract)  |  Capstone thread: provenance-conditioned fairness intervals", center=True)
    P(f"{BR.STUDENT}  |  {BR.STUDENT_ID}  |  Data Science  |  Repository: {BR.REPO_URL}", small=True, center=True)
    if R is None:
        P("<b>Status: results not computed yet.</b> Run notebooks/DS-A1_provenance_audit.ipynb top to bottom, then run "
          "python scripts/build_report_docx.py again. Sections 4-6 will then fill with your real numbers.", note=True)

    # ---- 1
    H1("1. Dataset selection and version freezing")
    P("<b>Dataset.</b> The UCI Adult Income dataset (also called Census Income) was donated to the UCI repository in 1996 by Ronny Kohavi and "
      "Barry Becker. It is a subset of the 1994 U.S. Current Population Survey (CPS) and is used to predict whether a person earns more than "
      "$50,000 a year. The release has 48,842 rows (32,561 in the training file, 16,281 in the test file) and 14 features plus the label.")
    P("<b>Why this dataset.</b> It is among the most used benchmarks in fairness research, which makes an audit of its provenance useful to many "
      "downstream papers; Ding et al. (2021) describe it as appearing in hundreds of papers. It is small enough to audit fully and rich enough "
      "to expose measurement problems (weights, proxies, missingness, arbitrary threshold).")
    P("<b>Freezing protocol.</b> Both raw files are hashed with SHA-256 on first download; later runs verify the hashes and stop if anything "
      "changed. This guarantees that assignments A2-A6 run on identical bytes.")
    if R:
        rows = [["File", "SHA-256"]] + [[k, v] for k, v in R["sha256_files"].items()] + [["Combined fingerprint", R["sha256_combined"]]]
        T(rows, [3.6, 13.4])
        P(f"Frozen (UTC): {R['frozen_utc']}.", small=True)
    else:
        P("Hashes will appear here after the notebook is run.", small=True)

    # ---- 2
    H1("2. Stakeholder, population, sample, unit, target and estimand")
    T([["Component", "Definition"],
       ["Stakeholder", "Fairness auditors and policy analysts who use Adult as a benchmark for income-prediction and fairness claims."],
       ["Target population (source)", "1994 U.S. civilian non-institutional population, age 17+, that satisfied the donor-reported filter: AAGE>16, "
        "AGI>100, AFNLWGT>1 and HRSWK>0 (working positive hours with adjusted gross income above $100)."],
       ["Sample (this file)", "48,842 released records (train + test). The 32,561/16,281 division is a modelling split, not a different sample."],
       ["Unit", "One person (survey respondent)."],
       ["Target", "Y = 1 if income > $50,000, else 0 (binarised by the donors; continuous income is not released)."],
       ["Standard estimand", "theta = P(Y = 1 | X) for features X (age, education, occupation, sex, race, hours, ...)."],
       ["Provenance-conditioned estimand", "theta(pi) = P_pi(Y = 1 | X), where pi is the unknown processing state that produced the file; reported "
        "as the set {theta(pi) : pi in Pi} (Section 6)."]], [4.2, 12.8])
    P("<b>Sampling design note.</b> The file carries survey weights (fnlwgt). Unweighted statistics describe the file; weighted statistics describe "
      "the surveyed population. Both are reported wherever it matters. The UCI documentation does not fully describe the stratification, so "
      "population claims remain provisional.")

    # ---- 3
    H1("3. Data-generating process and provenance lineage")
    IMG(fig / "provenance_lineage.png", 13.0)
    P("<b>Critical provenance gaps.</b> (i) UCI names no CPS variables; Ding et al. (2021) reconstructed Adult from IPUMS CPS 1994 ASEC and matched "
      "13 of the 15 attributes exactly, confirming that the phrase '1994 Census database' does not identify the source product. (ii) Recoding and "
      "anonymisation are undocumented. (iii) Only the donor-reported filter is known. (iv) The $50K cut-off is a convention. These gaps create "
      "epistemic uncertainty that flows into every statistic computed from the file.")

    # ---- 4
    H1("4. Schema, range, missingness, duplicate, anomaly and leakage checks")
    if R:
        H2("4.1 Schema and range")
        T([["Check", "Passed", "Detail"]] + [[c["check"], "yes" if c["passed"] else "NO", c["detail"][:110]] for c in R["checks"]["schema_range"]],
          [7.0, 1.6, 8.4])
        H2("4.2 Missingness")
        rows = [["Column", "Missing %", "P(>50K) if missing", "P(>50K) if observed"]]
        for r_ in R["missingness_vs_target"]:
            rows.append([r_["column"], f"{R['missingness_pct'].get(r_['column'], 0):.2f}", f"{r_['rate_>50K_if_missing']:.3f}",
                         f"{r_['rate_>50K_if_observed']:.3f}"])
        T(rows, [4.5, 3.0, 4.75, 4.75])
        P("If the two income rates differ, missingness is informative about the target, so dropping or imputing rows is not neutral. Rows with '?' "
          "are kept as NaN in A1; the decision is deferred to A3 with a sensitivity analysis (it is also one axis of the provenance grid).", small=True)
        H2("4.3 Duplicates")
        d = R["duplicates"]
        P(f"Exact duplicate rows: {d['combined']} in the combined file ({d['train']} in train, {d['test']} in test). Feature-identical groups with "
          f"conflicting labels: {d['conflicting_label_groups']}. Distinct rows found in both train and test: {d['train_test_overlap_rows']}. "
          "Duplicates are flagged, not removed; removal is one axis of the provenance grid.")
        H2("4.4 Anomalies")
        T([["Anomaly", "Rows"]] + [[k, v] for k, v in R["anomalies"].items()], [11, 3])
        H2("4.5 Leakage")
        top = R["leakage_screen"][:4]
        msg = ("Single-feature screen (5-fold CV AUC, shallow tree), top features: " +
               "; ".join(f"{x['feature']} = {x['single_feature_AUC']:.3f}" for x in top))
        msg += (". No feature approaching AUC 0.90 indicates no obvious direct target leakage." if top[0]["single_feature_AUC"] < 0.9
                else ". A feature exceeds AUC 0.90; investigate before modelling.")
        P(msg)
    else:
        P("Populated from the notebook run (schema/range table, missingness by target, duplicates, anomalies, single-feature leakage screen).", small=True)
    T([["Leakage type", "Risk", "Mitigation"],
       ["Target leakage", "Low (to be confirmed by screen)", "No feature directly encodes income; re-check after any feature engineering."],
       ["Train-test contamination", "Medium", "Duplicates can cross the split; deduplicate before splitting in A3; fix and log the split seed."],
       ["Provenance / selection", "High, untestable", "AGI>100 and undocumented steps may select on income-related variables; handled through the provenance grid."],
       ["Temporal", "n/a", "Cross-sectional 1994 snapshot."]], [3.8, 3.6, 9.6])

    # ---- 5
    H1("5. Bias / measurement counterexample and prohibited claims")
    P("<b>Naive reading:</b> 'Being female lowers income.' <b>Why it is not safe:</b> in this file the values Husband and Wife of the variable "
      "relationship are almost fully determined by sex, and hours worked, occupation and education differ between groups. A raw gap therefore mixes "
      "differences in measured covariates with everything unmeasured. We do not assume the size of each part; we estimate it with nested models and "
      "report the average marginal effect of sex at each step. The result is descriptive, not causal, because covariates such as occupation may "
      "themselves be shaped by sex-related processes (mediators).")
    if R:
        rows = [["Model", "Male-Female gap in P(>50K)", "Share of raw gap remaining"]]
        for r_ in R["sex_gap_decomposition"]:
            rows.append([r_["model"], f"{r_['AME_male_minus_female']:.3f}", f"{r_['share_of_raw_gap_remaining']:.0%}"])
        T(rows, [7.5, 4.8, 4.7])
        IMG(fig / "sex_gap_decomposition.png", 12.5)
    P("<b>Prohibited claims</b> (this dataset cannot support them):")
    T([["#", "Claim", "Why it is prohibited"],
       ["1", "Education is a causal determinant of income.", "Ability, family background and local labour markets are unobserved; no identification strategy."],
       ["2", "This describes the current U.S. income distribution.", "Data are from 1994; tax law, wages and labour markets have changed."],
       ["3", "A predicted <=50K means low individual value.", "Normative judgment, not a statistical conclusion; the threshold is a convention."],
       ["4", "Fairness metrics computed here are exact.", "Metrics depend on undocumented preprocessing; only intervals are defensible (Section 6)."],
       ["5", "The data represent a defined real population without qualification.", "Filtering and design are incompletely documented; use weights and state the filter."],
       ["6", "Group differences show discrimination (or its absence).", "Descriptive gaps cannot separate discrimination from mediating structure."]],
      [0.8, 6.4, 9.8])

    # ---- 6
    H1("6. Provenance-conditioned estimand (novel element)")
    P("<b>Idea.</b> Benchmarks are usually treated as fixed objects. Here the file is treated as the output of an unknown processing state pi. The "
      "parameter of interest becomes theta(pi), and because pi is not identified from the data, the defensible object is the <b>set</b> "
      "Theta = {theta(pi) : pi in Pi} and its range [theta_min, theta_max], a partially identified parameter in the sense of Manski (2003). "
      "Enumerating Pi as a grid of processing choices follows the multiverse-analysis logic of Steegen et al. (2016).")
    T([["Dimension", "Level A", "Level B", "Why it is open"],
       ["scope", "train + test", "train only", "Which release represents the source"],
       ["missing", "keep rows", "drop rows with '?'", "Mechanism behind '?' undocumented"],
       ["dups", "keep", "drop exact duplicates", "Unknown if duplicates are real people"],
       ["topcode", "keep capital-gain = 99999", "drop them", "99999 appears top-coded"],
       ["weight", "unweighted", "fnlwgt-weighted", "Survey design implies weights for population claims"]], [2.4, 4.2, 4.2, 6.2])
    P("The 2^5 = 32 states are a finite, documented subset of what could have happened, so the interval is an <b>inner bound</b> of the true "
      "identified set. <b>Provenance-to-Sampling Ratio:</b> PSR = (theta_max - theta_min) / width of the 95% bootstrap CI at the baseline state; "
      "PSR > 1 means provenance uncertainty exceeds sampling noise.")
    if R:
        rows = [["Metric", "Baseline", "Provenance range", "Bootstrap 95% CI", "PSR"]]
        for r_ in R["psr"]:
            rows.append([r_["metric"], f"{r_['baseline']:.3f}", f"[{r_['prov_min']:.3f}, {r_['prov_max']:.3f}]",
                         f"[{r_['boot_lo']:.3f}, {r_['boot_hi']:.3f}]", f"{r_['PSR']:.1f}"])
        T(rows, [5.0, 2.2, 4.0, 4.0, 1.8])
        P("*Adjusted for age, hours-per-week and education-num (logistic AME).", small=True)
        IMG(fig / "provenance_multiverse.png", 17.0)
        P(f"Bootstrap replicates: {R.get('n_boot', 'n/a')}. Which choice matters most is in outputs/tables/provenance_attribution.csv.", small=True)
    P("<b>Limitations.</b> Pi is not exhaustive; the bootstrap is computed at one baseline state; adjusted gaps are descriptive; the novelty is the "
      "combination (partial identification + multiverse + PSR) applied to benchmark fairness metrics, so a literature check for closest prior work "
      "is part of A2.")

    # ---- 7-8
    H1("7. Summary for platform submission")
    words = len(BR.SUMMARY.split())
    P(BR.SUMMARY)
    P(f"({words} words) Repository: {BR.REPO_URL}", small=True)
    H1("8. Connection to the next assignments")
    T([["Assignment", "Contribution from A1"],
       ["A2 Inference", "Bootstrap and interval estimation for theta(pi); quantify provenance width versus sampling width; extend Pi with the IPUMS reconstruction."],
       ["A3 Regression", "Logistic baseline with intervals across pi; residuals by provenance stratum; choose missing/duplicate handling using the A1 sensitivity results."],
       ["A4 Model comparison", "Compare models on provenance-conditioned metrics; calibration and error rates by demographic slice."],
       ["A5 Time series", "Adult is cross-sectional; plan an extension with repeated CPS/ACS years (folktables) to study temporal stability."],
       ["A6 Causal", "DAG with provenance nodes (selection node for the filter); sensitivity analysis for unobserved selection."]], [3.6, 13.4])
    H1("References")
    for ref in BR.REFERENCES:
        P(ref, small=True)

    doc.add_page_break()
    H1("Appendix A. Data dictionary")
    T([["Column", "Type", "Description", "Missing encoding", "Value range"]] + [list(x) for x in BR.DATA_DICT], [2.6, 1.9, 5.7, 3.0, 3.8])
    H1("Appendix B. Source, license and AI-use documentation")
    P("Source: https://archive.ics.uci.edu/dataset/2/adult. License: CC BY 4.0 as listed on the UCI page (re-check when you download). The AI-use and "
      "independent-verification log is in docs/ai_use_log.md; the data card is in docs/data_card.md and outputs/data_card.json.")

    doc.core_properties.title = "DS-A1 Data Provenance and Measurement Audit"
    doc.core_properties.author = BR.STUDENT
    out = report_dir / "DS-A1_report.docx"
    doc.save(out)
    print("Built", out)
    return out


def main(out_dir="outputs", report_dir="report"):
    return build(out_dir, report_dir)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    main(root / "outputs", root / "report")
