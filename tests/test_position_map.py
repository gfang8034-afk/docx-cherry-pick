import sys
import tempfile
import unittest
from pathlib import Path
from docx import Document

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from engine.position_map import equal_map, locations
from engine.skill import make_diff, classify


class PositionTests(unittest.TestCase):
    def test_shifted_repeats_keep_order_but_deleted_repeat_is_ambiguous(self):
        a = ['第一章', '交货60天', '第二章', '交货60天', '结束']
        h = ['目标独立说明']+a
        self.assertEqual(equal_map(a,h)[3],4)
        self.assertNotIn(1, equal_map(a,['第一章','第二章','交货60天','结束']))

    def test_missing_mapping_cannot_fall_back_to_remaining_repeated_text(self):
        item=dict(id='change',before='60天',after='75天',location='第二章',unsupported='',
                  source_indices=[3],source_match_count=2)
        rows=[dict(type=2,start=0,end=2,text='60',context='75天'),dict(type=1,start=2,end=4,text='75',context='75天')]
        result=classify({'changes':[item]},['60天'],rows,position_map={})[0]
        self.assertEqual(result['status'],'无法定位')
        self.assertFalse(result['revisions'])

    def test_chapters_and_identical_tables_have_distinct_source_locations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for role in 'AB':
                doc=Document()
                for section in (1,2):
                    doc.add_heading(f'第{section}章 采购要求',level=1)
                    table=doc.add_table(rows=2,cols=2)
                    for row,pair in zip(table.rows,[('项目','要求'),('交货期','75天' if role=='B' and section==2 else '60天')]):
                        for cell,value in zip(row.cells,pair):cell.text=value
                doc.save(root/(role+'.docx'))
            result=make_diff(root/'A.docx',root/'B.docx',root)
            item=result['changes'][0]
            self.assertIn('第2章',item['chapter'])
            self.assertIn('表格 2',item['location'])
            self.assertIn('第 2 行',item['location'])
            self.assertEqual(len(item['source_indices']),1)
            self.assertEqual(locations(root/'A.docx')[item['source_indices'][0]]['path'],item['location'])
