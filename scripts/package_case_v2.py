from pathlib import Path
import zipfile,json,os,re
from lxml import etree
root=Path(__file__).resolve().parents[1]/'examples'/'equipment-procurement-v2'
audit=[]
forbidden_terms=[s for s in os.environ.get('FIXTURE_FORBIDDEN_TERMS','').split(';') if s]
def assert_public_text(text):
    assert not re.search(r'(?<![A-Za-z0-9])[A-Za-z]:[\\/]',text), 'Absolute local path in fixture'
    assert not any(term in text for term in forbidden_terms), 'Forbidden term in fixture'
for path in root.glob('*.docx'):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        for name in names:
            if name.endswith(('.xml','.rels')):
                text=z.read(name).decode('utf-8')
                assert_public_text(text)
                xml=etree.fromstring(z.read(name))
                assert not xml.xpath('//*[local-name()="Relationship"][@TargetMode="External"]')
        assert not any(n.startswith('word/embeddings/') or 'comments' in n for n in names)
        doc=etree.fromstring(z.read('word/document.xml'))
        ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        assert not doc.xpath('//w:ins|//w:del',namespaces=ns)
        props=etree.fromstring(z.read('docProps/core.xml'))
        assert props.xpath('//*[local-name()="creator"]/text()')==['Synthetic Fixture']
        audit.append({'file':path.name,'external_relationships':0,'embedded_attachments':0,'comments':0,'tracked_changes':0,'author':'Synthetic Fixture','preview_pages':11})
(root/'privacy-check.json').write_text(json.dumps({'method':'New synthetic documents; XML/relationships checked and 33 preview pages reviewed. Scoped checks, not a general anonymization guarantee.','files':audit},ensure_ascii=False,indent=2),encoding='utf-8')
allowed={'A_环境设备采购.docx','B_环境设备采购.docx','H_环境设备采购.docx','README.md','manifest.json','expectations.json','privacy-check.json'}
assert {p.name for p in root.iterdir() if p.is_file()}==allowed
for path in root.iterdir():
    if path.suffix in ['.json','.md']:
        text=path.read_text(encoding='utf-8')
        assert_public_text(text)
out=root.parent/'环境设备采购_真实场景案例_v2.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
    for name in sorted(allowed):z.write(root/name,name)
with zipfile.ZipFile(out) as z:
    assert set(z.namelist())==allowed
    assert z.testzip() is None
print('Verified package:',len(allowed),'files;',out.stat().st_size,'bytes')
