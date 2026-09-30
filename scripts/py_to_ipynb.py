"""Converts notebooks/audit_source.py (percent format) into notebooks/DS-A1_provenance_audit.ipynb."""
import re, sys
from pathlib import Path
import nbformat as nbf

root = Path(__file__).resolve().parent.parent
src = (root / "notebooks" / "audit_source.py").read_text()
blocks = re.split(r"^# %%", src, flags=re.M)[1:]
nb = nbf.v4.new_notebook()
for b in blocks:
    first, _, rest = b.partition("\n")
    if first.strip().startswith("[markdown]"):
        text = "\n".join(l[2:] if l.startswith("# ") else l.lstrip("#") for l in rest.rstrip().split("\n"))
        nb.cells.append(nbf.v4.new_markdown_cell(text))
    else:
        nb.cells.append(nbf.v4.new_code_cell(rest.strip("\n")))
nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
out = root / "notebooks" / "DS-A1_provenance_audit.ipynb"
nbf.write(nb, out)
print("Wrote", out, "with", len(nb.cells), "cells")
