"""Verify that the domain remains importable without Word, Tkinter or the old GUI."""
import subprocess
import sys
import unittest
from pathlib import Path


class ArchitectureBoundary(unittest.TestCase):
    def test_core_loads_without_gui_or_com(self):
        src=Path(__file__).resolve().parents[1]/'src'
        code="import sys;sys.path.insert(0,sys.argv[1]);import core.cherry_pick;assert not any(x in sys.modules for x in ('tkinter','word_patch','pythoncom','win32com'))"
        result=subprocess.run([sys.executable,'-c',code,str(src)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)


if __name__=='__main__':
    unittest.main()
