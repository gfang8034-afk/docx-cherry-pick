import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'/'engine'))
import legacy_worker as worker


class WorkerGuards(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        case = ROOT/'examples'/'equipment-procurement-v2'
        self.a = next(case.glob('A_*.docx'))
        self.b = next(case.glob('B_*.docx'))
        self.h = next(case.glob('H_*.docx'))
        self.diff = worker.make_diff(self.a, self.b, self.folder)['diff']
        self.plan = worker.analyze(self.diff, self.h)
        self.copies = next(c for c in self.plan['items'] if '副本三份' in c['before'])

    def altered_target(self, alter):
        root, paragraphs, _, _ = worker.inspect(self.h)
        alter(root, paragraphs)
        out = self.folder/'altered.docx'
        with ZipFile(self.h) as src, ZipFile(out,'w') as z:
            for entry in src.infolist():
                z.writestr(entry, etree.tostring(root) if entry.filename==worker.PART else src.read(entry))
        return out

    def test_scope_and_row_number_dependencies(self):
        self.assertEqual(self.copies['status'], '可应用')
        for c in self.plan['items']:
            if c['before'] in ('22','23','24'):
                self.assertEqual(c['status'], '不支持')
        bond = next(c for c in self.plan['items'] if c['before']=='人民币1万元')
        self.assertEqual(bond['status'],'冲突')
        self.assertEqual(bond['target_text'],'免收')
        control = next(c for c in self.plan['items'] if '扩展采集' in c['before'])
        self.assertEqual(control['status'],'不支持')

    def test_repeated_text_is_not_guessed(self):
        def duplicate(root, paragraphs):
            p = paragraphs[self.copies['target_index']]
            p.addnext(copy.deepcopy(p))
        target = self.altered_target(duplicate)
        c = next(c for c in worker.analyze(self.diff,target)['items'] if c['id']==self.copies['id'])
        self.assertEqual(c['status'],'无法定位')

    def test_non_text_changes_are_disclosed_not_silently_ignored(self):
        value=json.loads(Path(self.diff).read_text(encoding='utf8'))
        base=worker.inspect(self.a)[3]
        formatting=next(b for b in value['unsupported_blocks'] if b['kind']=='markup' and any('未完成安全联锁' in t for t in base[slice(*b['base_range'])]))
        self.assertIn('格式变化',formatting['reason'])
        self.assertTrue(any(b['kind']=='part' and b['part'].startswith('word/header') for b in value['unsupported_blocks']))
        self.assertFalse(any('未完成安全联锁' in c['before'] for c in value['changes']))

    def test_changed_row_label_rejected(self):
        def relabel(root, paragraphs):
            row = next(a for a in paragraphs[self.copies['target_index']].iterancestors() if a.tag==worker.W+'tr')
            node = next(n for n in row.iter(worker.W+'t') if n.text=='文件份数')
            node.text='别的事项'
        target = self.altered_target(relabel)
        c = next(c for c in worker.analyze(self.diff,target)['items'] if c['id']==self.copies['id'])
        self.assertEqual(c['status'],'不支持')

    def test_stale_and_invalid_selections_never_start_word(self):
        with patch.object(worker,'word_verify',side_effect=AssertionError('Must not start Word')):
            for ids in ([],['unknown'],[self.copies['id']]*2):
                with self.assertRaisesRegex(ValueError,'INVALID_SELECTION'):
                    worker.apply(self.diff,self.h,ids,self.folder,self.plan['target_sha256'])
            with self.assertRaisesRegex(ValueError,'STALE_TARGET'):
                worker.apply(self.diff,self.h,[self.copies['id']],self.folder,'stale')

    def test_source_snapshot_change_rejected(self):
        snapshot=Path(self.diff).parent/'base.docx'
        with snapshot.open('ab') as f:
            f.write(b'changed')
        with self.assertRaisesRegex(ValueError,'STALE_DIFF'):
            worker.analyze(self.diff,self.h)

    def test_word_failure_does_not_publish_result(self):
        with patch.object(worker,'word_verify',side_effect=RuntimeError('Word unavailable')):
            with self.assertRaisesRegex(RuntimeError,'Word unavailable'):
                worker.apply(self.diff,self.h,[self.copies['id']],self.folder,self.plan['target_sha256'])
        self.assertFalse(list(self.folder.glob('apply-*/result.docx')))
        self.assertEqual(len(list(self.folder.glob('apply-*/failure.json'))),1)

    def test_existing_revisions_block_analysis(self):
        def add_revision(root, paragraphs):
            paragraphs[0].append(etree.Element(worker.W+'ins'))
        target=self.altered_target(add_revision)
        with self.assertRaisesRegex(ValueError,'EXISTING_REVISIONS'):
            worker.analyze(self.diff,target)


if __name__=='__main__':
    unittest.main()
