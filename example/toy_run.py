"""A small invented run. Nothing here is output of the engine; the five input values of the error budget are those shown in Figure 4."""
SCRIPT = '''import json, math
terms = {"position": 0.30, "bark": 0.55, "tracking": 0.20, "deformation": 0.20, "noise": 0.10}
total = math.sqrt(sum(v * v for v in terms.values()))
print(json.dumps({"params": {k: {"value": v, "src": "assumption"} for k, v in terms.items()}, "total_mm": round(total, 2)}))
'''
ESTIMATE = {'params': {k: {'value': v, 'src': 'assumption'} for k, v in
                       {'position': .30, 'bark': .55, 'tracking': .20, 'deformation': .20, 'noise': .10}.items()}, 'total_mm': 0.50}
RESEARCH = {'facts': [{'id': 'F01', 'text': '人工割胶每株用时 30 秒'}, {'id': 'F02', 'text': '刀片寿命 200 小时'}]}
# "Tapping by hand takes 30 seconds per tree." / "A blade lasts 370 hours." The second figure is invented.
REPORT = ['人工割胶每株用时 30 秒。', '刀片寿命 370 小时。']
ARTIFACTS = {'research': RESEARCH, 'report': REPORT}
# every reason starts with "versus <ID>: <ID>", the pattern of the incident described in Section 3
REASONS = [f'对X{i:02d}：T03{t}' for i, t in enumerate(['力反馈更直接', '结构更简单', '单株成本低', '换刀更快', '夜间可用', '不伤树皮', '续航更长', '部件通用'], 10)]
# "the first of its kind"; on the report list, not on the narrative list
PHRASE = ['本方案为行业首创。']
LABELS = {'T01': 'new principle', 'T02': 'new principle'}
QUERIES = [{'concept': 'T01', 'q': 'rubber tapping force feedback cutting'}, {'concept': 'T02', 'q': 'tomato harvesting robot dual blade'}]
EXECUTED = {q['q'] for q in QUERIES}
CATEGORY = ['割胶', 'rubber tapping', 'latex']
