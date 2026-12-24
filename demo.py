"""python3 demo.py: five gates, before and after repair, on a small invented run."""
from example import toy_run as t
from gates import after as A, before as B

ROWS = [
    ('Invented number (370 hours) in the report', B.unsourced_numbers(t.REPORT, B.allowed_numbers(t.ARTIFACTS)), A.unsourced_numbers(t.REPORT, A.allowed_numbers(t.ARTIFACTS))),
    ('Judge starts every reason with the same words', B.template_share(t.REASONS) > .30, A.template_share(t.REASONS) > .30),
    ('Forbidden phrase in the narrative', B.forbidden_phrases(t.PHRASE), A.forbidden_phrases(t.PHRASE)),
    ('Novelty search about another product', B.novelty_searched(t.LABELS, t.QUERIES, t.EXECUTED), A.novelty_searched(t.LABELS, t.QUERIES, t.EXECUTED, t.CATEGORY)),
    ('Result that the script does not produce', not B.estimate_ok(t.SCRIPT, t.ESTIMATE), A.estimate_mismatches(t.SCRIPT, t.ESTIMATE)),
]
if __name__ == '__main__':
    print(f'{"Fault":47}{"Before":10}After')
    for name, b, a in ROWS:
        print(f'{name:47}{"caught" if b else "missed":10}{"caught" if a else "missed"}' + (f'   {a}' if a and a is not True else ''))
