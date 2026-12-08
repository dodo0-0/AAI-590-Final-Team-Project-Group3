"""Build the submission draft from existing evidence; never train or score.

Run from project root with the optional PDF libraries available on PYTHONPATH.
Layout follows the retained capstone template: Letter, 0.75-inch side margins,
two 240-point text columns and a 24-point gutter, with title/member front matter.
"""
from pathlib import Path
import hashlib
import json
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle,
)
from reportlab.graphics.shapes import Drawing, Line, Circle, String
from pypdf import PdfReader
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'docs/results_and_conclusion_draft.md'
RUN = ROOT / 'results/assignment_5_1_gru_smoke_2026-11-24'
PDF = ROOT / 'output/pdf/AAI590_Results_and_Conclusion_Draft_References_Updated.pdf'
QA = ROOT / 'results/results_conclusion_draft_2026-12-03'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    # Verify the actual run, without fitting, scoring or editing its artifacts.
    evidence = json.loads((RUN / 'training_evidence.json').read_text())
    records = [json.loads(s) for s in (RUN / 'training_log.jsonl').read_text().splitlines()]
    assert records == evidence['history'] and len(records) == 1
    assert digest(ROOT / evidence['checkpoint']) == evidence['checkpoint_sha256']
    assert digest(ROOT / 'src/reliability/assignment51_gru.py') == evidence['code_sha256']
    assert evidence['checkpoint_reload_verified']
    assert evidence['initial_parameter_sha256'] != evidence['trained_parameter_sha256']
    for filename, value in evidence['audit']['parent_sha256'].items():
        assert digest(ROOT / 'results' / filename) == value
    for item in evidence['audit']['source_snapshot']:
        assert digest(ROOT / 'data/radio' / item['path']) == item['sha256']

    protected = {str(p.relative_to(ROOT)): digest(p)
                 for folder in ['src', 'notebooks'] for p in (ROOT / folder).rglob('*')
                 if p.is_file() and p.suffix in {'.py', '.ipynb'}}
    text = SOURCE.read_text(encoding='utf-8')
    assert str(records[0]['training_loss']) in text
    assert '2,669' in text and '26,455' in text and '42' in text
    assert 'neither supported nor disproved' in text
    front = json.loads((ROOT / 'docs/assignment_4_1_front_matter.json').read_text())

    # Embed the same Times family used by the earlier template-based draft.
    fonts = Path('C:/Windows/Fonts')
    for name, filename in [('ReportTimes', 'times.ttf'), ('ReportTimes-Bold', 'timesbd.ttf'),
                           ('ReportTimes-Italic', 'timesi.ttf'), ('ReportTimes-BoldItalic', 'timesbi.ttf')]:
        pdfmetrics.registerFont(TTFont(name, str(fonts / filename)))
    pdfmetrics.registerFontFamily('ReportTimes', normal='ReportTimes', bold='ReportTimes-Bold',
                                  italic='ReportTimes-Italic', boldItalic='ReportTimes-BoldItalic')
    body = ParagraphStyle('Body', fontName='ReportTimes', fontSize=12, leading=13.2,
                          spaceAfter=7, alignment=TA_JUSTIFY, splitLongWords=True)
    heading = ParagraphStyle('Section', parent=body, fontName='ReportTimes-Bold',
                             fontSize=13, leading=15, spaceBefore=9, spaceAfter=7,
                             keepWithNext=True, alignment=0)
    sub = ParagraphStyle('Subsection', parent=heading, fontSize=12, leading=13.2,
                         spaceBefore=7, spaceAfter=5)
    caption = ParagraphStyle('Caption', parent=body, fontSize=10, leading=11.5,
                             alignment=0, spaceAfter=9)
    tiny = ParagraphStyle('Evidence', parent=body, fontSize=10, leading=11.4,
                          alignment=0, spaceAfter=5)
    reference = ParagraphStyle('Reference', parent=tiny, leftIndent=18, firstLineIndent=-18)
    title = ParagraphStyle('Title', parent=body, fontName='ReportTimes-Bold',
                           fontSize=17, leading=19, alignment=TA_CENTER)
    centered = ParagraphStyle('Centered', parent=body, alignment=TA_CENTER,
                              fontSize=11, leading=13)

    PDF.parent.mkdir(parents=True, exist_ok=True)
    QA.mkdir(parents=True, exist_ok=True)
    doc = BaseDocTemplate(str(PDF), pagesize=(612, 792), leftMargin=54,
                          rightMargin=54, topMargin=75, bottomMargin=80,
                          title=front['title'] + ' Results and Conclusion Draft',
                          author=', '.join(front['authors']))

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont('ReportTimes', 9)
        canvas.drawCentredString(306, 47, str(document.page))
        canvas.restoreState()

    def first_page(canvas, document):
        footer(canvas, document)
        y = 717
        for content, style, gap in [(front['title'], title, 5),
                                    (front['subtitle'], centered, 11)]:
            paragraph = Paragraph(escape(content), style)
            _, height = paragraph.wrap(504, 100)
            paragraph.drawOn(canvas, 54, y-height)
            y -= height + gap
        for i, name in enumerate(front['authors']):
            paragraph = Paragraph(escape(name), centered)
            paragraph.wrap(168, 30)
            paragraph.drawOn(canvas, 54+i*168, y-15)
        paragraph = Paragraph('Results and Conclusion Draft | December 3, 2026', centered)
        paragraph.wrap(504, 30)
        paragraph.drawOn(canvas, 54, y-41)

    def frames(top):
        return [Frame(x, 80, 240, top-80, leftPadding=0, rightPadding=0,
                      topPadding=0, bottomPadding=0, id=str(x)) for x in (54, 318)]

    doc.addPageTemplates([
        PageTemplate(id='First', frames=frames(590), onPage=first_page, autoNextPageTemplate='Body'),
        PageTemplate(id='Body', frames=frames(717), onPage=footer),
    ])

    def loss_figure():
        d = Drawing(240, 132)
        x0, x1, y0, y1 = 35, 227, 28, 112
        d.add(Line(x0, y0, x1, y0, strokeColor=colors.black, strokeWidth=.6))
        d.add(Line(x0, y0, x0, y1, strokeColor=colors.black, strokeWidth=.6))
        for value in (0, .5, 1):
            y = y0 + value*(y1-y0)
            d.add(Line(x0-3, y, x0, y, strokeWidth=.6))
            d.add(String(x0-7, y-3, str(value), fontName='ReportTimes', fontSize=9, textAnchor='end'))
        x, loss = 131, records[0]['training_loss']
        d.add(Circle(x, y0+loss*(y1-y0), 3, fillColor=colors.black))
        d.add(String(x+8, y0+loss*(y1-y0)+3, f'{loss:.6f}', fontName='ReportTimes', fontSize=10))
        d.add(String(x, y0-13, '1', fontName='ReportTimes', fontSize=10, textAnchor='middle'))
        d.add(String(x, 1, 'Training epoch', fontName='ReportTimes', fontSize=10, textAnchor='middle'))
        d.add(String(35, 121, 'Mean minibatch training BCE', fontName='ReportTimes', fontSize=10))
        return d

    blocks = text.strip().split('\n\n')
    story, in_evidence = [], False
    def inline(content):
        formatted = escape(content)
        formatted = re.sub(r'\*([^*]+)\*', r'<i>\1</i>', formatted)
        def link(match):
            url = match.group(1)
            display = url.replace('/AAI-590', '/<br/>AAI-590').replace('/tree/', '/<br/>tree/')
            return '<br/><link href="'+url+'" color="black">'+display+'</link>'
        formatted = re.sub(r'(https://\S+)', link, formatted)
        return formatted
    for block in blocks[4:]:  # Front matter is drawn above the first two columns.
        if block.startswith('## '):
            label = block[3:]
            in_evidence = label == 'References'
            story.append(Paragraph(escape(label), heading))
        elif block.startswith('### '):
            story.append(Paragraph(escape(block[4:]), sub))
        elif block.startswith('|'):
            rows = [line.split('|')[1:-1] for line in block.splitlines()]
            rows = [row for row in rows if not all(re.fullmatch(r'\s*:?-+:?\s*', v) for v in row)]
            cells = [[Paragraph(escape(v.strip()), tiny) for v in row] for row in rows]
            table = Table(cells, colWidths=[124,116], hAlign='LEFT', repeatRows=1)
            table.setStyle(TableStyle([
                ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eeeeee')),
                ('VALIGN',(0,0),(-1,-1),'TOP'),
                ('LEFTPADDING',(0,0),(-1,-1),4), ('RIGHTPADDING',(0,0),(-1,-1),4),
                ('TOPPADDING',(0,0),(-1,-1),4), ('BOTTOMPADDING',(0,0),(-1,-1),4),
                ('LINEBELOW',(0,0),(-1,0),.5,colors.black),
                ('LINEBELOW',(0,-1),(-1,-1),.5,colors.black),
            ]))
            story.extend([table, Spacer(1,8)])
        elif block.startswith('- '):
            for line in block.splitlines():
                story.append(Paragraph(escape(line[2:]), body, bulletText='-'))
        else:
            story.append(Paragraph(inline(block.replace('\n',' ')), reference if in_evidence else body))
            if block.startswith('Only one epoch-level'):
                story.extend([loss_figure(), Paragraph(
                    'Figure 1. The single recorded epoch-level loss. No validation series or learning trend is available.', caption)])
    doc.build(story)

    reader = PdfReader(PDF)
    extracted = '\n'.join(page.extract_text() for page in reader.pages)
    extracted = ' '.join(extracted.split())
    for phrase in [front['title'], *front['authors'], '0.571900883934479',
                   '5 Results', '6 Conclusion', 'neither supported nor disproved',
                   'References', 'dodo0-0', 'Revision 0c8c9d3']:
        assert phrase in extracted, phrase
    assert 'Evidence record' not in extracted and not re.search(r'\[E[1-4]', extracted)
    assert 'results/' not in extracted and 'docs/' not in extracted
    expected_url = 'https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3/tree/0c8c9d39bf653e12856337a44d297dd2b35c6f68'
    links = [ref.get_object().get('/A', {}).get('/URI') for page in reader.pages
             for ref in page.get('/Annots', [])]
    assert expected_url in links
    rendered = pymupdf.open(PDF)
    for index, page in enumerate(rendered):
        page.get_pixmap(matrix=pymupdf.Matrix(1.5,1.5)).save(QA / f'page-{index+1}.png')
        for block in page.get_text('dict')['blocks']:
            for line in block.get('lines', []):
                for span in line.get('spans', []):
                    x0,y0,x1,y1 = span['bbox']
                    assert 0 <= x0 < x1 <= 612.5 and 0 <= y0 < y1 <= 792.5, span
    for name, value in protected.items():
        assert digest(ROOT / name) == value
    validation = {
        'draft_date':'2026-12-03', 'pdf':str(PDF.relative_to(ROOT)),
        'pages':len(reader.pages), 'pdf_sha256':digest(PDF),
        'manuscript_sha256':digest(SOURCE), 'training_evidence_sha256':digest(RUN/'training_evidence.json'),
        'raw_input_hashes_verified':len(evidence['audit']['source_snapshot']),
        'parent_hashes_verified':3, 'checkpoint_and_source_hashes_match_recorded_run':True,
        'protected_code_notebooks_unchanged':len(protected), 'new_training_or_scoring_executed':False,
        'text_and_page_bounds_checks':'passed', 'visual_review':'pending',
        'github_reference_url':expected_url, 'clickable_reference_verified':True,
        'local_evidence_markers_and_paths_absent_from_submission':True,
        'runtime':{'reportlab':__import__('reportlab').Version, 'pypdf':__import__('pypdf').__version__,
                   'pymupdf':pymupdf.__version__},
    }
    (QA/'validation.json').write_text(json.dumps(validation,indent=2),encoding='utf-8')
    print(json.dumps(validation,indent=2))


if __name__ == '__main__':
    build()
