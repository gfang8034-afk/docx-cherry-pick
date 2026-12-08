"""Fault injection against an independently edited synthetic target package."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from shared.docx_io import W, inspect
from engine.verification import verify_result, package_digest, preserve_control_ids, preserve_target_metadata


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/'result.docx'
        self.target = next((ROOT/'examples/equipment-procurement-v2').glob('H_*.docx'))
        with ZipFile(self.target) as z:
            self.parts = {n:z.read(n) for n in z.namelist()}
        doc = inspect(self.target)
        self.index = next(i for i,t in enumerate(doc[3]) if '记录间隔可设为10秒' in t)
        self.selected = [dict(target_index=self.index, before=doc[3][self.index],
                              after=doc[3][self.index].replace('10秒','5秒'))]
        root = etree.fromstring(self.parts['word/document.xml'])
        paragraph = list(root.find(W+'body').iter(W+'p'))[self.index]
        digit = next(n for n in paragraph.iter(W+'t') if n.text == '10秒')
        digit.text = '5秒'
        self.parts['word/document.xml'] = etree.tostring(root)

    def save(self):
        with ZipFile(self.path, 'w', ZIP_STORED) as z:
            for name,data in self.parts.items():
                z.writestr(name,data)

    def test_page_cache_can_recalculate_but_fixed_footer_and_field_code_are_protected(self):
        root = etree.fromstring(self.parts['word/footer1.xml'])
        active = False
        changed = False
        for field in root.iter(W+'fldSimple'):
            if field.get(W+'instr','').strip().upper() == 'PAGE':
                for node in field.iter(W+'t'):
                    node.text = '6'
                    changed = True
        for node in root.iter():
            if node.tag == W+'fldChar':
                active = node.get(W+'fldCharType') == 'separate'
            elif active and node.tag == W+'t':
                node.text = '6'
                changed = True
        self.assertTrue(changed)
        self.parts['word/footer1.xml'] = etree.tostring(root)
        self.save()
        verify_result(self.target, self.path, self.selected)
        for tag,value in [(W+'fldSimple','NUMPAGES'), (W+'t','Unexpected footer')]:
            changed_root = copy.deepcopy(root)
            node = next(changed_root.iter(tag))
            if tag == W+'fldSimple':node.set(W+'instr',value)
            else:node.text = value
            self.parts['word/footer1.xml'] = etree.tostring(changed_root)
            self.save()
            with self.assertRaisesRegex(ValueError,'VERIFY_FAILED'):
                verify_result(self.target,self.path,self.selected)

    def edit(self, part, fn):
        root = etree.fromstring(self.parts[part])
        fn(root)
        self.parts[part] = etree.tostring(root)

    def check(self):
        self.save()
        return verify_result(self.target,self.path,self.selected)

    def test_valid_selection(self):
        self.assertEqual(self.check()['changed_paragraphs'],1)

    def test_wrong_missing_extra_and_wrong_occurrence(self):
        original = dict(self.parts)
        for mode in ['wrong','missing','extra','wrong_occurrence']:
            with self.subTest(mode=mode):
                self.parts = dict(original)
                def corrupt(root):
                    paragraphs = list(root.find(W+'body').iter(W+'p'))
                    selected = paragraphs[self.index]
                    if mode != 'extra':
                        next(t for t in selected.iter(W+'t') if t.text == '5秒').text = '6秒' if mode=='wrong' else '10秒'
                    if mode in ('extra','wrong_occurrence'):
                        next(paragraphs[0].iter(W+'t')).text += '错误插入'
                self.edit('word/document.xml',corrupt)
                with self.assertRaisesRegex(ValueError,'VERIFY_FAILED'):
                    self.check()

    def test_selected_and_unselected_run_format(self):
        original = dict(self.parts)
        for where in ['new_digit','unchanged_same_paragraph','other_paragraph']:
            with self.subTest(where=where):
                self.parts = dict(original)
                def corrupt(root):
                    paragraphs=list(root.find(W+'body').iter(W+'p'))
                    p=paragraphs[0] if where=='other_paragraph' else paragraphs[self.index]
                    text=next(t for t in p.iter(W+'t') if t.text=='5秒') if where=='new_digit' else next(p.iter(W+'t'))
                    run=text.getparent()
                    if where == 'new_digit':
                        tail=copy.deepcopy(run)
                        next(tail.iter(W+'t')).text='秒'
                        text.text='5'
                        run.addnext(tail)
                    prop=run.find(W+'rPr')
                    if prop is None:
                        prop=etree.Element(W+'rPr');run.insert(0,prop)
                    color=etree.SubElement(prop,W+'color');color.set(W+'val','FF0000')
                self.edit('word/document.xml',corrupt)
                with self.assertRaisesRegex(ValueError,'格式'):
                    self.check()

    def test_protected_structures_header_style_and_relationship(self):
        original=dict(self.parts)
        def attribute(tag, attr, value):
            return lambda root: next(root.iter(W+tag)).set(W+attr,value)
        cases=[
            ('control','word/document.xml',lambda r: next(r.iter('{http://schemas.microsoft.com/office/word/2010/wordml}checked')).set('{http://schemas.microsoft.com/office/word/2010/wordml}val','1')),
            ('cell','word/document.xml',lambda r: etree.SubElement(next(r.iter(W+'tcPr')),W+'gridSpan', {W+'val':'2'})),
            ('field','word/footer1.xml',lambda r:next(r.iter(W+'fldSimple')).set(W+'instr','NUMPAGES')),
            ('header','word/header1.xml',lambda r:setattr(next(r.iter(W+'t')),'text','错误页眉')),
            ('style','word/styles.xml',lambda r: etree.SubElement(next(n for n in r.iter(W+'style') if n.get(W+'styleId')=='Normal').find(W+'rPr'),W+'color',{W+'val':'FF0000'})),
            ('relation','word/_rels/document.xml.rels',lambda r:r[0].set('Target','other.xml')),
            ('drawing','word/document.xml',lambda r:etree.SubElement(next(r.iter(W+'r')),W+'drawing')),
            ('numbering','word/numbering.xml',lambda r:next(r.iter(W+'start')).set(W+'val','2')),
            ('font','word/fontTable.xml',lambda r:next(r.iter(W+'font')).set(W+'name','ChangedFont')),
        ]
        for name,part,fn in cases:
            with self.subTest(name=name):
                self.parts=dict(original);self.edit(part,fn)
                with self.assertRaisesRegex(ValueError,'VERIFY_FAILED'):
                    self.check()
        self.parts=dict(original);self.parts['word/media/extra.png']=b'new image'
        with self.assertRaisesRegex(ValueError,'资源'):
            self.check()

    def test_repair_only_control_id(self):
        self.edit('word/document.xml',lambda r:next(r.iter(W+'sdtPr')).find(W+'id').set(W+'val','123456'))
        self.save()
        self.assertEqual(preserve_control_ids(self.target,self.path),1)
        verify_result(self.target,self.path,self.selected)
        self.edit('word/document.xml',lambda r:next(r.iter(W+'sdtPr')).find(W+'alias').set(W+'val','changed'))
        self.save()
        with self.assertRaisesRegex(ValueError,'控件状态'):
            preserve_control_ids(self.target,self.path)

    def test_row_autofit_restores_only_widths_in_selected_tables(self):
        def change_width(root):
            grid=next(root.iter(W+'tblGrid'))
            next(grid.iter(W+'gridCol')).set(W+'w','1')
        self.edit('word/document.xml',change_width)
        self.save()
        report=preserve_target_metadata(self.target,self.path,row_tables=[0])
        self.assertEqual(report['restored_table_grids'],[0])
        verify_result(self.target,self.path,self.selected)
        self.edit('word/document.xml',lambda r:etree.SubElement(next(r.iter(W+'tblGrid')),W+'gridCol',{W+'w':'1'}))
        self.save()
        with self.assertRaisesRegex(ValueError,'列结构变化'):
            preserve_target_metadata(self.target,self.path,row_tables=[0])

    def test_package_fingerprint_ignores_only_known_packaging(self):
        self.save();first=package_digest(self.path)
        ns='http://schemas.openxmlformats.org/package/2006/relationships'
        def add(root):
            etree.SubElement(root,'{'+ns+'}Relationship',Id='ephemeral',
                Type='http://schemas.microsoft.com/office/2006/relationships/officeDocumentMain',Target='docProps/core.xml')
        self.edit('_rels/.rels',add)
        self.parts=dict(reversed(list(self.parts.items())))
        self.save();self.assertEqual(first,package_digest(self.path))
        self.edit('_rels/.rels',lambda r:r[-1].set('Target','elsewhere.xml'))
        self.save();self.assertNotEqual(first,package_digest(self.path))

    def test_revision_or_source_mutation_rejected(self):
        self.edit('word/document.xml',lambda r:etree.SubElement(next(r.iter(W+'p')),W+'ins'))
        with self.assertRaisesRegex(ValueError,'EXISTING_REVISIONS'):
            self.check()
