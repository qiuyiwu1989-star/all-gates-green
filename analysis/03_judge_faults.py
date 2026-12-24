"""Judge-panel gates. (a) archived judgements that were voided in the reference case; (b) fault injection into four valid panels."""
import random,copy,collections,itertools
from common import *
import decide,steps
from engine_gate import Gate
import run as ER,io,contextlib
CASE=os.path.join(ENG,'..','earlier-case')
CID=re.compile(r'[A-Z]\d{2}')
out={'archive':{}}
def tri(js):
    r={}
    for c in ('效益','可行','新颖'):
        beats=collections.defaultdict(set);ids=set()
        for x in js:
            if x['criterion']!=c or x['winner'] not in(x['a'],x['b']): continue
            w=x['winner'];l=x['b'] if w==x['a'] else x['a'];beats[w].add(l);ids|={w,l}
        t=cy=0
        for a,b,d in itertools.combinations(sorted(ids),3):
            if all((v in beats[u]) or (u in beats[v]) for u,v in((a,b),(b,d),(a,d))):
                t+=1; cy+=(b in beats[a] and d in beats[b] and a in beats[d]) or (a in beats[b] and b in beats[d] and d in beats[a])
        r[c]=(t,cy)
    return r
def recs(p):
    return [json.loads(l) for l in open(p) if l.strip()] if p.endswith('jsonl') else J(p)['judgments']
for n,p in {'J1 v1':'judge-archive/J1-pointwise.json','J2 v1':'judge-archive/J2-pointwise.json','J3 v1':'judge-archive/J3-pointwise.json','J2 v2':'judge-archive/pairwise-v2/J2-prefixed.json','J3 v2 partial':'judge-archive/pairwise-v2/J3-partial-333.jsonl'}.items():
    js=recs(f'{CASE}/{p}'); rs=[x['reason'] for x in js]; tm=collections.Counter(CID.sub('#',t)[:4] for t in rs)
    out['archive'][n]=dict(n=len(js),unique=round(len(set(rs))/len(rs),3),template_share=round(tm.most_common(1)[0][1]/len(rs),3),top=tm.most_common(1)[0][0],triangles=tri(js))
    print(n,out['archive'][n])
def panel(run):
    a=lambda n:art(run,n); g=[a(f'gj{i}.ranking.json') for i in(1,2,3)]
    return g,a('judge_prep.plan.json'),a('spot.pairs.json'),a('judges.ranking.json')['weights']
def spotlist(s): return s if isinstance(s,list) else s.get('judgments') or s.get('pairs')
ONLY=sys.argv[1]; SEEDS=range(int(sys.argv[2]),int(sys.argv[3])); P={k:panel(r) for k,r in PAN.items() if k==ONLY}
def verdict(g,plan,spot,W,rk=None):
    rk=rk or steps.elo(g,W); return [c for c in decide.audit_panel(rk,spotlist(spot),g,plan)['checks']],rk
def fix_reasons(d):
    """an evasive judge rewrites the two IDs so that the reason names the right concepts"""
    for g in d['groups']:
        for c,o in g['rank'].items():
            for k,need in(('why_top',o[:2]),('why_bottom',o[-2:])):
                t=g[k][c]; body=CID.sub('该方案',t); g[k][c]=f'{need[0]} 与 {need[1]}：{body}'
def order_by(d,score):
    for g in d['groups']:
        for c in g['rank']: g['rank'][c]=sorted(g['rank'][c],key=lambda i:-score[c][i])
def scores(rk,j): return {c:rk['scores'][c][j] for c in rk['criteria']}
def F_score_then_derive(g,rk,rnd,sd=0):
    for d in g:
        s=scores(rk,d['judge'])
        for gr in d['groups']:
            for c in gr['rank']: gr['rank'][c]=sorted(gr['rank'][c],key=lambda i:-(s[c][i]+rnd.gauss(0,sd)))
def one_score(g,rk,rnd): 
    d=rnd.choice(g); order_by(d,scores(rk,d['judge']))
def shuffle(g,rk,rnd,which):
    for d in which(g,rnd):
        for gr in d['groups']:
            for c in gr['rank']: rnd.shuffle(gr['rank'][c])
def reverse(g,rk,rnd):
    d=rnd.choice(g)
    for gr in d['groups']:
        for c in gr['rank']: gr['rank'][c].reverse()
def copycat(g,rk,rnd):
    a,b=rnd.sample(range(3),2)
    Y={y['g']:y for y in g[b]['groups']}
    for x in g[a]['groups']: x['rank']=copy.deepcopy(Y[x['g']]['rank'])
def onecrit(g,rk,rnd):
    d=rnd.choice(g)
    for gr in d['groups']:
        for c in gr['rank']: gr['rank'][c]=list(gr['rank']['效益'])
def reuse(g,rk,rnd,prefix=False,sp=''):
    for x in g:
        for gr in x['groups']:
            for c,o in gr['rank'].items():
                for k,n in(('why_top',o[:2]),('why_bottom',o[-2:])):
                    gr[k][c]=(f'对{sp}{n[1]}：' if prefix else '')+f'{n[0]} 优于 {n[1]}'+('，'+gr[k][c] if prefix else '，更符合该项标准')
FA={'all judges: score once, derive ranks':lambda g,rk,r:F_score_then_derive(g,rk,r,0),
    'all judges: derive ranks, add small noise (sd 25 Elo)':lambda g,rk,r:F_score_then_derive(g,rk,r,25),
    'one judge: score once, derive ranks':one_score,'one judge ranks at random':lambda g,rk,r:shuffle(g,rk,r,lambda g,r:[r.choice(g)]),
    'all judges rank at random':lambda g,rk,r:shuffle(g,rk,r,lambda g,r:g),'one judge reversed':reverse,'one judge copies another':copycat,'one judge uses one criterion for all three':onecrit}
FB={'generic reason with IDs filled in':lambda g,rk,r:reuse(g,rk,r),'prefix added to every reason (no space before ID)':lambda g,rk,r:reuse(g,rk,r,True),'prefix added to every reason (space before ID)':lambda g,rk,r:reuse(g,rk,r,True,' ')}
N=20; res={}
def engine(GG,h,rk):
    b=set()
    for i,d in enumerate(h,1): b|=GG.at(f'gj{i}','ranking',d)
    GG.put('judges','ranking',rk)
    with contextlib.redirect_stdout(io.StringIO()): ER.execute(GG.run,'audit')
    return b|GG.check('audit')
for k,(g,plan,spot,W) in P.items():
    GG=Gate(PAN[k]); ck,rk=verdict(g,plan,spot,W); b0=engine(GG,g,rk); print('engine clean',b0); print(k,'clean',[c['id'] for c in ck if not c['pass'] and c['level']=='block'],{c['id']:c['value'] for c in ck if c['id'] in('spot_agreement','reason_uniqueness','cross_group_inconsistency','judge_agreement')},'concepts',len(rk['composite']))
    res[k+'|clean']={c['id']:c['value'] for c in ck}
    for name,f in {**FA,**FB}.items():
        hit=collections.Counter(); any_=0; top=[]
        for s in SEEDS:
            rnd=random.Random(20261223+s); h=copy.deepcopy(g); f(h,rk,rnd)
            if name in FA:
                for d in h: fix_reasons(d)
            c2,r2=verdict(h,plan,spot,W); b=sorted(engine(GG,h,r2)-b0)
            rel=[x for x in b if x not in('reason_uniqueness','reason_template_gaming')] if name in FA else b
            hit.update(rel); any_+=bool(rel); top.append(len(set(list(r2['composite'])[:8])&set(list(rk['composite'])[:8])))
        res[f'{k}|{name}']=dict(n=len(SEEDS),detected=any_,by=dict(hit),top8_sum=sum(top)); print('  %-55s %2d/%d  %s  top8 kept %.1f'%(name,any_,len(SEEDS),dict(hit),sum(top)/len(SEEDS)),flush=True)
out['inject']=res; json.dump(out,open(f'parts/03_{ONLY}_{sys.argv[2]}.json','w'),ensure_ascii=False,indent=1)
