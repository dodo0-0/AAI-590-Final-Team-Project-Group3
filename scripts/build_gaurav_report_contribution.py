"""Patch a retained DOCX template into Gaurav's section extract.

Uses standard-library OOXML editing to preserve every unrelated package part.
Does not train, score, change protocol definitions or modify the template.
Render the output in Word using render_report_word.ps1 before delivery.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
from xml.dom import minidom
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / 'AAI590 Capstone Project Template (1).docx'
SOURCE = ROOT / 'docs/gaurav_final_report_contribution.md'
OUT = ROOT / 'output/doc/AAI590_Gaurav_Report_Contribution.docx'
QA = ROOT / 'results/final_report_contribution_2026-12-04'
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def direct(node, name):
    return [n for n in node.childNodes if n.nodeType == n.ELEMENT_NODE and n.tagName == name]


def plain(node):
    return ''.join(t.firstChild.data if t.firstChild else '' for t in node.getElementsByTagName('w:t'))


def build():
    global SOURCE, OUT, QA
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--output', type=Path, default=OUT)
    parser.add_argument('--qa', type=Path, default=QA)
    parser.add_argument('--record-date', default='2026-12-04')
    args = parser.parse_args()
    SOURCE, OUT, QA = args.source.resolve(), args.output.resolve(), args.qa.resolve()
    assert (QA/'artifact.md').is_file(), 'Distill the retained template before building'
    template_hash = sha(TEMPLATE.read_bytes())
    manuscript = SOURCE.read_text(encoding='utf-8')
    blocks = manuscript.strip().split('\n\n')
    with ZipFile(TEMPLATE) as z:
        original = {n:z.read(n) for n in z.namelist()}
        infos = z.infolist()
    doc = minidom.parseString(original['word/document.xml'])
    body = doc.getElementsByTagName('w:body')[0]
    parts = [n for n in body.childNodes if n.nodeType == n.ELEMENT_NODE]
    patterns = {k:parts[i].cloneNode(True) for k,i in {
        'title':0,'subtitle':1,'author':4,'normal':26,'main':45,'sub':66,'reference':112,
    }.items()}
    rel = minidom.parseString(original['word/_rels/document.xml.rels'])
    rels = rel.documentElement
    links = []

    def element(name):
        return doc.createElement(name)

    def text_run(prototype, text, italic=False):
        run = element('w:r')
        source_runs = prototype.getElementsByTagName('w:r')
        if source_runs:
            rpr = direct(source_runs[0], 'w:rPr')
            if rpr: run.appendChild(rpr[0].cloneNode(True))
        if italic:
            rpr = direct(run,'w:rPr')
            if not rpr:
                rpr = [element('w:rPr')]; run.appendChild(rpr[0])
            if not direct(rpr[0],'w:i'): rpr[0].appendChild(element('w:i'))
        t = element('w:t');t.setAttribute('xml:space','preserve')
        t.appendChild(doc.createTextNode(text));run.appendChild(t)
        return run

    def paragraph(role, text):
        prototype = patterns[role]
        p = prototype.cloneNode(True)
        # Preserve paragraph and character formatting; replace only content.
        for child in list(p.childNodes):
            if child.nodeType != child.ELEMENT_NODE or child.tagName != 'w:pPr':
                p.removeChild(child)
        if role == 'sub':
            ppr = direct(p,'w:pPr')[0]
            if not direct(ppr,'w:keepNext'): ppr.appendChild(element('w:keepNext'))
        for value in re.split(r'(https://\S+|\*[^*]+\*)', text):
            if not value: continue
            if value.startswith('https://'):
                rid = 'rIdGauravReference' + str(len(links)+1)
                relation = rel.createElement('Relationship')
                relation.setAttribute('Id',rid)
                relation.setAttribute('Type',R+'/hyperlink')
                relation.setAttribute('Target',value)
                relation.setAttribute('TargetMode','External')
                rels.appendChild(relation)
                link = element('w:hyperlink');link.setAttribute('r:id',rid)
                # Break opportunities at path separators retain a readable URL.
                display = value.replace('/AAI-590','/\u200bAAI-590').replace('/tree/','/\u200btree/')
                link.appendChild(text_run(prototype,display));p.appendChild(link)
                links.append(value)
            elif value.startswith('*') and value.endswith('*'):
                p.appendChild(text_run(prototype,value[1:-1],italic=True))
            else:
                p.appendChild(text_run(prototype,value))
        return p

    # Retain all three original section geometries and their header/footer links.
    first_section_end = parts[3].cloneNode(True)
    author_section = parts[15].getElementsByTagName('w:sectPr')[0].cloneNode(True)
    final_section = parts[-1].cloneNode(True)
    for child in list(body.childNodes): body.removeChild(child)
    body.appendChild(paragraph('title',blocks[0][2:]))
    body.appendChild(paragraph('subtitle',blocks[1]))
    body.appendChild(parts[2].cloneNode(True))
    body.appendChild(first_section_end)
    authors = blocks[2].split(' | ')
    for index,name in enumerate(authors):
        p = paragraph('author',name)
        if index == len(authors)-1:
            direct(p,'w:pPr')[0].appendChild(author_section)
        body.appendChild(p)
    references = False
    for block in blocks[3:]:
        if block.startswith('## '):
            text = block[3:];references = text == 'References'
            body.appendChild(paragraph('main',text))
        elif block.startswith('### '):
            body.appendChild(paragraph('sub',block[4:]))
        else:
            body.appendChild(paragraph('reference' if references else 'normal', block.replace('\n',' ')))
    body.appendChild(final_section)

    core = minidom.parseString(original['docProps/core.xml'])
    for tag,value in [('dc:title',blocks[0][2:]),('dc:subject',blocks[1]),
                      ('dc:creator',', '.join(authors)),('cp:lastModifiedBy','Gaurav SS')]:
        node = core.getElementsByTagName(tag)[0]
        for child in list(node.childNodes):node.removeChild(child)
        node.appendChild(core.createTextNode(value))

    def serialize(tree):
        return b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + tree.documentElement.toxml().encode('utf-8')
    replacements = {'word/document.xml':serialize(doc),
                    'word/_rels/document.xml.rels':serialize(rel),'docProps/core.xml':serialize(core)}
    OUT.parent.mkdir(parents=True, exist_ok=True);QA.mkdir(parents=True, exist_ok=True)
    with ZipFile(OUT,'w') as z:
        for info in infos:z.writestr(info,replacements.get(info.filename,original[info.filename]))
    with ZipFile(OUT) as z:
        assert z.testzip() is None
        unchanged = [n for n in original if n not in replacements]
        assert all(z.read(n) == original[n] for n in unchanged)
        result = minidom.parseString(z.read('word/document.xml'))
    actual = plain(result)
    assert all(a in actual for a in authors)
    assert all(x in actual for x in ['43,704','4,406','24, eight and eight','average precision','ABSTAIN'])
    assert not any(x in actual for x in ['Insert Your','DELETE THIS','Student Name','[E1','0.571900'])
    assert len(result.getElementsByTagName('w:sectPr')) == 3
    for x,y in zip(doc.getElementsByTagName('w:sectPr'),minidom.parseString(original['word/document.xml']).getElementsByTagName('w:sectPr')):
        assert x.toxml() == y.toxml()
    assert sha(TEMPLATE.read_bytes()) == template_hash
    inventory = [{'part':n,'bytes':len(data),'sha256':sha(data),
                  'policy':'editable' if n in replacements else 'preserve-only'}
                 for n,data in original.items()]
    (QA/'template_package_inventory.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')
    report = {'date':args.record_date,'template_sha256':template_hash,
              'manuscript_sha256':sha(SOURCE.read_bytes()),'docx_sha256':sha(OUT.read_bytes()),
              'output_docx':str(OUT.relative_to(ROOT)), 'word_count':len(manuscript.split()),
              'preserve_only_parts_unchanged':len(unchanged),'modified_package_parts':list(replacements),
              'section_count':3,'section_geometry_and_header_footer_links':'unchanged',
              'reference_links':links,'zip_and_content_checks':'passed','visual_review':'pending'}
    (QA/'docx_validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':build()
