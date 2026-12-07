"""Adapted from template-update/scripts/_cherry_pick.py, see ADR-0007.
No COM startup, external scripts, project paths or business data on import.
"""
import difflib
import json
import re
import shutil
import tempfile
from pathlib import Path
from zipfile import ZipFile
from lxml import etree
from shared.docx_io import digest, inspect, PART
from engine.word_com import with_word
from engine.verification import verify_result, package_digest, preserve_control_ids

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
def N(s): return re.sub(r'[\s\r\n\t　\x0b\x0c]+', '', s or '')
def C(s): return N(s).replace('自由编辑', '')
def paras(f):
    with ZipFile(f) as archive:
        r = etree.fromstring(archive.read(PART))
    out = []
    body = r.find(f'{{{W}}}body')
    for ch in body.iterchildren():
        tag = etree.QName(ch).localname
        if tag == 'p':
            t = ''.join(x.text or '' for x in ch.iter(f'{{{W}}}t')).strip()
            if t: out.append(t)
        elif tag == 'tbl':
            for tr in ch.iter(f'{{{W}}}tr'):
                cs = [''.join(x.text or '' for x in tc.iter(f'{{{W}}}t')).strip() for tc in tr.findall(f'{{{W}}}tc')]
                l = ' | '.join(c for c in cs if c)
                if l.strip(): out.append('[表格] ' + l)
    return out

HINT = ('自由编辑', '如需设置', '此处需列出', '根据项目需要', '建议按照')
def guard(text):
    return ('{{S' in text) or ('【S' in text) or ('${' in text) or ('&{' in text) or any(h in text for h in HINT)


SCHEMA = 'template-update/1'
COVERAGE = 'Word 修订 · 正文文字、直接格式、使用中样式、表格及控件属性、域代码、页眉页脚和资源引用检查；不保证全部 OOXML 语义及显示效果'


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')


def diff_blocks(base, theirs):
    # Original normalized paragraph / table-row comparison. Retain boundaries
    # within each block so adjacent changed rows can be picked independently.
    left, right = paras(base), paras(theirs)
    sm = difflib.SequenceMatcher(None, list(map(C, left)), list(map(C, right)), autojunk=False)
    for tag, a, b, c, d in sm.get_opcodes():
        if tag != 'equal' and C(''.join(left[a:b])) != C(''.join(right[c:d])):
            yield a, left[a:b], right[c:d]


def units(old, new):
    if len(old) != len(new):
        yield ' / '.join(old), ' / '.join(new), '', '段落或行增删需要结构复核'
        return
    for a, b in zip(old, new):
        if a.startswith('[表格] ') and b.startswith('[表格] '):
            x, y = a[5:].split(' | '), b[5:].split(' | ')
            changed = [(i, u, v) for i, (u, v) in enumerate(zip(x, y)) if C(u) != C(v)]
            if len(x) == len(y) and len(changed) == 1:
                i, u, v = changed[0]
                yield u, v, '表格 · '+' / '.join(x[:i]), ''
                continue
            yield a, b, '表格', '多列同时变化，需复核'
        else:
            yield a, b, '', ''


def make_diff(base, revised, workspace):
    folder = Path(tempfile.mkdtemp(prefix='skill-', dir=workspace)).resolve()
    a, b = folder/'base.docx', folder/'revised.docx'
    shutil.copyfile(base, a)
    shutil.copyfile(revised, b)
    left, right = inspect(a), inspect(b)
    changes, unsupported = [], []
    controls = {text for doc in (left, right) for node, text in zip(doc[1], doc[3])
                if node.find('.//{'+W+'}sdt') is not None or any(node.iterancestors('{'+W+'}sdt'))}
    for block, (start, old, new) in enumerate(diff_blocks(a, b)):
        for i, (x, y, label, reason) in enumerate(units(old, new)):
            if x in controls or y in controls:
                reason = '控件状态与显示内容需要一起验证，暂不迁移'
            changes.append(dict(id=f's{block}-{i}', block=block, base_index=start+i,
                                before=x, after=y, location=label or f'来源段落或表格行 {start+i+1}',
                                chapter='表格' if label else '正文', unsupported=reason))
    # Preserve visibility of equal-text markup changes and other parts.
    for i, j, size in difflib.SequenceMatcher(None, left[3], right[3], autojunk=False).get_matching_blocks():
        for k in range(size):
            if etree.tostring(left[1][i+k], method='c14n') != etree.tostring(right[1][j+k], method='c14n'):
                unsupported.append(dict(kind='markup', base_range=[i+k,i+k+1], reason='同文格式或结构变化，保留目标'))
    for i, j, size in difflib.SequenceMatcher(None, list(map(C,left[3])), list(map(C,right[3])), autojunk=False).get_matching_blocks():
        for k in range(size):
            if left[3][i+k] != right[3][j+k]:
                unsupported.append(dict(kind='markup',base_range=[i+k,i+k+1],reason='仅规范化后相同的文字差异（含空白或保护提示），本轮保留目标'))
    with ZipFile(a) as za, ZipFile(b) as zb:
        for name in sorted(set(za.namelist()) | set(zb.namelist())):
            if name.startswith('word/') and name != PART and (name not in za.namelist() or name not in zb.namelist() or za.read(name) != zb.read(name)):
                unsupported.append(dict(kind='part', part=name, reason='非正文部件，保留目标'))
    data = dict(schema=SCHEMA, base_sha256=digest(a), revised_sha256=digest(b), changes=changes,
                unsupported_blocks=unsupported, coverage='Word 修订 · 已核对正文与表格段落文字、结构及残留修订，未验证全部格式和资源')
    write_json(folder/'diff.json', data)
    return dict(data, diff=str(folder/'diff.json'))


def load_diff(path):
    data = json.loads(path.read_text('utf8'))
    if data.get('schema') != SCHEMA:
        raise ValueError('DIFF_SCHEMA: 旧版修改集，请从原有两个版本重新生成 Diff')
    for name in ('base', 'revised'):
        if digest(path.parent/(name+'.docx')) != data[name+'_sha256']:
            raise ValueError('STALE_DIFF: 来源快照已变化')
    return data


def in_adopt(t, pool):
    # Skill substring rule is candidate evidence only. Allow a single character
    # ONLY inside a complete, context-checked replacement.
    return bool(t) and (t == pool or (len(t) >= 2 and (t in pool or pool in t)))


def matches(item, rows):
    a, b = item['before'], item['after']
    if not a or not b or guard(a) or guard(b):
        return
    for i, row in enumerate(rows):
        if row['type'] != 1 or row['context'] != b:
            continue
        added = row['text']
        if not added or guard(added) or any(c in added for c in '\r\x07'):
            continue
        prev = rows[i-1] if i else None
        paired = prev and prev['type'] == 2 and prev['end'] == row['start']
        removed = prev['text'] if paired else ''
        if guard(removed) or any(c in removed for c in '\r\x07'):
            continue
        if not (in_adopt(C(added), C(b)) or in_adopt(C(removed), C(a)) or
                (paired and len(added) == 1 and len(removed) == 1)):
            continue
        if b.count(added) == 1 and b.replace(added, removed, 1) == a:
            yield [i, i+1] if paired else [i+1]


def classify(data, target, rows, target_rows=(), protected=()):
    items = []
    for change in data['changes']:
        a, b = change['before'], change['after']
        found = list(matches(change, rows))
        ids, idx, current = [], None, ''
        label = change['location']
        if label.startswith('表格 · '):
            prefix = '[表格] '+label[5:].replace(' / ', ' | ')+' | '
            candidates = [r[len(prefix):].split(' | ')[0] for r in target_rows if r.startswith(prefix)]
            if len(candidates) == 1:
                current = candidates[0]
        if change['unsupported']:
            status, reason = '不支持', change['unsupported']
        elif a in protected:
            status, reason = '不支持', '目标含控件，保留目标'
        elif label.startswith('表格 · ') and current not in (a, b):
            status, reason = '冲突', '目标表格行已改动或位置不唯一'
        elif target.count(a) == 0 and target.count(b) == 1:
            status, reason, current = '已包含', '目标已有修改后文字', b
        elif target.count(a) != 1 or b in target:
            status, reason = '冲突', '目标原文已改动或位置不唯一'
        elif len(found) != 1:
            status, reason, current = '无法定位', '找不到唯一且完整的修订组，保留目标', a
        else:
            ids, idx, current = found[0], target.index(a), a
            status, reason = '可应用', 'Word 修订 '+ ' + '.join(map(str, ids))+'，整组采用或跳过'
        items.append(dict(change, status=status, reason=reason, target_text=current,
                          target_index=idx, revisions=ids))
    for item in items:
        if item['revisions'] and any(other is not item and
                (other['target_index'] == item['target_index'] or set(other['revisions']) & set(item['revisions']))
                for other in items):
            item.update(status='冲突', reason='多项变化指向同一目标或修订')
    return items


def plan_items(data, path, doc, rows):
    protected = {text for node, text in zip(doc[1], doc[3])
                 if node.find('.//{'+W+'}sdt') is not None or any(node.iterancestors('{'+W+'}sdt'))}
    return classify(data, doc[3], rows, paras(path), protected)


def snapshot(doc, retry):
    def read(revision):
        span = revision.Range
        return dict(type=revision.Type, start=span.Start, end=span.End, text=span.Text or '',
                    context=(span.Paragraphs(1).Range.Text or '').rstrip('\r\x07').strip())
    return [retry(lambda: read(r)) for r in retry(lambda: list(doc.Revisions))]


def analyze(diff_path, target, control=None):
    path, target = Path(diff_path).resolve(), Path(target).resolve()
    data = load_diff(path)
    folder = Path(tempfile.mkdtemp(prefix='preview-', dir=path.parent))
    h = folder/'target.docx'
    shutil.copyfile(target, h)
    target_doc = inspect(h)
    comparison = folder/'comparison.docx'
    normalized = folder/'target-word.docx'

    def compare(word, retry, ctl):
        def opened(file):
            return retry(lambda: word.Documents.Open(str(file), ReadOnly=True, AddToRecentFiles=False))
        left, right = opened(h), opened(path.parent/'revised.docx')
        retry(lambda: left.SaveAs2(str(normalized), 16, AddToRecentFiles=False))
        # Independent Word roundtrip of H, not an expected file generated by
        # the merge code. Word may normalize style IDs and explicit defaults.
        if inspect(normalized)[3] != target_doc[3] or inspect(normalized)[2] != target_doc[2]:
            raise ValueError('VERIFY_FAILED: Word 打开目标后文字或结构变化')
        ctl.checkpoint('comparing')
        doc = retry(lambda: word.CompareDocuments(left, right, Destination=2, IgnoreAllComparisonWarnings=True))
        retry(lambda: doc.SaveAs2(str(comparison), 16, AddToRecentFiles=False))
        retry(lambda: doc.Close(0))
        return snapshot(opened(comparison), retry)

    rows = with_word(compare, control)
    evidence = dict(target_sha256=digest(h), diff_sha256=digest(path), comparison_sha256=package_digest(comparison),
                    verification=1, baseline_sha256=package_digest(normalized), rows=rows)
    write_json(folder/'evidence.json', evidence)
    return dict(target_sha256=digest(h), items=plan_items(data, h, target_doc, rows),
                unsupported_blocks=data['unsupported_blocks'], coverage=COVERAGE,
                revision_count=len(rows), proof=dict(key=folder.name, sha256=digest(folder/'evidence.json')))


def apply(diff_path, target, adopt, workspace, target_sha256, proof, control=None):
    path, target = Path(diff_path).resolve(), Path(target).resolve()
    data = load_diff(path)
    if not proof or not re.fullmatch(r'preview-[a-z0-9_]+', proof['key']):
        raise ValueError('STALE_PLAN: 请重新预演')
    folder = path.parent/proof['key']
    evidence = folder/'evidence.json'
    if digest(evidence) != proof['sha256']:
        raise ValueError('STALE_PLAN: 修订清单已变化')
    saved = json.loads(evidence.read_text('utf8'))
    baseline = folder/'target-word.docx'
    if saved.get('verification') != 1 or not baseline.exists() or package_digest(baseline) != saved['baseline_sha256']:
        raise ValueError('STALE_PLAN: 缺少目标保护基线，请重新预演')
    if digest(target) != target_sha256 or target_sha256 != saved['target_sha256'] or digest(path) != saved['diff_sha256']:
        raise ValueError('STALE_PLAN: 目标或来源已变化')
    work = Path(tempfile.mkdtemp(prefix='apply-', dir=workspace)).resolve()
    copy, output = work/'comparison.docx', work/'result.docx'
    shutil.copyfile(folder/'comparison.docx', copy)
    if package_digest(copy) != saved['comparison_sha256']:
        raise ValueError('STALE_PLAN: 比较稿已变化')
    original = inspect(target)
    items = plan_items(data, target, original, saved['rows'])
    selected = [x for x in items if x['id'] in adopt and x['status'] == '可应用']
    if not adopt or len(selected) != len(adopt):
        raise ValueError('INVALID_SELECTION: 所选修订组不可执行')
    owners = {}
    for item in selected:
        owners.update({r:item['id'] for r in item['revisions']})

    def execute(word, retry, ctl):
        doc = retry(lambda: word.Documents.Open(str(copy), ReadOnly=False, AddToRecentFiles=False))
        ctl.checkpoint('checking_revisions')
        if snapshot(doc, retry) != saved['rows']:
            raise ValueError('STALE_PLAN: Word 重开后修订签名变化，请重新预演')
        ctl.checkpoint('applying')
        # Accept backwards to avoid shifts. Reject the remainder across all
        # stories (Document.Revisions alone omits e.g. headers).
        for n in sorted(owners, reverse=True):
            rev = retry(lambda: doc.Revisions(n))
            row = saved['rows'][n-1]
            if (rev.Type, rev.Range.Start, rev.Range.Text) != (row['type'], row['start'], row['text']):
                raise ValueError('STALE_PLAN: 修订位置变化')
            retry(lambda: rev.Accept())
        retry(lambda: doc.RejectAllRevisions())
        ctl.checkpoint('verifying')
        if retry(lambda: doc.Revisions.Count):
            raise ValueError('VERIFY_FAILED: 残留修订')
        retry(lambda: doc.SaveAs2(str(output), 16, AddToRecentFiles=False))
        retry(lambda: doc.Close(0))
        return word.Version

    version = with_word(execute, control)
    final = work/'verified.docx'
    repaired_ids = preserve_control_ids(baseline, output, final)
    output = final
    validation = verify_result(baseline, output, selected)
    write_json(work/'verification.json', dict(validation, restored_control_ids=repaired_ids))
    audit = [dict(row, number=i, item=owners.get(i), action='accept' if i in owners else 'reject')
             for i,row in enumerate(saved['rows'], 1)]
    write_json(work/'decisions.json', audit)
    return dict(status='verified_partial_scope', output=str(output), output_sha256=digest(output),
                target_sha256=target_sha256, word_version=version, items=items, adopt=adopt,
                unsupported_blocks=data['unsupported_blocks'], coverage=COVERAGE,
                accepted_revision_count=len(owners), rejected_revision_count=len(audit)-len(owners))
