"""Attribute existing Word paragraph/row revisions and project their expected shape.

Projection is an independent validation input. Published content always comes
from Word accepting/rejecting revisions, never from this projection.
"""
import copy
from shared.docx_io import W, read_doc


def text(node):
    if node is None:
        return None
    return ''.join(n.text or '' for n in node.iter(W+'t'))


def row_text(row):
    return '[表格] '+' | '.join(filter(None,(text(c).strip() for c in row.findall(W+'tc'))))


def plain(paragraph):
    allowed={W+t for t in ('p','pPr','r','rPr','t')}
    for n in paragraph.iter():
        if n.tag not in allowed and not any(a.tag in (W+'pPr',W+'rPr') for a in n.iterancestors()):
            return False
    return paragraph.find('.//'+W+'sectPr') is None


def plain_row(row):
    cells=row.findall(W+'tc')
    return bool(cells) and all(len(c.findall(W+'p'))==1 and plain(c.find(W+'p')) and
                              all(n.tag in (W+'tcPr',W+'p') for n in c) for c in cells)


def body(doc):
    return doc[0].find(W+'body')


def neighbors(nodes,i):
    def label(node):
        return text(node) if node.tag==W+'p' else row_text(node) if node.tag==W+'tr' else False
    return (label(nodes[i-1]) if i else None,
            label(nodes[i+1]) if i+1<len(nodes) else None)


def operation(old,new,left,right):
    """Only one complete paragraph/row per source block is eligible here."""
    if bool(old)==bool(new) or len(old or new)!=1:
        return None
    inserting=bool(new)
    value=(new or old)[0]
    source=right if inserting else left
    source_body=body(source)
    nodes=[n for n in source_body if n.tag!=W+'sectPr']
    found=[]
    if value.startswith('[表格] '):
        for bi,table in enumerate(nodes):
            if table.tag!=W+'tbl':
                continue
            rows=table.findall(W+'tr')
            for ri,row in enumerate(rows):
                if ri and row_text(row)==value and plain_row(row):
                    a,b=neighbors(rows,ri)
                    found.append(dict(kind='insert_row' if inserting else 'delete_row',source_body=bi,
                                      source_row=ri,header=row_text(rows[0]),anchor_before=a,anchor_after=b,
                                      source_text=value))
    else:
        for bi,node in enumerate(nodes):
            if node.tag==W+'p' and text(node)==value and plain(node):
                a,b=neighbors(nodes,bi)
                if a is not False and b is not False:
                    found.append(dict(kind='insert_paragraph' if inserting else 'delete_paragraph',source_body=bi,
                                      anchor_before=a,anchor_after=b,source_text=value))
    return found[0] if len(found)==1 else None


def locate(doc,op):
    nodes=[n for n in body(doc) if n.tag!=W+'sectPr']
    inserting=op['kind'].startswith('insert')
    found=[]
    def positions(nodes,label,valid):
        for i in range(len(nodes)+int(inserting)):
            if inserting:
                a=label(nodes[i-1]) if i else None
                b=label(nodes[i]) if i<len(nodes) else None
            else:
                if not valid(nodes[i]) or label(nodes[i])!=op['source_text']:
                    continue
                yield i
                continue
            if (a,b)==(op['anchor_before'],op['anchor_after']):
                yield i
    if op['kind'].endswith('_row'):
        for bi,table in enumerate(nodes):
            if table.tag!=W+'tbl':
                continue
            rows=table.findall(W+'tr')
            if not rows or row_text(rows[0])!=op['header']:
                continue
            for i in positions(rows,row_text,plain_row):
                found.append(dict(target_body=bi,target_row=i))
    else:
        label=lambda n:text(n) if n.tag==W+'p' else False
        for i in positions(nodes,label,lambda n:n.tag==W+'p' and plain(n)):
            found.append(dict(target_body=i))
    return found


def revision_ids(op,rows,source_doc):
    inserting=op['kind'].startswith('insert')
    nodes=[n for n in body(source_doc) if n.tag!=W+'sectPr']
    node=nodes[op['source_body']]
    if op['kind'].endswith('_row'):
        node=node.findall(W+'tr')[op['source_row']]
        expected=''.join(text(c)+'\r\x07' for c in node.findall(W+'tc'))+'\r\x07'
    else:
        expected=text(node)+'\r'
    return [[i+1] for i,r in enumerate(rows) if r['type']==(1 if inserting else 2) and r['text']==expected]


def classify_operation(change,doc,rows,left,right):
    op=change['operation']
    places=locate(doc,op)
    ids=revision_ids(op,rows,right if op['kind'].startswith('insert') else left)
    status='可应用' if len(places)==len(ids)==1 else '无法定位'
    reason='完整结构修订与目标位置唯一，整项采用或跳过' if status=='可应用' else '边界、目标内容或完整结构修订不唯一，保留目标'
    completed=False
    if op['kind'].startswith('insert'):
        deletion=dict(op,kind=op['kind'].replace('insert','delete'))
        existing=locate(doc,deletion)
        nodes=[n for n in body(doc) if n.tag!=W+'sectPr']
        complete=[]
        for position in existing:
            parent=nodes[position['target_body']].findall(W+'tr') if op['kind'].endswith('_row') else nodes
            index=position.get('target_row',position['target_body'])
            if neighbors(parent,index)==(op['anchor_before'],op['anchor_after']):
                complete.append(position)
        completed=len(complete)==1
    elif not places:
        gap=dict(op,kind=op['kind'].replace('delete','insert'))
        completed=len(locate(doc,gap))==1
    if completed:
        status,reason='已包含','目标已包含该结构变化，保留目标'
    current=change['after'] if completed else change['before']
    return dict(change,status=status,reason=reason,target_text=current,result_text=change['after'],
                target_index=None,revisions=ids[0] if status=='可应用' else [],
                structural_target=places[0] if len(places)==1 else None)


def footprint(item,doc):
    if not item.get('structural_target'):
        return {('p',item['target_index'])} if item.get('target_index') is not None else set()
    op,position=item['operation'],item['structural_target']
    bi=position['target_body']
    if op['kind'].startswith('insert'):
        return {('gap',bi,position.get('target_row'))}
    nodes=[n for n in body(doc) if n.tag!=W+'sectPr']
    node=nodes[bi]
    if op['kind'].endswith('_row'):
        node=node.findall(W+'tr')[position['target_row']]
    return {('p',doc[1].index(p)) for p in node.iter(W+'p')}


def project(target,source,selected,target_styles,source_styles):
    """Project shape changes for verification and remap existing paragraph IDs."""
    doc=read_doc(target)
    original=list(doc[1])
    original_text=dict(zip(doc[1],doc[3]))
    nodes=[n for n in body(doc) if n.tag!=W+'sectPr']
    source_nodes=[n for n in body(read_doc(source)) if n.tag!=W+'sectPr']
    inverse={name:key for key,name in target_styles.items()}
    operations=[x for x in selected if x.get('operation')]
    def key(item):
        position=item['structural_target']
        return (position['target_body'],position.get('target_row',-1))
    for item in sorted(operations,key=key,reverse=True):
        op,position=item['operation'],item['structural_target']
        if op['kind'].endswith('_row'):
            parent=nodes[position['target_body']]
            children=parent.findall(W+'tr')
            index=position['target_row']
        else:
            parent=body(doc);children=nodes;index=position['target_body']
        if op['kind'].startswith('delete'):
            parent.remove(children[index])
        else:
            source_node=source_nodes[op['source_body']]
            if op['kind'].endswith('_row'):
                source_node=source_node.findall(W+'tr')[op['source_row']]
            actual_source=row_text(source_node) if op['kind'].endswith('_row') else text(source_node)
            if actual_source!=op['source_text']:
                raise ValueError('VERIFY_FAILED: 来源结构在 Word 打开后发生变化')
            node=copy.deepcopy(source_node)
            for ref in node.iter():
                if ref.tag in (W+'pStyle',W+'rStyle',W+'tblStyle'):
                    name=source_styles[ref.get(W+'val')]
                    if name not in inverse:
                        raise ValueError('VERIFY_FAILED: 新增结构使用了未验证的样式')
                    ref.set(W+'val',inverse[name])
            if index<len(children):
                parent.insert(parent.index(children[index]),node)
            elif op['kind'].endswith('_row'):
                parent.append(node)
            else:
                section=parent.find(W+'sectPr')
                parent.insert(parent.index(section) if section is not None else len(parent),node)
    # read_doc's paragraph/layout projections are recreated without serializing
    # or emitting any candidate DOCX.
    root=doc[0]
    paragraphs=list(body(doc).iter(W+'p'))
    structure={W+t for t in ('body','p','tbl','tr','tc','sdt','sdtContent')}
    layout=[n.tag for n in body(doc).iter() if n.tag in structure]
    values=[original_text[p] if p in original_text else text(p) for p in paragraphs]
    indices={node:i for i,node in enumerate(paragraphs)}
    mapping={i:indices[node] for i,node in enumerate(original) if node in indices}
    ordinary=[dict(item,target_index=mapping[item['target_index']]) for item in selected if not item.get('operation')]
    return (root,paragraphs,layout,values),ordinary
