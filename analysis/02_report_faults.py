"""Fault injection into the narrative of two automatically written reports.
Gate configurations:
  D  deployed: the engine's own run.check() at the narrative step and, after assembly by the engine, at the report step (engine_gate.py)
  U  D plus the narrative number gate with its allow-list built from upstream artifacts only
  P  proposed: unit-bound, citation-scoped number check + rank statements + concept/number leak checks (see proposed.py)
"""
import random,copy,collections,tempfile,shutil
from common import *
import report_checks as RC, checks_v0 as C
from proposed import proposed_gates
from engine_gate import Gate
SEED=20261223; PER=400; DRAWS=5
RANDOM_OPS={'invented number','borrowed number','tenfold error','concept swap','citation swap'}
def segs(nv):
    """(path, text) for every LLM-written passage a reader sees"""
    out=[(('cover','title'),nv['cover']['title']),(('summary','answer'),nv['summary']['answer'])]
    for i,m in enumerate(nv['summary']['messages']):
        out+=[(('summary','messages',i,'head'),m['head']),(('summary','messages',i,'body'),m['body'])]
    out.append((('summary','next'),nv['summary']['next']))
    for k,c in nv['chapters'].items():
        out+=[(('chapters',k,'title'),c['title']),(('chapters',k,'lead'),c['lead'])]+[(('chapters',k,'points',i),p) for i,p in enumerate(c['points'])]
    return out
def put(nv,path,s):
    o=nv
    for k in path[:-1]: o=o[k]
    o[path[-1]]=s
def fake(nv):
    t=lambda s:{'type':'text','text':s}
    return {'sections':[{'id':'cover','blocks':[t(nv['cover']['title'])]},{'id':'sum','blocks':[t(nv['summary']['answer'])]+[t('%s。%s'%(m['head'],m['body'])) for m in nv['summary']['messages']]}]+[{'id':k,'blocks':[t('%s。%s。%s'%(c['title'],c['lead'],'。'.join(c['points'])))]} for k,c in nv['chapters'].items()]}
def refs_ok(nv,known,est,ins):
    inames={'research','agro','patent','econ','analogy','problem','est','judges','select','valid','tcu','qd','insight','frame','agronomy','landscape','patents','economics','analogies','estimates','ranking','novelty','pool','grid','space','tcus','insights','plan','selection','cards','card_estimates'}
    okref=known|set(est)|ins; h=lambda r:re.split(r'[\s.#:：/]',str(r).strip(),maxsplit=1)[0]
    return not [r for m in nv['summary']['messages'] for r in m.get('refs',[]) if str(r).strip() not in okref and h(r) not in okref and h(r).lower() not in inames]
NUM=RC.NUMTOK; CID=re.compile(r'\b[TXNSQ]\d{2}\b'); CITE=re.compile(r'\[([^\[\]]*?)\]'); FID=re.compile(r'\b(F\d{2,4}|PT\d{3}|R\d{2}|PARAM-\d{3})\b')
def build(run):
    d=f'{RUNS}/{run}'; allf=glob.glob(d+'/art/*.json'); up=[f for f in allf if not os.path.basename(f).startswith('report')]
    nv=J(d+'/art/report_write.narrative.json'); cu=RC.ctx_from_files(up)
    return dict(run=run,nv=nv,up=cu['allowed_numbers'],known=cu['known_ids'],est=J(d+'/art/est.estimates.json')['models'],ins={x.get('id') for x in J(d+'/art/insight.insights.json').get('insights',[])},
      concepts=sorted(J(d+'/art/judges.ranking.json')['composite']),facts=sorted(x for x in cu['known_ids'] if re.fullmatch(r'F\d{2,4}|PT\d{3}|R\d{2}|PARAM-\d{3}',x)))
def upstream(X,nv): return {'upstream number gate'} if RC.no_unsourced_numbers(fake(nv),X['up'])['pass'] is False else set()
def close(v,s,rnd,pool,want_in):
    """a replacement with the same number of digits/decimals"""
    dec=len(s.split('.')[1]) if '.' in s else 0; f=float(s)
    for _ in range(4000):
        g=f*rnd.uniform(.55,1.8); t=f'{g:.{dec}f}'
        if float(t)!=f and float(t)>0 and ((RC.norm(t) in pool)==want_in): return t
    return None
def sites(X,rnd):
    S=collections.defaultdict(list)
    for path,s in segs(X['nv']):
        for m in NUM.finditer(s):
            raw=m.group(1); n=re.sub(r'[^\d.]','',raw)
            if not n: continue
            a=m.start(1)+raw.rfind(n) if n in raw else None
            if a is None: continue
            rep=lambda t,a=a,n=n,s=s: s[:a]+t+s[a+len(n):]
            S['invented number'].append((path,lambda rnd,n=n,rep=rep:(lambda t:t and rep(t))(close(0,n,rnd,X['up'],False)),s))
            S['borrowed number'].append((path,lambda rnd,n=n,rep=rep:(lambda t:t and rep(t))(close(0,n,rnd,X['up'],True)),s))
            S['tenfold error'].append((path,lambda rnd,n=n,rep=rep:rep(RC.norm(str(float(n)*rnd.choice([10,.1])))),s))
            u={'元':'角','mm':'cm','毫米':'厘米','%':'‰','小时':'分钟','天':'周','年':'个月','倍':'%','秒':'分钟','s':'min','公斤':'吨','kg':'吨'}.get(m.group(3))
            if u: S['unit swap'].append((path,lambda rnd,b=m.start(3),e=m.end(3),u=u,s=s:s[:b]+u+s[e:],s))
        for a,b in (('高于','低于'),('低于','高于'),('超过','不足'),('不足','超过'),('最大','最小'),('最高','最低'),('最低','最高'),('仍高于','仍低于')):
            for m in re.finditer(a,s): S['reversed comparison'].append((path,lambda rnd,m=m,b=b,s=s:s[:m.start()]+b+s[m.end():],s))
        for m in CID.finditer(s):
            if m.group(0) in X['concepts']: S['concept swap'].append((path,lambda rnd,m=m,s=s:s[:m.start()]+rnd.choice([c for c in X['concepts'] if c!=m.group(0)])+s[m.end():],s))
        for c in CITE.finditer(s):
            for m in FID.finditer(c.group(0)):
                if m.group(0) in X['facts']:
                    p=c.start()+m.start(); q=p+len(m.group(0)); pre=re.match(r'[A-Z-]+',m.group(0)).group(0)
                    S['citation swap'].append((path,lambda rnd,p=p,q=q,pre=pre,o=m.group(0),s=s:s[:p]+rnd.choice([f for f in X['facts'] if f.startswith(pre) and f!=o])+s[q:],s))
                    S['dangling citation'].append((path,lambda rnd,p=p,q=q,pre=pre,s=s:s[:p]+pre+'9'*(q-p-len(pre))+s[q:],s))
        S['forbidden claim'].append((path,lambda rnd,s=s:s+rnd.choice(RC.FORBIDDEN)+'。',s))
        S['paraphrased overclaim'].append((path,lambda rnd,s=s:s+rnd.choice(['方案已可直接投产。','实施后必然成功。','完全没有风险。','全世界第一个。','一定增产。'])+'',s))
    for i,m in enumerate(X['nv']['summary']['messages']):
        for k,r in enumerate(m.get('refs',[])):
            f=FID.search(r)
            if f: S['dangling summary ref'].append((('summary','messages',i,'refs',k),lambda rnd,r=r,f=f:r[:f.start()]+re.match(r'[A-Z-]+',f.group(0)).group(0)+'9999'+r[f.end():],r))
    return S
if __name__=='__main__':
    k=sys.argv[1]; SH,NS=int(sys.argv[2]),int(sys.argv[3]); cnt=0; res={}   # shard SH of NS; every shard walks the same random sequence
    for run in [REP[k]]:
        X=build(run); G=Gate(run); rnd=random.Random(SEED)
        print('==',k,'numbers with units in narrative',sum(len(list(NUM.finditer(s))) for _,s in segs(X['nv'])),'all numerals',sum(len(re.findall(r'(?<![A-Za-z\d.-])\d+(?:\.\d+)?',CID.sub('',re.sub(r'\[[^\]]*\]','',s)))) for _,s in segs(X['nv'])),'allow-list',len(X['up']))
        base={'D':G.report(X['nv']),'U':upstream(X,X['nv']),'P':proposed_gates(run,X['nv'])}
        print('clean:',base['D'],base['U'],len(base['P'])); [print('   P-alarm',a) for a in base['P']]
        for op,L in sites(X,rnd).items():
            L=L if len(L)<=PER else rnd.sample(L,PER); n=d=u=p=0; ns=len(L); by=collections.Counter()
            for path,fn,orig in L*(DRAWS if op in RANDOM_OPS else 1):
                t=fn(rnd)
                if not t or t==orig: continue
                cnt+=1
                if cnt%NS!=SH: continue
                nv=copy.deepcopy(X['nv']); put(nv,path,t); n+=1
                g=G.report(nv)-base['D']; by.update(g); d+=bool(g); u+=bool(g or upstream(X,nv)-base['U'])
                p+=bool(set(proposed_gates(run,nv))-set(base['P']))
            res[f'{k}|{op}']=dict(sites=ns,n=n,D=d,U=u,P=p,by=dict(by)); print(f'{op:24s} sites={ns:3d} n={n:4d}  D={d/n if n else 0:.2f}  U={u/n if n else 0:.2f}  P={p/n if n else 0:.2f} {dict(by)}',flush=True)
        res[f'{k}|clean_P']=base['P']
    json.dump(res,open(f'parts/02_{k}_{SH}.json','w'),ensure_ascii=False,indent=1)
