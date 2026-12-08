"""Add the project opening to Gaurav's contribution, preserving native exhibits."""
from pathlib import Path
from xml.dom import minidom
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json
import posixpath
import re

from extract_gaurav_only_deck import replace_shape_text, replace_notes, shape_name

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'output/ppt/AAI590_Gaurav_Contribution_Only.pptx'
OUT=ROOT/'output/ppt/AAI590_Gaurav_Intro_EDA_Methodology.pptx'
Q=ROOT/'results/presentation_gaurav_intro_2026-12-06'


def main():
    Q.mkdir(parents=True,exist_ok=True)
    before=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    with ZipFile(SOURCE) as z:files={n:z.read(n) for n in z.namelist()}
    content=json.loads((ROOT/'docs/presentation/gaurav_contribution_only.json').read_text())
    cover=content['slides'][0]
    cover.update(seconds=15,cues=[
        'Hello everyone. I am Gaurav SS. I will introduce our AAI-590 project, explain the data and exploratory findings, and present the threat model, evaluation protocol and abstention policy that guide our analysis.'
    ])
    intro={'number':2,'kind':'opening','speaker':'Gaurav SS','seconds':35,
           'title':'Our project question','cues':[
        'Our project asks how reliably intrusion detection can operate when an O-RAN implementation exposes only a restricted subset of telemetry, and when it should abstain. The motivation is that a decision depends on the measurements available to the detector.',
        'We use recorded radio telemetry from NetsLab-5GORAN-IDD for an offline study. I will first explain the dataset and its evidence limitations, then show how those findings shape our evaluation and reliability rules.'
    ],'sources':[cover['sources'][0],'https://zenodo.org/records/18923275']}
    chosen=[cover,intro,*content['slides'][1:]]
    for i,s in enumerate(chosen,1):s['number']=i
    content.update(slides=chosen,scope='Gaurav project introduction, EDA and assigned methodology contribution only',total_target_seconds=260)
    content['visualizations']=[{'slide':2,'visual':'Conceptual project question overview'}]+[dict(v,slide=v['slide']+1) for v in content['visualizations']]
    (ROOT/'docs/presentation/gaurav_intro_eda_content.json').write_text(json.dumps(content,indent=2),encoding='utf-8')

    # Shift original content and references forward, retaining native package data.
    rename={}
    for name in files:
        m=re.fullmatch(r'ppt/(slides|notesSlides)/(?:(?:_rels)/)?(slide|notesSlide)(\d+)\.xml(?:\.rels)?',name)
        if m and int(m[3])>=2:
            new=int(m[3])+1
            rename[name]=re.sub(r'(slide|notesSlide)\d+\.xml',lambda x:x[1]+str(new)+'.xml',name)

    # Clone source-native text, nodes and connectors for an editable opening.
    diagram=minidom.parseString(files['ppt/slides/slide4.xml'])
    originals=list(diagram.getElementsByTagName('p:sp'))
    get=lambda name:next(s for s in originals if shape_name(s)==name)
    title_proto=get('Title');text_proto=get('Trust qualification');node_proto=get('Pipeline node 0')
    arrow_proto=diagram.getElementsByTagName('p:cxnSp')[0].cloneNode(True)
    tree=diagram.getElementsByTagName('p:spTree')[0]
    for x in list(tree.childNodes):
        if x.nodeType==x.ELEMENT_NODE and x.tagName not in ('p:nvGrpSpPr','p:grpSpPr'):tree.removeChild(x)
    next_id=2
    def identify(s,name):
        nonlocal next_id
        cn=s.getElementsByTagName('p:cNvPr')[0];cn.setAttribute('id',str(next_id));cn.setAttribute('name',name);next_id+=1
    def geometry(s,x,y,w,h):
        trans=s.getElementsByTagName('a:xfrm')[0]
        off=trans.getElementsByTagName('a:off')[0];ext=trans.getElementsByTagName('a:ext')[0]
        for k,v in {'x':x*12700,'y':y*12700}.items():off.setAttribute(k,str(v))
        for k,v in {'cx':w*12700,'cy':h*12700}.items():ext.setAttribute(k,str(v))
    def write(s,text,size=None,bold=None):
        ts=s.getElementsByTagName('a:t')
        for i,t in enumerate(ts):
            for c in list(t.childNodes):t.removeChild(c)
            if i==0:t.appendChild(diagram.createTextNode(text))
        if '\n' in text:
            lines=text.split('\n');first=ts[0]
            for c in list(first.childNodes):first.removeChild(c)
            first.appendChild(diagram.createTextNode(lines[0]))
            source_run=first.parentNode;paragraph=source_run.parentNode
            endings=[x for x in paragraph.childNodes if x.nodeType==x.ELEMENT_NODE and x.tagName=='a:endParaRPr']
            for ending in endings:paragraph.removeChild(ending)
            for line in lines[1:]:
                paragraph.appendChild(diagram.createElement('a:br'))
                run=source_run.cloneNode(True);target=run.getElementsByTagName('a:t')[0]
                for c in list(target.childNodes):target.removeChild(c)
                target.appendChild(diagram.createTextNode(line));paragraph.appendChild(run)
            for ending in endings:paragraph.appendChild(ending)
        for props in list(s.getElementsByTagName('a:rPr'))+list(s.getElementsByTagName('a:defRPr'))+list(s.getElementsByTagName('a:endParaRPr')):
            if size is not None:props.setAttribute('sz',str(int(size*100)))
            if bold is not None:props.setAttribute('b',str(int(bold)))
    def add_text(prototype,name,text,x,y,w,h,size=None,bold=None):
        s=prototype.cloneNode(True);identify(s,name);geometry(s,x,y,w,h);write(s,text,size,bold);tree.appendChild(s)
    add_text(title_proto,'Title',intro['title'],48,30,864,44,32,True)
    add_text(text_proto,'Presenter','Gaurav SS',48,84,864,21,12,False)
    add_text(title_proto,'Research question','How reliable is intrusion detection\nwhen telemetry visibility is restricted?',48,146,864,90,29,False)
    for i,label in enumerate(['Radio measurements','Restricted visibility','Security decision']):
        add_text(node_proto,f'Project concept {i}',label,48+316*i,306,232,76,21,False)
        if i<2:
            edge=arrow_proto.cloneNode(True);identify(edge,f'Project connector {i}');geometry(edge,280+316*i,344,84,0);tree.appendChild(edge)
    add_text(text_proto,'Research objective','Evaluate detection reliability and when to abstain',48,430,864,35,21,False)
    add_text(text_proto,'Study context','Offline radio-telemetry study using NetsLab-5GORAN-IDD',48,478,864,23,16,False)
    add_text(get('Source footer'),'Source footer','Sources: Confirmed research scope and dataset record',48,512,864,18,10.5,False)
    opening_xml=diagram.toxml(encoding='utf-8')
    # Reuse only the layout relationship; the new slide needs no chart/workbook.
    opening_rels=minidom.parseString(files['ppt/slides/_rels/slide4.xml.rels'])
    for r in list(opening_rels.getElementsByTagName('Relationship')):
        if not r.getAttribute('Type').endswith('/slideLayout'):r.parentNode.removeChild(r)
    r=opening_rels.createElement('Relationship');r.setAttribute('Id','rIdOpeningNotes');r.setAttribute('Type','http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide');r.setAttribute('Target','../notesSlides/notesSlide2.xml');opening_rels.documentElement.appendChild(r)
    notes=minidom.parseString(files['ppt/notesSlides/notesSlide1.xml'])
    replace_notes(notes,intro['cues'],intro['sources'])
    notes_rels=minidom.parseString(files['ppt/notesSlides/_rels/notesSlide1.xml.rels'])
    for r in notes_rels.getElementsByTagName('Relationship'):
        if r.getAttribute('Type').endswith('/slide'):r.setAttribute('Target','../slides/slide2.xml')

    cover_doc=minidom.parseString(files['ppt/slides/slide1.xml'])
    replace_shape_text(cover_doc,'Subtitle','Project introduction, EDA and evaluation methodology')
    files['ppt/slides/slide1.xml']=cover_doc.toxml(encoding='utf-8')
    cover_notes=minidom.parseString(files['ppt/notesSlides/notesSlide1.xml'])
    replace_notes(cover_notes,cover['cues'],cover['sources'])
    files['ppt/notesSlides/notesSlide1.xml']=cover_notes.toxml(encoding='utf-8')
    # Shift existing relationship targets before inserting the new parts.
    for name,data in list(files.items()):
        if not name.endswith('.rels'):continue
        doc=minidom.parseString(data)
        base='' if name=='_rels/.rels' else posixpath.dirname(posixpath.dirname(name))
        newname=rename.get(name,name)
        newbase='' if newname=='_rels/.rels' else posixpath.dirname(posixpath.dirname(newname))
        for r in doc.getElementsByTagName('Relationship'):
            if r.getAttribute('TargetMode')=='External':continue
            target=posixpath.normpath(posixpath.join(base,r.getAttribute('Target')))
            if target in rename:r.setAttribute('Target',posixpath.relpath(rename[target],newbase))
        files[name]=doc.toxml(encoding='utf-8')
    result={rename.get(n,n):v for n,v in files.items()}
    result['ppt/slides/slide2.xml']=opening_xml
    result['ppt/slides/_rels/slide2.xml.rels']=opening_rels.toxml(encoding='utf-8')
    result['ppt/notesSlides/notesSlide2.xml']=notes.toxml(encoding='utf-8')
    result['ppt/notesSlides/_rels/notesSlide2.xml.rels']=notes_rels.toxml(encoding='utf-8')
    pres=minidom.parseString(result['ppt/presentation.xml']);seq=pres.getElementsByTagName('p:sldIdLst')[0]
    item=seq.firstChild.cloneNode(True);item.setAttribute('id','999');item.setAttribute('r:id','rIdProjectOpening')
    seq.insertBefore(item,seq.getElementsByTagName('p:sldId')[1]);result['ppt/presentation.xml']=pres.toxml(encoding='utf-8')
    prels=minidom.parseString(result['ppt/_rels/presentation.xml.rels']);r=prels.createElement('Relationship')
    for k,v in {'Id':'rIdProjectOpening','Type':'http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide','Target':'slides/slide2.xml'}.items():r.setAttribute(k,v)
    prels.documentElement.appendChild(r);result['ppt/_rels/presentation.xml.rels']=prels.toxml(encoding='utf-8')
    types=minidom.parseString(result['[Content_Types].xml'])
    for x in types.getElementsByTagName('Override'):
        old=x.getAttribute('PartName').lstrip('/')
        if old in rename:x.setAttribute('PartName','/'+rename[old])
    for part,kind in [('ppt/slides/slide2.xml','slide'),('ppt/notesSlides/notesSlide2.xml','notesSlide')]:
        x=types.createElement('Override');x.setAttribute('PartName','/'+part);x.setAttribute('ContentType','application/vnd.openxmlformats-officedocument.presentationml.'+kind+'+xml');types.documentElement.appendChild(x)
    result['[Content_Types].xml']=types.toxml(encoding='utf-8')
    app=minidom.parseString(result['docProps/app.xml'])
    for tag in ['Slides','Notes']:
        for node in app.getElementsByTagName(tag):
            for x in list(node.childNodes):node.removeChild(x)
            node.appendChild(app.createTextNode('9'))
    result['docProps/app.xml']=app.toxml(encoding='utf-8')
    with ZipFile(OUT,'w',ZIP_DEFLATED) as z:
        for name,data in result.items():z.writestr(name,data)
    with ZipFile(OUT) as z:assert z.testzip() is None
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==before

    lines=['# Gaurav project opening and presentation script','',
        'Your contribution starts the team presentation: project introduction, data/EDA, threat model, evaluation protocol and abstention policy. It contains no teammate sections or allocations.','',
        'Target about 4:20: 15 seconds for the cover, 35 seconds for the research question and about 35 seconds for each of the six existing content slides. This is an estimate; rehearse your own actual pace. References are backup.','']
    for s in chosen[:-1]:lines.extend([f"## Slide {s['number']}  {s['title']}",'',f"About {s['seconds']} seconds.",'',*sum(([c,''] for c in s['cues']),[])])
    lines+=['## Handoff and scope','',
        'Teammates will add their own contributions to the shared team deck. The project introduction does not transfer ownership of models, calibration or telemetry/playback to you. Preserve the nine existing evidence/protocol visualizations when integrating. The added opening diagram is a conceptual overview.','',
        'Measure the assembled video against the overall time limit and each speaker\'s minimum two minutes. Your section estimate is not proof of the final video duration.','',
        'Assignment 4.1 and 5.1 work remains submission support. No model results or policy outcomes are introduced here.','',
        '## Sources','',*['- '+s for s in chosen[-1]['sources']],'']
    (ROOT/'docs/presentation/gaurav_project_opening_script.md').write_text('\n'.join(lines),encoding='utf-8')
    v={'date':'2026-12-06','output':str(OUT.relative_to(ROOT)),'sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),
       'source_unchanged_sha256':before,'slides':9,'content_slides':list(range(2,9)),'teammate_sections':0,
       'introductory_seconds':50,'existing_narration_seconds':210,'total_target_seconds':260,
       'visual_review':'pending','new_model_experiments':False}
    (Q/'validation.json').write_text(json.dumps(v,indent=2),encoding='utf-8');print(json.dumps(v,indent=2))


if __name__=='__main__':main()
