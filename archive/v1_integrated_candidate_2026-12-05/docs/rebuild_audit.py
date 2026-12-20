from docx import Document
from docx.shared import Inches, Pt
from pathlib import Path

source = Path("/work/FINAL_SUBMISSION_AUDIT.md")
target = Path("/work/FINAL_SUBMISSION_AUDIT.docx")

doc = Document()
section = doc.sections[0]
section.top_margin = Inches(0.75)
section.bottom_margin = Inches(0.75)

styles = doc.styles
styles["Normal"].font.name = "Arial"
styles["Normal"].font.size = Pt(10)

for line in source.read_text(encoding="utf-8-sig").splitlines():
    s = line.strip()
    if not s:
        continue
    if s.startswith("# "):
        doc.add_heading(s[2:], level=0)
    elif s.startswith("## "):
        doc.add_heading(s[3:], level=1)
    elif s.startswith("### "):
        doc.add_heading(s[4:], level=2)
    elif s.startswith("- "):
        doc.add_paragraph(s[2:], style="List Bullet")
    elif len(s) > 2 and s[0].isdigit() and s[1:3] == ". ":
        doc.add_paragraph(s[3:], style="List Number")
    else:
        doc.add_paragraph(s.replace("**", "").replace("`", ""))

doc.save(target)
print("UPDATED:", target.name)
print("PARAGRAPHS:", len(doc.paragraphs))
