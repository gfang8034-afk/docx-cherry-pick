"""Real Word regression for ordered positioning; only synthetic documents."""
import json
import sys
import tempfile
from pathlib import Path
from docx import Document

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from engine.skill import make_diff,analyze,apply
from shared.docx_io import inspect,digest

(ROOT/'tmp').mkdir(exist_ok=True)
folder=Path(tempfile.mkdtemp(prefix='position-',dir=ROOT/'tmp'))
for role in 'ABH':
    doc=Document()
    doc.core_properties.author=doc.core_properties.last_modified_by='Synthetic Fixture'
    if role=='H':doc.add_paragraph('仅目标保留的说明')
    for section in (1,2):
        doc.add_heading(f'第{section}章 采购要求',level=1)
        doc.add_paragraph('交货期为75天' if role=='B' and section==2 else '交货期为60天')
        table=doc.add_table(rows=2,cols=2)
        for row,pair in zip(table.rows,[('项目','要求'),('交货期','75天' if role=='B' and section==2 else '60天')]):
            for cell,value in zip(row.cells,pair):cell.text=value
    doc.add_heading('第三章 独立修改',level=1)
    doc.add_paragraph({'A':'保证金1万元','B':'保证金2万元','H':'保证金免收'}[role])
    doc.save(folder/(role+'.docx'))
paths={r:folder/(r+'.docx') for r in 'ABH'}
hashes={r:digest(p) for r,p in paths.items()}
diff=make_diff(paths['A'],paths['B'],folder)
plan=analyze(diff['diff'],paths['H'])
selected=[x for x in plan['items'] if x['status']=='可应用']
assert len(selected)==2,[(x['before'],x['status'],x['reason']) for x in plan['items']]
assert all('第2章' in x['chapter'] and '第2章' in x['target_location'] for x in selected)
assert len({x['target_index'] for x in selected})==2
assert all(x['status']!='可应用' for x in plan['items'] if '保证金' in x['before'])
# Apply only the paragraph. The table change is deliberately unchecked.
chosen=next(x for x in selected if x['before']=='交货期为60天')
result=apply(diff['diff'],paths['H'],[chosen['id']],folder,plan['target_sha256'],plan['proof'])
expected=list(inspect(paths['H'])[3])
expected[8]='交货期为75天'
assert inspect(result['output'])[3]==expected,(inspect(result['output'])[3],expected)
assert {r:digest(p) for r,p in paths.items()}==hashes
report=dict(status='passed',selected=[chosen['id']],duplicate_paragraphs=True,identical_tables=True,
            shifted_target=True,independent_conflict_preserved=True,unchecked_table_preserved=True,inputs_unchanged=True)
(folder/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(report,ensure_ascii=False))
