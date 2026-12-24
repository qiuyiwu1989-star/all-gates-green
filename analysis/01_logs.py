"""Run-log statistics: usage, gate evaluations, first-pass failures by gate. Reads engine/runs only."""
import json,collections,os
B=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','private','runs')
RUNS={'R0':'R0','T1':'T1','T2':'T2','T3':'T3','R1':'R1','R2':'R2'}
J=lambda r:[json.loads(l) for l in open(f'{B}/{RUNS[r]}/{r and "events.jsonl"}')]
out={}
t2ev=len(J('T2'));t2us=sum(1 for _ in open(f"{B}/{RUNS['T2']}/usage.jsonl"));t2tl=sum(1 for _ in open(f"{B}/{RUNS['T2']}/tools.jsonl"))
seen=collections.Counter()
for k,r in RUNS.items():
    ev=J(k); us=[json.loads(l) for l in open(f'{B}/{r}/usage.jsonl')]
    tl=sum(1 for _ in open(f'{B}/{r}/tools.jsonl')) if os.path.exists(f'{B}/{r}/tools.jsonl') else None
    if k=='T3': ev,us,tl=ev[t2ev:],us[t2us:],tl-t2tl      # T3 is a copy of T2 with four nodes re-run
    ch=[e for e in ev if e['ev']=='check']
    c=collections.Counter();f=collections.Counter();fn=collections.defaultdict(set); rej=0
    for e in ch:
        bad=False
        for x in e.get('check') or []:
            i,p=x[0],x[1]; c[i]+=1
            if p is False: f[i]+=1; fn[i].add(e['node']); bad=True
        rej+=bad
    out[k]=dict(run=r,tokens=sum(u['tokens'] or 0 for u in us),model_calls=sum(1 for u in us if u['model']!='script'),tools=tl,check_events=len(ch),any_gate_failed=rej,rejected=sum('不通过' in e['text'] for e in ch),
      gate_evals=sum(c.values()),gate_ids=len(c),fails=dict(f.most_common()),nodes={i:sorted(v) for i,v in fn.items()},
      by_model=dict(collections.Counter({m:sum(u['tokens'] or 0 for u in us if u['model']==m) for m in {u['model'] for u in us}})))
    print(k,json.dumps(out[k],ensure_ascii=False))
tot=collections.Counter()
for v in out.values(): tot.update(v['fails'])
print('TOTAL',sum(v['check_events'] for v in out.values()),sum(v['rejected'] for v in out.values()),sum(v['gate_evals'] for v in out.values()),tot.most_common())
json.dump(out,open('01_logs.json','w'),ensure_ascii=False,indent=1)
