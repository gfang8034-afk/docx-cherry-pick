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
                    (folder/'comparison.docx').write_bytes(b'test')
                    return []
                run.side_effect = comparison
                plan = skill.analyze(diff['diff'], h)
                proof = plan['proof']
                folder = Path(diff['diff']).parent/proof['key']
                for file in ['comparison.docx','evidence.json']:
                    (folder/file).write_bytes(b'tampered')
                    with self.assertRaisesRegex(ValueError, 'STALE_PLAN'):
                        skill.apply(diff['diff'], h, ['s0-0'], tmp, plan['target_sha256'], proof)
                self.assertEqual(run.call_count,1)
