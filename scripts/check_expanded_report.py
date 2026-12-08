"""Check the exported contribution and render every page for visual review."""
import hashlib
import json
from pathlib import Path
import re
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
qa = ROOT/'results/expanded_report_contribution_2026-12-07'
pdf = ROOT/'output/pdf/AAI590_Gaurav_Expanded_Report_Contribution.pdf'
doc = pymupdf.open(pdf)
pages = []
for i, page in enumerate(doc):
    page.get_pixmap(matrix=pymupdf.Matrix(1.25, 1.25)).save(str(qa/f'page-{i+1}.png'))
    pages.append({'page': i+1, 'words': len(page.get_text().split())})
text = '\n'.join(p.get_text() for p in doc)
normalized = re.sub(r'\s+', ' ', text)
for heading in ('1 Introduction','2 Data Summary','3 Literature Review','4 Methodology','5 Results','6 Conclusion','References'):
    assert heading in normalized, heading
assert "Gaurav's Contribution Extract" in normalized
assert all(name in normalized for name in ('Gaurav SS','Marco Gonzalez Ortiz','Nitendra Tiwari'))
assert all(value in normalized for value in ('43,704','4,406','ABSTAIN'))
assert '0.571900' not in text
assert not any(value in text for value in ('C:\\Users', 'results/', 'Insert Your', 'DELETE THIS'))
links = [link['uri'] for p in doc for link in p.get_links() if 'uri' in link]
record = json.loads((qa/'docx_validation.json').read_text(encoding='utf-8'))
assert all(url in links for url in record['reference_links'])
record.update({'pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),
               'pdf_pages':len(doc),'page_word_counts':pages,
               'pdf_text_and_hyperlink_checks':'passed',
               'visual_review':'pending manual inspection of final page PNGs'})
(qa/'docx_validation.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
print(json.dumps({'pages':len(doc),'page_words':pages,'checks':'passed'},indent=2))
