#!/usr/bin/env python3
"""Convert the Persian Markdown sample report to an RTL DOCX.
Run with the jobtools venv python (has python-docx):
  ~/workspace/venvs/jobtools/bin/python scripts/build_docx.py \
      samples/sample-report-fa.md samples/sample-report-fa.docx
"""
import re, sys
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Pt

FONT = "Tahoma"


def set_rtl(par, align_right=True):
    pPr = par._p.get_or_add_pPr()
    bidi = OxmlElement("w:bidi")
    bidi.set(qn("w:val"), "1")
    pPr.append(bidi)
    if align_right:
        par.alignment = WD_ALIGN_PARAGRAPH.RIGHT


def add_run(par, text, bold=False, size=11):
    # split **bold** segments
    parts = re.split(r"(\*\*.+?\*\*)", text)
    for part in parts:
        if not part:
            continue
        b = bold or (part.startswith("**") and part.endswith("**"))
        clean = part.strip("*") if b and part.startswith("**") else part
        run = par.add_run(clean)
        run.bold = b
        run.font.size = Pt(size)
        run.font.name = FONT
        rPr = run._element.get_or_add_rPr()
        rFonts = rPr.get_or_add_rFonts()
        rFonts.set(qn("w:cs"), FONT)
        rFonts.set(qn("w:eastAsia"), FONT)


def main(src, dst):
    lines = open(src, encoding="utf-8").read().splitlines()
    doc = Document()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if line.startswith("|") and i + 1 < len(lines) and \
                re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not re.match(r"^[\s:|-]+$", "|".join(cells)):
                    rows.append(cells)
                i += 1
            table = doc.add_table(rows=len(rows), cols=len(rows[0]))
            table.style = "Table Grid"
            for r, row in enumerate(rows):
                for c, cell_text in enumerate(row):
                    cell = table.cell(r, c)
                    cell.text = ""
                    par = cell.paragraphs[0]
                    set_rtl(par)
                    add_run(par, cell_text, bold=(r == 0), size=10)
            continue
        if line.startswith("# "):
            par = doc.add_heading(level=0)
            set_rtl(par)
            add_run(par, line[2:], bold=True, size=18)
        elif line.startswith("## "):
            par = doc.add_heading(level=1)
            set_rtl(par)
            add_run(par, line[3:], bold=True, size=15)
        elif line.startswith("### "):
            par = doc.add_heading(level=2)
            set_rtl(par)
            add_run(par, line[4:], bold=True, size=13)
        elif line.startswith("- "):
            par = doc.add_paragraph(style="List Bullet")
            set_rtl(par)
            add_run(par, line[2:])
        elif line.startswith("> "):
            par = doc.add_paragraph()
            set_rtl(par)
            add_run(par, line[2:])
        elif line.strip():
            par = doc.add_paragraph()
            set_rtl(par)
            add_run(par, line)
        i += 1
    doc.save(dst)
    print("wrote", dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
