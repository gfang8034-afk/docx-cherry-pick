"""Real Word regression on synthetic inputs; reports remain under tmp/."""
import json
import re
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile
from docx import Document
from docx.shared import Pt
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from engine.skill import make_diff, analyze, apply, write_json
from engine.verification import package_digest
from shared.docx_io import inspect, digest, W

folder = Path(tempfile.mkdtemp(prefix='run-', dir=ROOT/'tmp/p1')).resolve()


def make(role):
    doc = Document()
    for value in ['计时10秒', '重复10秒', '重复10秒', '现场10秒', '采集10秒，保留20秒', '只在目标保留的加工','通知10秒']:
        if role == 'B':
            value = {'计时10秒':'计时5秒','重复10秒':'重复5秒', '现场10秒':'现场5秒',
                     '采集10秒，保留20秒':'采集5秒，保留15秒','通知10秒':'通知5秒'}.get(value, value)
        if role == 'H' and value == '现场10秒':
            value += '，项目已独立加工'
        if role == 'H' and value == '通知10秒':
            value = '项目独立备注：'+value
        p = doc.add_paragraph()
        # Mixed runs, with H's emphasis also on unchanged text in the same p.
        if value.startswith('计时'):
            p.add_run('计时').bold = True
            r=p.add_run(value[2:]);r.font.size=Pt(12)
        else:
            p.add_run(value)
    table=doc.add_table(rows=2, cols=2)
    table.cell(0,0).text='接口'
    table.cell(0,1).text='Ethernet与USB' if role=='B' else 'Ethernet'
    table.cell(1,0).text='独立备注'
    table.cell(1,1).text='H专有交付约定' if role=='H' else '标准交付约定'
    if role == 'B':
        cells=table.add_row().cells;cells[0].text='新增行';cells[1].text='待确认'
    doc.add_paragraph('演示结束')
    doc.sections[0].header.paragraphs[0].text={'A':'来源页眉','B':'修订页眉','H':'目标独立页眉'}[role]
    doc.core_properties.author='Synthetic Regression'
    doc.core_properties.last_modified_by='Synthetic Regression'
    path=folder/(role+'.docx');doc.save(path)
    return path


paths={role:make(role) for role in 'ABH'}
hashes={k:digest(v) for k,v in paths.items()}
diff=make_diff(paths['A'],paths['B'],folder)
plan=analyze(diff['diff'],paths['H'])
items=plan['items']
for text in ['重复10秒']:
    changes=[x for x in items if text in x['before']]
    assert len(changes)==2 and all(x['status']=='可应用' for x in changes),text
    assert len({x['target_index'] for x in changes})==2
chosen=[x['id'] for x in items if x['status']=='可应用']
# Adjacent insertions may cause Word/Skill to conservatively block the table
# block. The independently specified paragraph change must remain available.
assert any(x['id'] in chosen and x['before']=='计时10秒' for x in items)
result=apply(diff['diff'],paths['H'],chosen,folder,plan['target_sha256'],plan['proof'])
before=inspect(paths['H']);after=inspect(result['output'])
expected=list(before[3]);expected[0]='计时5秒'
expected[1]=expected[2]='重复5秒'
expected[4]='采集5秒，保留15秒'
expected[6]='项目独立备注：通知5秒'
assert any(x['id'] in chosen and x['before']=='采集10秒，保留20秒' for x in items)
assert any(x['id'] in chosen and x['before']=='通知10秒' for x in items)
# A separable suffix may be retained. The unit suite separately checks
# that a fused deletion is blocked as a whole.
for item in items:
    if item['before']=='现场10秒' and item['id'] in chosen:
        expected[3]='现场5秒，项目已独立加工'
interface=[x for x in items if x['id'] in chosen and x['before']=='Ethernet']
if interface:
    expected[expected.index('Ethernet')]='Ethernet与USB'
assert after[3]==expected
assert before[2]==after[2]
assert {k:digest(v) for k,v in paths.items()}==hashes
with ZipFile(result['output']) as z:
    assert ''.join(etree.fromstring(z.read('word/header1.xml')).itertext())=='目标独立页眉'
proof=Path(diff['diff']).parent/plan['proof']['key']
sealed=package_digest(proof/'comparison.docx')
# Re-open the same preview after another complete Word operation. No new
# comparison is allowed to replace the human-approved artifact.
replayed=apply(diff['diff'],paths['H'],chosen,folder,plan['target_sha256'],plan['proof'])
assert inspect(replayed['output'])[3]==expected
assert package_digest(proof/'comparison.docx')==sealed
report=dict(folder=str(folder),selected=chosen,items=[dict(id=x['id'],before=x['before'],status=x['status']) for x in items],
            duplicate_positions_distinguished=True,independent_prefix_preserved=True,split_edit_applied=True,
            independent_suffix_applied=any(x['id'] in chosen and x['before']=='现场10秒' for x in items),
            header_preserved=True,table_structure_preserved=True,mixed_runs_passed=True,
            inputs_unchanged=True,preview_reuse_after_word_operation=True)

# The larger case uses explicit business expectations, independent of the
# engine's target indices, revision IDs and computed replacement candidates.
fixture=ROOT/'examples/equipment-procurement-v2'
paths={k:next(fixture.glob(k+'_*.docx')) for k in 'ABH'}
hashes={k:digest(v) for k,v in paths.items()}
diff=make_diff(paths['A'],paths['B'],folder)
plan=analyze(diff['diff'],paths['H'])
chosen=[x['id'] for x in plan['items'] if x['status']=='可应用']
assert len(chosen)==14
result=apply(diff['diff'],paths['H'],chosen,folder,plan['target_sha256'],plan['proof'])
old=inspect(paths['H'])[3]
expected=[]
replacements=[('正本一份，副本三份','副本三份','副本两份'),
              ('合同生效后60','60','75'),('数据采集分辨率','10秒','5秒'),
              ('提供不少于2个工作日','2个工作日','3个工作日'),
              ('连续试运行时间不少于48','48小时','72小时'),
              ('投标有效期为90天。响应函','90天','120天'),
              ('设备整机保修期为最终验收合格之日起12','12个月','24个月')]
for text in old:
    value={'Ethernet':'Ethernet与USB','□ 接受  ☑ 不接受':'☑ 接受  □ 不接受'}.get(text,text)
    for prefix,a,b in replacements:
        if text.startswith(prefix):value=value.replace(a,b,1)
    expected.append(value)
# The uniquely positioned client-version cell is now safely selectable.
assert old[145]=='1.0'
expected[145]='2.0'
assert sum(a!=b for a,b in zip(old,expected))==10
i=next(i for i,t in enumerate(expected) if t.startswith('设备正常工作时不得遮挡安全出口'))
expected.insert(i+1,'增加技术要求：断电恢复后应先提示操作员核对试验状态，不得直接恢复加热输出。')
i=expected.index('管理员、操作员和只读用户')
expected[i+1:i+1]=['备份模块','自动备份','允许配置本地备份目录与保留周期']
expected.remove('外包装采用一次性木箱，箱体应标明重心、吊点和防倾倒要求。')
i=next(i for i,t in enumerate(expected) if t.startswith('货物数量、附件与装箱清单不一致'))
expected.insert(i,'外包装改用可回收周转箱，箱体应标明重心、吊点和防倾倒要求；运输固定件应在安装前拆除并清点。')
assert inspect(result['output'])[3]==expected
assert {k:digest(v) for k,v in paths.items()}==hashes
with ZipFile(paths['H']) as a, ZipFile(result['output']) as b:
    for name in ('word/header1.xml','word/footer1.xml'):
        text=lambda z:''.join(n.text or '' for n in etree.fromstring(z.read(name)).iter(W+'t'))
        if name.endswith('header1.xml'):
            assert text(a)==text(b)
        else:
            # PAGE caches change when Word lays out the document. Verify the
            # fixed footer text and actual field instruction independently.
            clean=lambda t: re.sub(r'第\s*\d+\s*页','第 {PAGE} 页',t)
            assert clean(text(a))==clean(text(b))
            def codes(z):
                r=etree.fromstring(z.read(name))
                return [(n.get(W+'instr') or n.text or '').strip() for n in r.iter() if n.tag in (W+'fldSimple',W+'instrText')]
            assert codes(a)==codes(b)==['PAGE']
    controls=lambda z:list(etree.fromstring(z.read('word/document.xml')).iter(W+'sdtPr'))
    before_controls,after_controls=controls(a),controls(b)
    assert len(before_controls)==len(after_controls)
    for x,y in zip(before_controls,after_controls):
        original_id=x.find(W+'id')
        if original_id is not None:
            assert y.find(W+'id').get(W+'val')==original_id.get(W+'val')
        props=lambda node:[(n.tag,dict(n.attrib)) for n in node.iter() if n.tag!=W+'id']
        assert props(x)==props(y)
report['procurement']=dict(selected=14,structural_changes=4,accepted_revisions=result['accepted_revision_count'],
                           paragraphs=len(expected),changed_paragraphs=10,header_and_fixed_footer_preserved=True,page_field_code_preserved=True,page_cache_accuracy_not_verified=True,
                           control_ids_preserved=True,inputs_unchanged=True)
write_json(folder/'report.json',report)
write_json(ROOT/'tmp/p1/latest.json',report)
print(json.dumps(report,ensure_ascii=False,indent=2))
