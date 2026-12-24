"""Re-execute every model-written estimate script in a write-confined sandbox and diff its output with the JSON the pipeline accepted."""
import subprocess,tempfile,shutil
from common import *
R={'R0':'R0','T1':'T1','T2':'T2','R1':REP['R1'],'R2':REP['R2']}
def flat(x,p=''):
    if isinstance(x,dict):
        for k,w in x.items(): yield from flat(w,p+'/'+str(k))
    elif isinstance(x,list):
        for i,w in enumerate(x): yield from flat(w,p+'/%d'%i)
    elif isinstance(x,(int,float)) and not isinstance(x,bool): yield p,x
def run(src,run_id):
    """the output path is redirected to the sandbox; nothing else in the script is changed"""
    d=os.path.realpath(tempfile.mkdtemp()); s=open(src,encoding='utf-8').read()
    s=re.sub(r'(["\'])/Users/[^"\']*/(?=[\w.]+\.json\1)',lambda m:m.group(1)+d+'/',s); s=re.sub(r'(["\'])/Users/[^"\']*/art/?\1',lambda m:m.group(1)+d+m.group(1),s)
    p=d+'/s.py'; open(p,'w',encoding='utf-8').write(s)
    prof=f'(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (subpath "{d}") (literal "/dev/null"))'
    r=subprocess.run(['sandbox-exec','-p',prof,'python3',p],cwd=d,capture_output=True,text=True,timeout=120)
    js=[f for f in glob.glob(d+'/**/*.json',recursive=True)]; out=None
    if js: out=J(js[0])
    else:
        try: out=json.loads(r.stdout[r.stdout.index('{'):])
        except Exception: pass
    return r.returncode,(r.stderr.strip().splitlines() or [''])[-1][:160],out
res={}
for k,r in R.items():
    b=f'{RUNS}/{r}/art/'
    for scr,js in [('est.script.py','est.estimates.json')]+[(f'cards.script.part{i}.py',f'cards.card_estimates.part{i}.json') for i in range(1,6)]+([('cards.script.py','cards.card_estimates.json')] if not os.path.exists(b+'cards.script.part1.py') else []):
        if not(os.path.exists(b+scr) and os.path.exists(b+js)): continue
        rc,err,out=run(b+scr,r); A=dict(flat(J(b+js))); 
        e=dict(rc=rc,err=err,leaves=len(A))
        if out is not None:
            B=dict(flat(out)); c=[x for x in A if x in B]; d=[x for x in c if abs(A[x]-B[x])>.01*max(abs(B[x]),1e-9)]
            e.update(common=len(c),differ=len(d),examples=[(x,A[x],B[x]) for x in d[:6]])
        res[f'{k}|{scr}']=e; print(k,scr,json.dumps(e,ensure_ascii=False)[:700])
json.dump(res,open('04_rerun_estimates.json','w'),ensure_ascii=False,indent=1)
