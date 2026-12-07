"""Structure attribution and independent expected-result validation without COM."""
import sys
import tempfile
import unittest
from pathlib import Path
from docx import Document

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from shared.docx_io import inspect,digest
from engine.skill import make_diff,plan_items
from engine.structural import locate,footprint
from engine.verification import verify_result


class StructuralTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder=Path(self.temp.name)

    def document(self,name,paragraphs,rows=None):
        doc=Document()
        for value in paragraphs:doc.add_paragraph(value)
        if rows:
            table=doc.add_table(rows=len(rows),cols=2)
            for row,pair in zip(table.rows,rows):
                for cell,value in zip(row.cells,pair):cell.text=value
            doc.add_paragraph('结束')
        path=self.folder/(name+'.docx');doc.save(path)
        return path

    def plan(self,a,b,h,revision_text,kind):
        data=make_diff(a,b,self.folder)
        rows=[dict(type=kind,start=0,end=len(revision_text),text=revision_text,context='')]
        items=plan_items(data,h,inspect(h),rows,(inspect(a),inspect(b)))
        self.assertEqual(len(items),1)
        return items[0]

    def test_insert_and_wrong_position(self):
        a=self.document('a',['首段','甲','乙','末段旧'])
        b=self.document('b',['首段','甲','新增','乙','末段旧'])
        h=self.document('h',['独立首段','甲','乙','末段旧'])
        item=self.plan(a,b,h,'新增\r',1)
        self.assertEqual(item['status'],'可应用')
        correct=self.document('correct',['独立首段','甲','新增','乙','末段旧'])
        self.assertEqual(verify_result(h,correct,[item],source=b)['structural_changes'],1)
        self.assertEqual(self.plan(a,b,correct,'新增\r',1)['status'],'已包含')
        wrong=self.document('wrong',['独立首段','甲','乙','新增','末段旧'])
        with self.assertRaisesRegex(ValueError,'VERIFY_FAILED'):
            verify_result(h,wrong,[item],source=b)

    def test_mixed_text_change_is_remapped_after_insertion(self):
        a=self.document('a',['甲','乙','末段旧'])
        b=self.document('b',['甲','新增','乙','末段旧'])
        h=self.document('h',['甲','乙','末段旧'])
        item=self.plan(a,b,h,'新增\r',1)
        selected=[item,dict(target_index=2,before='末段旧',after='末段新')]
        correct=self.document('correct',['甲','新增','乙','末段新'])
        old_hash=digest(h)
        verify_result(h,correct,selected,source=b)
        self.assertEqual(digest(h),old_hash)

    def test_delete_with_independent_neighbor_and_extra_deletion(self):
        a=self.document('a',['甲','删除','乙'])
        b=self.document('b',['甲','乙'])
        h=self.document('h',['甲独立加工','删除','乙'])
        item=self.plan(a,b,h,'删除\r',2)
        self.assertEqual(item['status'],'可应用')
        correct=self.document('correct',['甲独立加工','乙'])
        verify_result(h,correct,[item],source=b)
        self.assertEqual(self.plan(a,b,self.document('done',['甲','乙']),'删除\r',2)['status'],'已包含')
        wrong=self.document('wrong',['乙'])
        with self.assertRaisesRegex(ValueError,'VERIFY_FAILED'):
            verify_result(h,wrong,[item],source=b)

    def test_ambiguous_or_nonadjacent_insertion_boundary_is_blocked(self):
        a=self.document('a',['甲','乙'])
        b=self.document('b',['甲','新增','乙'])
        for values in (['甲','乙','甲','乙'],['甲','独立新增段落','乙']):
            h=self.document('h',values)
            self.assertEqual(self.plan(a,b,h,'新增\r',1)['status'],'无法定位')

    def test_single_row_and_column_structure(self):
        old=[('名称','要求'),('温度','10'),('期限','30')]
        new=old[:2]+[('日志','保留')]+old[2:]
        a=self.document('a',['首段'],old)
        b=self.document('b',['首段'],new)
        h=self.document('h',['独立首段'],old)
        item=self.plan(a,b,h,'日志\r\x07保留\r\x07\r\x07',1)
        self.assertEqual(item['status'],'可应用')
        correct=self.document('correct',['独立首段'],new)
        verify_result(h,correct,[item],source=b)
        wrong=self.document('wrong',['独立首段'],old+[('日志','保留')])
        with self.assertRaisesRegex(ValueError,'VERIFY_FAILED'):
            verify_result(h,wrong,[item],source=b)

    def test_row_delete_and_repeated_rows(self):
        old=[('名称','要求'),('日志','保留'),('期限','30')]
        new=[old[0],old[2]]
        a=self.document('a',['首段'],old)
        b=self.document('b',['首段'],new)
        h=self.document('h',['首段'],old)
        item=self.plan(a,b,h,'日志\r\x07保留\r\x07\r\x07',2)
        self.assertEqual(item['status'],'可应用')
        correct=self.document('correct',['首段'],new)
        verify_result(h,correct,[item],source=b)
        repeated=self.document('repeated',['首段'],old[:2]+[old[1]]+old[2:])
        self.assertEqual(self.plan(a,b,repeated,'日志\r\x07保留\r\x07\r\x07',2)['status'],'无法定位')
