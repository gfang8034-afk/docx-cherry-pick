"""Independent oracle for the two selected changes in the synthetic fixture."""
import sys
from pathlib import Path
from zipfile import ZipFile
from lxml import etree

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'src'))
from shared.docx_io import inspect, W

h = next((root/'examples/equipment-procurement-v2').glob('H_*.docx'))
result = Path(sys.argv[1])
original, actual = inspect(h), inspect(result)
expected = [v.replace('副本三份', '副本两份').replace('记录间隔可设为10秒', '记录间隔可设为5秒') for v in original[3]]
assert sum(a != b for a, b in zip(original[3], expected)) == 2
assert expected == actual[3] and original[2] == actual[2]
def header(path):
    with ZipFile(path) as z:
        return ''.join(n.text or '' for n in etree.fromstring(z.read('word/header1.xml')).iter(W+'t'))
assert header(h) == header(result)
print('Verified two selected edits, remaining paragraphs, body structure and header.')
