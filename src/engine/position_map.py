"""Ordered source/target alignment and human-readable document locations.

Equal spans provide position evidence. Changed spans are never paired merely
because they contain the same number of paragraphs.
"""
import difflib
import re
from collections import Counter
from zipfile import ZipFile
from lxml import etree
from shared.docx_io import W, read_doc


def norm(value):
    return re.sub(r'\s+', '', value or '')


def equal_map(left, right):
    result = {}
    left, right = list(map(norm, left)), list(map(norm, right))
    lc, rc = Counter(left), Counter(right)
    for a, b, size in difflib.SequenceMatcher(None, left, right, autojunk=False).get_matching_blocks():
        for k in range(size):
            if lc[left[a+k]] == rc[left[a+k]]:
                result[a+k] = b+k
    return result


def locations(path):
    root, paragraphs, _, values = read_doc(path)
    levels = {}
    with ZipFile(path) as z:
        if 'word/styles.xml' in z.namelist():
            for style in etree.fromstring(z.read('word/styles.xml')).findall(W+'style'):
                outline = style.find(W+'pPr/'+W+'outlineLvl')
                name = style.find(W+'name')
                heading = re.fullmatch(r'(?:heading|标题)\s*([1-9])', name.get(W+'val','') if name is not None else '', re.I)
                if outline is not None:
                    levels[style.get(W+'styleId')] = int(outline.get(W+'val'))
                elif heading:
                    levels[style.get(W+'styleId')] = int(heading[1])-1
    tables = list(root.find(W+'body').iter(W+'tbl'))
    result, stack = [], {}
    for p, value in zip(paragraphs, values):
        prop = p.find(W+'pPr')
        style = prop.find(W+'pStyle') if prop is not None else None
        outline = prop.find(W+'outlineLvl') if prop is not None else None
        level = int(outline.get(W+'val')) if outline is not None else levels.get(style.get(W+'val') if style is not None else None)
        # Do not treat decimal values or arbitrary numbered table cells as headings.
        if level is None and re.match(r'^第[一二三四五六七八九十百零〇\d]+[章节]\s*', value):
            level = 0 if '章' in value.split()[0] else 1
        if level is not None and level < 9 and value.strip():
            stack = {k:v for k,v in stack.items() if k < level}
            stack[level] = value.strip()
        chapter = ' › '.join(stack[k] for k in sorted(stack)) or '未识别章节'
        path_label = chapter
        cell = next(p.iterancestors(W+'tc'), None)
        if cell is not None:
            row = cell.getparent()
            table = next(row.iterancestors(W+'tbl'), None)
            if table is not None:
                rows = table.findall(W+'tr')
                cells = row.findall(W+'tc')
                path_label += f' › 表格 {tables.index(table)+1} › 第 {rows.index(row)+1} 行 › 第 {cells.index(cell)+1} 单元格'
        else:
            path_label += f' › 正文段落 {len(result)+1}'
        result.append(dict(chapter=chapter, path=path_label))
    return result


def source_indices(path, before, block_index):
    """Resolve inside the source block, never through a global substring search."""
    root, paragraphs, _, values = read_doc(path)
    blocks = []
    for node in root.find(W+'body'):
        if node.tag == W+'p':
            if ''.join(node.itertext()).strip():
                text = ''.join(t.text or '' for t in node.iter(W+'t')).strip()
                if text:
                    blocks.append([node])
        elif node.tag == W+'tbl':
            for row in node.iter(W+'tr'):
                ps = list(row.iter(W+'p'))
                if any(''.join(t.text or '' for t in p.iter(W+'t')).strip() for p in ps):
                    blocks.append(ps)
    if block_index >= len(blocks):
        return []
    return [paragraphs.index(p) for p in blocks[block_index]
            if before is None or (before and before in values[paragraphs.index(p)])]


def comparison_targets(path, target_values):
    """Map comparison paragraphs' pre-revision text back to target paragraphs."""
    with ZipFile(path) as z:
        root = etree.fromstring(z.read('word/document.xml'))
    values = []
    for p in root.find(W+'body').iter(W+'p'):
        tokens = []
        for n in p.iter():
            if next(n.iterancestors(W+'p'), None) is not p:
                continue
            if any(a.tag == W+'ins' for a in n.iterancestors()):
                continue
            if n.tag in (W+'t', W+'delText'):
                tokens.append(n.text or '')
            elif n.tag == W+'tab':
                tokens.append('\t')
            elif n.tag in (W+'br', W+'cr'):
                tokens.append('\n')
        values.append(''.join(tokens))
    return equal_map(values, target_values)
