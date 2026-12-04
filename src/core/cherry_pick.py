"""Host-independent diff, alignment, selection, candidate and verification policy."""
import copy
import difflib
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from zipfile import ZipFile
from lxml import etree
from shared.docx_io import inspect, read_doc, digest, W, PART, XML_SPACE

def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def replacement(paragraph, old, new):
    """Change only a single text node; never flatten mixed runs or structures."""
    if ''.join(n.text or '' for n in paragraph.iter(W+'t')) != old:
        raise ValueError('PRECONDITION_FAILED: 段落原文不一致')
    if any(etree.QName(a).localname in {'sdt', 'txbxContent'} for a in paragraph.iterancestors()):
        raise ValueError('UNSUPPORTED: 内容控件或文本框')
    allowed = {W + t for t in ('p', 'pPr', 'r', 'rPr', 't')}
    if any(n.tag not in allowed and not any(a.tag in {W+'pPr', W+'rPr'} for a in n.iterancestors()) for n in paragraph.iter()):
        raise ValueError('UNSUPPORTED: 域、链接、换行或复杂段落')
    if any(c in new for c in '\r\n\t'):
        raise ValueError('UNSUPPORTED: 控制字符')
    first = 0
    while first < min(len(old), len(new)) and old[first] == new[first]:
        first += 1
    last = 0
    while last < min(len(old), len(new))-first and old[-last-1] == new[-last-1]:
        last += 1
    stop = len(old)-last
    offset = 0
    candidates = []
    for node in paragraph.iter(W+'t'):
        text = node.text or ''
        if offset <= first and stop <= offset+len(text):
            candidates.append((node, offset))
        offset += len(text)
    if len(candidates) != 1:
        raise ValueError('UNSUPPORTED: 修改跨越多个文字run或插入边界不唯一')
    node, offset = candidates[0]
    text = node.text or ''
    node.text = text[:first-offset]+new[first:len(new)-last]+text[stop-offset:]
    node.set(XML_SPACE, 'preserve')


def anchor(paragraph):
    """Require unchanged row labels or heading context, not only a matching number."""
    row = next((a for a in paragraph.iterancestors() if a.tag == W+'tr'), None)
    if row is not None:
        root = copy.deepcopy(row)
        relative = row.getroottree().getpath(paragraph)[len(row.getroottree().getpath(row)):]
        node = root.xpath('.'+relative, namespaces=paragraph.nsmap)[0]
        node.getparent().remove(node)
        return 'row:'+''.join(n.text or '' for n in root.iter(W+'t'))
    headings = paragraph.xpath('preceding::w:p[w:pPr/w:pStyle[starts-with(@w:val,"Heading")]]', namespaces={'w': W[1:-1]})
    return 'body:'+(''.join(n.text or '' for n in headings[-1].iter(W+'t')) if headings else '')


def make_diff(base, revised, workspace):
    base, revised = Path(base).resolve(), Path(revised).resolve()
    folder = Path(tempfile.mkdtemp(prefix='diff-', dir=workspace))
    shutil.copy2(base, folder/'base.docx')
    shutil.copy2(revised, folder/'revised.docx')
    left, right = inspect(folder/'base.docx'), inspect(folder/'revised.docx')
    changes, unsupported = [], []
    for kind, a, b, c, d in difflib.SequenceMatcher(None, left[3], right[3], autojunk=False).get_opcodes():
        if kind == 'equal':
            for i, j in zip(range(a,b), range(c,d)):
                if etree.tostring(left[1][i], method='c14n') != etree.tostring(right[1][j], method='c14n'):
                    unsupported.append({'kind': 'markup', 'base_range': [i,i+1], 'revised_range': [j,j+1], 'reason': '文字相同但段落OOXML结构或格式变化，本轮不迁移'})
            continue
        if kind != 'replace' or b-a != d-c:
            unsupported.append({'kind': kind, 'base_range': [a,b], 'revised_range': [c,d], 'reason': '段落新增/删除或无法一对一对齐'})
            continue
        for i, j in zip(range(a,b), range(c,d)):
            old, new = left[3][i], right[3][j]
            if old == new:
                continue
            reason = None
            try:
                cell = next((a for a in left[1][i].iterancestors() if a.tag == W+'tc'), None)
                if old.isdecimal() and new.isdecimal() and cell is not None and cell.getparent().find(W+'tc') is cell:
                    raise ValueError('UNSUPPORTED: 表格首列序号可能依赖行增删，本轮不单独迁移')
                if anchor(left[1][i]) != anchor(right[1][j]):
                    raise ValueError('UNSUPPORTED: 来源行标签或章节上下文不同，无法证明是一对修改')
                replacement(copy.deepcopy(left[1][i]), old, new)
            except ValueError as error:
                reason = str(error)
            cid = hashlib.sha256((str(i)+'\0'+old+'\0'+new).encode()).hexdigest()[:20]
            headings = left[1][i].xpath('preceding::w:p[w:pPr/w:pStyle[starts-with(@w:val,"Heading")]]', namespaces={'w': W[1:-1]})
            chapter = ''.join(n.text or '' for n in headings[-1].iter(W+'t')) if headings else '正文'
            context = anchor(left[1][i])
            location = context.replace('row:', '表格 · ', 1) if context.startswith('row:') else chapter+' · 段落 '+str(i+1)
            changes.append({'id': cid, 'base_index': i, 'before': old, 'after': new, 'anchor': context, 'chapter': chapter, 'location': location, 'table_depth': sum(a.tag == W+'tbl' for a in left[1][i].iterancestors()), 'unsupported': reason})
    with ZipFile(folder/'base.docx') as src, ZipFile(folder/'revised.docx') as dst:
        for name in sorted(set(src.namelist()) | set(dst.namelist())):
            if name.startswith('word/') and name != PART and (name not in src.namelist() or name not in dst.namelist() or src.read(name) != dst.read(name)):
                unsupported.append({'kind': 'part', 'part': name, 'reason': '非正文部件发生变化，本轮仅提示，不分析语义或迁移'})
    value = {'schema': 1, 'base_sha256': digest(folder/'base.docx'), 'revised_sha256': digest(folder/'revised.docx'), 'changes': changes, 'unsupported_blocks': unsupported, 'coverage': '仅document.xml段落文字可执行；等文段落标记与非正文部件变化仅提示，不作完整格式/页眉语义分析'}
    write_json(folder/'diff.json', value)
    return {'diff': str(folder/'diff.json'), **value}


def load_diff(path):
    path = Path(path).resolve()
    value = json.loads(path.read_text(encoding='utf-8'))
    if value.get('schema') != 1:
        raise ValueError('DIFF_SCHEMA: 不支持的Diff格式')
    for file, key in [('base.docx','base_sha256'), ('revised.docx','revised_sha256')]:
        if digest(path.parent/file) != value[key]:
            raise ValueError('STALE_DIFF: 来源快照已变化')
    return value


def analyze(diff_path, target):
    value, doc = load_diff(diff_path), inspect(target)
    items = []
    for c in value['changes']:
        matches = [i for i,t in enumerate(doc[3]) if t == c['before']]
        after = [i for i,t in enumerate(doc[3]) if t == c['after']]
        status, reason, index = '无法定位', '原文缺失或存在多个候选，不猜测位置', None
        if c['unsupported']:
            status, reason = '不支持', c['unsupported']
        elif len(matches) == 1:
            index = matches[0]
            depth = sum(a.tag == W+'tbl' for a in doc[1][index].iterancestors())
            try:
                if depth != c['table_depth'] or depth > 1:
                    raise ValueError('UNSUPPORTED: 结构位置变化或嵌套表格')
                if anchor(doc[1][index]) != c['anchor']:
                    raise ValueError('UNSUPPORTED: 目标行标签或章节上下文不同')
                replacement(copy.deepcopy(doc[1][index]), c['before'], c['after'])
                status, reason = '可应用', '全文原文唯一、结构类型一致、修改限于单个run'
            except ValueError as error:
                status, reason = '不支持', str(error)
        elif not matches and len(after) == 1 and anchor(doc[1][after[0]]) == c['anchor']:
            status, reason = '已包含', '已发现唯一的新文本；本轮不重复应用'
            index = after[0]
        elif not matches and c['anchor'].startswith('row:'):
            contextual = [i for i,p in enumerate(doc[1]) if anchor(p)==c['anchor']]
            if len(contextual)==1:
                index = contextual[0]
                status, reason = '冲突', '唯一行标签定位到目标独立内容，本轮只允许保留，不强制覆盖'
        items.append({**c, 'status': status, 'reason': reason, 'target_index': index, 'target_text': doc[3][index] if index is not None else None})
    return {'target_sha256': digest(Path(target)), 'items': items, 'coverage': value['coverage'], 'unsupported_blocks': value['unsupported_blocks']}


def apply(diff_path, target, adopt, workspace, target_sha256, *, verify, checkpoint=lambda *args: None):
    checkpoint('aligning')
    target = Path(target).resolve()
    plan = analyze(diff_path, target)
    if plan['target_sha256'] != target_sha256:
        raise ValueError('STALE_TARGET: 目标已变化，请重新分析')
    if not isinstance(adopt, list) or not adopt or len(set(adopt)) != len(adopt):
        raise ValueError('INVALID_SELECTION: 请选择不重复的改动ID')
    selected = [c for c in plan['items'] if c['id'] in adopt]
    if len(selected) != len(adopt) or any(c['status'] != '可应用' for c in selected):
        raise ValueError('INVALID_SELECTION: 选中未知、冲突、未支持或已包含的改动')
    if len({c['target_index'] for c in selected}) != len(selected):
        raise ValueError('INVALID_SELECTION: 多项变化指向相同段落，需先明确依赖')
    folder = Path(tempfile.mkdtemp(prefix='apply-', dir=workspace))
    # Freeze input; subsequent work and Word access use only this task copy.
    snapshot = folder/'target.docx'
    shutil.copy2(target, snapshot)
    if digest(snapshot) != target_sha256:
        raise ValueError('STALE_TARGET: 复制时目标变化')
    root, paragraphs, _, values = inspect(snapshot)
    for c in selected:
        replacement(paragraphs[c['target_index']], c['before'], c['after'])
    candidate = folder/'candidate.docx'
    checkpoint('building_candidate')
    with ZipFile(snapshot) as src, ZipFile(candidate, 'x') as out:
        for entry in src.infolist():
            out.writestr(entry, etree.tostring(root, encoding='UTF-8', xml_declaration=True) if entry.filename == PART else src.read(entry))
    expected = list(values)
    for c in selected:
        expected[c['target_index']] = c['after']
    actual = inspect(candidate)
    if actual[3] != expected:
        raise ValueError('VERIFY_FAILED: 候选存在非预期文字变化')
    # Restore selected paragraphs in a comparison copy: everything else must be identical.
    masked = copy.deepcopy(actual[0])
    masked_paragraphs = list(masked.find(W+'body').iter(W+'p'))
    original_root, original_paragraphs, _, _ = inspect(snapshot)
    for c in selected:
        p = masked_paragraphs[c['target_index']]
        p.getparent().replace(p, copy.deepcopy(original_paragraphs[c['target_index']]))
    if etree.tostring(masked, method='c14n') != etree.tostring(original_root, method='c14n'):
        raise ValueError('VERIFY_FAILED: 所选段落以外的正文结构或格式变化')
    with ZipFile(snapshot) as before, ZipFile(candidate) as after:
        if any(before.read(n) != after.read(n) for n in before.namelist() if n != PART):
            raise ValueError('VERIFY_FAILED: 非正文部件变化')
    try:
        checkpoint('candidate_verified')
        proof = verify(snapshot, candidate, folder)
        checkpoint('word_verified')
        if digest(target) != target_sha256:
            raise ValueError('STALE_TARGET: 验证期间目标变化')
        output = folder/'result.docx'
        shutil.copy2(candidate, output)
        result = {'status': 'verified_partial_scope', 'output': str(output), 'preview_pdf': str(folder/'preview.pdf'), 'target_sha256': target_sha256, 'output_sha256': digest(output), 'adopt': adopt, 'items': plan['items'], 'coverage': plan['coverage'], 'unsupported_blocks': plan['unsupported_blocks'], **proof}
        write_json(folder/'result.json', result)
        return result
    except Exception as error:
        write_json(folder/'failure.json', {'status': 'failed', 'error': str(error), 'candidate': '未验证，不作为结果'})
        raise


