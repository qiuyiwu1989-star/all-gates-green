"""python3 verify_paper.py: recompute the paper's main numbers from data/ and compare them with the text."""
import collections, csv, json, os

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
J = lambda f: json.load(open(os.path.join(D, f), encoding='utf-8'))
L, R, G, X, E, F = [J(f) for f in ('01_logs.json', '02_report_faults.json', '03_judge_faults.json', '04_rerun_estimates.json', '05_evidence_novelty.json', '07_fixes.json')]
AU = list(csv.DictReader(open(os.path.join(D, '06_audit.csv'), encoding='utf-8')))
ok = [a for a in AU if a['accepted'] == 'yes']
S = lambda k: sum(v[k] for v in L.values())


def rep(op, k='D'):
    v = [R[f'{r}|{op}'] for r in ('R1', 'R2') if f'{r}|{op}' in R]
    return sum(x[k] for x in v), sum(x['n'] for x in v)


def ev(k): return E[k]['hit'], E[k]['n']


add = lambda xs: tuple(map(sum, zip(*xs)))
generic = add((v['detected'], v['n']) for k, v in G['inject'].items() if k.endswith('|generic reason with IDs filled in'))
form = add([rep('forbidden claim'), rep('dangling citation'), rep('dangling summary ref'), generic] + [ev(k) for k in (
    'quote|one character changed', 'quote|attributed to another project', 'source|source id does not exist', 'novelty|closest patent does not exist')])
meaning = add([rep(k) for k in ('invented number', 'borrowed number', 'tenfold error', 'unit swap', 'reversed comparison', 'concept swap', 'citation swap', 'paraphrased overclaim')] + [ev(k) for k in (
    'quote|quote cut to its first six characters', 'quote|quote replaced by another passage of the same project', 'quote|interpretation swapped with another unit',
    'source|source swapped for another valid source', 'source|value multiplied by ten', 'novelty|new principle relabelled as improvement',
    'novelty|known concept relabelled as new principle, with the required phrases', 'novelty|closest patent swapped for another real patent', 'novelty|feature lists of two concepts exchanged')])
inj = [v for k, v in R.items() if isinstance(v, dict) and 'forbidden' not in k]
fails = collections.Counter()
for v in L.values(): fails.update(v['fails'])
ref = J('08_refused_script_runs.json')
N = J('10_novelty_repeat.json')
new = lambda k: N[k]['levels']['new principle']
CHECKS = [
    ('5.1', 'check events / sent back / gate results / failures', (S('check_events'), S('rejected'), S('gate_evals'), sum(fails.values())), (299, 81, 765, 104)),
    ('5.2', 'flags / confirmed / major / upstream', (len(AU), len(ok), sum(a['severity'] == 'major' for a in ok), sum(a['origin'] == 'upstream' for a in ok)), (59, 46, 17, 14)),
    ('5.2', 'confirmed in R1 and R2', tuple(sum(a['report'] == r for a in ok) for r in ('R1', 'R2')), (20, 26)),
    ('5.3', 'faults of form or existence detected', form, (629, 691)),
    ('5.3', 'faults of meaning detected', meaning, (3, 2862)),
    ('5.4', 'template share on the archived file, before and after', (F['archive|J2 v2 prefixed']['share_old'], F['archive|J2 v2 prefixed']['share_new']), (0.029, 0.98)),
    ('5.4', 'new principles without a query naming the category, R1 and R2', tuple(E[f'{r}|queries']['np_no_rubber_query'] for r in ('R1', 'R2')), (19, 27)),
    ('5.5', 'values that differ from the script, T2 and R2', tuple(X[f'{r}|est.script.py']['differ'] for r in ('T2', 'R2')), (6, 4)),
    ('5.5', 'refused attempts to run the script', (sum(v for k, v in ref.items() if k != 'note'),), (13,)),
    ('5.6', 'report faults injected / upstream list / binding gates', (sum(v['n'] for v in inj), sum(v['U'] for v in inj), sum(v['P'] for v in inj)), (2074, 125, 897)),
    ('5.6', 'novelty step repeated: queries naming the category / new principles, before and after', (N['before']['queries_naming_category'], N['after']['queries_naming_category'], new('before'), new('after')), (72, 152, 53, 45)),
]
if __name__ == '__main__':
    bad = 0
    for sec, what, got, want in CHECKS:
        same = tuple(got) == want; bad += not same
        print(f'{"ok  " if same else "DIFF"} {sec}  {what}: {", ".join(map(str, got))}' + ('' if same else f'   (paper: {want})'))
    raise SystemExit(bad)
