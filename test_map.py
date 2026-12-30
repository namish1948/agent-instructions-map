import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from instructions import chain, explain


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

    def test_fallback_priority(self):
        (self.root / 'app' / 'TEAM_GUIDE.md').write_text('fictional guide')
        (self.root / 'app' / '.agents.md').write_text('fictional fallback')
        names = ['TEAM_GUIDE.md', '.agents.md']
        self.assertEqual(chain(self.root, 'app', names)[-1], 'app/AGENTS.override.md')
        for name in ['AGENTS.override.md', 'AGENTS.md']:
            (self.root / 'app' / name).write_text('')
        self.assertEqual(chain(self.root, 'app', names)[-1], 'app/TEAM_GUIDE.md')
        self.assertEqual(dict(explain(self.root, 'app', names))['app/.agents.md'],
                         'shadowed by TEAM_GUIDE.md')
        (self.root / 'app' / 'TEAM_GUIDE.md').write_text('')
        self.assertEqual(chain(self.root, 'app', names)[-1], 'app/.agents.md')
        self.assertEqual(chain(self.root, 'app'), ['AGENTS.md'])

    def test_fallback_names_cannot_escape(self):
        for name in ('../outside.md', '/outside.md', 'sub/guide.md', 'C:guide.md',
                     'sub\\guide.md', '', '..', '.'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                chain(self.root, 'app', [name])

    def test_fallback_cli(self):
        (self.root / 'app' / 'AGENTS.override.md').write_text('')
        (self.root / 'app' / 'AGENTS.md').write_text('')
        (self.root / 'app' / 'TEAM_GUIDE.md').write_text('fictional private text')
        cmd = [sys.executable, 'instructions.py', '--root', str(self.root),
               '--fallback', 'TEAM_GUIDE.md', '--fallback', 'TEAM_GUIDE.md',
               '--diff', '.', 'app', '--json']
        output = subprocess.check_output(cmd, text=True)
        self.assertEqual(json.loads(output), {
            'removed': [], 'added': ['app/TEAM_GUIDE.md']})
        self.assertNotIn('fictional private text', output)
        bad = subprocess.run(cmd + ['--fallback', '../outside.md'],
                             capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
