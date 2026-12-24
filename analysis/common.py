import json,glob,os,sys,re
HERE=os.path.dirname(os.path.abspath(__file__)); ENG=os.path.join(HERE,'..','private','engine')
RUNS=os.path.join(HERE,'..','private','runs')
sys.path[:0]=[os.path.join(ENG,'checks'),os.path.join(ENG,'runtime')]
REP={'R1':'R1','R2':'R2'}
PAN={'R0':'R0','T2':'T2','R1':REP['R1'],'R2':REP['R2']}
def J(p): return json.load(open(p,encoding='utf-8'))
def art(r,n): return J(f'{RUNS}/{r}/art/{n}')
