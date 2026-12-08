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
from shared.docx_io import digest, inspect, PART, read_doc
from engine.word_com import with_word
from engine.revision_selection import groups, assignments
from engine.structural import operation, classify_operation, footprint
from engine.verification import verify_result, package_digest, preserve_target_metadata
from engine.position_map import locations, source_indices, equal_map, comparison_targets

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
        op = operation(old,new,left,right) if not guard(''.join(old+new)) else None
        for i, (x, y, label, reason) in enumerate(units(old, new)):
            if op:
                reason = ''
                label={'insert_paragraph':'新增段落','delete_paragraph':'删除段落','insert_row':'新增表格行','delete_row':'删除表格行'}[op['kind']]+' · '+op['source_text'][:45]
            if x in controls or y in controls:
                reason = '控件状态与显示内容需要一起验证，暂不迁移'
            changes.append(dict(id=f's{block}-{i}', block=block, base_index=start+i,
                                before=x, after=y, location=label or f'来源段落或表格行 {start+i+1}',
                                chapter='表格' if label or (op and op['kind'].endswith('_row')) else '正文', unsupported=reason,
                                **({'operation':op} if op else {})))
    labels = locations(a)
    for change in changes:
        change['row_key'] = change['location'] if change['location'].startswith('表格 · ') else ''
        indices = source_indices(a, change['before'], change['base_index'])
        change['source_indices'] = indices
        change['source_match_count'] = sum(t.count(change['before']) for t in left[3]) if change['before'] else 0
        if len(indices) == 1:
            change['chapter'] = labels[indices[0]]['chapter']
            change['location'] = labels[indices[0]]['path']
        else:
            op = change.get('operation')
            change['chapter'] = '结构改动' if op else '未识别章节'
            block_indices = source_indices(a, None, change['base_index']) if change['before'] else []
            if block_indices:
                change['chapter'] = labels[block_indices[0]]['chapter']
                change['location'] = labels[block_indices[0]]['path']+'（改动块起始位置，含多个段落或单元格）'
            if op:
                source_path = b if op['kind'].startswith('insert') else a
                source_doc = right if op['kind'].startswith('insert') else left
                nodes = [n for n in source_doc[0].find('{'+W+'}body') if n.tag != '{'+W+'}sectPr']
                node = nodes[op['source_body']]
                if op['kind'].endswith('_row'):
                    node = node.findall('{'+W+'}tr')[op['source_row']]
                paragraph = node if node.tag == '{'+W+'}p' else next(node.iter('{'+W+'}p'))
                label = locations(source_path)[source_doc[1].index(paragraph)]
                change['chapter'] = label['chapter']
                change['location'] = label['path']+' › '+('新增' if op['kind'].startswith('insert') else '删除')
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


def matches(item, rows):
    a, b = item['before'], item['after']
    if not a or not b or guard(a) or guard(b):
        return
    yield from assignments(a,b,groups(rows,b,guard))


def classify(data, target, rows, target_rows=(), protected=(), structural_items=None, position_map=None, target_labels=None):
    items = []
    for change in data['changes']:
        if change.get('operation'):
            items.append(structural_items[change['id']])
            continue
        a, b = change['before'], change['after']
        source = change.get('source_indices', [])
        mapped = position_map.get(source[0]) if position_map is not None and len(source) == 1 else None
        scoped = [r for r in rows if r.get('target_index') == mapped] if mapped is not None else rows
        # Preserve original revision numbers when restricting the evidence.
        found = list(matches(change, scoped))
        if mapped is not None:
            found = [[rows.index(scoped[n-1])+1 for n in proof] for proof in found]
        ids, idx, current = [], None, ''
        locations = [(i,text) for i,text in enumerate(target) if a and a in text]
        if mapped is not None:
            locations = [(i,text) for i,text in locations if i == mapped]
        unique = (len(locations) == 1 and
                  locations[0][1].find(a, locations[0][1].find(a)+1) < 0)
        if unique:
            idx,current = locations[0]
        label = change.get('row_key', change['location'])
        if label.startswith('表格 · '):
            prefix = '[表格] '+label[5:].replace(' / ', ' | ')+' | '
            candidates = [r[len(prefix):].split(' | ')[0] for r in target_rows if r.startswith(prefix)]
            if len(candidates) == 1 and not unique:
                current = candidates[0]
        if change['unsupported']:
            status, reason = '不支持', change['unsupported']
        elif mapped is None and change.get('source_match_count', 0) > 1:
            status, reason = '无法定位', '来源有重复文字，缺少可靠的原版到目标位置映射，保留目标'
        elif current in protected:
            status, reason = '不支持', '目标含控件，保留目标'
        elif mapped is None and label.startswith('表格 · ') and (len(candidates) != 1 or (unique and candidates[0] != current) or (not unique and candidates[0] != b)):
            status, reason = '冲突', '目标表格行已改动或位置不唯一'
        elif not locations and sum(t.count(b) for t in target) == 1:
            status, reason, current = '已包含', '目标已有修改后文字', b
        elif not unique or (b in current if mapped is not None else any(b in t for t in target)):
            status, reason = '冲突', '目标原文已改动或位置不唯一'
        elif len(found) != 1:
            status, reason = '无法定位', '找不到唯一且完整的修订组，保留目标'
        else:
            ids = found[0]
            status, reason = '可应用', 'Word 修订 '+ ' + '.join(map(str, ids))+'，整组采用或跳过'
        items.append(dict(change, status=status, reason=reason, target_text=current,
                          target_index=idx, revisions=ids, result_text=current.replace(a,b,1) if ids else current,
                          target_location=target_labels[idx]['path'] if target_labels and idx is not None else '目标位置未确认',
                          mapping_basis='原版→目标的有序段落对齐及 Word 修订' if mapped is not None else '唯一文字及 Word 修订核对'))
    for item in items:
        if item['revisions'] and any(other is not item and
                ((item['target_index'] is not None and other['target_index'] == item['target_index']) or set(other['revisions']) & set(item['revisions']))
                for other in items):
            item.update(status='冲突', reason='多项变化指向同一目标或修订')
    return items


def plan_items(data, path, doc, rows, sources=None):
    protected = {text for node, text in zip(doc[1], doc[3])
                 if node.find('.//{'+W+'}sdt') is not None or any(node.iterancestors('{'+W+'}sdt'))}
    structural = {c['id']:classify_operation(c,doc,rows,*sources) for c in data['changes'] if c.get('operation')}
    mapping = equal_map(sources[0][3], doc[3]) if sources else None
    target_labels = locations(path)
    items = classify(data, doc[3], rows, paras(path), protected, structural, mapping, target_labels)
    for item in items:
        position = item.get('structural_target')
        if position:
            nodes = [n for n in doc[0].find('{'+W+'}body') if n.tag != '{'+W+'}sectPr']
            index = position['target_body']
            suffix = '之后' if index == len(nodes) else '之前'
            node = nodes[min(index,len(nodes)-1)]
            if 'target_row' in position:
                table_rows = node.findall('{'+W+'}tr')
                index = position['target_row']
                suffix = '之后' if index == len(table_rows) else '之前'
                node = table_rows[min(index,len(table_rows)-1)]
            paragraph = node if node.tag == '{'+W+'}p' else next(node.iter('{'+W+'}p'))
            item['target_location'] = target_labels[doc[1].index(paragraph)]['path']
            if item['operation']['kind'].startswith('insert'):
                item['target_location'] += ' '+suffix+'插入'
        own = footprint(item,doc)
        if item['revisions'] and any(other is not item and own & footprint(other,doc) for other in items):
            item.update(status='冲突',reason='结构修改与其他变化重叠')
    return items


def snapshot(doc, retry):
    paragraphs = retry(lambda:list(doc.Paragraphs))
    word_values = [retry(lambda p=p:p.Range.Text).rstrip('\r\x07').strip() for p in paragraphs]
    # Word exposes extra cell/end-marker paragraphs. Its paragraph ordinal is
    # not an OOXML paragraph index; align both ordered representations first.
    xml_values = read_doc(Path(retry(lambda:doc.FullName)))[3]
    indices = equal_map(word_values, xml_values)
    starts = {retry(lambda p=p:p.Range.Start):indices.get(i) for i,p in enumerate(paragraphs)}
    def read(revision):
        span = revision.Range
        return dict(type=revision.Type, start=span.Start, end=span.End, text=span.Text or '',
                    paragraph_index=starts.get(span.Paragraphs(1).Range.Start),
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
    source_word = folder/'source-word.docx'

    def compare(word, retry, ctl):
        def opened(file):
            return retry(lambda: word.Documents.Open(str(file), ReadOnly=True, AddToRecentFiles=False))
        left, right = opened(h), opened(path.parent/'revised.docx')
        retry(lambda: left.SaveAs2(str(normalized), 16, AddToRecentFiles=False))
        # Independent Word roundtrip of H, not an expected file generated by
        # the merge code. Word may normalize style IDs and explicit defaults.
        if inspect(normalized)[3] != target_doc[3] or inspect(normalized)[2] != target_doc[2]:
            raise ValueError('VERIFY_FAILED: Word 打开目标后文字或结构变化')
        retry(lambda: right.SaveAs2(str(source_word), 16, AddToRecentFiles=False))
        ctl.checkpoint('comparing')
        doc = retry(lambda: word.CompareDocuments(left, right, Destination=2, IgnoreAllComparisonWarnings=True))
        retry(lambda: doc.SaveAs2(str(comparison), 16, AddToRecentFiles=False))
        retry(lambda: doc.Close(0))
        return snapshot(opened(comparison), retry)

    rows = with_word(compare, control)
    mapping = comparison_targets(comparison, target_doc[3])
    for row in rows:
        row['target_index'] = mapping.get(row.get('paragraph_index'))
    # Word can report a deleted range's Paragraphs(1) as the first paragraph.
    # Adjacent deletion/insertion pairs belong to the insertion's paragraph;
    # keep both halves together before narrowing to a mapped target.
    for left, right in zip(rows, rows[1:]):
        if left['type'] == 2 and right['type'] == 1 and left['end'] == right['start']:
            left['target_index'] = right['target_index']
    evidence = dict(target_sha256=digest(h), diff_sha256=digest(path), comparison_sha256=package_digest(comparison),
                    verification=2, baseline_sha256=package_digest(normalized), source_sha256=package_digest(source_word), rows=rows)
    write_json(folder/'evidence.json', evidence)
    return dict(target_sha256=digest(h), items=plan_items(data, h, target_doc, rows, (inspect(path.parent/'base.docx'),inspect(path.parent/'revised.docx'))),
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
    source_word = folder/'source-word.docx'
    if saved.get('verification') != 2 or not baseline.exists() or package_digest(baseline) != saved['baseline_sha256']:
        raise ValueError('STALE_PLAN: 缺少目标保护基线，请重新预演')
    if not source_word.exists() or package_digest(source_word) != saved['source_sha256']:
        raise ValueError('STALE_PLAN: 来源基线已变化')
    if digest(target) != target_sha256 or target_sha256 != saved['target_sha256'] or digest(path) != saved['diff_sha256']:
        raise ValueError('STALE_PLAN: 目标或来源已变化')
    work = Path(tempfile.mkdtemp(prefix='apply-', dir=workspace)).resolve()
    copy, output = work/'comparison.docx', work/'result.docx'
    shutil.copyfile(folder/'comparison.docx', copy)
    if package_digest(copy) != saved['comparison_sha256']:
        raise ValueError('STALE_PLAN: 比较稿已变化')
    original = inspect(target)
    items = plan_items(data, target, original, saved['rows'], (inspect(path.parent/'base.docx'),inspect(path.parent/'revised.docx')))
    selected = [x for x in items if x['id'] in adopt and x['status'] == '可应用']
    if not adopt or len(selected) != len(adopt):
        raise ValueError('INVALID_SELECTION: 所选修订组不可执行')
    owners = {}
    for item in selected:
        owners.update({r:item['id'] for r in item['revisions']})

    def execute(word, retry, ctl):
        doc = retry(lambda: word.Documents.Open(str(copy), ReadOnly=False, AddToRecentFiles=False))
        ctl.checkpoint('checking_revisions')
        reopened = snapshot(doc, retry)
        if reopened != [{k:v for k,v in row.items() if k != 'target_index'} for row in saved['rows']]:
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
    baseline_doc=inspect(baseline)
    body_nodes=[n for n in baseline_doc[0].find('{'+W+'}body') if n.tag!='{'+W+'}sectPr']
    tables=baseline_doc[0].find('{'+W+'}body').findall('{'+W+'}tbl')
    row_tables=[tables.index(body_nodes[item['structural_target']['target_body']]) for item in selected
                if item.get('operation',{}).get('kind','').endswith('_row')]
    metadata = preserve_target_metadata(baseline, output, final, row_tables)
    output = final
    effective = [dict(item,before=item['target_text'],after=item['result_text']) for item in selected]
    validation = verify_result(baseline, output, effective, source=source_word)
    write_json(work/'verification.json', dict(validation, **metadata))
    audit = [dict(row, number=i, item=owners.get(i), action='accept' if i in owners else 'reject')
             for i,row in enumerate(saved['rows'], 1)]
    write_json(work/'decisions.json', audit)
    return dict(status='verified_partial_scope', output=str(output), output_sha256=digest(output),
                target_sha256=target_sha256, word_version=version, items=items, adopt=adopt,
                unsupported_blocks=data['unsupported_blocks'], coverage=COVERAGE,
                accepted_revision_count=len(owners), rejected_revision_count=len(audit)-len(owners))
