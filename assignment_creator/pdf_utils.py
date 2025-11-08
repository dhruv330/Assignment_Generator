
import logging
logging.basicConfig(level=logging.INFO)
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
import os

def ensure_dir(path):
    os.makedirs(path, exist_ok=True)

def render_assignment_pdf(student, questions, rubric, meta, output_path, logo_path=None):

    ensure_dir(os.path.dirname(output_path) or '.')
    doc = SimpleDocTemplate(output_path, pagesize=A4, leftMargin=36, rightMargin=36, topMargin=48, bottomMargin=36)
    styles = getSampleStyleSheet()
    H1 = ParagraphStyle('H1', parent=styles['Heading1'], alignment=TA_CENTER, spaceAfter=6)
    H2 = ParagraphStyle('H2', parent=styles['Heading2'], spaceAfter=6)
    SMALL = ParagraphStyle('SMALL', parent=styles['Normal'], fontSize=9, textColor=colors.grey, alignment=TA_RIGHT)
    BODY = styles['Normal']
    story = []

    def header(canv, _doc):
        canv.saveState()
        if logo_path and os.path.exists(logo_path):
            try:
                canv.drawImage(logo_path, 36, A4[1] - 72, width=64, height=64, preserveAspectRatio=True, mask='auto')
            except Exception:
                pass
        canv.setFont('Helvetica', 9)
        canv.drawRightString(A4[0] - 36, A4[1] - 24, f"Date: {meta.get('date', '')}")
        canv.restoreState()
    doc.build(_build_story(meta, student, questions, rubric, H1, H2, BODY, SMALL), onFirstPage=header, onLaterPages=header)

def _build_story(meta, student, questions, rubric, H1, H2, BODY, SMALL):
    from reportlab.platypus import Spacer, Paragraph, Table, TableStyle
    from reportlab.lib import colors
    story = []
    story.append(Paragraph(meta.get('title', 'Assignment'), H1))
    info_table = [['Name:', student.get('name', ''), 'Roll:', str(student.get('roll', ''))], ['Class:', f"{student.get('class', '')}-{student.get('section', '')}", '', '']]
    t = Table(info_table, colWidths=[40, 200, 40, 120])
    t.setStyle(TableStyle([('BOX', (0, 0), (-1, -1), 0.25, colors.black), ('GRID', (0, 0), (-1, -1), 0.25, colors.grey), ('BACKGROUND', (0, 0), (-1, 0), colors.whitesmoke), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')]))
    story.append(t)
    story.append(Spacer(1, 12))
    instr = meta.get('instructions', '').strip()
    if instr:
        story.append(Paragraph('<b>Instructions</b>', H2))
        for line in instr.splitlines():
            story.append(Paragraph(line, BODY))
        story.append(Spacer(1, 6))
    story.append(Paragraph('<b>Questions</b>', H2))
    if not questions:
        story.append(Paragraph('— No questions selected —', BODY))
    else:
        for index, question in enumerate(questions, 1):
            txt = question.get('text', '')
            diff = question.get('difficulty', '')
            story.append(Paragraph(f'{index}. {txt} <font size=8 color=grey>[{diff}]</font>', BODY))
            story.append(Spacer(1, 4))
    if rubric:
        story.append(Spacer(1, 12))
        story.append(Paragraph('<b>Grading Rubric</b>', H2))
        data = [['Criterion', 'Points']]
        total = 0
        for record in rubric:
            data.append([record['criterion'], f"{record['points']}"])
            total += float(record['points'])
        data.append(['<b>Total</b>', f'<b>{total}</b>'])
        tbl = Table(data, colWidths=[360, 80])
        tbl.setStyle(TableStyle([('BOX', (0, 0), (-1, -1), 0.5, colors.black), ('GRID', (0, 0), (-1, -1), 0.25, colors.grey), ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey), ('ALIGN', (1, 1), (1, -1), 'CENTER'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')]))
        story.append(tbl)
    footer = meta.get('footer', '').strip()
    if footer:
        story.append(Spacer(1, 12))
        story.append(Paragraph(footer, SMALL))
    return story
