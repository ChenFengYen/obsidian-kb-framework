"""Tests for framework/moc_health.py, the check that ships with KB-STRUCT-002."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'framework'))

import moc_health as mh  # noqa: E402


def vault(files):
    return {rel: text for rel, text in files.items()}


class MocHealthTests(unittest.TestCase):
    def test_note_with_no_link_to_its_map_neighbours_is_isolated(self):
        # The pattern the rule names: each note gets a one-line summary, no sentence joins them
        r = mh.analyze(vault({
            'Stats/Map/Stats_MOC.md': '[[A]] relates to [[B]]; [[C]] is listed alone.',
            'Stats/Note/A.md': 'see [[B]]',
            'Stats/Note/B.md': 'text',
            'Stats/Note/C.md': 'text',
        }))
        self.assertEqual(r['isolated'], [('Stats_MOC', 3, ['Stats/Note/C.md'])])

    def test_reachability_counts_hub_notes_as_design_not_defect(self):
        r = mh.analyze(vault({
            'Home.md': '[[Stats_MOC]]',
            'Stats/Map/Stats_MOC.md': '[[Hub]]',
            'Stats/Note/Hub.md': '[[Leaf]]',
            'Stats/Note/Leaf.md': 'text',
            'Stats/Note/Lost.md': 'text',
        }))
        self.assertEqual(r['notes'], 3)
        self.assertEqual(r['not_collected'], 2)       # Leaf and Lost are not in any MOC
        self.assertEqual(r['unreachable'], ['Stats/Note/Lost.md'])  # Leaf is reached through Hub

    def test_maps_sharing_notes_without_linking_each_other(self):
        r = mh.analyze(vault({
            'Stats/Map/Stats_MOC.md': '[[H]] [[R]]',
            'Gen/Map/Genomics_MOC.md': '[[H]] [[R]]',
            'Bio/Map/Breeding_MOC.md': '[[H]] and the statistical side in [[Stats_MOC]]',
            'Stats/Note/H.md': 'text',
            'Stats/Note/R.md': 'text',
        }))
        # Breeding links Stats, so that pair is excluded; it still shares H with Genomics unlinked
        self.assertEqual(r['unlinked_pairs'], [(2, 'Genomics_MOC', 'Stats_MOC'),
                                               (1, 'Breeding_MOC', 'Genomics_MOC')])
        self.assertEqual(sorted(r['no_outlinks']), ['Genomics_MOC', 'Stats_MOC'])

    def test_frontmatter_code_and_embeds_are_not_links_but_aliases_resolve(self):
        r = mh.analyze(vault({
            'Stats/Map/Stats_MOC.md': ('---\nup: "[[Other_MOC]]"\n---\n'
                                       '```\n[[B]]\n```\n![[B]]\n[[Alias of A]]'),
            'Other/Map/Other_MOC.md': 'text',
            'Stats/Note/A.md': '---\naliases:\n  - Alias of A\n---\ntext',
            'Stats/Note/B.md': 'text',
        }))
        self.assertEqual(r['isolated'], [('Stats_MOC', 1, ['Stats/Note/A.md'])])
        self.assertIn('Stats_MOC', r['no_outlinks'])  # the up: link to Other_MOC is frontmatter
        self.assertNotIn('Other_MOC', r['no_outlinks'])  # collects no note yet, so not reported

    def test_home_is_a_start_point_but_not_a_map(self):
        r = mh.analyze(vault({
            'Start.md': '[[A]]',
            'Stats/Note/A.md': 'text',
        }), home='Start.md')
        self.assertEqual(r['unreachable'], [])
        self.assertEqual(r['isolated'], [])
        self.assertEqual(r['no_outlinks'], [])

    def test_runs_on_a_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'Stats' / 'Map').mkdir(parents=True)
            (root / 'Stats' / 'Note').mkdir(parents=True)
            (root / 'Home.md').write_text('[[Stats_MOC]]', encoding='utf-8')
            (root / 'Stats' / 'Map' / 'Stats_MOC.md').write_text('[[A]]', encoding='utf-8')
            (root / 'Stats' / 'Note' / 'A.md').write_text('text', encoding='utf-8')
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(mh.main(['--root', str(root)]), 0)
            self.assertIn('unreachable 0', out.getvalue())


if __name__ == '__main__':
    unittest.main()
