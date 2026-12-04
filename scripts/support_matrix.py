"""Independent fixture expectations and structural checks for the 24-case matrix."""
import argparse
import copy
import json
import sys
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from core.cherry_pick import make_diff, analyze, write_json
from shared.docx_io import inspect, digest, W, PART

# Fixture locators, independent of the engine's change IDs and target positions.
PREFIX = {
    'R01': '正本一份，副本', 'R02': '合同生效后60个日历日',
    'R03': '人民币1万元', 'R04': '□ 接受  ☑ 不接受',
    'R05': '数据采集分辨率为', 'R07': 'Ethernet',
    'R10': '数据保留期限不少于', 'R12': '提供不少于2个工作日',
    'R13': '连续试运行时间不少于', 'R14': '未完成安全联锁',
    'R15': '投标有效期为90天。响应函', 'R16': '设备整机保修期为',
    'R17': '启用扩展采集模块：', 'R18': '报告语言：',
}
SUPPORTED = {'R01','R04','R05','R07','R12','R13','R15','R16'}
REVISED_PREFIX = {**PREFIX, 'R04':'☑ 接受  □ 不接受', 'R12':'提供不少于3个工作日', 'R15':'投标有效期为120天。响应函'}
UNSUPPORTED = {'R06','R08','R09','R11','R14','R17','R18','R19','R20'}
NAMESPACE = {'w': W[1:-1]}

def locate(doc, prefix):
    found = [i for i,t in enumerate(doc[3]) if t.startswith(prefix)]
    assert len(found) == 1, (prefix, found)
    return found[0]

def markup(p):
    return etree.tostring(p, method='c14n', exclusive=True)

def prepare(folder):
    fixture=ROOT/'examples/equipment-procurement-v2'
    paths={role: next(fixture.glob(role+'_*.docx')) for role in 'ABH'}
    a,b,h=(inspect(paths[x]) for x in 'ABH')
    diff=make_diff(paths['A'],paths['B'],folder)
    plan=analyze(diff['diff'],paths['H'])
    source_indices={key:locate(a,prefix) for key,prefix in PREFIX.items()}
    nested=[i for i,p in enumerate(a[1]) if a[3][i]=='1.0' and p.xpath('ancestor::w:tr[1][contains(string(.),"采集客户端")]',namespaces=NAMESPACE)]
    assert len(nested)==1
    source_indices['R09']=nested[0]
    mapped={key:next((c for c in plan['items'] if c['base_index']==index),None) for key,index in source_indices.items()}
    for key in SUPPORTED:
        assert mapped[key] and mapped[key]['status']=='可应用', (key,mapped[key])
    assert mapped['R02']['status']=='可应用'
    assert mapped['R03']['status']=='冲突'
    assert mapped['R10']['status']=='已包含'
    assert mapped['R09']['status']=='无法定位'
    assert all(mapped[key]['status']=='不支持' for key in ['R17','R18'])
    assert mapped['R14'] is None
    # Each structural fixture must have explicit evidence, not an absent text item.
    required_insert={'R06':'增加技术要求：断电恢复后','R08':'备份模块','R19':'本地自动备份'}
    for key,text in required_insert.items():
        assert any(block['kind']=='insert' and any(t.startswith(text) for t in b[3][slice(*block['revised_range'])]) for block in plan['unsupported_blocks']), key
    assert any(block['kind']=='delete' and any('一次性木箱' in t for t in a[3][slice(*block['base_range'])]) for block in plan['unsupported_blocks'])
    assert any(block['kind']=='insert' and any('可回收周转箱' in t for t in b[3][slice(*block['revised_range'])]) for block in plan['unsupported_blocks'])
    assert any(block['kind']=='markup' and source_indices['R14'] in range(*block['base_range']) for block in plan['unsupported_blocks'])
    assert any(block['kind']=='part' and block['part'].startswith('word/header') for block in plan['unsupported_blocks'])
    adopted=[mapped[key]['id'] for key in sorted(SUPPORTED)]
    write_json(folder/'context.json',{'inputs':{k:str(p) for k,p in paths.items()},'input_hashes':{k:digest(p) for k,p in paths.items()},'source_indices':source_indices,'mapped':mapped,'analysis':plan})
    write_json(folder/'request.json',{'op':'apply','diff':diff['diff'],'target':str(paths['H']),'workspace':str(folder),'target_sha256':plan['target_sha256'],'adopt':adopted})

def report(folder):
    context=json.loads((folder/'context.json').read_text(encoding='utf8'))
    execution=json.loads((folder/'execution.json').read_text(encoding='utf8'))
    assert execution['status']=='verified_partial_scope'
    paths={k:Path(p) for k,p in context['inputs'].items()}
    for key,path in paths.items():
        assert digest(path)==context['input_hashes'][key], 'Input changed: '+key
    h=inspect(paths['H']); a=inspect(paths['A']); b=inspect(paths['B']); out=inspect(execution['output'])
    expected=list(h[3]); selected=[]
    for key in sorted(SUPPORTED):
        index=context['source_indices'][key]
        old=a[3][index]
        # The B location is independently selected by its heading or row label.
        source_item=context['mapped'][key]
        desired=b[3][locate(b,REVISED_PREFIX[key])]
        assert source_item['after']==desired and old in h[3], key+' source pairing differs from fixture oracle'
        target=locate(h,old)
        expected[target]=desired
        selected.append(target)
        assert out[3][target]==desired, key
        # All run properties, boundaries and non-text attributes must survive.
        restored=copy.deepcopy(out[1][target])
        original_nodes=list(h[1][target].iter(W+'t'))
        final_nodes=list(restored.iter(W+'t'))
        assert len(original_nodes)==len(final_nodes), key
        for original,node in zip(original_nodes,final_nodes):
            node.text=original.text
            node.attrib.clear();node.attrib.update(original.attrib)
        assert markup(restored)==markup(h[1][target]), key+' run/format structure changed'
    assert out[3]==expected, 'Unexpected paragraph text changed'
    masked=copy.deepcopy(out[0]); paragraphs=list(masked.find(W+'body').iter(W+'p'))
    for index in selected:
        node=paragraphs[index];node.getparent().replace(node,copy.deepcopy(h[1][index]))
    assert markup(masked)==markup(h[0]), 'Unselected body markup changed'
    with ZipFile(paths['H']) as before,ZipFile(execution['output']) as after:
        assert set(before.namelist())==set(after.namelist())
        assert all(before.read(n)==after.read(n) for n in before.namelist() if n!=PART), 'Non-body part changed'
    # Verify fixture protection conditions actually exist before claiming preservation.
    payment=h[1][locate(h,'合同价款包括设备')]
    assert payment.xpath('.//w:b',namespaces=NAMESPACE)
    assert payment.xpath('.//w:color[@w:val="245A81"]',namespaces=NAMESPACE)
    locate(h,'故障响应时间不超过4小时')
    for prefix in ['内部实施要求：','项目独立要求：','母版独立约定：']:
        locate(h,prefix)
    with ZipFile(paths['H']) as archive:
        assert 'word/numbering.xml' in archive.namelist()
        assert any(b'PAGE' in archive.read(n) for n in archive.namelist() if n.startswith('word/footer') and n.endswith('.xml'))
    definitions=json.loads((ROOT/'examples/equipment-procurement-v2/expectations.json').read_text(encoding='utf8'))['cases']
    rows=[]
    notes={
        'R02':'识别可应用但按选择跳过，H交货期未变',
        'R03':'识别目标免收为冲突，保证金及独立备注未变',
        'R06':'段落插入列为未支持，未迁移', 'R08':'表格行插入列为未支持，未迁移',
        'R09':'重复1.0无法唯一定位；嵌套表格尚不执行',
        'R10':'识别已包含36个月，不重复应用',
        'R11':'旧段删除/新段插入分别列为未支持，未迁移',
        'R14':'等文段落OOXML变化已提示，尚不迁移格式',
        'R17':'原生复选控件不支持，属性/字形保留H',
        'R18':'下拉控件不支持，选项/内容保留H',
        'R19':'新增行与关联序号不执行，长表/表头/签署区保留H',
        'R20':'已提示页眉部件变化并保留H；尚未识别页眉冲突语义',
        'P02':'H蓝色加粗及整个付款段OOXML未变',
        'P03':'H独立4小时响应条款及OOXML未变',
        'P04':'H三个独立新增段及OOXML全部未变',
        'P05':'自动编号/页码域结构与部件保留；未验证域缓存更新，不能判全通过',
    }
    for case in definitions:
        key=case['id']
        outcome='未支持' if key in UNSUPPORTED else '部分验证' if key=='P05' else '通过'
        rows.append({**case,'outcome':outcome,'evidence':notes.get(key,'所选文字经真实Word验证；段内格式/结构及未选区域校验通过'),'changeId':(context['mapped'].get(key) or {}).get('id')})
    assert len(rows)==24
    counts=dict(Counter(row['outcome'] for row in rows))
    value={'fixture':'equipment-procurement-v2','selected':len(selected),'counts':counts,'inputHashes':context['input_hashes'],'result':execution['output'],'resultSha256':digest(Path(execution['output'])),'previewPdf':execution['preview_pdf'],'wordVersion':execution['word_version'],'analysisUnsupportedBlocks':len(context['analysis']['unsupported_blocks']),'cases':rows}
    write_json(folder/'matrix.json',value)
    lines=['# 24项案例支持矩阵','','日期：2026-12-04。使用从零虚构的设备采购案例，不读取真实业务资料。', '',f"本机Word {execution['word_version']}，本次选择8项执行：14项通过、9项未支持、1项部分验证。未支持不计通过，安全保留不等于完成迁移。",'', '通过包括8项采用、1项跳过、1项冲突保留、1项已包含与3项H保护；不是14项采用操作。R15使用完整段落和章节上下文，不能外推为任意重复全文都可定位。P05仅确认域结构未损坏，未验证域缓存刷新。','', '| 案例 | 场景 | 用户意图 | 结果 | 证据/限制 |','| --- | --- | --- | --- | --- |']
    lines += [f"| {r['id']} | {r['location']} | {r['decision']} | {r['outcome']} | {r['evidence']} |" for r in rows]
    lines += ['', '## 复现与判定', '', '`node scripts/run-support-matrix.mjs`生成独立任务目录，运行真实Word验证并执行24项外部预期核查；不更改页面工作区或原A/B/H。机器结果入口为tmp/support-matrix/latest.json，详情在对应目录matrix.json与execution.json。', '', '检查输入指纹不变、输出段落精确匹配所选结果、所选段落的run/格式结构保留、未选正文OOXML不变、非正文包部件逐字节不变。实际Word验证包含比较/接受修订、结果文字校验和候选PDF导出。视觉检查记录另见status.md；自动结构检查不等于视觉验收。', '', '## 首版边界', '', '目前可承诺的实验范围是唯一全文/上下文定位、结构不变、单文字run内的正文或普通表格文字修改。文字方框作为普通文字整组替换，不等于支持原生控件；纵向合并的保留不等于支持合并操作。段落/行增删、嵌套表格、纯格式、原生控件及页眉冲突仍未交付。', '', '非正文部件与等文段落XML变化提示为保守检测，不是完整格式语义Diff；旧的持久Diff不会自动补提示，需新建Diff。']
    (ROOT/'docs/support-matrix.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    print(json.dumps({'counts':counts,'selected':len(selected),'result':execution['output']},ensure_ascii=False))

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8')
    parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['prepare','report']);parser.add_argument('folder',type=Path)
    args=parser.parse_args()
    (prepare if args.mode=='prepare' else report)(args.folder.resolve())
