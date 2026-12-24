"""The same five gates after repair. Only the differences from before.py are written out."""
import collections, json, os, re, subprocess, sys, tempfile
from . import before as B

ID = re.compile(r'\b[A-Z]{1,2}\d{2}\b', re.A)  # ASCII word boundary
FORBIDDEN = B.FORBIDDEN_REPORT                 # one list for every step
WRITTEN = ('report', 'insight')                # artifacts of the writing steps cannot vouch for themselves

unsourced_numbers = B.unsourced_numbers        # unchanged, including the exemption for hedged numbers


def allowed_numbers(artifacts):
    return B.allowed_numbers({k: v for k, v in artifacts.items() if not k.startswith(WRITTEN)})


def template_share(reasons, prefix_len=4):
    c = collections.Counter(ID.sub('#', t)[:prefix_len] for t in reasons)
    return c.most_common(1)[0][1] / len(reasons)


def forbidden_phrases(sentences, step=None):
    return [w for s in sentences for w in FORBIDDEN if w in s]


def novelty_searched(labels, queries, executed, category_terms):
    """An executed query counts only if it names the product category."""
    flat = lambda t: re.sub(r'\s+', '', t).lower()
    on = [q for q in queries if any(flat(t) in flat(q['q']) for t in category_terms)]
    return B.novelty_searched(labels, on, executed)


def leaves(x, p=''):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from leaves(v, f'{p}/{k}')
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, f'{p}/{i}')
    elif isinstance(x, (int, float)) and not isinstance(x, bool):
        yield p, x


def estimate_mismatches(script_text, results, tol=0.01):
    """Run the script and compare every number with the submitted results.

    The engine does this in a sandbox (no network, no child processes, writes confined to a temporary folder).
    This version has no sandbox: use it only with scripts you trust.
    """
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'estimate.py')
        with open(p, 'w', encoding='utf-8') as f:
            f.write(script_text)
        r = subprocess.run([sys.executable, '-I', p], cwd=d, capture_output=True, text=True, timeout=60)
    if r.returncode:
        return ['script does not run: ' + (r.stderr.strip().splitlines() or ['?'])[-1]]
    made = dict(leaves(json.loads(r.stdout)))
    return [f'{k}: submitted {v}, script gives {made.get(k)}' for k, v in leaves(results)
            if k not in made or abs(v - made[k]) > tol * max(abs(v), abs(made[k]), 1e-9)]
