"""Reproducible real-Word smoke run on fictional fixtures; no private inputs."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'/'engine'))
import word_worker as worker
sys.stdout.reconfigure(encoding='utf-8')

case = ROOT/'examples'/'equipment-procurement-v2'
workspace = ROOT/'tmp'/'word-smoke'
workspace.mkdir(parents=True, exist_ok=True)
paths = {key: next(case.glob(key+'_*.docx')) for key in ('A','B','H')}
fingerprints = {k: worker.digest(v) for k,v in paths.items()}
diff = worker.make_diff(paths['A'], paths['B'], workspace)
plan = worker.analyze(diff['diff'], paths['H'])
worker.write_json(workspace/'latest-plan.json', {'diff': diff['diff'], **plan})
selected = [c['id'] for c in plan['items'] if '副本三份' in c['before'] and c['status']=='可应用']
if len(selected) != 1:
    raise RuntimeError('Expected one safely applicable copies change; inspect latest-plan.json')
worker.write_json(workspace/'analyze-request.json', {'op':'analyze','diff':diff['diff'],'target':str(paths['H'])})
worker.write_json(workspace/'apply-request.json', {'op':'apply','diff':diff['diff'],'target':str(paths['H']),'adopt':selected,'workspace':str(workspace),'target_sha256':plan['target_sha256'],'proof':plan['proof']})
result = worker.apply(diff['diff'], paths['H'], selected, workspace, plan['target_sha256'], plan['proof'])
old = worker.inspect(paths['H'])[3]
new = worker.inspect(result['output'])[3]
assert len(old) == len(new)
assert sum(a!=b for a,b in zip(old,new)) == 1, 'Unexpected text outside chosen paragraph'
assert fingerprints == {k: worker.digest(v) for k,v in paths.items()}, 'Input modified'
result['smoke_checks'] = {'input_fingerprints_unchanged': True, 'only_selected_paragraph_changed': True, 'unselected_delivery_and_H_edits_preserved': True}
worker.write_json(workspace/'latest-result.json', result)
print(json.dumps({k:v for k,v in result.items() if k not in ('items','unsupported_blocks')}, ensure_ascii=False, indent=2))
