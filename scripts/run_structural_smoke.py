"""Direct core regression with fictional paragraph/row insertions and deletions."""
import json
import sys
import tempfile
from pathlib import Path
from docx import Document
from docx.shared import Pt

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from engine.skill import make_diff,analyze,apply,write_json
from shared.docx_io import inspect,digest

parent=ROOT/'tmp/structural';parent.mkdir(parents=True,exist_ok=True)
run=Path(tempfile.mkdtemp(prefix='run-',dir=parent)).resolve()
reports=[]
for kind in ('insert_paragraph','delete_paragraph','insert_row','delete_row'):
    folder=run/kind;folder.mkdir()
    paths={}
    for role in 'ABH':
        doc=Document()
        doc.add_paragraph('目标独立首段' if role=='H' else '标准首段')
        if kind.endswith('_paragraph'):
            values=['边界甲','边界乙']
            if (kind=='insert_paragraph' and role=='B') or (kind=='delete_paragraph' and role!='B'):
                values.insert(1,'新增约束' if kind=='insert_paragraph' else '删除约束')
            for value in values:
                p=doc.add_paragraph(value)
                if value=='边界甲':p.runs[0].bold=True
                if role=='B' and value=='新增约束':p.runs[0].italic=True
        else:
            values=[('名称','要求'),('温度','10'),('期限','30')]
            if (kind=='insert_row' and role=='B') or (kind=='delete_row' and role!='B'):
                values.insert(2,('日志','保留'))
            table=doc.add_table(rows=len(values),cols=2)
            for cells,pair in zip(table.rows,values):
                for cell,value in zip(cells.cells,pair):
                    cell.text=value
                    if role=='B' and value=='日志':cell.paragraphs[0].runs[0].bold=True
        doc.add_paragraph('结束')
        doc.core_properties.author=doc.core_properties.last_modified_by='Synthetic Structure'
        paths[role]=folder/(role+'.docx');doc.save(paths[role])
    hashes={k:digest(p) for k,p in paths.items()}
    diff=make_diff(paths['A'],paths['B'],folder)
    plan=analyze(diff['diff'],paths['H'])
    write_json(folder/'plan.json',plan)
    chosen=[x['id'] for x in plan['items'] if x['status']=='可应用']
    print(kind,[(x['before'],x['after'],x['status']) for x in plan['items']],flush=True)
    assert len(chosen)==1,(kind,plan)
    result=apply(diff['diff'],paths['H'],chosen,folder,plan['target_sha256'],plan['proof'])
    actual=inspect(result['output'])
    expected=inspect(paths['B'])[3]
    expected[0]='目标独立首段'
    assert actual[3]==expected,(kind,actual[3],expected)
    assert actual[2]==inspect(paths['B'])[2]
    assert {k:digest(p) for k,p in paths.items()}==hashes
    reports.append(dict(kind=kind,output=str(result['output']),accepted=result['accepted_revision_count'],
                        expected_text_passed=True,expected_structure_passed=True,inputs_unchanged=True))
write_json(run/'report.json',reports)
write_json(parent/'latest.json',dict(run=str(run),cases=reports))
print(json.dumps(reports,ensure_ascii=False,indent=2))
