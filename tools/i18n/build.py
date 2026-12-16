# 영어·일본어 페이지 생성기: index.html(한국어 원본) + 번역 사전(t*.json, extra.json) → en.html, ja.html
# 사용법: python3 tools/i18n/build.py  (번역이 없는 새 한국어 문구는 missing 목록에 나와요 → extra.json에 추가)
import re, json, glob, sys, os
HERE=os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
SRC=os.path.join(HERE,'..','..','index.html')
OUT=os.path.join(HERE,'..','..')
HANG=re.compile('[가-힣]')
INLINE=r'(?:<span(?:\s[^<>]*)?>|</span>|<b>|</b>|<i>|</i>|<em>|</em>|<strong>|</strong>|<br(?:\s[^<>]*)?>|<small>|</small>|<s>|</s>)'
SKIP_ATTR=('class','id','style','href','src')
# dictionary
order=json.load(open('order.json'))
idko={str(o['id']):o['ko'] for o in order}
D={}
for f in sorted(glob.glob('t*.json')):
    for k,v in json.load(open(f)).items(): D[idko[k]]=v
extra=json.load(open('extra.json')) if os.path.exists('extra.json') else {}
for k,v in extra.items(): D[k]=v
PATCH={
 'en':[('${esc(t)}의 집행관','Executor of ${esc(t)}'),
       ('${mo}월 ${da}일','${["","Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][+mo]} ${+da}'),
       ('x.label + "(으)로 이동"','"Go to " + x.label'),
       ('${ms.length}인</small>','${ms.length}</small>'),
       ('${ETC.length}인</small>','${ETC.length}</small>'),
       ('"총 " + r.members.length + "인"','r.members.length + " members"'),
       ('content:"설명 보기"','content:"View details"'),
      ],
 'ja':[('${esc(t)}의 집행관','${esc(t)}の執行官'),
       ('${mo}월 ${da}일','${+mo}月${+da}日'),
       ('x.label + "(으)로 이동"','x.label + "へ移動"'),
       ('"총 " + r.members.length + "인"','"全" + r.members.length + "人"'),
       ('content:"설명 보기"','content:"説明を見る"'),
      ],
}
def tr(s,li):
    v=D.get(s)
    if v is None: return None
    return v[li]
def build(lang):
    li=0 if lang=='en' else 1
    src=open(SRC,encoding='utf-8').read()
    for a,b in PATCH[lang]:
        if a not in src: print('PATCH MISSING',lang,a)
        src=src.replace(a,b)
    out=[]; miss=[]
    mode='html'; in_bc=False
    def fix_attrs(line,ln):
        def tagrep(tm):
            t=tm.group(0)
            def arep(am):
                name,val=am.group(1),am.group(2)
                if name in SKIP_ATTR or not HANG.search(val): return am.group(0)
                r=tr(val,li)
                if r is None: miss.append((ln,'attr',val)); return am.group(0)
                return f' {name}="{r}"'
            return re.sub(r'\s([a-zA-Z-]+)="([^"]*)"',arep,t)
        return re.sub(r'<[a-zA-Z][^<>]*>',tagrep,line)
    def rep_seg(seg,ln,kind):
        s2=seg.strip()
        if not HANG.search(s2): return seg
        r=tr(s2,li)
        if r is None: miss.append((ln,kind,s2)); return seg
        i=seg.find(s2)
        return seg[:i]+r+seg[i+len(s2):]
    for ln,line in enumerate(src.split('\n'),1):
        if mode=='html':
            line2=fix_attrs(line,ln)
            parts=re.split(r'((?!'+INLINE+r')<[^<>]*>)',line2)
            parts=[p if (k%2==1) else rep_seg(p,ln,'html') for k,p in enumerate(parts)]
            out.append(''.join(parts))
            if re.search(r'<script[^>]*>',line) and '</script>' not in line: mode='js'
            if re.search(r'<style[^>]*>',line) and '</style>' not in line: mode='css'
            continue
        if mode=='css':
            if '</style>' in line: mode='html'
            out.append(line); continue
        if '</script>' in line: mode='html'; out.append(line); continue
        line2=fix_attrs(line,ln)
        tok=re.compile(INLINE+r'|<[^<>]*>|(?<!\\)["`]|\$\{|\}|//|/\*|\*/')
        res=[];last=0;comment=False
        for m in tok.finditer(line2):
            t=m.group(0)
            if re.fullmatch(INLINE,t): continue
            seg=line2[last:m.start()]
            res.append(seg if (comment or in_bc) else rep_seg(seg,ln,'js'))
            res.append(t)
            if t=='//' and not (m.start()>0 and line2[m.start()-1]==':'): comment=True
            if t=='/*': in_bc=True
            if t=='*/': in_bc=False
            last=m.end()
        seg=line2[last:]
        res.append(seg if (comment or in_bc) else rep_seg(seg,ln,'js'))
        out.append(''.join(res))
    html='\n'.join(out)
    html=html.replace('<html lang="ko">',f'<html lang="{lang}" class="tr-{lang}">',1)
    html=html.replace('data-lang="ko" aria-current="page">','data-lang="ko">',1)
    html=html.replace(f'data-lang="{lang}">',f'data-lang="{lang}" aria-current="page">',1)
    open(f'{OUT}/{lang}.html','w',encoding='utf-8').write(html)
    return miss
for lang in ('en','ja'):
    miss=build(lang)
    print(lang,'missing',len(miss))
    for m in miss[:80]: print('  ',m[0],m[1],m[2][:100])
