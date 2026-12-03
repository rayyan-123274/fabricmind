from html.parser import HTMLParser
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape
import re

SRC=Path('report_content.html')
OUT=Path('output')
OUT.mkdir(exist_ok=True)
DOCX=OUT/'MOHAMMEDRAYAN_Research_Report.docx'

class Reader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.blocks=[]; self.stack=[]; self.cur=None; self.table=None; self.row=None; self.cell=None; self.list_stack=[]
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if t in ('h1','h2','h3','p','div'):
            self.cur={'tag':t,'attrs':a,'runs':[]}
            if t=='div' and 'diagram' in a.get('class',''): self.cur['tag']='diagram'
            if t=='div' and 'coverbox' in a.get('class',''): self.cur['tag']='coverbox'
        elif t=='section' and 'cover' in a.get('class',''): self.blocks.append({'tag':'coverstart'})
        elif t=='table': self.table=[]
        elif t=='tr': self.row=[]
        elif t in ('td','th'): self.cell={'tag':t,'runs':[]}
        elif t in ('ul','ol'): self.list_stack.append({'tag':t,'n':0})
        elif t=='li':
            if self.list_stack and self.list_stack[-1]['tag']=='ol': self.list_stack[-1]['n']+=1; pref=f"{self.list_stack[-1]['n']}. "
            else: pref='• '
            self.cur={'tag':'listitem','attrs':{},'runs':[{'text':pref,'bold':False,'italic':False,'code':False}]}
        elif t=='br': self.addtext('\n')
        elif t=='a': self.stack.append(('a',a.get('href','')))
        elif t in ('b','strong','i','em','code'): self.stack.append((t,None))
        elif t=='section' and self.blocks and self.blocks[-1]['tag']=='coverstart': pass
    def handle_endtag(self,t):
        if t in ('b','strong','i','em','code','a'):
            if self.stack: self.stack.pop()
        elif t in ('h1','h2','h3','p','div','li'):
            if self.cur:
                self.blocks.append(self.cur); self.cur=None
        elif t in ('td','th'):
            if self.row is not None: self.row.append(self.cell or {'tag':t,'runs':[]})
            self.cell=None
        elif t=='tr':
            if self.table is not None: self.table.append(self.row or [])
            self.row=None
        elif t=='table':
            self.blocks.append({'tag':'table','rows':self.table or []}); self.table=None
        elif t in ('ul','ol'):
            if self.list_stack: self.list_stack.pop()
        elif t=='section': self.blocks.append({'tag':'pagebreak'})
    def handle_data(self,d): self.addtext(d)
    def addtext(self,d):
        if self.cell is not None: target=self.cell['runs']
        elif self.cur is not None: target=self.cur['runs']
        else: return
        target.append({'text':d,'bold':any(x[0] in ('b','strong') for x in self.stack),'italic':any(x[0] in ('i','em') for x in self.stack),'code':any(x[0]=='code' for x in self.stack),'link':next((x[1] for x in reversed(self.stack) if x[0]=='a'),None)})

parser=Reader(); parser.feed(SRC.read_text(encoding='utf-8'))
rels=[]; relmap={}
def rpr(run):
    bits=[]
    if run.get('bold'): bits.append('<w:b/>')
    if run.get('italic'): bits.append('<w:i/>')
    if run.get('code'): bits += ['<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/>','<w:color w:val="176C67"/>']
    return '<w:rPr>'+''.join(bits)+'</w:rPr>' if bits else ''
def runs_xml(runs):
    out=[]
    for r in runs:
        txt=r['text']
        if not txt: continue
        if r.get('link'):
            url=r['link']
            if url not in relmap:
                rid=f'rId{len(relmap)+3}'; relmap[url]=rid; rels.append(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="{escape(url)}" TargetMode="External"/>')
            rid=relmap[url]
            out.append(f'<w:hyperlink r:id="{rid}"><w:r><w:rPr><w:color w:val="08767A"/><w:u w:val="single"/></w:rPr><w:t xml:space="preserve">{escape(txt)}</w:t></w:r></w:hyperlink>')
        else:
            out.append(f'<w:r>{rpr(r)}<w:t xml:space="preserve">{escape(txt)}</w:t></w:r>')
    return ''.join(out)
def para(runs,style=None,props=''):
    st=f'<w:pStyle w:val="{style}"/>' if style else ''
    return f'<w:p><w:pPr>{st}{props}</w:pPr>{runs_xml(runs)}</w:p>'
def cell_xml(cell,header=False):
    fill='<w:shd w:fill="DCEFEB"/>' if header else ''
    return f'<w:tc><w:tcPr><w:tcW w:w="0" w:type="auto"/>{fill}<w:vAlign w:val="top"/></w:tcPr>{para(cell.get("runs",[]))}</w:tc>'
body=[]
for b in parser.blocks:
    tag=b['tag']
    if tag=='coverstart': continue
    if tag=='pagebreak': body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>'); continue
    if tag=='table':
        rows=[]
        for ri,row in enumerate(b['rows']):
            rows.append('<w:tr>'+''.join(cell_xml(c,ri==0 or c['tag']=='th') for c in row)+'</w:tr>')
        body.append('<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders><w:top w:val="single" w:sz="4" w:color="9EB9B7"/><w:left w:val="single" w:sz="4" w:color="9EB9B7"/><w:bottom w:val="single" w:sz="4" w:color="9EB9B7"/><w:right w:val="single" w:sz="4" w:color="9EB9B7"/><w:insideH w:val="single" w:sz="4" w:color="9EB9B7"/><w:insideV w:val="single" w:sz="4" w:color="9EB9B7"/></w:tblBorders></w:tblPr><w:tblGrid>'+''.join('<w:gridCol w:w="1800"/>' for _ in range(max(map(len,b['rows']),default=1)))+'</w:tblGrid>'+''.join(rows)+'</w:tbl>')
    elif tag=='diagram':
        body.append(para(b['runs'],None,'<w:shd w:fill="F1F5F5"/><w:spacing w:before="80" w:after="100"/>'))
    elif tag=='coverbox':
        body.append(para(b['runs']))
    elif tag=='h1':
        if not any(x.startswith('<w:p><w:pPr><w:pStyle w:val="Title"') for x in body):
            body.append(para(b['runs'],'Title','<w:jc w:val="center"/>'))
        else:
            props='<w:pageBreakBefore/>' if 'pagebreak' in b.get('attrs',{}).get('class','') else ''
            body.append(para(b['runs'],'Heading1',props))
    elif tag=='h2': body.append(para(b['runs'],'Heading2'))
    elif tag=='h3': body.append(para(b['runs'],'Heading3'))
    elif tag=='listitem': body.append(para(b['runs'],None,'<w:ind w:left="360" w:hanging="240"/>'))
    elif tag in ('p','div'):
        if b.get('attrs',{}).get('class')=='subtitle': body.append(para(b['runs'],'Subtitle','<w:jc w:val="center"/>'))
        else: body.append(para(b['runs']))

document='''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:xml="http://www.w3.org/XML/1998/namespace"><w:body>'''+''.join(body)+'''<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1037" w:right="979" w:bottom="1008" w:left="979" w:header="400" w:footer="400" w:gutter="0"/></w:sectPr></w:body></w:document>'''
styles='''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="20"/><w:color w:val="17252B"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="100" w:line="285" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style><w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:rPr><w:b/><w:color w:val="123C44"/><w:sz w:val="62"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Subtitle"><w:name w:val="Subtitle"/><w:basedOn w:val="Normal"/><w:rPr><w:color w:val="176C67"/><w:sz w:val="32"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="280" w:after="100"/></w:pPr><w:rPr><w:b/><w:color w:val="123C44"/><w:sz w:val="32"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="220" w:after="80"/></w:pPr><w:rPr><w:b/><w:color w:val="176C67"/><w:sz w:val="25"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:rPr><w:b/><w:color w:val="28545A"/><w:sz w:val="22"/></w:rPr></w:style></w:styles>'''
relsxml='''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'''+''.join(rels)+'''</Relationships>'''
with ZipFile(DOCX,'w',ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml','''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>''')
    z.writestr('_rels/.rels','''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>''')
    z.writestr('word/document.xml',document); z.writestr('word/styles.xml',styles); z.writestr('word/_rels/document.xml.rels',relsxml)
print(DOCX, DOCX.stat().st_size)
