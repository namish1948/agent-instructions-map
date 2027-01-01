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

    def test_budget_reports_real_byte_lengths_without_reading(self):
        from unittest.mock import patch
        from instructions import budget_report
        (self.root / 'AGENTS.md').write_bytes('é🙂'.encode('utf8'))
        (self.root / 'app/AGENTS.override.md').write_bytes(b'12345')
        (self.root / 'app/AGENTS.md').write_bytes(b'x' * 1000)
        with patch.object(Path, 'open', side_effect=AssertionError('content read')), \
             patch.object(Path, 'read_bytes', side_effect=AssertionError('content read')), \
             patch.object(Path, 'read_text', side_effect=AssertionError('content read')):
            report = budget_report(self.root, 'app', 9)
        self.assertEqual(report, {
            'budget_bytes': 9, 'total_bytes': 11, 'remaining_bytes': 0,
            'over_by_bytes': 2, 'first_exceeding_file': 'app/AGENTS.override.md',
            'files': [
                {'path': 'AGENTS.md', 'bytes': 6, 'cumulative_bytes': 6},
                {'path': 'app/AGENTS.override.md', 'bytes': 5, 'cumulative_bytes': 11}]})

    def test_budget_exact_boundary_zero_and_empty(self):
        from instructions import budget_report
        (self.root / 'AGENTS.md').write_bytes(b'abc')
        (self.root / 'app/AGENTS.override.md').write_bytes(b'12345')
        exact = budget_report(self.root, 'app', 8)
        self.assertEqual(exact['remaining_bytes'], 0)
        self.assertEqual(exact['over_by_bytes'], 0)
        self.assertIsNone(exact['first_exceeding_file'])
        self.assertEqual(budget_report(self.root, 'app', 0)['first_exceeding_file'], 'AGENTS.md')
        self.assertEqual(budget_report(self.root, 'app', 15)['remaining_bytes'], 7)
        (self.root / 'AGENTS.md').write_bytes(b'')
        self.assertEqual(budget_report(self.root, '.', 0)['files'], [])

    def test_budget_fallback_and_symlink(self):
        from instructions import budget_report
        (self.root / 'app/AGENTS.override.md').write_bytes(b'')
        (self.root / 'app/AGENTS.md').write_bytes(b'')
        (self.root / 'app/TEAM_GUIDE.md').write_bytes(b'fictional guide')
        report = budget_report(self.root, 'app', 100, ['TEAM_GUIDE.md'])
        self.assertEqual(report['files'][-1]['path'], 'app/TEAM_GUIDE.md')
        self.assertEqual(report['files'][-1]['bytes'], 15)
        symlink = self.root / 'app/AGENTS.override.md'
        symlink.unlink()
        try:
            symlink.symlink_to(self.root / 'AGENTS.md')
        except OSError:
            self.skipTest('symlinks unavailable')
        self.assertEqual(budget_report(self.root, 'app', 100, ['TEAM_GUIDE.md'])['files'][-1]['path'],
                         'app/TEAM_GUIDE.md')

    def test_budget_cli_text_json_and_bad_arguments(self):
        cmd = [sys.executable, 'instructions.py', '--root', str(self.root), '--budget', '20', '.', 'app']
        output = subprocess.check_output(cmd, text=True)
        self.assertIn('AGENTS.md', output)
        self.assertIn('first exceeding file: app/AGENTS.override.md', output)
        self.assertNotIn('private instruction', output)
        data = json.loads(subprocess.check_output(cmd + ['--json'], text=True))
        self.assertEqual(data['.']['total_bytes'], 19)
        self.assertEqual(data['app']['total_bytes'], 38)
        self.assertEqual(data['app']['over_by_bytes'], 18)
        for flags in [['--budget', '-1', '.'], ['--budget', '9', '--diff', '.', 'app'],
                      ['--budget', '9', '..']]:
            process = subprocess.run([sys.executable, 'instructions.py', '--root', str(self.root)] + flags,
                                     capture_output=True, text=True)
            self.assertEqual(process.returncode, 2)
