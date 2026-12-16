import re, json
import os
SRC=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','index.html')
src=open(SRC,encoding='utf-8').read()
HANG=re.compile('[가-힣]')
INLINE=r'(?:<span(?:\s[^<>]*)?>|</span>|<b>|</b>|<i>|</i>|<em>|</em>|<strong>|</strong>|<br(?:\s[^<>]*)?>|<small>|</small>|<s>|</s>)'
def units_of(src):
    out=[]
    mode='html'; in_bc=False
    for ln_no,line in enumerate(src.split('\n'),1):
        low=line.strip()
        # attribute values in tags (any mode)
        for tm in re.finditer(r'<[a-zA-Z][^<>]*>',line):
            for am in re.finditer(r'\s([a-zA-Z-]+)="([^"]*)"',tm.group(0)):
                if HANG.search(am.group(2)) and am.group(1) not in ('class','id','style','href','src'):
                    out.append((ln_no,am.group(2),'attr:'+am.group(1)))
        if mode=='html':
            # text between non-inline tags
            pieces=re.split(r'(?!'+INLINE+r')<[^<>]*>',line)
            for p in pieces:
                p2=p.strip()
                if HANG.search(p2): out.append((ln_no,p2,'html'))
            if re.search(r'<script[^>]*>',line) and '</script>' not in line: mode='js'
            if re.search(r'<style[^>]*>',line) and '</style>' not in line: mode='css'
            continue
        if mode=='css':
            if '</style>' in line: mode='html'
            continue
        if '</script>' in line: mode='html'; continue
        # js: tokens
        tok=re.compile(INLINE+r'|<[^<>]*>|(?<!\\)["`]|\$\{|\}|//|/\*|\*/')
        last=0;segs=[];comment=False
        for m in tok.finditer(line):
            t=m.group(0)
            if re.fullmatch(INLINE,t): continue
            segs.append((last,m.start(),comment or in_bc))
            if t=='//' and not (m.start()>0 and line[m.start()-1]==':'): comment=True
            if t=='/*': in_bc=True
            if t=='*/': in_bc=False
            last=m.end()
        segs.append((last,len(line),comment or in_bc))
        for a,b,c in segs:
            seg=line[a:b].strip()
            if c or not HANG.search(seg): continue
            out.append((ln_no,seg,'js'))
    return out
if __name__=='__main__':
    out=units_of(src)
    uniq={}
    for ln,t,k in out: uniq.setdefault(t,{'lines':[],'kind':k})['lines'].append(ln)
    print('units',len(out),'unique',len(uniq),'chars',sum(len(k) for k in uniq))
    json.dump(uniq,open('units.json','w'),ensure_ascii=False,indent=0)
