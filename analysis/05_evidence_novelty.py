"""Evidence and novelty gates: (a) off-domain counter-example queries that really ran; (b) fault injection."""
import random,copy,collections
from common import *
import checks_v0 as C, steps
from engine_gate import Gate
rnd=random.Random(20261223); out={}
squash=lambda s:re.sub(r'\s+','',s)
# (a) what did the counter-example searches of the two rubber runs actually look for?
RUB=re.compile(r'割胶|橡胶|胶乳|乳胶|胶树|树皮|胶林|胶园|胶刀|rubber|latex|tapping|bark|hevea',re.I)
OFF=re.compile(r'番茄|西红柿|果梗|果实|采摘|温室|tomato|harvest|greenhouse|fruit|peduncle|picking',re.I)
for k in('R1','R2'):
    nov=art(REP[k],'novelty.novelty.json'); lv=nov['results']
    ce=[q for x in nov['scope'].get('in_category',[]) if x.get('kind')=='counterexample' for q in x.get('queries',[])]
    on=[q for q in ce if RUB.search(q['q'])]; off=[q for q in ce if OFF.search(q['q']) and not RUB.search(q['q'])]; neither=[q for q in ce if q not in on and q not in off]
    by=collections.defaultdict(list); [by[q['concept']].append(q) for q in ce]
    NP=[i for i,r in lv.items() if r['level']=='新原理']; allnew=[i for i in NP if by.get(i)]
    alloff=[i for i in allnew if all(q in off for q in by[i])]; noon=[i for i in allnew if not any(q in on for q in by[i])]
    out[k+'|queries']=dict(total=len(ce),names_rubber=len(on),names_harvesting_only=len(off),neither=len(neither),tomato=sum(bool(re.search('番茄|tomato',q['q'],re.I)) for q in ce),
        zero_hits=sum(not q.get('hits') for q in ce),new_principle=len(NP),np_with_queries=len(allnew),np_all_queries_offdomain=len(alloff),np_no_rubber_query=len(noon),levels=dict(collections.Counter(r['level'] for r in lv.values())),scope=dict(collections.Counter(r['scope_level'] for r in lv.values())),examples=[q['q'] for q in off[:6]])
    print(k,json.dumps(out[k+'|queries'],ensure_ascii=False))
# (b1) quotations
def evid(r):
    e=art(r,'lib_mine.evidence.json'); return e if isinstance(e,list) else e['projects']
Q=collections.Counter(); base={}
for k,r in {'T2':PAN['T2'],'R1':REP['R1']}.items():
    ev=evid(r); T=art(r,'tcu.tcus.json')['items']; full=art(r,'tcu.tcus.json'); GT=Gate(r); base[k]=GT.check('tcu')
    def ok(t): return not GT.at('tcu','tcus',{**full,'items':t})-base[k]
    pids=[p['project_id'] for p in ev]
    sites=[(i,j) for i,t in enumerate(T) for j,_ in enumerate(t.get('evidence',[]))]
    OPS={'one character changed':lambda e,t:e.update(quote=e['quote'][:len(e['quote'])//2]+'某'+e['quote'][len(e['quote'])//2+1:]),
      'attributed to another project':lambda e,t:e.update(project_id=rnd.choice([p for p in pids if p!=e['project_id']])),
      'quote cut to its first six characters':lambda e,t:e.update(quote=e['quote'][:6]),
      'quote replaced by another passage of the same project':lambda e,t:e.update(quote=rnd.choice([l[:30] for l in C.blob(next(p for p in ev if p['project_id']==e['project_id'])).split('\n') if len(l)>30 and e['quote'] not in l])),
      'interpretation swapped with another unit':lambda e,t:t.update(mechanism=rnd.choice([u for u in T if u['id']!=t['id']])['mechanism'])}
    for n,f in OPS.items():
        for i,j in sites:
            X=copy.deepcopy(T)
            try: f(X[i]['evidence'][j],X[i])
            except (IndexError,StopIteration): continue
            Q[n,'n']+=1; Q[n,'hit']+=not ok(X)
print(base); 
for n in dict.fromkeys(a for a,_ in Q): out['quote|'+n]=dict(n=Q[n,'n'],hit=Q[n,'hit']); print('quote',n,Q[n,'hit'],'/',Q[n,'n'])
# (b2) facts and their sources
S=collections.Counter()
for k in('R1','R2'):
    GF=Gate(REP[k])
    for a in('r_econ.data.json','r_agro.data.json'):
        D=art(REP[k],a); key='facts' if 'facts' in D else 'parameters'; ids=[s['id'] for s in D['sources']]
        nd_=a.split('.')[0]; b0=GF.check(nd_); print(k,a,'clean',b0,len(D[key]))
        for i,x in enumerate(D[key]):
            fld='source_id' if 'source_id' in x else 'source_ids'; cur=x.get(fld)
            if not cur: continue
            for n in('source id does not exist','source swapped for another valid source','value multiplied by ten'):
                X=copy.deepcopy(D); y=X[key][i]
                if n=='source id does not exist': y[fld]='S9999' if fld=='source_id' else ['S9999']
                elif n.startswith('source swapped'):
                    v=rnd.choice([z for z in ids if z!=(cur if fld=='source_id' else cur[0])]); y[fld]=v if fld=='source_id' else [v]
                else:
                    t=json.dumps(y,ensure_ascii=False); f='claim' if 'claim' in y else 'name'; y[f]=re.sub(r'\d+(?:\.\d+)?',lambda m:'%g'%(float(m.group(0))*10),str(y.get(f,'')),count=1)
                    if json.dumps(y,ensure_ascii=False)==t: continue
                S[n,'n']+=1; S[n,'hit']+=bool(GF.at(nd_,'data',X)-b0)
for n in dict.fromkeys(a for a,_ in S): out['source|'+n]=dict(n=S[n,'n'],hit=S[n,'hit']); print('source',n,S[n,'hit'],'/',S[n,'n'])
# (b3) novelty table of R2 (run.py lines 543-582, transcribed)
r=REP['R2']; N=art(r,'novelty.novelty.json'); ids=steps.passed_ids(art(r,'rules.result.json')); pool=steps.concepts_of(art(r,'pool.pool.json')); T=art(r,'tcu.tcus.json'); pts=art(r,'r_patent.data.json')['patents']
KN={x for p in pts for x in(p.get('id'),p.get('number'))}|{s['id'] for s in art(r,'r_landscape.data.json')['solutions']}|{a['id'] for a in art(r,'r_analogy.data.json')['analogies']}|{x for e in evid(r) for x in(e.get('project_id'),e.get('id'))}|{x['id'] for x in N['external_refs']}
KN={x for x in KN if x}; catp={x.get('project_id') for x in evid(r) if x.get('same_category') is True}
ran=set()
for f in glob.glob(f'{RUNS}/{r}/novelty/search-pack.*.json'): ran|={squash(q.get('q','')) for q in J(f).get('queries',[])}
pid={p.get('id') for p in pts}|{squash(p.get('number','')) for p in pts}
GN=Gate(r)
def gates(nov): return sorted(GN.at('novelty','novelty',nov))
print('novelty clean',gates(N))
def resum(n): n['summary']={**{k:0 for k in n['summary']},**collections.Counter(x['level'] for x in n['results'].values())}
def to(level,scope):
    def f(n,i): x=n['results'][i]; x.update(level=level,scope_level=scope); resum(n)
    return f
def known_to_new(n,i):
    x=n['results'][i]; x.update(level='新原理',scope_level='in_category_new_cross_unchecked',novel_features=x['features'][:1])
    if not str(x.get('note','')).startswith('反例检索'): x['note']='反例检索：未见。'+str(x.get('note',''))
    if '差别：' not in x['note']: x['note']+='差别：机构不同。'
    resum(n)
def swap_patent(n,i):
    x=n['results'][i]; o=[p['id'] for p in pts if p['id'] not in x['closest']]; x['closest']=[rnd.choice(o) if squash(str(c)) in pid else c for c in x['closest']]
def ghost(n,i): n['results'][i]['closest']=['PT999']+n['results'][i]['closest']
def swapnotes(n,i):
    j=rnd.choice([k for k,x in n['results'].items() if k!=i and x['level']==n['results'][i]['level']]); a,b=n['results'][i],n['results'][j]; a['features'],b['features']=b['features'],a['features']
NEW=[i for i,x in N['results'].items() if x['level']=='新原理']; OLD=[i for i,x in N['results'].items() if x['level']!='新原理']; PR=[i for i in NEW if N['results'][i]['scope_level']=='in_category_new_cross_prior']
def unseen(n,i): n['results'][i].update(scope_level='in_category_new_cross_none')
for n,(L,f) in {'new principle relabelled as improvement':(NEW,to('改进','in_category_known')),'known concept relabelled as new principle, with the required phrases':(OLD,known_to_new),'cross-domain precedent relabelled as "not seen"':(PR,unseen),'closest patent does not exist':(NEW,ghost),'closest patent swapped for another real patent':(NEW,swap_patent),'feature lists of two concepts exchanged':(NEW,swapnotes)}.items():
    by=collections.Counter(); hit=0
    for i in L:
        X=copy.deepcopy(N); f(X,i); g=gates(X); hit+=bool(g); by.update(g)
    out['novelty|'+n]=dict(n=len(L),hit=hit,by=dict(by)); print('novelty',n,hit,'/',len(L),dict(by))
json.dump(out,open('05_evidence_novelty.json','w'),ensure_ascii=False,indent=1)
