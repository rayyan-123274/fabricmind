from html.parser import HTMLParser
from pathlib import Path
import re

source = Path('report_content.html')
target = Path('output/MOHAMMEDRAYAN_Research_Report.md')

class Converter(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out=[]; self.inline=[]; self.stack=[]; self.table=None; self.row=None; self.cell=None
        self.list_types=[]; self.list_count=[]; self.in_cover=False; self.diagram=False; self.in_inline=False; self.skip_head=False
    def emit(self, s):
        if self.cell is not None: self.cell.append(s)
        elif self.in_inline: self.inline.append(s)
        else: self.out.append(s)
    def flush_inline(self, suffix='\n\n'):
        if self.inline:
            s=''.join(self.inline).strip()
            if s: self.out.append(s+suffix)
            self.inline=[]
        self.in_inline=False
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag=='head': self.skip_head=True; return
        if self.skip_head: return
        if tag=='section' and attrs.get('class')=='cover': self.in_cover=True
        if tag in ('h1','h2','h3'):
            self.flush_inline(); self.inline=[]; self.in_inline=True; self.stack.append(('heading',tag))
        elif tag=='p':
            self.flush_inline(); self.inline=[]; self.in_inline=True; self.stack.append(('p',None))
        elif tag=='div' and attrs.get('class')=='diagram':
            self.flush_inline(); self.out.append('```text\n'); self.diagram=True
        elif tag=='table': self.flush_inline(); self.table=[]
        elif tag=='tr': self.row=[]
        elif tag in ('td','th'): self.cell=[]
        elif tag in ('ul','ol'):
            self.flush_inline(); self.list_types.append(tag); self.list_count.append(0)
        elif tag=='li':
            self.flush_inline()
            if self.list_types and self.list_types[-1]=='ol':
                self.list_count[-1]+=1; prefix=f'{self.list_count[-1]}. '
            else: prefix='- '
            self.inline=[prefix]; self.in_inline=True; self.stack.append(('li',None))
        elif tag in ('b','strong'): self.emit('**'); self.stack.append(('bold',None))
        elif tag in ('i','em'): self.emit('*'); self.stack.append(('italic',None))
        elif tag=='code': self.emit('`'); self.stack.append(('code',None))
        elif tag=='a': self.emit('['); self.stack.append(('link',attrs.get('href','')))
        elif tag=='br': self.emit('  \n')
    def handle_endtag(self, tag):
        if tag=='head': self.skip_head=False; return
        if self.skip_head: return
        if tag in ('b','strong','i','em','code','a'):
            if self.stack:
                kind,value=self.stack.pop()
                if kind in ('bold','italic','code'): self.emit({'bold':'**','italic':'*','code':'`'}[kind])
                elif kind=='link': self.emit(f']({value})')
        elif tag in ('h1','h2','h3'):
            level={'h1':'#','h2':'##','h3':'###'}[tag]
            content=''.join(self.inline).strip(); self.inline=[]
            if content: self.out.append(level+' '+content+'\n\n')
            self.in_inline=False
            if self.stack and self.stack[-1][0]=='heading': self.stack.pop()
        elif tag in ('p','li'):
            self.flush_inline()
            if self.stack and self.stack[-1][0]==tag: self.stack.pop()
        elif tag in ('td','th'):
            self.row.append(''.join(self.cell or []).strip().replace('|','\\|').replace('\n',' ')); self.cell=None
        elif tag=='tr':
            if self.table is not None: self.table.append(self.row or [])
            self.row=None
        elif tag=='table':
            rows=self.table or []
            if rows:
                width=max(map(len,rows))
                rows=[r+['']*(width-len(r)) for r in rows]
                self.out.append('| '+' | '.join(rows[0])+' |\n')
                self.out.append('| '+' | '.join(['---']*width)+' |\n')
                for r in rows[1:]: self.out.append('| '+' | '.join(r)+' |\n')
                self.out.append('\n')
            self.table=None
        elif tag in ('ul','ol'):
            if self.list_types: self.list_types.pop(); self.list_count.pop()
            self.flush_inline()
        elif tag=='div' and self.diagram:
            self.out.append('\n```\n\n'); self.diagram=False
        elif tag=='section' and self.in_cover:
            self.flush_inline(); self.out.append('\n---\n\n'); self.in_cover=False
    def handle_data(self, data):
        if not data or self.skip_head: return
        if self.diagram:
            self.out.append(data)
            return
        if self.table is not None and self.cell is None: return
        self.emit(data)

c=Converter(); c.feed(source.read_text(encoding='utf-8'))
text=''.join(c.out)
for bad,good in [('â€œ','“'),('â€\x9d','”'),('â€™','’'),('â€“','–'),('â€”','—')]: text=text.replace(bad,good)
text=re.sub(r'\n{3,}','\n\n',text).strip()+'\n'
target.write_text(text,encoding='utf-8')
plain=[]
for line in text.splitlines():
    if line.startswith('# '):
        title=line[2:].strip(); plain.extend([title,'='*len(title),''])
    elif line.startswith('## '):
        title=line[3:].strip(); plain.extend([title,'-'*len(title),''])
    elif line.startswith('### '):
        plain.extend([line[4:].strip(),''])
    elif line.startswith('```'):
        continue
    else:
        line=re.sub(r'\[([^\]]+)\]\(([^)]+)\)',r'\1 (\2)',line)
        line=re.sub(r'\*\*(.*?)\*\*',r'\1',line)
        line=re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)',r'\1',line)
        line=line.replace('`','')
        plain.append(line)
plain_path=Path('output/MOHAMMEDRAYAN_Research_Report.txt')
plain_path.write_text('\n'.join(plain).strip()+'\n',encoding='utf-8')
print(f'Created {target} ({len(text.split())} words) and {plain_path} ({len(plain_path.read_text(encoding="utf-8").split())} words)')
