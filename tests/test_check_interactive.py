"""Tests for the pure logic of framework/check_interactive.py (KB-VISUAL-005).

The cases come from failures met while the check was first used upstream.
"""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'framework'))

import check_interactive as ci  # noqa: E402


class EmbedSizeTests(unittest.TestCase):
    def test_mixed_percent_and_native_size_is_ignored_by_the_plugin(self):
        # `100%x760` is neither a bare-number size nor a width/height key
        self.assertEqual(ci.classify_size('100%x760'), 'invalid')

    def test_css_and_native_sizes_are_accepted(self):
        self.assertEqual(ci.parse_size_token('height: 640px'), ({'height': '640px'}, []))
        self.assertEqual(ci.parse_size_token('width: 100%; height: 760px'),
                         ({'width': '100%', 'height': '760px'}, []))
        self.assertEqual(ci.parse_size_token('800x600'), ({'width': '800px', 'height': '600px'}, []))

    def test_partly_valid_size_keeps_the_valid_part(self):
        self.assertEqual(ci.parse_size_token('100%x760; height: 700px'), ({'height': '700px'}, ['100%x760']))
        self.assertEqual(ci.classify_size('100%x760; height: 700px'), 'partial')

    def test_unsafe_length_is_dropped(self):
        self.assertEqual(ci.classify_size('height: calc(100% - 10px)'), 'invalid')

    def test_no_size_is_fine(self):
        self.assertEqual(ci.classify_size(''), 'none')


class EmbedParsingTests(unittest.TestCase):
    def test_embeds_in_code_are_examples_not_embeds(self):
        md = ('body ![[A_erd.html|height: 640px]]\n'
              'inline `![[B_x.html|height: 1px]]`\n'
              '```markdown\n![[Note_topic.html|height: 640px]]\n```\n')
        self.assertEqual(ci.find_html_embeds(md), [('A_erd.html', 'height: 640px')])

    def test_table_escaped_pipe_and_non_html_embeds(self):
        md = '| ![[Domain/Interactive/A_x.html\\|height: 500px]] | ![[figure.png]] |'
        self.assertEqual(ci.find_html_embeds(md), [('Domain/Interactive/A_x.html', 'height: 500px')])

    def test_anchor_is_stripped_from_target(self):
        self.assertEqual(ci.find_html_embeds('![[A_x.html#top]]'), [('A_x.html', '')])


class UrlScanTests(unittest.TestCase):
    def test_svg_namespace_is_not_external(self):
        page = '<script>document.createElementNS("http://www.w3.org/2000/svg","g")</script>'
        self.assertEqual(ci.scan_urls(page), ([], [], []))

    def test_cdn_script_fonts_images_and_fetch_are_loads(self):
        page = ('<script src="https://cdn.example.com/d3.js"></script>'
                '<style>@import url("https://fonts.example.com/a.css");'
                'body{background:url(//img.example.com/x.png)}</style>'
                '<script>fetch("https://api.example.com/v1")</script>')
        loads, links, _ = ci.scan_urls(page)
        urls = {u for _, u in loads}
        for expected in ('https://cdn.example.com/d3.js', 'https://fonts.example.com/a.css',
                         '//img.example.com/x.png', 'https://api.example.com/v1'):
            self.assertIn(expected, urls)
        self.assertEqual(links, [])

    def test_anchor_href_is_a_link_not_a_load(self):
        self.assertEqual(ci.scan_urls('<a href="https://example.com/doc">doc</a>'),
                         ([], ['https://example.com/doc'], []))

    def test_bare_url_stops_at_non_ascii_punctuation(self):
        _, _, others = ci.scan_urls('<p>data from https://example.org/data' + chr(0x3002) + '</p>')
        self.assertEqual(others, ['https://example.org/data'])


class SandboxApiTests(unittest.TestCase):
    def test_history_replace_state_is_flagged(self):
        found = ci.scan_sandbox_apis("try{history.replaceState(null,'','#step=1')}catch(e){}")
        self.assertEqual([f[0] for f in found], ['history.pushState/replaceState'])

    def test_property_named_top_is_not_parent_frame_access(self):
        self.assertEqual(ci.scan_sandbox_apis('const r=el.getBoundingClientRect(); y=r.top.toFixed(1); box.top=3'), [])

    def test_modals_and_storage_are_flagged(self):
        names = [f[0] for f in ci.scan_sandbox_apis("alert('x'); localStorage.setItem('a',1)")]
        self.assertIn('localStorage', names)
        self.assertIn('alert/confirm/prompt', names)


class PageFactsTests(unittest.TestCase):
    def test_script_detection(self):
        self.assertTrue(ci.has_script('<script>let a=1</script>'))
        self.assertTrue(ci.has_script('<button onclick="go()">x</button>'))
        self.assertFalse(ci.has_script('<svg><rect/></svg><script></script>'))

    def test_name_prefix_must_be_an_embedding_note(self):
        self.assertTrue(ci.name_matches('Schema design_layered ERD.html', ['Schema design']))
        self.assertFalse(ci.name_matches('erd_layers.html', ['Schema design']))

    def test_digest_strips_bom_like_text_decoder(self):
        body = '<p>text</p>'
        self.assertEqual(ci.text_digest(ci.decode_html(b'\xef\xbb\xbf' + body.encode('utf-8'))),
                         ci.text_digest(body))

    def test_non_utf8_is_rejected(self):
        self.assertIsNone(ci.decode_html(b'<p>\xa4\xa4</p>'))

    def test_corrupted_characters_are_counted(self):
        self.assertEqual(ci.count_bad_chars('a' + chr(0xFFFD) + 'b' + chr(0xE000)), 2)

    def test_approval_status(self):
        p, d = 'Domain/Interactive/A_x.html', 'abc'
        self.assertEqual(ci.approval_status(False, None, p, d), ci.NOT_NEEDED)
        self.assertTrue(ci.approval_status(True, None, p, d).startswith('not approved (no plugin settings'))
        self.assertEqual(ci.approval_status(True, {'allowHtmlScripts': False}, p, d),
                         'not approved (scripts switched off)')
        settings = {'allowHtmlScripts': True, 'approvedScriptFiles': {p: d}}
        self.assertEqual(ci.approval_status(True, settings, p, d), ci.APPROVED)
        self.assertEqual(ci.approval_status(True, settings, p, 'changed'), 'content changed, approve again')
        self.assertEqual(ci.approval_status(True, settings, 'Other/Interactive/B.html', d), 'not approved')

    def test_interactive_dir(self):
        self.assertTrue(ci.in_interactive_dir('Domain/Interactive/A_x.html'))
        self.assertFalse(ci.in_interactive_dir('Domain/Pic/A_x.html'))
        self.assertFalse(ci.in_interactive_dir('A_x.html'))


class RenderHelperTests(unittest.TestCase):
    def test_hash_slug_names_each_render_state(self):
        # KB-VISUAL-006 rule 9: "on open" and "#step=8" must land in separate screenshot files
        self.assertEqual(ci.hash_slug(''), 'start')
        self.assertEqual(ci.hash_slug('#step=8'), 'step-8')
        self.assertEqual(ci.hash_slug('#step=3&phase=2'), 'step-3-phase-2')

    def test_page_url_keeps_the_hash(self):
        url = ci.page_url(str(Path(tempfile.gettempdir()) / 'page.html'), 'step=8')
        self.assertTrue(url.startswith('file:///'))
        self.assertTrue(url.endswith('page.html#step=8'))
        self.assertFalse(ci.page_url('page.html').endswith('#'))


VAULT = ['Stats/Map/Methods_MOC.md', 'Stats/Note/Heritability.md',
         'Lab/Note/Error.md', 'Code/Note/Error.md', 'Lab/Pic/a.png']


class NoteLinkTests(unittest.TestCase):
    def test_scan_decodes_entities_and_percent_encoding(self):
        page = ('<a href="obsidian://open?vault=Vault&amp;file=Stats/Map/Methods_MOC&amp;paneType=tab">1</a>'
                '<a href="obsidian://open?vault=Vault&file=Heritabilit%79">2</a>')
        found = [(v, f, p) for _, v, f, p in ci.scan_obsidian_links(page)]
        self.assertEqual(found, [('Vault', 'Stats/Map/Methods_MOC', None), ('Vault', 'Heritability', None)])

    def test_plus_is_not_a_space(self):
        _, _, f, _ = ci.scan_obsidian_links('<a href="obsidian://open?file=C%2B%2B+tips">x</a>')[0]
        self.assertEqual(f, 'C+++tips')

    def test_full_path_and_bare_name_both_resolve(self):
        # Both forms opened the note when tested upstream
        self.assertEqual(ci.resolve_obsidian_file('Stats/Map/Methods_MOC', VAULT)[0], 'ok')
        self.assertEqual(ci.resolve_obsidian_file('Methods_MOC', VAULT)[0], 'ok')
        self.assertEqual(ci.resolve_obsidian_file('lab/pic/A.PNG', VAULT)[0], 'ok')

    def test_moved_note_is_missing_and_shared_name_is_ambiguous(self):
        self.assertEqual(ci.resolve_obsidian_file('Stats/Note/Methods_MOC', VAULT)[0], 'missing')
        self.assertEqual(ci.resolve_obsidian_file('No such note', VAULT)[0], 'missing')
        status, hits = ci.resolve_obsidian_file('Error', VAULT)
        self.assertEqual((status, len(hits)), ('ambiguous', 2))

    def test_levels(self):
        page = ('<a href="obsidian://open?vault=Vault&file=Stats/Map/Methods_MOC">ok</a>'
                '<a href="obsidian://open?vault=Vault&file=Old/Note/Heritability">moved</a>'
                '<a href="obsidian://open?vault=Other&file=Error">shared name, other vault</a>'
                '<a href="obsidian://open?path=C:/x/y.md">absolute</a>'
                "<script>window.open('obsidian://open?vault=' + v + '&file=' + f)</script>")
        errs, warns, n = ci.check_obsidian_links(page, VAULT, 'Vault')
        self.assertEqual(n, 5)
        self.assertEqual(errs, ["broken note link: 'Old/Note/Heritability' not found"])
        self.assertEqual(len(warns), 4)  # other vault, shared name, path=, built by script


class WholeVaultTests(unittest.TestCase):
    def test_check_reports_each_kind_of_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'Demo' / 'Note').mkdir(parents=True)
            (root / 'Demo' / 'Interactive').mkdir(parents=True)
            (root / 'Demo' / 'Pic').mkdir(parents=True)
            (root / 'Demo' / 'Note' / 'A.md').write_text(
                '![[A_ok.html|height: 640px]]\n![[A_bad.html|100%x760]]\n'
                '![[missing.html]]\n![[A_misplaced.html]]\n', encoding='utf-8')
            (root / 'Demo' / 'Interactive' / 'A_ok.html').write_text('<p>ok</p>', encoding='utf-8')
            (root / 'Demo' / 'Interactive' / 'A_bad.html').write_text(
                '<script src="https://cdn.example.com/x.js"></script>', encoding='utf-8')
            (root / 'Demo' / 'Interactive' / 'orphan.html').write_text('<p>x</p>', encoding='utf-8')
            (root / 'Demo' / 'Pic' / 'A_misplaced.html').write_text('<p>x</p>', encoding='utf-8')

            html_files, embeds, unresolved, _ = ci.collect(str(root))
            self.assertEqual(unresolved, [('Demo/Note/A.md', 'missing.html')])
            self.assertEqual(embeds['Demo/Interactive/orphan.html'], [])
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(ci.check(str(root)), 1)

            for name in ('A_bad.html', 'orphan.html'):
                (root / 'Demo' / 'Interactive' / name).unlink()
            (root / 'Demo' / 'Pic' / 'A_misplaced.html').unlink()
            (root / 'Demo' / 'Note' / 'A.md').write_text('![[A_ok.html|height: 640px]]\n', encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(ci.check(str(root)), 0)


if __name__ == '__main__':
    unittest.main()
