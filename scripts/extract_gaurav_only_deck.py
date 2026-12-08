"""Create a contribution-only deck while preserving native slides/charts.

Removes teammate slides and their notes/package parts, repairs relationships,
and keeps the prior shared draft unchanged as a historical artifact.
"""
from pathlib import Path
from xml.dom import minidom
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json
import posixpath
import re

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'output/ppt/AAI590_Team_Draft_Gaurav_Contribution.pptx'
OUT=ROOT/'output/ppt/AAI590_Gaurav_Contribution_Only.pptx'
Q=ROOT/'results/presentation_gaurav_only_2026-12-06'
KEEP=[1,4,5,6,7,8,9,14]
MAP={old:new for new,old in enumerate(KEEP,1)}


def children(node,tag):return [x for x in node.childNodes if x.nodeType==x.ELEMENT_NODE and x.tagName==tag]


def shape_name(shape):
    nodes=shape.getElementsByTagName('p:cNvPr')
    return nodes[0].getAttribute('name') if nodes else ''


def replace_shape_text(doc,name,text):
    s=next(x for x in doc.getElementsByTagName('p:sp') if shape_name(x)==name)
    nodes=s.getElementsByTagName('a:t')
    for i,node in enumerate(nodes):
        for c in list(node.childNodes):node.removeChild(c)
        if i==0:node.appendChild(doc.createTextNode(text))


def note_body(doc):
    return next(x for x in doc.getElementsByTagName('p:sp')
                if any(p.getAttribute('type')=='body' for p in x.getElementsByTagName('p:ph')))


def replace_notes(doc,cues,sources):
    body=note_body(doc).getElementsByTagName('p:txBody')[0]
    sample=next(iter(body.getElementsByTagName('a:rPr')),None)
    for p in list(children(body,'a:p')):body.removeChild(p)
    lines=[('Notes',False,True)]+[(x,True,False) for x in cues]+[('',False,False),('',False,False),('Sources',False,True)]+[(x,True,False) for x in sources]
    for text,bullet,bold in lines:
        p=doc.createElement('a:p');pr=doc.createElement('a:pPr')
        if bullet:
            pr.setAttribute('marL','228600');pr.setAttribute('indent','-114300')
            b=doc.createElement('a:buChar');b.setAttribute('char','\u2022');pr.appendChild(b)
        else:pr.appendChild(doc.createElement('a:buNone'))
        p.appendChild(pr)
        if text:
            r=doc.createElement('a:r');rp=sample.cloneNode(True) if sample is not None else doc.createElement('a:rPr')
            rp.setAttribute('b','1' if bold else '0');rp.setAttribute('sz','1200')
            r.appendChild(rp);t=doc.createElement('a:t');t.appendChild(doc.createTextNode(text));r.appendChild(t);p.appendChild(r)
        body.appendChild(p)


def main():
    Q.mkdir(parents=True,exist_ok=True)
    original_hash=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    with ZipFile(SOURCE) as z:files={n:z.read(n) for n in z.namelist()}
    content=json.loads((ROOT/'docs/presentation/gaurav_team_deck_content.json').read_text())
    chosen=[content['slides'][i-1].copy() for i in KEEP]
    for old,spec in zip(KEEP,chosen):spec['number']=MAP[old]
    chosen[0].update(speaker='Gaurav SS',seconds=0,
        cues=['I will cover the threat model, evaluation protocol and abstention policy, with supporting data-evidence checks.'])
    chosen[3]['title']='Evaluation boundary and telemetry visibility'
    chosen[6]['cues']=[x.replace('which my teammates will add.','which the team will add after agreeing on integration responsibilities.') for x in chosen[6]['cues']]
    chosen[-1].update(speaker='Gaurav SS',cues=['References for this methodology contribution.'])
    scope=content.copy();scope.update(slides=chosen,scope='Gaurav contribution only, without teammate or team-conclusion slides',total_target_seconds=210)
    scope['visualizations']=[dict(x,slide=MAP[x['slide']]) for x in content['visualizations']]
    (ROOT/'docs/presentation/gaurav_contribution_only.json').write_text(json.dumps(scope,indent=2),encoding='utf-8')

    rename={};dropped=set()
    for name in files:
        m=re.fullmatch(r'ppt/(slides|notesSlides)/(?:(?:_rels)/)?(slide|notesSlide)(\d+)\.xml(?:\.rels)?',name)
        if m:
            old=int(m[3])
            if old not in MAP:dropped.add(name)
            else:rename[name]=re.sub(r'(slide|notesSlide)\d+\.xml',lambda x:x[1]+str(MAP[old])+'.xml',name)
    pres=minidom.parseString(files['ppt/presentation.xml'])
    prels=minidom.parseString(files['ppt/_rels/presentation.xml.rels'])
    discarded_ids=[]
    for r in list(prels.getElementsByTagName('Relationship')):
        target=posixpath.normpath(posixpath.join('ppt',r.getAttribute('Target')))
        if target in dropped:discarded_ids.append(r.getAttribute('Id'));r.parentNode.removeChild(r)
    for item in list(pres.getElementsByTagName('p:sldId')):
        if item.getAttribute('r:id') in discarded_ids:item.parentNode.removeChild(item)
    files['ppt/presentation.xml']=pres.toxml(encoding='utf-8')
    files['ppt/_rels/presentation.xml.rels']=prels.toxml(encoding='utf-8')

    # Localized cover/scope edits; preserve all other text and diagram geometry.
    cover=minidom.parseString(files['ppt/slides/slide1.xml'])
    replace_shape_text(cover,'Cover label',"AAI-590 GAURAV'S CONTRIBUTION")
    replace_shape_text(cover,'Subtitle','Threat model, evaluation protocol and abstention policy')
    replace_shape_text(cover,'Members','Gaurav SS')
    files['ppt/slides/slide1.xml']=cover.toxml(encoding='utf-8')
    threat=minidom.parseString(files['ppt/slides/slide6.xml'])
    replace_shape_text(threat,'Title',chosen[3]['title'])
    replace_shape_text(threat,'Trust qualification','Conceptual pipeline. Collection placement and clocks remain unverified')
    files['ppt/slides/slide6.xml']=threat.toxml(encoding='utf-8')
    ref=minidom.parseString(files['ppt/slides/slide14.xml'])
    for s in list(ref.getElementsByTagName('p:sp')):
        if shape_name(s)=='Reference addition instruction':s.parentNode.removeChild(s)
    files['ppt/slides/slide14.xml']=ref.toxml(encoding='utf-8')
    for old,spec in zip(KEEP,chosen):
        name=f'ppt/notesSlides/notesSlide{old}.xml';doc=minidom.parseString(files[name])
        if old in (1,9,14):replace_notes(doc,spec['cues'],spec['sources'])
        files[name]=doc.toxml(encoding='utf-8')

    types=minidom.parseString(files['[Content_Types].xml'])
    for x in list(types.getElementsByTagName('Override')):
        old=x.getAttribute('PartName').lstrip('/')
        if old in dropped:x.parentNode.removeChild(x)
        elif old in rename:x.setAttribute('PartName','/'+rename[old])
    files['[Content_Types].xml']=types.toxml(encoding='utf-8')
    # Rewrite each relative relationship against its renamed source part.
    for name,data in list(files.items()):
        if name in dropped or not name.endswith('.rels'):continue
        doc=minidom.parseString(data)
        if name=='_rels/.rels':base=''
        else:base=posixpath.dirname(posixpath.dirname(name))
        newname=rename.get(name,name)
        newbase='' if newname=='_rels/.rels' else posixpath.dirname(posixpath.dirname(newname))
        for r in list(doc.getElementsByTagName('Relationship')):
            if r.getAttribute('TargetMode')=='External':continue
            target=posixpath.normpath(posixpath.join(base,r.getAttribute('Target')))
            if target in dropped:r.parentNode.removeChild(r)
            elif target in rename:r.setAttribute('Target',posixpath.relpath(rename[target],newbase))
        files[name]=doc.toxml(encoding='utf-8')
    core=minidom.parseString(files['docProps/core.xml'])
    for tag,value in [('dc:creator','Gaurav SS'),('cp:lastModifiedBy','Gaurav SS'),('dc:subject','Threat model, evaluation protocol and abstention policy')]:
        nodes=core.getElementsByTagName(tag)
        if nodes:
            node=nodes[0]
            for x in list(node.childNodes):node.removeChild(x)
            node.appendChild(core.createTextNode(value))
    files['docProps/core.xml']=core.toxml(encoding='utf-8')
    app=minidom.parseString(files['docProps/app.xml'])
    for tag in ['Slides','Notes']:
        for node in app.getElementsByTagName(tag):
            for x in list(node.childNodes):node.removeChild(x)
            node.appendChild(app.createTextNode('8'))
    # Old title-list metadata must not retain removed teammate slide titles.
    for tag in ['TitlesOfParts','HeadingPairs']:
        for node in list(app.getElementsByTagName(tag)):node.parentNode.removeChild(node)
    files['docProps/app.xml']=app.toxml(encoding='utf-8')
    OUT.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(OUT,'w',ZIP_DEFLATED) as z:
        for name,data in files.items():
            if name not in dropped:z.writestr(rename.get(name,name),data)
    with ZipFile(OUT) as z:
        assert z.testzip() is None
        active=[n for n in z.namelist() if re.fullmatch(r'ppt/slides/slide\d+\.xml',n)]
        notes=[n for n in z.namelist() if re.fullmatch(r'ppt/notesSlides/notesSlide\d+\.xml',n)]
        assert len(active)==len(notes)==8
        text=' '.join(z.read(n).decode('utf-8') for n in active+notes)
        assert all(s not in text for s in ['TEAM SECTION TO COMPLETE','Marco Gonzalez Ortiz','Nitendra Tiwari',"which my teammates will add"])
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==original_hash

    lines=['# Gaurav presentation script','',
        'Contribution only: threat modeling, evaluation protocol and abstention policy, with supporting audit/EDA. This file contains no teammate sections or proposed speaking assignments.','',
        'Slides 2-7 contain six narration segments of about 35 seconds each, totaling approximately 3:30. The cover can receive a brief introduction; the references are backup. Rehearse your actual duration. The team will decide the complete presentation structure and timing after adding their own work.','',
        '## Cover','',chosen[0]['cues'][0],'']
    elapsed=0
    for spec in chosen[1:-1]:
        lines.extend([f"## Slide {spec['number']}  {spec['title']}",'',f"About {spec['seconds']} seconds.",'',*sum(([c,''] for c in spec['cues']),[])])
        elapsed+=spec['seconds']
    lines.extend(['## Sharing with the team','',
        'Share the contribution-only PowerPoint. Teammates can add their own sections to the shared team presentation. This deck does not allocate or describe their unfinished work. Preserve the nine existing visualizations and source notes when integrating.','',
        'The final team video must include at least two minutes from each person and fit the applicable overall duration. Those are requirements for the assembled team presentation, not a reason to expand this contribution.','',
        'Assignment 4.1 and Assignment 5.1 submission drafts do not change project ownership. This contribution contains no GRU training result, calibration result or playback implementation. Required inputs, numerical cutoffs and empirical policy results remain pending.','',
        '## Sources','',*['- '+s for s in chosen[-1]['sources']],''])
    (ROOT/'docs/presentation/gaurav_presentation_script.md').write_text('\n'.join(lines),encoding='utf-8')
    report={'date':'2026-12-06','source_sha256':original_hash,'output':str(OUT.relative_to(ROOT)),
            'pptx_sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'slides':8,
            'content_slides':[2,3,4,5,6,7],'teammate_slides':0,'visualizations':9,
            'retained_source_slide_map':MAP,'removed_slide_parts_and_notes':len(dropped),
            'original_shared_draft_unchanged':True,'content_target_seconds':elapsed,
            'native_charts_and_workbooks_preserved':3,'pdf_changed':False,'visual_review':'pending'}
    (Q/'extraction_validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
