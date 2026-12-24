"""Three proposed deterministic gates. Written while looking at report R2 only; R1 is the held-out report."""
from common import *
import functools
NUMU=re.compile(r'(?<![A-Za-z\d.\-_])(\d+(?:,\d{3})*(?:\.\d+)?)(?:\s*[–\-~至]\s*(\d+(?:\.\d+)?))?\s*(元|角|%|％|‰|mm|毫米|cm|厘米|小时|分钟|秒|kg|公斤|吨|倍|个月|年|天|周|棵|株|件|台|条|个|项|种|篇|分|s\b|h\b|min\b)?')
CITE=re.compile(r'\[([^\[\]]+)\]')
ART={'estimates':'est.estimates','unitcost':'est.estimates','timewindow':'est.estimates','errorbudget':'est.estimates','payback':'est.estimates','economics':'r_econ.data','agronomy':'r_agro.data','landscape':'r_landscape.data','patents':'r_patent.data','patent':'r_patent.data','analogies':'r_analogy.data','frame':'problem.frame','plan':'valid.plan','ranking':'judges.ranking','novelty':'novelty.novelty','pool':'pool.pool','grid':'qd.grid','tcus':'tcu.tcus','insights':'insight.insights','selection':'select.selection','card_estimates':'cards.card_estimates','cards':'cards.cards','intake':'intake.intake','space':'space.space','axes':'axes.axes'}
def fl(x): return '%g'%float(x.replace(',',''))
@functools.lru_cache(None)
def text(run,name):
    try: return json.dumps(art(run,name+'.json'),ensure_ascii=False)
    except Exception: return ''
@functools.lru_cache(None)
def pairs(run,name):
    """(value, unit) pairs and bare values that occur in one artifact"""
    P,B=set(),set()
    for m in NUMU.finditer(text(run,name)):
        for g in (m.group(1),m.group(2)):
            if g: B.add(fl(g)); P.add((fl(g),(m.group(3) or '').replace('％','%')))
    for m in re.finditer(r'\d+(?:\.\d+)?',text(run,name)): B.add(fl(m.group(0)))
    return P,B
ALL=tuple(sorted(set(ART.values())))
SYN={'毫米':'mm','厘米':'cm','公斤':'kg','株':'棵','s':'秒','h':'小时','min':'分钟'}
def supported(run,names,v,u):
    c=lambda x:SYN.get(x,x)
    for n in names:
        P,B=pairs(run,n)
        if any(p==v and c(q)==c(u) for p,q in P): return True
        if n in('est.estimates','judges.ranking','qd.grid','cards.card_estimates','select.selection') and u not in('角','‰','周','个月'):   # structured artifacts keep the unit in the key
            if v in B or (u=='%' and '%g'%(float(v)/100) in B): return True
    return False
def sentences(s): return [x for x in re.split(r'(?<=[。；！？])',s) if x.strip()]
def segments(nv):
    yield 'cover',nv['cover']['title'],[]
    yield 'sum',nv['summary']['answer'],[]
    for m in nv['summary']['messages']: yield 'sum',m['head']+'。'+m['body'],m.get('refs',[])
    yield 'sum',nv['summary']['next'],[]
    for k,c in nv['chapters'].items():
        yield k,c['title'],[]
        yield k,c['lead'],[]
        for p in c['points']: yield k,p,[]
def proposed_gates(run,nv):
    out=[]; order=list(art(run,'judges.ranking.json')['composite'])
    known=text(run,'r_econ.data')+text(run,'r_agro.data')+text(run,'r_landscape.data')+text(run,'r_patent.data')+text(run,'r_analogy.data')
    for sec,s,refs in segments(nv):
        for sent in sentences(s):
            cites=CITE.findall(sent)+refs; plain=CITE.sub('',sent)
            names=tuple(sorted({ART[w] for c in cites for w in re.findall(r'[a-z_]+',c) if w in ART})) or ALL
            for m in NUMU.finditer(plain):
                u=(m.group(3) or '').replace('％','%')
                if not u: continue
                for g in (m.group(1),m.group(2)):
                    if g and not supported(run,names,fl(g),u): out.append(('number_bound',sec,g+u+('' if names==ALL else ' @'+','.join(names))))
            for c in cites:
                for i in re.findall(r'\b(?:F\d{2,4}|PT\d{3}|R\d{2}|PARAM-\d{3})\b',c):
                    if '"'+i+'"' not in known: out.append(('citation_exists',sec,i))
            m=re.search(r'(?:排|综合分)?前([两二三四五]|\d)位?(?:的是|名是|是|的概念[（(])?',plain)
            ids=re.findall(r'\b[TXNSQ]\d{2}\b',plain)
            if m and ids:
                n={'两':2,'二':2,'三':3,'四':4,'五':5}.get(m.group(1)) or int(m.group(1))
                if '综合' in plain or '排前' in plain:
                    got=ids[:n]
                    if set(got)!=set(order[:n]): out.append(('rank_statement',sec,'top-%d stated %s, ranking %s'%(n,got,order[:n])))
    return sorted(set(out))
