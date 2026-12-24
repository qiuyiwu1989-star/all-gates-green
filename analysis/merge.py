"""Joins the shards into 02_report_faults.json and 03_judge_faults.json"""
import json,glob,collections
R={}
for f in sorted(glob.glob('parts/02_*.json')):
    for k,v in json.load(open(f)).items():
        if not isinstance(v,dict): R[k]=v; continue
        a=R.setdefault(k,dict(sites=v['sites'],n=0,D=0,U=0,P=0,by={}))
        for x in('n','D','U','P'): a[x]+=v[x]
        for x,y in v['by'].items(): a['by'][x]=a['by'].get(x,0)+y
json.dump(R,open('02_report_faults.json','w'),ensure_ascii=False,indent=1)
G={'archive':{},'inject':{}}
for f in sorted(glob.glob('parts/03_*.json')):
    d=json.load(open(f)); G['archive']=d['archive']
    for k,v in d['inject'].items():
        if k.endswith('|clean'): G['inject'][k]=v; continue
        a=G['inject'].setdefault(k,dict(n=0,detected=0,by={},top8_sum=0))
        for x in('n','detected','top8_sum'): a[x]+=v[x]
        for x,y in v['by'].items(): a['by'][x]=a['by'].get(x,0)+y
for v in G['inject'].values():
    if 'top8_sum' in v: v['top8_overlap']=v['top8_sum']/v['n']
json.dump(G,open('03_judge_faults.json','w'),ensure_ascii=False,indent=1)
