import os
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER

EXPORTS_DIR = os.getenv("EXPORTS_DIR", "../exports")


def _safe_filename(book):
    slug = book.title.replace(" ", "_")[:40]
    return f"book_{book.id}_{slug}"


def export_to_docx(book, chapters):
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    doc = Document()

    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title_p.add_run(book.title)
    run.font.size = Pt(28)
    run.bold = True

    if book.description:
        doc.add_paragraph()
        desc_p = doc.add_paragraph(book.description)
        desc_p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_page_break()
    doc.add_heading("Índice", 1)
    for ch in chapters:
        doc.add_paragraph(f"Capítulo {ch.number}: {ch.title}")

    doc.add_page_break()

    for ch in chapters:
        if not ch.content:
            continue
        doc.add_heading(f"Capítulo {ch.number}", 1)
        if ch.title:
            doc.add_heading(ch.title, 2)
        for line in ch.content.split("\n"):
            if line.strip():
                p = doc.add_paragraph(line.strip())
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        doc.add_page_break()

    path = os.path.join(EXPORTS_DIR, f"{_safe_filename(book)}.docx")
    doc.save(path)
    return path


def export_to_pdf(book, chapters):
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    path = os.path.join(EXPORTS_DIR, f"{_safe_filename(book)}.pdf")

    doc = SimpleDocTemplate(path, pagesize=A4, rightMargin=inch, leftMargin=inch, topMargin=inch, bottomMargin=inch)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("BookTitle", parent=styles["Title"], fontSize=28, alignment=TA_CENTER, spaceAfter=20))
    styles.add(ParagraphStyle("ChapterHead", parent=styles["Heading1"], fontSize=16, spaceAfter=8))
    styles.add(ParagraphStyle("Body", parent=styles["Normal"], fontSize=12, leading=18, spaceAfter=8, alignment=TA_JUSTIFY))

    story = []
    story.append(Paragraph(book.title, styles["BookTitle"]))
    if book.description:
        story.append(Spacer(1, 12))
        story.append(Paragraph(book.description[:400], styles["Normal"]))
    story.append(PageBreak())

    for ch in chapters:
        if not ch.content:
            continue
        story.append(Paragraph(f"Capítulo {ch.number}: {ch.title}", styles["ChapterHead"]))
        story.append(Spacer(1, 8))
        for line in ch.content.split("\n"):
            if line.strip():
                story.append(Paragraph(line.strip(), styles["Body"]))
        story.append(PageBreak())

    doc.build(story)
    return path


def export_to_txt(book, chapters):
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    path = os.path.join(EXPORTS_DIR, f"{_safe_filename(book)}.txt")

    lines = [book.title, "=" * len(book.title), ""]
    if book.description:
        lines += [book.description, ""]
    for ch in chapters:
        if not ch.content:
            continue
        lines += [f"\nCAPÍTULO {ch.number}: {ch.title}", "-" * 50, "", ch.content, ""]

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path
