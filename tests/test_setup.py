import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import setup_v2
from framework.validate_conventions import (build_index, headline, parse_registry,
                                            rules_for_trigger, validate)

REGISTRY = ROOT / 'conventions' / 'registry.md'


def mutated_tree(tmp, mutate):
    '''Copy the Convention tree with one edit applied to the registry.'''
    tree = Path(tmp) / 'conventions'
    shutil.copytree(ROOT / 'conventions', tree)
    target = tree / 'registry.md'
    text = target.read_text(encoding='utf-8')
    changed = mutate(text)
    assert changed != text, 'the mutation did not change the registry'
    target.write_text(changed, encoding='utf-8')
    return tree


DOMAIN_TABLE = """

## Domain rule ids

| id | name_zh | lifecycle | note |
|---|---|---|---|
| `PHENO-QC-001` | [[Object level QC stays binary]] | active | — |
| `PHENO-TRAIT-002` | — | retired | downgraded into the table it governed |
"""


def with_domain_table(text):
    return text + DOMAIN_TABLE


def claiming(root, rule_id):
    '''Point one core Convention at another id, and return the tree.'''
    victim = root / 'conventions' / 'core' / 'Do not invent facts or thresholds.md'
    victim.write_text(
        victim.read_text(encoding='utf-8').replace('KB-EVIDENCE-001', rule_id),
        encoding='utf-8',
    )
    return root / 'conventions'


def all_text(root):
    suffixes = {'.md', '.yaml', '.yml', '.json', '.py', '.js'}
    chunks = []
    for path in Path(root).rglob('*'):
        if path.is_file() and path.suffix.lower() in suffixes:
            chunks.append(path.read_text(encoding='utf-8'))
    return '\n'.join(chunks)


class SetupTests(unittest.TestCase):
    def test_source_conventions_are_valid(self):
        self.assertEqual(validate(ROOT / 'conventions'), [])

    def test_invalid_convention_reports_schema_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'bad.md'
            path.write_text('---\ntype: note\nseverity: fatal\n---\n', encoding='utf-8')
            errors = validate(tmp)
            self.assertTrue(any('missing' in error for error in errors))
            self.assertTrue(any('invalid severity' in error for error in errors))

    def test_general_defaults_are_portable(self):
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'vault'
            setup_v2.create_vault(cfg, target)
            self.assertTrue((target / 'AGENTS.md').is_file())
            self.assertTrue((target / 'CLAUDE.md').is_file())
            self.assertTrue((target / 'GEMINI.md').is_file())
            self.assertTrue((target / 'AgentRules.md').is_file())
            self.assertFalse((target / 'Papers').exists())
            self.assertFalse((target / '.claude' / 'settings.local.json').exists())
            self.assertEqual(validate(target / 'KnowledgeBase' / 'Convention'), [])
            text = all_text(target)
            self.assertNotIn('ChenFengYen', text)
            self.assertNotIn('ObsidianWork', text)
            self.assertNotIn('Plant physiology', text)

    def test_agents_contract_is_whole_and_within_the_load_cap(self):
        '''The contract must carry its own end marker and fit in one load.

        Measured 2026-09-02 against Antigravity: a rules file is truncated at
        24,000 bytes with no error, so a contract can arrive with its ending
        missing while everything else looks normal. `AGENTS-EOF` is what makes
        that visible from inside a session; this test is what keeps the file
        small enough that it never happens.
        '''
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'vault'
            setup_v2.create_vault(cfg, target)
            agents = (target / 'AGENTS.md').read_text(encoding='utf-8')
            self.assertTrue(agents.rstrip().endswith('AGENTS-EOF'))
            self.assertIn('AGENTS-EOF', agents.split('## Startup self-check')[1])
            size = len((target / 'AGENTS.md').read_bytes())
            self.assertLess(size, 20000, 'AGENTS.md is approaching the 24,000-byte load cap')

    def test_opening_marker_is_named_only_at_the_end(self):
        '''The marker proves the tail arrived only if nothing above it names it.

        A self-check that asks "did you see AGENTS-EOF?" is answered by the
        model about its own context, and that kind of answer was measured to
        miss. Printing a marker is behavior instead - but only while the marker
        appears in the final instruction and nowhere earlier, in the contract or
        in an adapter that loads beside it.
        '''
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'vault'
            setup_v2.create_vault(cfg, target)
            agents = (target / 'AGENTS.md').read_text(encoding='utf-8')
            marker = setup_v2.START_MARKER
            self.assertEqual(agents.count(marker), 1)
            tail = [line for line in agents.splitlines() if line.strip()][-2:]
            self.assertIn(marker, tail[0])
            self.assertEqual(tail[1], 'AGENTS-EOF')
            for name in setup_v2.ADAPTER_FILES.values():
                adapter = target / name
                if adapter.is_file():
                    self.assertNotIn(marker, adapter.read_text(encoding='utf-8'), name)

    def test_contract_carries_the_pre_write_steps(self):
        '''The outline rule only bites if a step every write passes through
        names it. Upstream, the rule alone was the one most often missed.'''
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'vault'
            setup_v2.create_vault(cfg, target)
            agents = (target / 'AGENTS.md').read_text(encoding='utf-8')
            block = agents.split('## Before the first write')[1].split('\n## ')[0]
            self.assertIn('KB-COLLAB-002', block)
            self.assertIn('tools/vault_health.py --broken-links', block)
            self.assertTrue((target / 'tools' / 'vault_health.py').is_file())
            for path in ('Present the argument outline before writing.md',
                         'Enumerate every match before a batch replacement.md'):
                self.assertTrue(
                    list((target / 'KnowledgeBase' / 'Convention').rglob(path)), path
                )
            # The mojibake scan belongs to the Windows pack, not every vault.
            self.assertNotIn('mojibake', block)
            cfg['conventions'] = {'packs': ['core', 'obsidian', 'windows-zh-tw']}
            other = Path(tmp) / 'zh'
            setup_v2.create_vault(cfg, other)
            zh = (other / 'AGENTS.md').read_text(encoding='utf-8')
            self.assertIn('mojibake', zh.split('## Before the first write')[1].split('\n## ')[0])

    def test_agents_contract_carries_debrief_and_skills(self):
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'vault'
            setup_v2.create_vault(cfg, target)
            agents = (target / 'AGENTS.md').read_text(encoding='utf-8')
            self.assertIn('## Conversation debrief', agents)
            self.assertIn('## Available skills', agents)
            for skill in setup_v2.CORE_SKILLS:
                self.assertIn('/' + skill, agents)

    def test_neuroscience_has_no_domain_leakage(self):
        path = ROOT / 'examples' / 'configs' / 'neuroscience.yaml'
        cfg = yaml.safe_load(path.read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'neuro'
            setup_v2.create_vault(cfg, target)
            text = all_text(target)
            self.assertNotIn('植物表型', text)
            self.assertNotIn('Plant physiology', text)
            self.assertNotIn('Bioinformatics', text)
            self.assertFalse((target / 'Papers').exists())
            agents = (target / 'AGENTS.md').read_text(encoding='utf-8')
            self.assertNotIn('Zotero work', agents)
            self.assertNotIn('Paper processing', agents)

    def test_v1_batch_pipeline_scripts_are_not_installed(self):
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'no_v1_batch'
            setup_v2.create_vault(cfg, target)
            text = all_text(target)
            self.assertNotIn('concept_index.py', text)
            self.assertNotIn('extract_candidates.py', text)
            self.assertNotIn('quickadd-create-concept.js', text)
            self.assertFalse((target / 'Papers').exists())

    def test_paper_module_installs_its_runtime_dependencies(self):
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        cfg['modules']['paper_pipeline'] = True
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'papers'
            setup_v2.create_vault(cfg, target)
            scripts = target / 'Papers' / 'scripts'
            self.assertTrue((scripts / 'config.py').is_file())
            self.assertTrue((scripts / 'status_tracker.py').is_file())
            self.assertTrue((target / 'Papers' / 'PAPER_PROCESSING_GUIDE.md').is_file())
            result = subprocess.run(
                [sys.executable, str(scripts / 'insert_figures.py'), '--help'],
                cwd=target,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_zotero_module_points_to_the_standalone_tools(self):
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        cfg['modules']['zotero'] = True
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'zotero'
            setup_v2.create_vault(cfg, target)
            self.assertFalse((target / 'zotero-tools').exists())
            self.assertTrue((target / 'Papers' / 'PDF-raw').is_dir())
            agents = (target / 'AGENTS.md').read_text(encoding='utf-8')
            self.assertIn(setup_v2.ZOTERO_TOOLS_REPO, agents)
            self.assertIn('ZOTERO_AGENT_DIR', agents)

    def test_zotero_key_is_looked_up_only_through_the_variable(self):
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'vault'
            setup_v2.create_vault(cfg, target)
            probe = 'import vault_health; print(vault_health.zotero_env_path())'
            env = {k: v for k, v in os.environ.items() if k != 'ZOTERO_AGENT_DIR'}
            unset = subprocess.run([sys.executable, '-c', probe], cwd=target / 'tools',
                                   env=env, capture_output=True, text=True, check=False)
            self.assertEqual(unset.returncode, 0, unset.stderr)
            self.assertEqual(unset.stdout.strip(), 'None')
            agent_dir = Path(tmp) / 'zotero-with-ai-agent'
            env['ZOTERO_AGENT_DIR'] = str(agent_dir)
            set_ = subprocess.run([sys.executable, '-c', probe], cwd=target / 'tools',
                                  env=env, capture_output=True, text=True, check=False)
            self.assertEqual(set_.returncode, 0, set_.stderr)
            self.assertEqual(Path(set_.stdout.strip()), agent_dir / '.env')

    def test_generated_gitignore_keeps_any_env_file_out(self):
        if shutil.which('git') is None:
            self.skipTest('git not available')
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'vault'
            setup_v2.create_vault(cfg, target)
            nested = target / 'zotero-with-ai-agent'
            nested.mkdir()
            for path in (target / '.env', nested / '.env'):
                path.write_text('ZOTERO_API_KEY=secret\n', encoding='utf-8')
            subprocess.run(['git', 'init', '-q'], cwd=target, check=True)
            for rel in ('.env', 'zotero-with-ai-agent/.env'):
                ignored = subprocess.run(['git', 'check-ignore', '-q', rel], cwd=target)
                self.assertEqual(ignored.returncode, 0, rel + ' would be committed')

    def test_image_audit_runs_in_a_generated_vault_and_reports_outside_it(self):
        '''audit_images.py used to write to Papers/scripts/, which a vault
        without the paper module does not have, so it crashed before writing
        anything; and a report inside the vault would be committed by sync.'''
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'vault'
            setup_v2.create_vault(cfg, target)
            reports = Path(tmp) / 'reports'
            before = {p for p in target.rglob('*')}
            env = dict(os.environ, VAULT_AUDIT_REPORT_DIR=str(reports))
            run = subprocess.run([sys.executable, str(target / 'tools' / 'audit_images.py')],
                                 cwd=target, capture_output=True, env=env)
            self.assertEqual(run.returncode, 0, run.stderr.decode('utf-8', 'replace'))
            self.assertTrue((reports / 'image_audit_report.md').is_file())
            created = {p for p in target.rglob('*')} - before
            self.assertEqual({p for p in created if '__pycache__' not in p.parts}, set())

    def test_interactive_page_rule_ships_with_its_check(self):
        '''KB-VISUAL-005 tells the agent to run tools/check_interactive.py, so a
        vault that receives the rule must also receive the tool, and the tool
        must pass on a fresh vault that has no pages yet.'''
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'vault'
            setup_v2.create_vault(cfg, target)
            rule = (target / 'KnowledgeBase' / 'Convention'
                    / 'Use an interactive page only when a static figure cannot carry the relation.md')
            self.assertTrue(rule.is_file())
            self.assertIn('tools/check_interactive.py', rule.read_text(encoding='utf-8'))
            tool = target / 'tools' / 'check_interactive.py'
            self.assertTrue(tool.is_file())
            run = subprocess.run([sys.executable, str(tool)], cwd=target, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stdout.decode('utf-8', 'replace'))

    def test_moc_rule_ships_with_its_check(self):
        '''KB-STRUCT-002 tells the agent to run tools/moc_health.py, so a vault
        that receives the rule must also receive the tool, and the tool must run
        on a fresh vault and find its home note and domain MOC.'''
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'vault'
            setup_v2.create_vault(cfg, target)
            rule = (target / 'KnowledgeBase' / 'Convention'
                    / 'MOCs record relations, not tables of contents.md')
            self.assertTrue(rule.is_file())
            self.assertIn('tools/moc_health.py', rule.read_text(encoding='utf-8'))
            tool = target / 'tools' / 'moc_health.py'
            self.assertTrue(tool.is_file())
            run = subprocess.run([sys.executable, str(tool)], cwd=target, capture_output=True)
            out = run.stdout.decode('utf-8', 'replace')
            self.assertEqual(run.returncode, 0, out)
            self.assertIn('unreachable 0', out)


def citing(root, sentence):
    '''Append a sentence to one core Convention's body, and return the tree.'''
    victim = root / 'conventions' / 'core' / 'Do not invent facts or thresholds.md'
    victim.write_text(
        victim.read_text(encoding='utf-8') + '\n' + sentence + '\n',
        encoding='utf-8',
    )
    return root / 'conventions'


class ReferenceTests(unittest.TestCase):
    '''Ids cited in a note's body, as opposed to the one it claims.'''

    def run_with(self, sentence, domain=False):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / 'conventions', root / 'conventions')
            if domain:
                registry = root / 'conventions' / 'registry.md'
                registry.write_text(
                    with_domain_table(registry.read_text(encoding='utf-8')),
                    encoding='utf-8',
                )
            warnings = []
            errors = validate(citing(root, sentence), warnings=warnings)
            return [str(e) for e in errors], warnings

    def test_unregistered_citation_is_rejected_with_its_line(self):
        # The upstream vault had exactly this: a rule citing KB-CLAIM-001 for
        # a note whose id is KB-PRECISION-001. No check read body ids.
        errors, _ = self.run_with('See `KB-CLAIM-001` for citation rules.')
        hits = [e for e in errors if 'KB-CLAIM-001' in e]
        self.assertEqual(len(hits), 1, errors)
        self.assertRegex(hits[0], r'\.md:\d+: cites KB-CLAIM-001')

    def test_registered_citation_passes(self):
        errors, warnings = self.run_with('See KB-PRECISION-001 and KB-VISUAL-004.')
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_former_id_is_a_warning_naming_the_current_one(self):
        errors, warnings = self.run_with('Formerly filed as KB-AI-001.')
        self.assertEqual(errors, [])
        self.assertEqual(len(warnings), 1, warnings)
        self.assertIn('cite KB-EVIDENCE-004', warnings[0])

    def test_only_registry_namespaces_are_judged(self):
        errors, warnings = self.run_with('Encoded as UTF-8, per ISO-IEC-001.')
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_reserved_prefix_is_silent_until_enumerated(self):
        errors, _ = self.run_with('Compare PHENO-XXX-999.')
        self.assertEqual(errors, [])
        errors, _ = self.run_with('Compare PHENO-XXX-999.', domain=True)
        self.assertTrue([e for e in errors if 'PHENO-XXX-999' in e], errors)


class RegistryTests(unittest.TestCase):
    def test_unlisted_rule_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / 'conventions', root / 'conventions')
            victim = root / 'conventions' / 'core' / 'Do not invent facts or thresholds.md'
            victim.write_text(
                victim.read_text(encoding='utf-8').replace('KB-EVIDENCE-001', 'KB-UNLISTED-999'),
                encoding='utf-8',
            )
            errors = validate(root / 'conventions', strict=True)
            self.assertTrue(any('KB-UNLISTED-999' in error for error in errors))
            self.assertTrue(any('shipped' in error for error in errors))

    def test_shipped_check_is_off_for_a_subset(self):
        # A single domain folder holds only some ids. Without opting in, the
        # absent ones must not be reported as missing notes.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / 'conventions' / 'core', root / 'core')
            shutil.copy2(REGISTRY, root / 'core' / 'registry.md')
            errors = [str(e) for e in validate(root / 'core')]
            self.assertFalse([e for e in errors if 'marked shipped' in e], errors)
            strict = [str(e) for e in validate(root / 'core', strict=True)]
            self.assertTrue([e for e in strict if 'KB-LINK-001' in e])

    def test_reserved_prefix_is_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / 'conventions', root / 'conventions')
            victim = root / 'conventions' / 'core' / 'Do not invent facts or thresholds.md'
            victim.write_text(
                victim.read_text(encoding='utf-8').replace('KB-EVIDENCE-001', 'PHENO-QC-001'),
                encoding='utf-8',
            )
            errors = validate(root / 'conventions')
            self.assertFalse([error for error in errors if 'PHENO-QC-001' in error])

    def test_enumerated_prefix_rejects_an_unlisted_id(self):
        # The rows are what asks for the check: once PHENO- is enumerated, an
        # id under it is no longer waved through by the prefix alone.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / 'conventions', root / 'conventions')
            registry = root / 'conventions' / 'registry.md'
            registry.write_text(
                with_domain_table(registry.read_text(encoding='utf-8')),
                encoding='utf-8',
            )
            errors = [str(e) for e in validate(claiming(root, 'PHENO-XXX-999'))]
            self.assertTrue(
                [e for e in errors if 'PHENO-XXX-999' in e and 'domain table' in e],
                errors,
            )

    def test_enumerated_prefix_accepts_a_listed_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / 'conventions', root / 'conventions')
            registry = root / 'conventions' / 'registry.md'
            registry.write_text(
                with_domain_table(registry.read_text(encoding='utf-8')),
                encoding='utf-8',
            )
            errors = [str(e) for e in validate(claiming(root, 'PHENO-QC-001'))]
            self.assertFalse([e for e in errors if 'PHENO-QC-001' in e], errors)

    def test_domain_rows_are_silent_for_a_prefix_not_scanned(self):
        # No single root covers every namespace. A run that sees no PHENO-
        # note must not report the enumerated PHENO- ids as missing.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / 'conventions', root / 'conventions')
            registry = root / 'conventions' / 'registry.md'
            registry.write_text(
                with_domain_table(registry.read_text(encoding='utf-8')),
                encoding='utf-8',
            )
            errors = [str(e) for e in validate(root / 'conventions', strict=True)]
            self.assertFalse([e for e in errors if 'PHENO-' in e], errors)

    def test_retired_domain_id_cannot_be_claimed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / 'conventions', root / 'conventions')
            registry = root / 'conventions' / 'registry.md'
            registry.write_text(
                with_domain_table(registry.read_text(encoding='utf-8')),
                encoding='utf-8',
            )
            tree = claiming(root, 'PHENO-TRAIT-002')
            errors = [str(e) for e in validate(tree, strict=True)]
            self.assertTrue(
                [e for e in errors if 'PHENO-TRAIT-002' in e and 'retired' in e],
                errors,
            )

    def test_domain_lifecycle_vocabulary_is_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = mutated_tree(
                tmp,
                lambda text: with_domain_table(text).replace(
                    '| active | — |', '| archived | — |'
                ),
            )
            errors = [str(e) for e in validate(tree)]
            self.assertTrue(
                [e for e in errors if 'lifecycle' in e and 'archived' in e],
                errors,
            )

    def test_partial_pack_install_still_validates(self):
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        cfg['conventions']['packs'] = ['core']
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'partial'
            setup_v2.create_vault(cfg, target)
            conventions = target / 'KnowledgeBase' / 'Convention'
            self.assertTrue((conventions / 'registry.md').is_file())
            self.assertEqual(validate(conventions, strict=True), [])
            rules, _, _, _, errors = parse_registry(conventions / 'registry.md')
            self.assertEqual(errors, [])
            shipped = {i for i, r in rules.items() if r['status'] == 'shipped'}
            self.assertIn('KB-EVIDENCE-001', shipped)      # core, installed
            self.assertNotIn('KB-LINK-001', shipped)       # obsidian, not installed
            self.assertIn('KB-LINK-001', rules)
            # A downgraded rule must lose its link too: a vault that does not
            # install the note must not carry a link that resolves to nothing.
            self.assertIsNone(rules['KB-LINK-001']['linked'])
            self.assertIsNotNone(rules['KB-EVIDENCE-001']['linked'])

    def test_generated_registry_keeps_its_explanation(self):
        # The prose above the table is the only place the numbering is
        # explained to whoever opens the vault. Rewriting the file from parsed
        # values would drop it without failing anything.
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'prose'
            setup_v2.create_vault(cfg, target)
            text = (target / 'KnowledgeBase' / 'Convention' / 'registry.md').read_text(
                encoding='utf-8')
            self.assertIn('type: registry', text)
            self.assertIn('never renumber an existing entry', text)


    def test_bom_prefixed_convention_is_still_validated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            body = (
                '---\ntype: convention\nrule_id: KB-EVIDENCE-001\n'
                'scope: [x]\napplies_to: [all-agents]\ntriggers: [y]\n'
                'enforcement: review\nseverity: error\nstatus: active\n---\n本文\n'
            )
            (root / 'bom.md').write_text('﻿' + body, encoding='utf-8')
            errors = [str(e) for e in validate(root)]
            # The BOM must not hide the file from field validation.
            self.assertFalse([e for e in errors if 'missing YAML frontmatter' in e], errors)

    def test_registry_parses_every_row(self):
        rules, prefixes, _, _, errors = parse_registry(REGISTRY)
        self.assertEqual(errors, [])
        self.assertIn('PHENO-', prefixes)
        # Every row the file lists must survive parsing. A parser that drops
        # rows reports a clean run on an incomplete registry.
        listed = REGISTRY.read_text(encoding='utf-8').count('\n| `KB-')
        self.assertEqual(len(rules), listed)
        for entry in rules.values():
            self.assertIn(entry['status'], {'shipped', 'reserved'})

    def test_every_trigger_is_in_the_vocabulary(self):
        _, _, _, vocabulary, errors = parse_registry(REGISTRY)
        self.assertEqual(errors, [])
        self.assertTrue(vocabulary)
        self.assertEqual(sorted(vocabulary), sorted(set(vocabulary)))
        used = set()
        for path in (ROOT / 'conventions').rglob('*.md'):
            text = path.read_text(encoding='utf-8-sig')
            if not text.startswith('---'):
                continue
            fm = yaml.safe_load(text.split('---', 2)[1]) or {}
            if fm.get('type') == 'convention':
                used |= set(fm.get('triggers') or [])
        self.assertEqual(used - set(vocabulary), set())

    def test_trigger_outside_the_vocabulary_is_rejected(self):
        # The whole point of closing the list is that closure is enforced.
        # Each case is a way an open value creeps back: invented wording, a
        # leftover from the pre-closure vocabulary, and a plain typo, which
        # would otherwise become a term that no other rule can ever share.
        victim = 'core/Approval before destructive or published changes.md'
        cases = {
            'invented': lambda t: t.replace('  - version-control', '  - git-stuff'),
            'pre-closure leftover':
                lambda t: t.replace('  - destructive-op', '  - breaking-change'),
            'typo': lambda t: t.replace('  - version-control', '  - version-controls'),
        }
        for label, mutate in cases.items():
            with self.subTest(label):
                with tempfile.TemporaryDirectory() as tmp:
                    tree = Path(tmp) / 'conventions'
                    shutil.copytree(ROOT / 'conventions', tree)
                    target = tree / victim
                    target.write_text(mutate(target.read_text(encoding='utf-8')),
                                      encoding='utf-8')
                    errors = [str(e) for e in validate(tree)]
                    self.assertTrue([e for e in errors if 'vocabulary' in e], errors)

    def test_index_carries_every_rule_and_its_headline(self):
        # The index exists so that no task has to be classified before the
        # rules can be found, which only works if it is complete: a rule with
        # no headline is invisible in exactly the situation the index is for.
        index = build_index(ROOT / 'conventions')
        self.assertNotIn('# missing a one-line version', index)
        self.assertNotIn('(no one-line version)', index)
        rules, _, _, _, _ = parse_registry(REGISTRY)
        shipped = {i for i, r in rules.items() if r['status'] == 'shipped'}
        for rule_id in shipped:
            self.assertIn(rule_id, index)
        self.assertEqual(len(index.splitlines()), len(shipped))

    def test_index_reports_a_rule_with_no_headline(self):
        # Silence here would be the worst outcome: an incomplete index that
        # looks complete sends the agent on with rules it never saw.
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / 'conventions'
            shutil.copytree(ROOT / 'conventions', tree)
            victim = tree / 'core' / 'Do not invent facts or thresholds.md'
            text = victim.read_text(encoding='utf-8')
            # Past the cap the opening paragraph is prose, not a headline.
            victim.write_text(text.rstrip() + ' padding.' * 60 + '\n',
                              encoding='utf-8')
            index = build_index(tree)
            self.assertIn('# missing a one-line version: KB-EVIDENCE-001', index)

    def test_headline_joins_a_multi_line_blockquote(self):
        text = (
            '---\ntype: convention\n---\n\n'
            '## 一句話版\n\n> 第一行，\n> 第二行。\n\n## 下一節\n\n> 不該被吃進來\n'
        )
        self.assertEqual(headline(text), '第一行， 第二行。')
        self.assertIsNone(headline('---\ntype: convention\n---\n\n## 別的\n\n> x\n'))

    def test_trigger_retrieval_ignores_tags_and_survives_crlf(self):
        # The two obvious greps for this are both wrong, in opposite
        # directions: `^  - term$` misses CRLF files, and it also matches the
        # same word sitting in `tags`. Retrieval that quietly returns the
        # wrong set is worse than none - the agent reads rules it was not
        # given and misses the ones it was.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            note = (
                '---\ntype: convention\nrule_id: KB-EVIDENCE-001\n'
                'applies_to: [all-agents]\n'
                'tags:\n  - verification\n'
                'triggers:\n  - claim-writing\n'
                'enforcement: review\nseverity: error\nstatus: active\n---\n本文\n'
            )
            (root / 'tagged.md').write_bytes(note.encode('utf-8'))

            crlf = note.replace('KB-EVIDENCE-001', 'KB-VERIFY-001')
            crlf = crlf.replace('  - claim-writing', '  - verification')
            (root / 'crlf.md').write_bytes(crlf.replace('\n', '\r\n').encode('utf-8'))

            hits = rules_for_trigger(root, 'verification')
            self.assertEqual([r for r, _ in hits], ['KB-VERIFY-001'])
            self.assertEqual(
                [r for r, _ in rules_for_trigger(root, 'claim-writing')],
                ['KB-EVIDENCE-001'])
            self.assertEqual(rules_for_trigger(root, 'note-write'), [])

    def test_scope_is_no_longer_required(self):
        # scope carried 51 distinct values across 51 rules, 75% of them used
        # once: it duplicated triggers at worse quality and was dropped.
        for path in (ROOT / 'conventions').rglob('*.md'):
            text = path.read_text(encoding='utf-8-sig')
            if not text.startswith('---'):
                continue
            fm = yaml.safe_load(text.split('---', 2)[1]) or {}
            if fm.get('type') == 'convention':
                self.assertNotIn('scope', fm, path.name)

    def test_registry_is_not_validated_as_a_convention(self):
        # It sits among the Convention notes and has no rule_id of its own.
        errors = [str(e) for e in validate(ROOT / 'conventions')]
        self.assertFalse([e for e in errors if 'registry.md' in e], errors)

    def test_malformed_registry_rows_are_rejected(self):
        # Each mutation is a way the table can rot. A Markdown table has no
        # schema, so every one of these has to be caught by hand or the
        # registry can silently mean less than it says.
        cases = {
            'short row': lambda t: t.replace(
                '| 變更提交前核准 | shipped | core | — |', '| shipped | core | — |'),
            'duplicate id': lambda t: t.replace('| `KB-COLLAB-001` |', '| `KB-CHANGE-001` |', 1),
            'unknown status': lambda t: t.replace(
                '| 變更提交前核准 | shipped |', '| 變更提交前核准 | draft |'),
            'malformed id': lambda t: t.replace('| `KB-CHANGE-001` |', '| `KB-CHANGE-1` |'),
            'two links in one row': lambda t: t.replace(
                '| 變更提交前核准 | shipped |', '| [[變更提交前核准]] | shipped |'),
            'no rule table': lambda t: t.replace('| rule_id |', '| ruleid |'),
        }
        for label, mutate in cases.items():
            with self.subTest(label):
                with tempfile.TemporaryDirectory() as tmp:
                    errors = validate(mutated_tree(tmp, mutate), strict=True)
                    self.assertTrue(errors, label)

    def test_registry_links_must_match_the_notes(self):
        cases = {
            'shipped rule left unlinked': lambda t: t.replace(
                '[[Approval before destructive or published changes]]',
                'Approval before destructive or published changes'),
            'link with no note behind it': lambda t: t.replace(
                '| Literature search completeness |', '| [[Literature search completeness]] |'),
            'link points at another note': lambda t: t.replace(
                '[[Approval before destructive or published changes]]', '[[Some other note]]'),
        }
        for label, mutate in cases.items():
            with self.subTest(label):
                with tempfile.TemporaryDirectory() as tmp:
                    tree = mutated_tree(tmp, mutate)
                    # Link drift is a property of this tree, so it is opt-in:
                    # a subset of the packs would report every absent note.
                    self.assertEqual(validate(tree), [], label)
                    self.assertTrue(validate(tree, strict=True), label)

    def test_adapters_carry_the_agents_import(self):
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'adapters'
            setup_v2.create_vault(cfg, target)
            for name in ('CLAUDE.md', 'GEMINI.md', 'AgentRules.md'):
                text = (target / name).read_text(encoding='utf-8')
                self.assertTrue(text.startswith('@AGENTS.md'), name)


class VaultLayoutTests(unittest.TestCase):
    def test_generated_vault_has_no_domain_prefix(self):
        cfg = yaml.safe_load((ROOT / 'vault_config.yaml.example').read_text(encoding='utf-8'))
        cfg['modules']['paper_pipeline'] = True
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'unprefixed'
            setup_v2.create_vault(cfg, target)
            prefixed = [p.name for p in target.rglob('*') if p.name.startswith('OV-')]
            self.assertEqual(prefixed, [])
            # Anchored to the prefixed folder names, not the bare prefix: the
            # batch-replacement rule cites `OV-DETR`, a model name that must
            # survive, as its example of what a bare-prefix check gets wrong.
            text = all_text(target)
            for name in cfg['domains']:
                self.assertNotIn('OV-' + name, text)
            for name in cfg['domains']:
                self.assertTrue((target / name / 'Map').is_dir(), name)


class VaultHealthTests(unittest.TestCase):
    def test_frontmatter_aliases_resolve_as_link_targets(self):
        sys.path.insert(0, str(ROOT / 'framework'))
        import config
        import vault_health

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'vault_config.yaml').write_text('domains:\n  Demo:\n    keywords: []\n', encoding='utf-8')
            notes = root / 'Demo' / 'Note'
            notes.mkdir(parents=True)
            (notes / 'Canonical.md').write_text(
                '---\naliases:\n  - Old Name\n---\nbody\n', encoding='utf-8'
            )
            original = vault_health.VAULT_ROOT
            try:
                vault_health.VAULT_ROOT = str(root)
                index = vault_health.build_vault_index()
            finally:
                vault_health.VAULT_ROOT = original
            self.assertIn('Canonical', index)
            self.assertIn('Old Name', index)
            self.assertNotIn('Missing', index)

    def test_embedded_html_page_is_an_attachment_not_a_broken_link(self):
        # KB-VISUAL-005 pages are embedded as ![[page.html]]; before .html was an
        # attachment extension every such embed was counted as a missing note.
        sys.path.insert(0, str(ROOT / 'framework'))
        import vault_health

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'vault_config.yaml').write_text('domains:\n  Demo:\n    keywords: []\n', encoding='utf-8')
            (root / 'Demo' / 'Note').mkdir(parents=True)
            (root / 'Demo' / 'Interactive').mkdir(parents=True)
            (root / 'Demo' / 'Interactive' / 'Note A_walkthrough.html').write_text('<p>page</p>', encoding='utf-8')
            (root / 'Demo' / 'Note' / 'Note A.md').write_text(
                '![[Note A_walkthrough.html|height: 640px]]\n![[Missing_page.html]]\n', encoding='utf-8'
            )
            original = vault_health.VAULT_ROOT
            try:
                vault_health.VAULT_ROOT = str(root)
                broken = vault_health.check_broken_links(vault_health.build_vault_index())
            finally:
                vault_health.VAULT_ROOT = original
            targets = {t for by_target in broken.values() for t in by_target}
            self.assertNotIn('Note A_walkthrough.html', targets)
            self.assertIn('Missing_page.html', broken.get(vault_health.ATTACHMENT_CATEGORY, {}))


if __name__ == '__main__':
    unittest.main()
