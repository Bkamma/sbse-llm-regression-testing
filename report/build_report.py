"""Render the final report from its Markdown source."""
from pathlib import Path
import html
import re
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Image, KeepTogether

root = Path(__file__).resolve().parent
text = (root / 'report_final.md').read_text(encoding='utf-8')
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='PaperTitle', parent=styles['Title'], fontName='Helvetica-Bold', fontSize=16, leading=19, alignment=TA_CENTER, spaceAfter=10))
styles.add(ParagraphStyle(name='PaperBody', parent=styles['BodyText'], fontName='Helvetica', fontSize=10, leading=14, spaceAfter=7))
styles.add(ParagraphStyle(name='PaperBullet', parent=styles['PaperBody'], leftIndent=14, firstLineIndent=-10, spaceAfter=4))
styles.add(ParagraphStyle(name='PaperHeading', parent=styles['Heading2'], fontName='Helvetica-Bold', fontSize=12, leading=15, spaceBefore=8, spaceAfter=8, keepWithNext=True))
styles.add(ParagraphStyle(name='PaperSubheading', parent=styles['Heading3'], fontName='Helvetica-Bold', fontSize=10.5, leading=13, spaceBefore=6, spaceAfter=5, keepWithNext=True))
styles.add(ParagraphStyle(name='PaperReference', parent=styles['PaperBody'], fontSize=9, leading=13))

def safe(text):
    text = html.escape(text)
    return re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)

def footer(canvas, doc):
    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(colors.grey)
    canvas.drawString(0.8 * inch, 0.48 * inch, 'VP8 configuration regression testing')
    canvas.drawRightString(7.7 * inch, 0.48 * inch, str(doc.page))

doc = SimpleDocTemplate(str(root / 'VP8_Final_Report.pdf'), pagesize=(8.5 * inch, 11 * inch), leftMargin=.8*inch, rightMargin=.8*inch, topMargin=.7*inch, bottomMargin=.75*inch)
story=[]
for block in text.split('\n\n'):
    block=block.strip()
    if not block:
        continue
    if block.startswith('!['):
        match = re.fullmatch(r'!\[(.*?)\]\((.*?)\)', block)
        if not match:
            raise ValueError('Invalid image directive: ' + block)
        image = Image(str((root / match.group(2)).resolve()), width=5.6 * inch, height=3.15 * inch)
        story.append(KeepTogether([image, Paragraph(safe(match.group(1)), styles['PaperReference'])]))
    elif block.startswith('# '):
        story.append(Paragraph(safe(block[2:]),styles['PaperTitle']))
    elif block.startswith('### '):
        story.append(Paragraph(safe(block[4:]),styles['PaperSubheading']))
    elif block.startswith('## '):
        heading=block[3:]
        story.append(Paragraph(safe(heading),styles['PaperHeading']))
    else:
        lines=block.split('\n')
        if lines and all(line.startswith('- ') for line in lines):
            for line in lines: story.append(Paragraph('- '+safe(line[2:]),styles['PaperBullet']))
            continue
        style=styles['PaperReference'] if block.startswith('[') else styles['PaperBody']
        paragraph = Paragraph(safe(block.replace('\n',' ')), style)
        story.append(KeepTogether([paragraph]) if block.startswith(('[', 'A preference-setting demonstration')) else paragraph)
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(root / 'VP8_Final_Report.pdf')


