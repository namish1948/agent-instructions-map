import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from instructions import chain


class TestMap(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / 'app').mkdir()
        for path in ['AGENTS.md', 'app/AGENTS.md', 'app/AGENTS.override.md']:
            (self.root / path).write_text('private instruction')

    def test_order(self):
        self.assertEqual(chain(self.root, 'app'), ['AGENTS.md', 'app/AGENTS.override.md'])

    def test_empty_override(self):
        (self.root / 'app/AGENTS.override.md').write_text('')
        self.assertEqual(chain(self.root, 'app')[-1], 'app/AGENTS.md')

    def test_escape(self):
        with self.assertRaises(ValueError):
            chain(self.root, '..')

    def test_diff(self):
        out = subprocess.check_output([sys.executable, 'instructions.py', '--root',
                                       str(self.root), '--diff', '.', 'app', '--json'])
        self.assertEqual(json.loads(out), {'added': ['app/AGENTS.override.md'], 'removed': []})

    def test_explain(self):
        cmd = [sys.executable, 'instructions.py', '--root', str(self.root), '--explain', 'app']
        output = subprocess.check_output(cmd, text=True)
        self.assertIn('app/AGENTS.md (shadowed by override)', output)
        self.assertNotIn('private instruction', output)
        (self.root / 'app/AGENTS.override.md').write_text('')
        data = json.loads(subprocess.check_output(cmd + ['--json']))
        self.assertEqual(data['app'], {
            'AGENTS.override.md': 'missing', 'AGENTS.md': 'selected',
            'app/AGENTS.override.md': 'empty', 'app/AGENTS.md': 'selected'})
