# Setup

## Requirements

- Python 3.10 or newer
- PyYAML
- Obsidian
- A terminal AI agent with filesystem access

## Generate a vault

```bash
pip install -r requirements.txt
python setup.py --config vault_config.yaml.example --target ./my-knowledge-base
```

The target must be empty. The generator creates domains, `Home.md`, `AGENTS.md`, selected Conventions, thin adapters, core skills, and tools.

## Verify the result

```bash
cd my-knowledge-base
python tools/validate_conventions.py --root KnowledgeBase/Convention
python tools/vault_health.py --summary
```

The Convention check reads `KnowledgeBase/Convention/registry.md`, which the
generator installs next to the Conventions themselves. It is an ordinary note,
so you can open it in the vault; it is also the authority the validator reads.
The check rejects a `rule_id` that is not registered, and — with
`--strict-registry` — a registered id marked `shipped` that no note claims, or a
rule name whose `[[ ]]` link does not match the note claiming the id. Domain
rules use their own reserved prefix; declare it in the registry before writing
the first one.

The only dependency is PyYAML, which is not in the standard library. Which
interpreter can run these scripts is therefore a property of the machine, not of
the vault: stopping at `ModuleNotFoundError: No module named 'yaml'` means the
wrong interpreter, not a broken rule set.

No tool-specific permissions are installed. Configure permissions locally according to the agent and operating environment.

## Modules

Enable modules in `vault_config.yaml` before generation. Zotero and paper processing create `Papers`; v2 does not install automatic link, stub, or batch-enrichment scripts.

The Zotero tools are maintained in their own repository, [zotero-with-ai-agent](https://github.com/ChenFengYen/zotero-with-ai-agent); the Zotero module installs no scripts. It creates `Papers/`, where ZotFile can file PDFs, and adds a routing line to `AGENTS.md`. Clone the tools outside the vault, put the API key in `.env` at the root of that clone, and set the environment variable `ZOTERO_AGENT_DIR` to the clone's path. The vault's agents and `vault_health.py --zotero` both find the tools and the key through that variable. The generated `.gitignore` excludes `.env` anywhere in the vault, as a second guard in case the tools are cloned inside it.

Vaults generated before 2.8.0 have a `zotero-tools/` folder. Move its `.env` into the new clone, set `ZOTERO_AGENT_DIR`, then delete the folder.

Existing vaults should adopt v2 manually: add `AGENTS.md`, select Conventions, and validate behavior before changing established paths.

## Optional: interactive pages

`KB-VISUAL-005` (obsidian pack) allows a self-contained HTML page beside a note when a static figure cannot carry the relation. Obsidian's Markdown rendering strips `<script>`, so running such a page inside a note needs a plugin that places it in a sandboxed iframe. The framework does not install one; this section records the one it was built and tested against.

**HTML Frame** - https://github.com/aStudyMachine/obsidian-html-frame, MIT License, Copyright (c) 2026 HTML Frame contributors. It is a third-party plugin that is not in Obsidian's community plugin directory, so nothing has reviewed it for you. The framework was tested against commit `80ca160` (2026-12-05, manifest version 0.1.2). Before installing a later version, read the changes since that commit. The upstream review found:

- A page without approved scripts loads in `sandbox="allow-same-origin allow-popups allow-popups-to-escape-sandbox"`, so its scripts do not run. An approved page loads in `sandbox="allow-scripts allow-popups"`, without `allow-same-origin`: it runs in an opaque origin and cannot reach Obsidian, Node or the vault's files. It can still reach the network.
- Approval is per file: the plugin stores the vault-relative path and the SHA-256 of the file's text, and any change to the file revokes it. Approve only pages you wrote or your own generator produced.
- **Do not press "Agent Skill" in its settings.** It writes agent instructions into `.agents/skills/` and can rewrite the vault-root `AGENTS.md`, which is the single authority for the rules this framework generates.
- Resizing a card writes the new size back into the note's embed. `.html` and `.htm` files open as source text in the editor; the rendered page is in the card and in the expanded view.

Embed a page from its note:

```markdown
![[Note name_topic.html|height: 640px]]
```

The size is either bare numbers (`800x600`) or `width:`/`height:` keys with a CSS length; anything else, such as `100%x760`, is ignored without an error. The card is limited to the note's reading width, so use the card's expand button to work with wide pages.

Build from source rather than downloading a release, so that what runs is what was read. The repository pins esbuild in its lock file; build it in a temporary folder outside the vault and copy `main.js`, `manifest.json` and `styles.css` into `.obsidian/plugins/html-frame/`. `.obsidian/` is normally not synced, so each machine installs and approves on its own.

After adding or updating a page, run `python tools/check_interactive.py` (see `SCRIPTS_REFERENCE.md`).
