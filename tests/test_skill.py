import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from engine import skill


def row(t, start, text, context):
    return dict(type=t, start=start, end=start+len(text), text=text, context=context)


class SkillTests(unittest.TestCase):
    def setUp(self):
        self.old, self.new = '记录间隔10秒', '记录间隔5秒'
        self.change = dict(id='a', before=self.old, after=self.new, location='正文', unsupported='')
        self.rows = [row(2, 4, '10', self.new), row(1, 6, '5', self.new)]

    def classify(self, rows, target):
        return skill.classify({'changes':[self.change]}, target, rows)[0]

    def test_one_digit_is_paired_with_deletion(self):
        item = self.classify(self.rows, [self.old])
        self.assertEqual((item['status'], item['revisions']), ('可应用', [1,2]))
        for incomplete in [self.rows[:1], self.rows[1:], self.rows*2]:
            self.assertFalse(self.classify(incomplete, [self.old])['revisions'])

    def test_independent_edit_repeat_and_guard(self):
        for target in [[self.old]*2, ['记录间隔15秒'], [self.new]]:
            self.assertFalse(self.classify(self.rows, target)['revisions'])
        self.change.update(before='自由编辑10秒', after='自由编辑5秒')
        self.assertFalse(self.classify(self.rows, ['自由编辑10秒'])['revisions'])

    def test_reject_legacy_plan_before_com(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'diff.json'
            path.write_text(json.dumps({'schema':1}))
            with self.assertRaisesRegex(ValueError, 'DIFF_SCHEMA'):
                skill.analyze(path, 'unused')

    def test_split_pairs_are_atomic_and_partial_replacement_is_blocked(self):
        self.change.update(before='采集10秒，保留20秒', after='采集5秒，保留15秒')
        rows=[row(2,0,'10',self.change['after']),row(1,2,'5',self.change['after']),
              row(2,10,'20',self.change['after']),row(1,12,'15',self.change['after'])]
        self.assertEqual(self.classify(rows,[self.change['before']])['revisions'],[1,2,3,4])
        for i in range(4):
            self.assertFalse(self.classify(rows[:i]+rows[i+1:],[self.change['before']])['revisions'])

    def test_row_context_and_revision_ownership_are_required(self):
        self.change['location']='表格 · 时间'
        item=skill.classify({'changes':[self.change]},[self.old],self.rows,['[表格] 其他 | '+self.old])[0]
        self.assertEqual(item['status'],'冲突')
        self.change['location']='正文'
        other=dict(self.change,id='other')
        items=skill.classify({'changes':[self.change,other]},[self.old],self.rows)
        self.assertTrue(all(x['status']=='冲突' for x in items))

    def test_whitespace_only_change_is_disclosed(self):
        from docx import Document
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name,text in [('a','计时 10 秒'),('b','计时10秒')]:
                doc=Document();doc.add_paragraph(text);doc.save(root/(name+'.docx'))
            result=skill.make_diff(root/'a.docx',root/'b.docx',root)
            self.assertFalse(result['changes'])
            self.assertTrue(any('规范化' in x['reason'] for x in result['unsupported_blocks']))

    def test_fixture_diff_and_tampered_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = ROOT/'examples/equipment-procurement-v2'
            a,b,h = [next(fixture.glob(k+'_*.docx')) for k in 'ABH']
            diff = skill.make_diff(a,b,tmp)
            self.assertEqual(len({c['block'] for c in diff['changes']}), 16)
            self.assertTrue(any(c['unsupported'] and '报告语言' in c['before'] for c in diff['changes']))
            with patch.object(skill, 'with_word') as run:
                def comparison(action, control):
                    folder = next(Path(tmp).glob('skill-*/preview-*'))
                    __import__('shutil').copyfile(h, folder/'comparison.docx')
                    __import__('shutil').copyfile(h, folder/'target-word.docx')
                    __import__('shutil').copyfile(b, folder/'source-word.docx')
                    return []
                run.side_effect = comparison
                plan = skill.analyze(diff['diff'], h)
                proof = plan['proof']
                folder = Path(diff['diff']).parent/proof['key']
                originals = {name:(folder/name).read_bytes() for name in ['target-word.docx','source-word.docx','comparison.docx','evidence.json']}
                for file in originals:
                    for name, data in originals.items():
                        (folder/name).write_bytes(data)
                    (folder/file).write_bytes(b'tampered')
                    with self.assertRaisesRegex(ValueError, 'STALE_PLAN'):
                        skill.apply(diff['diff'], h, ['s0-0'], tmp, plan['target_sha256'], proof)
                self.assertEqual(run.call_count,1)
