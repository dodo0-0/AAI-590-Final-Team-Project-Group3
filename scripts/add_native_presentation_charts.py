"""Insert editable OOXML charts and embedded XLSX data into the native deck.

The Windows background Office chart-construction API is unavailable here.
This standard-library package patch retains native chart objects and data,
instead of flattening evidence into screenshots. PowerPoint renders the final.
"""
from io import BytesIO
from pathlib import Path
from xml.dom import minidom
from xml.etree import ElementTree as E
from zipfile import ZipFile, ZIP_DEFLATED
import json

ROOT=Path(__file__).resolve().parents[1]
Q=ROOT/'results/presentation_2026-12-06'
OUT=ROOT/'output/ppt/AAI590_Team_Draft_Gaurav_Contribution.pptx'
NS={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart',
    'a':'http://schemas.openxmlformats.org/drawingml/2006/main',
    'r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
for k,v in NS.items():E.register_namespace(k,v)


def node(parent,tag,attrs=None,text=None):
    prefix,name=tag.split(':');x=E.SubElement(parent,'{'+NS[prefix]+'}'+name,attrs or {})
    if text is not None:x.text=str(text)
    return x


def val(parent,tag,value):return node(parent,tag,{'val':str(value)})


def font(parent,size=14,color='102B46',bold=False):
    tx=node(parent,'c:txPr');node(tx,'a:bodyPr');node(tx,'a:lstStyle')
    p=node(tx,'a:p');ppr=node(p,'a:pPr');r=node(ppr,'a:defRPr',{'sz':str(size*100),'b':str(int(bold))})
    node(node(r,'a:solidFill'),'a:srgbClr',{'val':color});node(r,'a:latin',{'typeface':'Arial'})
    node(p,'a:endParaRPr',{'lang':'en-US'})
    return tx


def title(parent,text,size=17):
    t=node(parent,'c:title');rich=node(node(t,'c:tx'),'c:rich')
    node(rich,'a:bodyPr');node(rich,'a:lstStyle');p=node(rich,'a:p')
    r=node(p,'a:r');rp=node(r,'a:rPr',{'sz':str(size*100),'b':'1'})
    node(node(rp,'a:solidFill'),'a:srgbClr',{'val':'102B46'});node(rp,'a:latin',{'typeface':'Arial'})
    node(r,'a:t',text=text);node(t,'c:layout');val(t,'c:overlay',0)


def cache(parent,tag,values,formula):
    ref=node(parent,'c:'+tag);node(ref,'c:f',text=formula)
    numeric=tag=='numRef';c=node(ref,'c:numCache' if numeric else 'c:strCache')
    if numeric:node(c,'c:formatCode',text='General')
    val(c,'c:ptCount',len(values))
    for i,value in enumerate(values):node(node(c,'c:pt',{'idx':str(i)}),'c:v',text=value)


def solid(parent,color):
    p=node(parent,'c:spPr');node(node(p,'a:solidFill'),'a:srgbClr',{'val':color})
    node(node(p,'a:ln'),'a:noFill')
    return p


def axis(plot,tag,aid,cross,position,*,hide=False,minimum=None,maximum=None,major=None,reverse=False,fmt='General'):
    a=node(plot,'c:'+tag);val(a,'c:axId',aid);sc=node(a,'c:scaling')
    val(sc,'c:orientation','maxMin' if reverse else 'minMax')
    if maximum is not None:val(sc,'c:max',maximum)
    if minimum is not None:val(sc,'c:min',minimum)
    val(a,'c:delete',int(hide));val(a,'c:axPos',position)
    if aid==301:title(a,'Source files ordered by correlation',13)
    node(a,'c:numFmt',{'formatCode':fmt,'sourceLinked':'0'})
    val(a,'c:majorTickMark','none');val(a,'c:minorTickMark','none')
    val(a,'c:tickLblPos','none' if aid==301 else 'nextTo');font(a,13)
    val(a,'c:crossAx',cross);val(a,'c:crosses','autoZero')
    if tag=='valAx':
        val(a,'c:crossBetween','between' if position=='b' else 'midCat')
        if major is not None:val(a,'c:majorUnit',major)
    else:
        val(a,'c:auto',1);val(a,'c:lblAlgn','ctr');val(a,'c:lblOffset',100)


def chart_xml(kind,rows):
    root=E.Element('{'+NS['c']+'}chartSpace')
    val(root,'c:date1904',0);val(root,'c:lang','en-US');val(root,'c:roundedCorners',0)
    chart=node(root,'c:chart')
    title(chart,{'cohort':'Audited database reports','scenarios':'Primary scenario labels',
                 'correlations':'Downlink versus uplink BLER'}[kind])
    val(chart,'c:autoTitleDeleted',0);plot=node(chart,'c:plotArea');node(plot,'c:layout')
    if kind in ('cohort','scenarios'):
        bar=node(plot,'c:barChart');val(bar,'c:barDir','bar')
        val(bar,'c:grouping','stacked' if kind=='cohort' else 'clustered');val(bar,'c:varyColors',0)
        for i in range(len(rows[0])-1):
            s=node(bar,'c:ser');val(s,'c:idx',i);val(s,'c:order',i)
            cache(node(s,'c:tx'),'strRef',[rows[0][i+1]],f'Sheet1!${chr(66+i)}$1')
            solid(s,('007F82' if i==0 else 'C77C13'))
            if kind=='scenarios':
                point=node(s,'c:dPt');val(point,'c:idx',0);solid(point,'102B46')
            cache(node(s,'c:cat'),'strRef',[r[0] for r in rows[1:]],f'Sheet1!$A$2:$A${len(rows)}')
            col=chr(66+i)
            cache(node(s,'c:val'),'numRef',[r[i+1] for r in rows[1:]],f'Sheet1!${col}$2:${col}${len(rows)}')
        if kind=='scenarios':
            labels=node(bar,'c:dLbls');node(labels,'c:numFmt',{'formatCode':'#,##0','sourceLinked':'0'})
            font(labels,13);val(labels,'c:dLblPos','outEnd')
            val(labels,'c:showLegendKey',0);val(labels,'c:showVal',1);val(labels,'c:showCatName',0)
            val(labels,'c:showSerName',0);val(labels,'c:showPercent',0)
        val(bar,'c:gapWidth',75 if kind=='cohort' else 65)
        if kind=='cohort':val(bar,'c:overlap',100)
        val(bar,'c:axId',101);val(bar,'c:axId',102)
        axis(plot,'catAx',101,102,'l',hide=kind=='cohort',reverse=kind=='scenarios')
        axis(plot,'valAx',102,101,'b',hide=kind=='cohort',minimum=0,maximum=45244 if kind=='cohort' else 18000,
             major=6000 if kind=='scenarios' else None,fmt='0,"k"')
    else:
        scatter=node(plot,'c:scatterChart');val(scatter,'c:scatterStyle','lineMarker');val(scatter,'c:varyColors',0)
        for i in range(2):
            s=node(scatter,'c:ser');val(s,'c:idx',i);val(s,'c:order',i)
            cache(node(s,'c:tx'),'strRef',[rows[0][i+1]],f'Sheet1!${chr(66+i)}$1')
            sp=node(s,'c:spPr');line=node(sp,'a:ln',{'w':'19050'})
            if i==0:node(line,'a:noFill')
            else:
                node(node(line,'a:solidFill'),'a:srgbClr',{'val':'102B46'})
                node(line,'a:prstDash',{'val':'dash'})
            marker=node(s,'c:marker');val(marker,'c:symbol','circle' if i==0 else 'none')
            if i==0:
                val(marker,'c:size',7);solid(marker,'007F82')
            cache(node(s,'c:xVal'),'numRef',[r[0] for r in rows[1:]],f'Sheet1!$A$2:$A${len(rows)}')
            col=chr(66+i);cache(node(s,'c:yVal'),'numRef',[r[i+1] for r in rows[1:]],f'Sheet1!${col}$2:${col}${len(rows)}')
            val(s,'c:smooth',0)
        val(scatter,'c:axId',301);val(scatter,'c:axId',302)
        axis(plot,'valAx',301,302,'b',minimum=0,maximum=39,major=10,fmt='0')
        axis(plot,'valAx',302,301,'l',minimum=0,maximum=1,major=.25,fmt='0.00')
        legend=node(chart,'c:legend');val(legend,'c:legendPos','b');node(legend,'c:layout');val(legend,'c:overlay',0);font(legend,12)
    val(chart,'c:plotVisOnly',1);val(chart,'c:dispBlanksAs','gap');val(chart,'c:showDLblsOverMax',0)
    font(root,14)
    ext=node(root,'c:externalData',{'{'+NS['r']+'}id':'rIdWorkbook'});val(ext,'c:autoUpdate',0)
    return E.tostring(root,encoding='utf-8',xml_declaration=True)


def workbook(rows,source):
    s='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    sheet=E.Element('{'+s+'}worksheet');data=E.SubElement(sheet,'{'+s+'}sheetData')
    for i,values in enumerate(rows+[['Source: '+source]],1):
        row=E.SubElement(data,'{'+s+'}row',{'r':str(i)})
        for j,value in enumerate(values):
            c=E.SubElement(row,'{'+s+'}c',{'r':chr(65+j)+str(i),'s':'0'})
            if isinstance(value,str):
                c.set('t','inlineStr');E.SubElement(E.SubElement(c,'{'+s+'}is'),'{'+s+'}t').text=value
            else:E.SubElement(c,'{'+s+'}v').text=str(value)
    files={
        '[Content_Types].xml': '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>',
        '_rels/.rels':'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="'+NS['r']+'/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        'xl/workbook.xml':'<workbook xmlns="'+s+'" xmlns:r="'+NS['r']+'"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>',
        'xl/_rels/workbook.xml.rels':'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="'+NS['r']+'/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="'+NS['r']+'/styles" Target="styles.xml"/></Relationships>',
        'xl/styles.xml':'<styleSheet xmlns="'+s+'"><fonts count="1"><font><sz val="14"/><name val="Arial"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>',
        'xl/worksheets/sheet1.xml':E.tostring(sheet,encoding='unicode'),
    }
    buffer=BytesIO()
    with ZipFile(buffer,'w',ZIP_DEFLATED) as z:
        for name,value in files.items():z.writestr(name,value)
    return buffer.getvalue()


def main():
    content=json.loads((ROOT/'docs/presentation/gaurav_team_deck_content.json').read_text())
    slides=content['slides'];cohort=slides[3];corr=slides[4]
    charts=[(4,'cohort',[['Cohort','Source-supported primary','Uncertain metadata'],['Reports',43704,1540]],cohort['sources'][0]),
            (4,'scenarios',[['Scenario','Reports']]+[[k,v] for k,v in cohort['categories'].items()],cohort['sources'][1]),
            (5,'correlations',[['File rank','File correlation','Pooled correlation']]+[[i+1,v,corr['pooled']] for i,v in enumerate(corr['correlations'])],corr['sources'][0])]
    with ZipFile(Q/'candidate.pptx') as z:files={n:z.read(n) for n in z.namelist()}
    types=minidom.parseString(files['[Content_Types].xml'])
    for i,(slide,kind,rows,source) in enumerate(charts,1):
        part=f'ppt/slides/slide{slide}.xml';doc=minidom.parseString(files[part])
        shape=next(x for x in doc.getElementsByTagName('p:sp') if x.getElementsByTagName('p:cNvPr')[0].getAttribute('name')=='OXMLCHART_'+kind)
        oldid=shape.getElementsByTagName('p:cNvPr')[0].getAttribute('id')
        xf=shape.getElementsByTagName('a:xfrm')[0];off=xf.getElementsByTagName('a:off')[0];ext=xf.getElementsByTagName('a:ext')[0]
        rid=f'rIdNativeChart{i}'
        frame=f'<p:graphicFrame xmlns:p="{NS["p"]}" xmlns:a="{NS["a"]}" xmlns:c="{NS["c"]}" xmlns:r="{NS["r"]}"><p:nvGraphicFramePr><p:cNvPr id="{oldid}" name="{kind} native chart"/><p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr><p:xfrm><a:off x="{off.getAttribute("x")}" y="{off.getAttribute("y")}"/><a:ext cx="{ext.getAttribute("cx")}" cy="{ext.getAttribute("cy")}"/></p:xfrm><a:graphic><a:graphicData uri="{NS["c"]}"><c:chart r:id="{rid}"/></a:graphicData></a:graphic></p:graphicFrame>'
        shape.parentNode.replaceChild(doc.importNode(minidom.parseString(frame).documentElement,True),shape)
        files[part]=doc.toxml(encoding='utf-8')
        rpart=f'ppt/slides/_rels/slide{slide}.xml.rels';rels=minidom.parseString(files[rpart]);r=rels.createElement('Relationship')
        for k,v in {'Id':rid,'Type':NS['r']+'/chart','Target':f'../charts/chart{i}.xml'}.items():r.setAttribute(k,v)
        rels.documentElement.appendChild(r);files[rpart]=rels.toxml(encoding='utf-8')
        files[f'ppt/charts/chart{i}.xml']=chart_xml(kind,rows)
        files[f'ppt/charts/_rels/chart{i}.xml.rels']=('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rIdWorkbook" Type="'+NS['r']+f'/package" Target="../embeddings/chart_data_{i}.xlsx"/></Relationships>').encode()
        files[f'ppt/embeddings/chart_data_{i}.xlsx']=workbook(rows,source)
        override=types.createElement('Override');override.setAttribute('PartName',f'/ppt/charts/chart{i}.xml')
        override.setAttribute('ContentType','application/vnd.openxmlformats-officedocument.drawingml.chart+xml');types.documentElement.appendChild(override)
    if not any(n.getAttribute('Extension')=='xlsx' for n in types.getElementsByTagName('Default')):
        default=types.createElement('Default');default.setAttribute('Extension','xlsx');default.setAttribute('ContentType','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');types.documentElement.appendChild(default)
    files['[Content_Types].xml']=types.toxml(encoding='utf-8')
    # Office's legacy Font.Name setter can leave inherited Calibri references.
    # Persist the design family explicitly for every editable text run and theme.
    for name,data in list(files.items()):
        if not name.startswith('ppt/') or not name.endswith('.xml'):continue
        part=minidom.parseString(data)
        for tag in ('a:latin',):
            for face in part.getElementsByTagName(tag):face.setAttribute('typeface','Arial')
        for tag in ('a:rPr','a:defRPr','a:endParaRPr'):
            for props in part.getElementsByTagName(tag):
                faces=[n for n in props.childNodes if n.nodeType==n.ELEMENT_NODE and n.tagName=='a:latin']
                if not faces:
                    face=part.createElement('a:latin');face.setAttribute('typeface','Arial');props.appendChild(face)
        files[name]=part.toxml(encoding='utf-8')
    OUT.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(OUT,'w',ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    with ZipFile(OUT) as z:assert z.testzip() is None
    (Q/'chart_sources.json').write_text(json.dumps([{'slide':s,'kind':k,'rows':rows,'source':url} for s,k,rows,url in charts],indent=2),encoding='utf-8')
    print('Added three native editable charts and their embedded data workbooks:',OUT)


if __name__=='__main__':main()
