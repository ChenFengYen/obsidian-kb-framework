import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import setup_v2
from framework import moc_overview


def make_example(root):
    config = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
    setup_v2.create_vault(config, root)
    moc = root / 'General/Map/General_MOC.md'
    original = moc.read_text(encoding='utf-8')
    assert '## §1 Core relationships' in original
    quote = 'Measurements supply Evidence.'
    body = original.replace('## §1 Core relationships',
                            '## §1 Measurement: how observations from different instruments become comparable')
    body = body.replace('Group concepts by how they relate, not alphabetically.',
                        '**Inputs**\n' + '\n'.join('- [[Sensor ' + str(i) + ']] —— ' + quote
                        for i in range(1, 8)))
    body += '\n- [[Evidence]] —— Observations become comparable.\n'
    moc.write_text(body, encoding='utf-8')
    notes = root / 'General/Note'
    for i in range(1, 8):
        (notes / ('Sensor ' + str(i) + '.md')).write_text('Feeds [[Evidence]].\n', encoding='utf-8')
    (notes / 'Evidence.md').write_text('Measurements.\n', encoding='utf-8')
    decisions = root.parent / 'decisions.json'
    decisions.write_text(json.dumps({'relations': [{'a': 'Sensor 1', 'b': 'Evidence', 'dir': '->',
                          'source': 'agent', 'quote': quote}],
                          'layout': {'stages': [['§1'], ['§2']], 'quote': quote}}), encoding='utf-8')
    return moc, decisions


class OverviewTests(unittest.TestCase):
    def test_installed_tools_preview_embed_rebuild_and_detect_stale_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'vault'
            moc, decisions = make_example(root)
            def run(tool, *args):
                return subprocess.run([sys.executable, '-B', str(root / 'tools' / tool), *args],
                                      cwd=root, capture_output=True, encoding='utf-8')
            args = ('General_MOC', '--curation', str(decisions), '--embed')
            original = moc.read_bytes()
            preview = run('moc_overview.py', *args, '--preview')
            self.assertEqual(preview.returncode, 0, preview.stderr)
            self.assertEqual(original, moc.read_bytes())
            build = run('moc_overview.py', *args)
            self.assertEqual(build.returncode, 0, build.stderr)
            page = root / 'General/Interactive/General_MOC_overview.html'
            before = page.read_bytes()
            data = moc_overview.read_page_data(page)
            self.assertEqual(data['stats']['notes'], 8)
            self.assertEqual(data['groups'][0]['label'], 'Inputs')
            self.assertEqual(data['layoutSource']['line'], data['relations'][0]['loc']['line'])
            self.assertEqual(run('moc_overview.py', '--all', '--embed').returncode, 0)
            self.assertEqual(page.read_bytes(), before)
            self.assertEqual(moc.read_text(encoding='utf-8').count('![[General_MOC_overview.html'), 1)
            check = run('check_interactive.py')
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            self.assertNotIn('overview is stale', check.stdout)
            moc.write_text(moc.read_text(encoding='utf-8').replace('Measurements supply Evidence.',
                                                                   'Review the evidence.'), encoding='utf-8')
            self.assertIn('overview is stale', run('check_interactive.py').stdout)
            self.assertNotEqual(run('moc_overview.py', 'General_MOC').returncode, 0)
            self.assertEqual(page.read_bytes(), before)
