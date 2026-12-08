"""Independent result checks and narrowly scoped restoration of control IDs."""
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, BadZipFile
import os
import shutil
import copy
from lxml import etree
from shared.docx_io import inspect, W


def package_digest(path):
    """Hash all decompressed parts. Only two property aliases in root rels
    may be added by local Office tooling, without changing referenced content.
    All other relation attributes and every other part remain significant.
    """
    aliases = {
        ('http://schemas.microsoft.com/office/2006/relationships/officeDocumentMain', 'docProps/core.xml'),
        ('http://schemas.microsoft.com/office/2006/relationships/officeDocumentExtended', 'docProps/app.xml'),
    }
    try:
        with ZipFile(path) as z:
            if len(z.namelist()) != len(set(z.namelist())):
                raise ValueError('duplicate package entries')
            parts = []
            for name in sorted(z.namelist()):
                data = z.read(name)
                if name == '_rels/.rels':
                    root = etree.fromstring(data)
                    rows = [tuple(sorted(n.attrib.items())) for n in root
                            if not ((n.get('Type'), n.get('Target')) in aliases
                                    and set(n.attrib) == {'Id','Type','Target'})]
                    data = json.dumps(sorted(rows)).encode()
                parts.append((name, hashlib.sha256(data).hexdigest()))
        return 'package-sha256:' + hashlib.sha256(json.dumps(parts).encode()).hexdigest()
    except (OSError, ValueError, etree.XMLSyntaxError, BadZipFile) as error:
        raise ValueError('STALE_PLAN: 无效的封存文档') from error


def properties(node, styles=None):
    if node is None:
        return None
    # rsid is an editing-session identifier, not document formatting.
    attrs = dict(node.attrib)
    # Compare/reject may materialize only the script hint on Chinese runs.
    # Keep actual font-family attributes, language, sizes, colors and toggles.
    if node.tag == W+'rFonts':
        attrs.pop(W+'hint', None)
    if styles and node.tag in {W+t for t in ('pStyle','rStyle','tblStyle','basedOn','next','link')}:
        attrs[W+'val'] = styles.get(attrs.get(W+'val'), attrs.get(W+'val'))
    children = tuple(p for c in node if (p := properties(c, styles)) is not None)
    if node.tag in (W+'rFonts', W+'rPr') and not attrs and not children:
        return None
    return (node.tag, tuple(sorted((k, v) for k, v in attrs.items()
                                  if not k.startswith(W+'rsid'))), node.text or '', children)


def characters(paragraph, styles=None):
    result = []
    for run in paragraph.iter(W+'r'):
        if next(run.iterancestors(W+'p'), None) is not paragraph:
            continue
        style = properties(run.find(W+'rPr'), styles)
        for node in run:
            text = node.text or '' if node.tag == W+'t' else '\t' if node.tag == W+'tab' else '\n' if node.tag in (W+'br',W+'cr') else ''
            result.extend((c, style) for c in text)
    return result


def page_cache_view(paragraph):
    """PAGE display caches may recalculate; field instructions remain protected.

    Mask only the displayed text of an exact PAGE field. Retain run formatting,
    fixed text, nested-field boundaries and every other field's result.
    """
    paragraph = copy.deepcopy(paragraph)
    for field in paragraph.iter(W+'fldSimple'):
        if field.get(W+'instr','').strip().upper() == 'PAGE':
            for node in field.iter(W+'t'):
                node.text = '{PAGE}'
    fields = []
    for node in paragraph.iter():
        if node.tag == W+'fldChar':
            kind = node.get(W+'fldCharType')
            if kind == 'begin':
                fields.append({'instruction':'', 'result':False})
            elif kind == 'separate' and fields:
                fields[-1]['result'] = True
            elif kind == 'end' and fields:
                fields.pop()
        elif node.tag == W+'instrText' and fields and not fields[-1]['result']:
            fields[-1]['instruction'] += node.text or ''
        elif node.tag == W+'t' and fields and fields[-1]['result'] and fields[-1]['instruction'].strip().upper() == 'PAGE':
            node.text = '{PAGE}'
    return paragraph


def story_characters(paragraph, styles=None):
    return characters(page_cache_view(paragraph), styles)


def preserve_target_metadata(target, result, destination=None, row_tables=()):
    """Word compare/reject can regenerate an untouched control's ID.
    Restore only IDs after proving all other control properties identical.
    Control state/binding is never repaired. For selected row changes only,
    existing table grid widths may be restored after proving column topology.
    """
    original, actual = inspect(target), inspect(result)
    left, right = list(original[0].iter(W+'sdtPr')), list(actual[0].iter(W+'sdtPr'))
    if len(left) != len(right):
        raise ValueError('VERIFY_FAILED: 控件数量变化')
    changes = 0
    for a, b in zip(left, right):
        aid, bid = a.find(W+'id'), b.find(W+'id')
        def without_id(node):
            return tuple(properties(n) for n in node if n.tag != W+'id')
        if without_id(a) != without_id(b) or (aid is None) != (bid is None):
            raise ValueError('VERIFY_FAILED: 控件状态、绑定或配置变化')
        if aid is not None and aid.attrib != bid.attrib:
            bid.attrib.clear()
            bid.attrib.update(aid.attrib)
            changes += 1
    grids=[]
    original_tables=original[0].find(W+'body').findall(W+'tbl')
    actual_tables=actual[0].find(W+'body').findall(W+'tbl')
    if row_tables and len(original_tables)!=len(actual_tables):
        raise ValueError('VERIFY_FAILED: 表格数量变化')
    for index in sorted(set(row_tables)):
        a,b=original_tables[index].find(W+'tblGrid'),actual_tables[index].find(W+'tblGrid')
        if properties(a)!=properties(b):
            # Row deletion can trigger Word AutoFit. Restore existing column
            # widths only, after proving grid count and other attributes intact.
            def without_width(node):
                value=copy.deepcopy(node)
                for col in value.findall(W+'gridCol'):
                    col.attrib.pop(W+'w',None)
                return properties(value)
            if a is None or b is None or without_width(a)!=without_width(b):
                raise ValueError('VERIFY_FAILED: 表格列结构变化')
            actual_tables[index].replace(b,copy.deepcopy(a))
            grids.append(index)
    if changes or grids:
        temp = Path(result).with_suffix('.repair')
        try:
            with ZipFile(result) as src, ZipFile(temp, 'w') as dst:
                for entry in src.infolist():
                    dst.writestr(entry, etree.tostring(actual[0], xml_declaration=True, encoding='UTF-8', standalone=True)
                                 if entry.filename == 'word/document.xml' else src.read(entry.filename))
            os.replace(temp, destination or result)
        finally:
            temp.unlink(missing_ok=True)
    elif destination:
        shutil.copyfile(result, destination)
    return dict(restored_control_ids=changes,restored_table_grids=grids)


def preserve_control_ids(target,result,destination=None):
    return preserve_target_metadata(target,result,destination)['restored_control_ids']


def verify_result(target, result, selected, source=None):
    """Verify expected text plus target formatting outside changed characters.

    Selected changes supply only a target paragraph and source before/after.
    No generated expected DOCX or whole-paragraph mask is trusted.
    """
    def style_names(path):
        with ZipFile(path) as z:
            root = etree.fromstring(z.read('word/styles.xml'))
        return {n.get(W+'styleId'): n.find(W+'name').get(W+'val') for n in root.findall(W+'style')}
    ls, rs = style_names(target), style_names(result)
    selected_count=len(selected)
    structural_count=sum(bool(item.get('operation')) for item in selected)
    before, after = inspect(target), inspect(result)
    if any(item.get('operation') for item in selected):
        if source is None:
            raise ValueError('VERIFY_FAILED: 缺少新增结构来源')
        from engine.structural import project
        before,selected = project(target,source,selected,ls,style_names(source))
    expected = list(before[3])
    for item in selected:
        i = item['target_index']
        if expected[i] != item['before']:
            raise ValueError('VERIFY_FAILED: 所选目标原文不符')
        expected[i] = item['after']
    if expected != after[3] or before[2] != after[2]:
        raise ValueError('VERIFY_FAILED: 结果文字或正文结构与所选计划不符，未发布')
    for i, (a, b) in enumerate(zip(before[1], after[1])):
        if properties(a.find(W+'pPr'), ls) != properties(b.find(W+'pPr'), rs):
            raise ValueError(f'VERIFY_FAILED: 段落属性变化 {i}')
        left, right = characters(a, ls), characters(b, rs)
        if ''.join(c for c,_ in left) != before[3][i] or ''.join(c for c,_ in right) != after[3][i]:
            raise ValueError('VERIFY_FAILED: 段落含未覆盖的文字结构')
        for tag, x, y, u, v in SequenceMatcher(None, before[3][i], after[3][i], autojunk=False).get_opcodes():
            if tag == 'equal' and left[x:y] != right[u:v]:
                raise ValueError(f'VERIFY_FAILED: 目标文字格式变化 {i}')
            if tag in ('replace','insert'):
                allowed = {style for _, style in (left[x:y] or left[max(0,x-1):x+1])}
                if any(style not in allowed for _, style in right[u:v]):
                    raise ValueError(f'VERIFY_FAILED: 新文字未继承目标格式 {i}')
    # Properties of tables, cells, controls, section layout and field codes
    # must survive even where selected text changed in the same paragraph.
    protected = {W+t for t in ('tblPr','tblGrid','trPr','tcPr','sdtPr','sectPr','fldChar','instrText','fldSimple',
                               'drawing','object','pict','hyperlink')}
    surfaces = lambda doc, styles: [properties(n, styles) for n in doc[0].iter() if n.tag in protected]
    if surfaces(before, ls) != surfaces(after, rs):
        raise ValueError('VERIFY_FAILED: 表格、控件、域或节属性变化')
    with ZipFile(target) as a, ZipFile(result) as b:
        def style_definitions(z, names, used):
            root = etree.fromstring(z.read('word/styles.xml'))
            definitions = {names[n.get(W+'styleId')]: n for n in root.findall(W+'style')}
            result, pending = {}, list(used)
            while pending:
                name = pending.pop()
                if name in result:
                    continue
                node = definitions.get(name)
                if node is None:
                    raise ValueError('VERIFY_FAILED: 样式定义缺失')
                result[name] = tuple(properties(c, names) for c in node if c.tag in
                                     {W+t for t in ('basedOn','pPr','rPr','tblPr','trPr','tcPr','tblStylePr')})
                base = node.find(W+'basedOn')
                if base is not None:
                    pending.append(names[base.get(W+'val')])
            result['defaults'] = properties(root.find(W+'docDefaults'), names)
            return result
        def used_styles(z, names):
            used = set()
            for name in z.namelist():
                if name == 'word/document.xml' or name.startswith(('word/header','word/footer','word/footnotes','word/endnotes')) and name.endswith('.xml'):
                    root = etree.fromstring(z.read(name))
                    used.update(names[n.get(W+'val')] for n in root.iter()
                                if n.tag in {W+'pStyle',W+'rStyle',W+'tblStyle'})
            root = etree.fromstring(z.read('word/styles.xml'))
            used.update(names[n.get(W+'styleId')] for n in root.findall(W+'style') if n.get(W+'default') == '1')
            return used
        used = used_styles(a, ls) | used_styles(b, rs)
        if style_definitions(a, ls, used) != style_definitions(b, rs, used):
            raise ValueError('VERIFY_FAILED: 使用中的样式定义或默认格式变化')
        def relationships(z):
            return {name: sorted((n.get('Type'), n.get('Target'), n.get('TargetMode') or '')
                                 for n in etree.fromstring(z.read(name))) for name in z.namelist()
                    if name.startswith('word/') and name.endswith('.rels')}
        if relationships(a) != relationships(b):
            raise ValueError('VERIFY_FAILED: 文档关联资源引用变化')
        for name in ('word/numbering.xml', 'word/fontTable.xml'):
            if (name in a.namelist()) != (name in b.namelist()):
                raise ValueError('VERIFY_FAILED: 编号或字体部件变化')
            if name in a.namelist() and properties(etree.fromstring(a.read(name)),ls) != properties(etree.fromstring(b.read(name)),rs):
                raise ValueError('VERIFY_FAILED: 编号或字体定义变化')
        assets = lambda z: {name:z.read(name) for name in z.namelist()
                            if name.startswith(('word/media/', 'word/embeddings/'))}
        if assets(a) != assets(b):
            raise ValueError('VERIFY_FAILED: 图片或嵌入资源变化')
        stories = lambda z: {name for name in z.namelist() if name.startswith(('word/header','word/footer','word/footnotes','word/endnotes')) and name.endswith('.xml')}
        if stories(a) != stories(b):
            raise ValueError('VERIFY_FAILED: 页眉页脚或注释部件变化')
        for name in stories(a):
            x, y = etree.fromstring(a.read(name)), etree.fromstring(b.read(name))
            for root in (x, y):
                # Word creates an empty continuation notice even in documents
                # without user footnotes/endnotes. Keep any nonempty notice.
                for node in list(root):
                    if node.get(W+'type') == 'continuationNotice' and not ''.join(node.itertext()).strip() and all(
                            n.tag in {W+t for t in ('footnote','endnote','p','pPr','spacing')} for n in node.iter()):
                        root.remove(node)
            # Compare text, character formatting, paragraph properties and controls.
            def story(root, styles):
                return ([story_characters(p, styles) for p in root.iter(W+'p')],
                        [properties(p.find(W+'pPr'), styles) for p in root.iter(W+'p')],
                        [properties(page_cache_view(n) if n.tag == W+'fldSimple' else n, styles) for n in root.iter() if n.tag in protected],
                        [tuple(sorted(n.attrib.items())) for n in root if n.tag in (W+'footnote',W+'endnote')])
            if story(x, ls) != story(y, rs):
                raise ValueError('VERIFY_FAILED: 页眉页脚或注释内容变化')
    return {'paragraphs': len(expected), 'changed_paragraphs': len(selected) if not structural_count else None,
            'selected_changes':selected_count,'structural_changes':structural_count}
