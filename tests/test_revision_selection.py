"""Complete source-change proofs, including ambiguous and incomplete evidence."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from engine.revision_selection import assignments, groups
from engine.skill import classify


class RevisionSelectionTests(unittest.TestCase):
    def test_all_groups_required_with_short_overlapping_numbers(self):
        candidates=[('10','5',(1,2)),('20','15',(3,4))]
        self.assertEqual(assignments('采集10秒，保留20秒','采集5秒，保留15秒',candidates),([1,2,3,4],))
        for candidate in candidates:
            self.assertFalse(assignments('采集10秒，保留20秒','采集5秒，保留15秒',[candidate]))
        self.assertFalse(assignments('采集10秒，保留20秒','采集5秒，保留15秒',list(reversed(candidates))))

    def test_unrelated_target_edits_are_excluded(self):
        candidates=[('目标备注：','',(1,)),('10','5',(2,3)),('，目标专用','',(4,))]
        self.assertEqual(assignments('通知10秒','通知5秒',candidates),([2,3],))
        # A fused deletion cannot lose the independent suffix.
        self.assertFalse(assignments('通知10秒','通知5秒',[('10秒，目标专用','5秒',(1,2))]))

    def test_multiple_possible_groups_are_ambiguous(self):
        proofs=assignments('等待10秒','等待5秒',[('10','5',(1,2)),('10','5',(3,4))])
        self.assertEqual(len(proofs),2)
        self.assertFalse(assignments('等待10秒','等待5秒',[]))

    def test_pure_insert_and_delete(self):
        self.assertEqual(assignments('接口USB','接口USB-C',[('','-C',(1,))]),([1],))
        self.assertEqual(assignments('接口USB-C','接口USB',[('-C','',(1,))]),([1],))

    def test_protected_text_and_boundaries_are_not_candidates(self):
        rows=[dict(type=2,start=0,end=2,text='10',context='通知5秒'),
              dict(type=1,start=2,end=3,text='5',context='通知5秒'),
              dict(type=1,start=3,end=5,text='\r\x07',context='通知5秒')]
        self.assertEqual(groups(rows,'通知5秒',lambda text:False),[('10','5',(1,2))])
        self.assertEqual(groups(rows,'通知5秒',lambda text:text=='5'),[])

    def test_target_prefix_is_preserved_and_same_group_ownership_is_unique(self):
        change=dict(id='one',before='通知10秒',after='通知5秒',location='正文',unsupported='')
        rows=[dict(type=2,start=0,end=5,text='项目备注：',context='通知5秒'),
              dict(type=2,start=7,end=9,text='10',context='通知5秒'),
              dict(type=1,start=9,end=10,text='5',context='通知5秒')]
        result=classify({'changes':[change]},['项目备注：通知10秒'],rows)[0]
        self.assertEqual(result['revisions'],[2,3])
        self.assertEqual(result['result_text'],'项目备注：通知5秒')
        duplicate=classify({'changes':[change]},['通知10秒，通知10秒'],rows)[0]
        self.assertEqual(duplicate['status'],'冲突')

    def test_overlapping_target_occurrences_are_not_unique(self):
        change=dict(id='one',before='aaa',after='aaX',location='正文',unsupported='')
        rows=[dict(type=2,start=2,end=3,text='a',context='aaX'),
              dict(type=1,start=3,end=4,text='X',context='aaX')]
        item=classify({'changes':[change]},['aaaa'],rows)[0]
        self.assertEqual(item['status'],'冲突')

    def test_unicode_source_text_uses_complete_groups(self):
        self.assertEqual(assignments('等待😀10秒','等待😀5秒',[('10','5',(1,2))]),([1,2],))

    def test_unmodified_text_must_match_exactly(self):
        self.assertFalse(assignments('等待10秒','排队5秒',[('10','5',(1,2))]))
        self.assertFalse(assignments('等待10秒','等待5秒',[('1','5',(1,2))]))
        self.assertFalse(assignments('等待10秒','等待5秒',[('10','5',(i,)) for i in range(129)]))
