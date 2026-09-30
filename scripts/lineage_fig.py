"""Draws the provenance lineage diagram (Section 3 of the A1 report)."""
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

STAGES = [
    ("1994 CPS ASEC (U.S. Census Bureau)",
     "Multistage household survey; final weights (fnlwgt) controlled to population estimates",
     "known"),
    ("Raw CPS microdata",
     "Donor-reported filter: AAGE>16, AGI>100, AFNLWGT>1, HRSWK>0",
     "partial"),
    ("Extraction by Kohavi & Becker (Silicon Graphics)",
     "UNDOCUMENTED: which CPS variables, recoding rules, $50K binarisation",
     "unknown"),
    ("UCI release, 1996: adult.data + adult.test",
     "48,842 rows, 14 features + label, fixed train/test split, '?' = missing",
     "known"),
    ("This project: download > SHA-256 freeze > audit",
     "Unknown steps become a provenance state pi; results reported as intervals",
     "ours"),
]
COLORS = {"known": "#DCEBFA", "partial": "#FFF1CC", "unknown": "#F8D7DA", "ours": "#D8F0DC"}


def draw_lineage(path, dpi=160):
    fig, ax = plt.subplots(figsize=(8.2, 6.6))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis("off")
    h, gap, top = 1.45, 0.55, 9.8
    for i, (title, sub, kind) in enumerate(STAGES):
        y = top - i * (h + gap) - h
        ax.add_patch(FancyBboxPatch((0.6, y), 8.8, h, boxstyle="round,pad=0.02,rounding_size=0.15",
                                    fc=COLORS[kind], ec="#555555", lw=1.1))
        ax.text(5, y + h * 0.66, title, ha="center", va="center", fontsize=10.5, fontweight="bold")
        ax.text(5, y + h * 0.28, sub, ha="center", va="center", fontsize=8.6)
        if i < len(STAGES) - 1:
            ax.annotate("", xy=(5, y - gap + 0.05), xytext=(5, y - 0.02),
                        arrowprops=dict(arrowstyle="-|>", color="#333333", lw=1.3))
    ax.text(5, 0.05, "Blue = documented   Yellow = partly documented   Red = undocumented   Green = this project",
            ha="center", fontsize=8, color="#444444")
    fig.tight_layout()
    fig.savefig(path, dpi=dpi)
    plt.close(fig)


if __name__ == "__main__":
    import sys
    draw_lineage(sys.argv[1] if len(sys.argv) > 1 else "provenance_lineage.png")
