"""Runs the engine's own acceptance function, run.check(), on a scratch copy of a run. Nothing is written to the original run."""
import sys,os,shutil,tempfile,atexit,io,contextlib,json
from common import *
import run as ER, report_build as RB, report_checks as RC
_c={}; _f=RC.ctx_from_files
def _memo(files):  # same result as the original; unchanged files are parsed once
    a,k=set(),set(); names=None
    for p in files:
        s=os.stat(p); key=(p,s.st_mtime_ns,s.st_size)
        if _c.get(p,(None,))[0]!=key: _c[p]=(key,_f([p]))
        x=_c[p][1]; a|=x['allowed_numbers']; k|=x['known_ids']; names=x['known_names']
    return {'allowed_numbers':a,'known_ids':k,'known_names':names,'known_files':{os.path.basename(f) for f in files}}
RC.ctx_from_files=_memo
class Gate:
    def __init__(self,run_id):
        t=os.path.realpath(tempfile.mkdtemp()); atexit.register(shutil.rmtree,t,True); self.d=t+'/run'
        shutil.copytree(os.path.realpath(f'{RUNS}/{run_id}'),self.d); self.run=ER.Run(self.d); self.base={}
    def put(self,node,port,obj): ER.W(obj,self.run.art(node,port))
    def check(self,node):
        """set of blocking failures at one step"""
        with contextlib.redirect_stdout(io.StringIO()): ER.check(self.run,node)
        r=J(self.run.p(node,'checks.json')); onf={c['id']:c.get('on_fail','block') for c in self.run.N[node].get('checks',[])}
        return {'schema:'+k for k,v in r['schema'].items() if v not in('通过','有')}|{c['id'] for c in r['checks'] if c['pass'] is False and onf.get(c['id'],'retry')!='warn'}|({'checker_error'} if any(c['id']=='checker_error' for c in r['checks']) else set())
    def at(self,node,port,obj):
        self.put(node,port,obj); return self.check(node)
    def report(self,nv):
        """narrative step, then assembly by the engine, then the report step"""
        for f in('report.spec.json','report.report.json'):
            if os.path.exists(self.d+'/art/'+f): os.remove(self.d+'/art/'+f)
        a={'narrative|'+x for x in self.at('report_write','narrative',nv)}
        with contextlib.redirect_stdout(io.StringIO()): ER.execute(self.run,'report')
        return a|{'report|'+x for x in self.check('report')}
