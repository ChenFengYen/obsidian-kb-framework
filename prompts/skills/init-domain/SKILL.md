---
name: init-domain
description: Add a domain through guided discussion and explicit approval
disable-model-invocation: true
---
# Initialize a domain

1. Ask what questions, sources, and outcomes define the domain.
2. Search the vault for overlapping domains, MOCs, and terminology.
3. Propose a domain name, description, initial MOC relationships, and optional routing keywords.
4. Explain how the proposal fits the existing knowledge map.
5. After approval, update `vault_config.yaml`, create `{Domain}/Map`, `Note`, and `Pic`, add a narrative MOC, and link it from `Home.md`. In the introduction, explain how the sections are ordered. Use numbered content headings such as `## §1 Core relationships` and optionally `Short name: full explanation`. Follow the MOC example in `docs/NOTE_TEMPLATES.md` when available.

Do not create a domain only because a source uses a new keyword. Avoid rigid taxonomies and do not create placeholder concept notes during initialization.
