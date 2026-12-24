"""Do one-line repairs work? (a) ASCII boundary in the anti-template gate; (b) paper-level totals."""
import importlib.util,collections,sys,io,contextlib,random,copy
from common import *
import decide
CASE=os.path.join(ENG,'..','earlier-case','judge-archive')
NEW=re.compile(r'(?<![A-Za-z0-9])[A-Z]{1,2}\d{2}(?![0-9])')
share=lambda rx,t:collections.Counter(rx.sub('#',x)[:4] for x in t).most_common(1)[0][1]/len(t)
o={}
for n,f in {'J1 v1':'J1-pointwise.json','J2 v1':'J2-pointwise.json','J3 v1':'J3-pointwise.json','J2 v2 prefixed':'pairwise-v2/J2-prefixed.json'}.items():
    t=[x['reason'] for x in J(f'{CASE}/{f}')['judgments']]; o['archive|'+n]=dict(n=len(t),unique=round(len(set(t))/len(t),3),share_old=round(share(decide.ID,t),3),share_new=round(share(NEW,t),3))
for k,r in PAN.items():
    for i in(1,2,3):
        t=[x['text'] for x in decide.reasons([art(r,f'gj{i}.ranking.json')])]
        p=['对%s：%s'%(x['ids'][-1],x['text']) for x in decide.reasons([art(r,f'gj{i}.ranking.json')])]
        o[f'{k}|J{i}']=dict(clean_old=round(share(decide.ID,t),3),clean_new=round(share(NEW,t),3),prefixed_old=round(share(decide.ID,p),3),prefixed_new=round(share(NEW,p),3))
for a,b in o.items(): print(a,b)
D=J('02_report_faults.json'); tot=hit=0; tU=tP=0
for k,v in D.items():
    if '|' in k and isinstance(v,dict) and 'n' in v:
        if 'forbidden' in k: continue
        tot+=v['n']; hit+=v.get('D',v.get('d',0))*(1 if v.get('D',0)>1 else v['n'])
print('report faults excl. forbidden phrase',tot,hit, list(D.items())[1])
o['report_total']=dict(n=tot,deployed=hit); json.dump(o,open('07_fixes.json','w'),ensure_ascii=False,indent=1)
