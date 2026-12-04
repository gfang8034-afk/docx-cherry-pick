"""Shared OOXML I/O, extracted from word_patch without its Tkinter UI."""
import hashlib
from pathlib import Path
from zipfile import ZipFile
from lxml import etree

PART = "word/document.xml"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def read_doc(path):
    with ZipFile(path) as archive:
        root = etree.fromstring(archive.read(PART))
    body = root.find(W + "body")
    # Keep empty paragraphs and cell/row boundaries in the alignment.
    structure = {W + tag for tag in ("body", "p", "tbl", "tr", "tc", "sdt", "sdtContent")}
    layout = [node.tag for node in body.iter() if node.tag in structure]
    paragraphs = list(body.iter(W + "p"))
    values = []
    for paragraph in paragraphs:
        tokens = []
        for node in paragraph.iter(W + "*"):
            if next(node.iterancestors(W + "p"), None) is not paragraph:
                continue
            if node.tag == W + "t":
                tokens.append(node.text or "")
            elif node.tag == W + "tab":
                tokens.append("\t")
            elif node.tag in (W + "br", W + "cr"):
                tokens.append("\n")
        values.append("".join(tokens))
    return root, paragraphs, layout, values


def digest(path):
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()



def inspect(path):
    path = Path(path).resolve()
    with ZipFile(path) as z:
        for name in z.namelist():
            if name.startswith('word/') and name.endswith('.xml'):
                root = etree.fromstring(z.read(name))
                if any(etree.QName(n).namespace == W[1:-1] and (etree.QName(n).localname.endswith('Change') or etree.QName(n).localname in {'ins', 'del', 'moveFrom', 'moveTo', 'moveFromRangeStart', 'moveToRangeStart', 'cellIns', 'cellDel', 'cellMerge'}) for n in root.iter()):
                    raise ValueError('EXISTING_REVISIONS: 请先整理已有修订的副本')
    return read_doc(path)


