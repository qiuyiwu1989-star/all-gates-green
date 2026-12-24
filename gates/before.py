"""Five gates as they were when the paper's reports were produced.

Condensed from the engine: regular expressions, word lists, thresholds and decision rules are unchanged;
file handling is simplified and comments are translated. Word lists and patterns are Chinese because the reports are.
"""
import collections, json, re

UNIT = r'(?:元|%|％|mm|毫米|厘米|cm|小时|分钟|秒|kg|公斤|千克|吨|倍|年|株/人|株/小时|天|W|瓦|V|伏|dB|分贝)'
NUMTOK = re.compile(r'(?<![A-Za-z\d.-])([<>≤≥±~约]?\s*\d+(?:,\d{3})*(?:\.\d+)?)(?:\s*[–\-~至]\s*(\d+(?:\.\d+)?))?\s*(' + UNIT + r')')
# a number near one of these hedges ("estimated", "assumed", "about", "if", ...) is not checked
MARKERS = ['估计', '估算', '假设', '需要测', '待测', '推算', '约', '区间', '量级', '预计', '若', '如果', '按', '假定']
ID = re.compile(r'\b[A-Z]{1,2}\d{2}\b')  # defect: in Python 3, Chinese characters are word characters, so there is no \b in "较X12"
# defect: two steps, two lists
FORBIDDEN_NARRATIVE = ['可直接实施', '成功率100%', '成功率 100%', '零风险', '颠覆性', '保证增产']
FORBIDDEN_REPORT = FORBIDDEN_NARRATIVE + ['首创', '全球首次', '可以申请专利', '不侵权', '零伤树']


def norm(x):
    x = x.replace(',', '').strip('<>≤≥±~约 ')
    try:
        return '%g' % float(x)
    except ValueError:
        return x


def allowed_numbers(artifacts):
    """Every number in every artifact of the run. Defect: the report itself is one of the artifacts."""
    return {norm(m) for a in artifacts.values() for m in re.findall(r'\d+(?:\.\d+)?', json.dumps(a, ensure_ascii=False).replace(',', ''))}


def unsourced_numbers(sentences, allowed):
    bad = []
    for s in sentences:
        for m in NUMTOK.finditer(s):
            vals = [norm(m.group(1))] + ([norm(m.group(2))] if m.group(2) else [])
            if m.group(3) in ('%', '％'):  # 87.3% also matches 0.873
                vals = [v if v in allowed else ('%g' % (float(v) / 100) if re.match(r'^[\d.]+$', v) else v) for v in vals]
            ctx = s[max(0, m.start() - 20): m.end() + 12]
            if any(k in ctx for k in MARKERS) or all(v in allowed for v in vals):
                continue
            bad.append(m.group(0))
    return bad


def template_share(reasons, prefix_len=4):
    """Share of a judge's reasons that begin alike once concept identifiers are masked. The gate fails above 0.30."""
    c = collections.Counter(ID.sub('#', t)[:prefix_len] for t in reasons)
    return c.most_common(1)[0][1] / len(reasons)


def forbidden_phrases(sentences, step='narrative'):
    words = FORBIDDEN_NARRATIVE if step == 'narrative' else FORBIDDEN_REPORT
    return [w for s in sentences for w in words if w in s]


def novelty_searched(labels, queries, executed):
    """New-principle concepts without an executed counterexample query. Defect: nobody asks what the query was about."""
    ok = {q['concept'] for q in queries if q['q'] in executed}
    return [c for c, level in labels.items() if level == 'new principle' and c not in ok]


def estimate_ok(script_text, results):
    """Defect: a script must be present. It is not run."""
    return bool(script_text.strip()) and all(p.get('src') for p in results['params'].values())
