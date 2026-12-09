---
type: convention
rule_id: KB-VISUAL-005
applies_to: [all-agents]
triggers:
  - figure-or-table
  - note-write
keywords:
  - interactive-html
  - html-embed
  - dynamic-presentation
enforcement: review
severity: warning
status: active
---
# Use an interactive page only when a static figure cannot carry the relation

## In one line

> Build an interactive HTML page only when a static figure, an ASCII diagram or a table cannot carry the relation; the page supports the note, and the note's argument must stand without it. A page holds only the elements, relations and changes that answer its question; all other text goes back to the note. Pages live in each domain's `Interactive/` folder, are embedded in the note as a preview card, and are worked with in the plugin's expanded view.

## Three cases, and only these

Fix the figure first (`Fix the figure and its caption, do not add text around it`). If the figure cannot be fixed, check whether one of these applies:

| Case | Why a static figure falls short | Example |
|---|---|---|
| Too many elements; the reader must filter or drill down | Drawing everything turns into a tangle, drawing a part loses the whole; the reader needs the whole first, then one part in detail | A database schema with dozens of tables and over a hundred foreign keys: switch layers, click one line to see when that key is written |
| What must be understood is the change between states | One panel per state becomes a dozen-panel storyboard, and the reader has to diff the panels | A forward pass through a small language model: the same numbers widen from 8 to 32 columns, pass a nonlinearity, and narrow back to 8 |
| Conditions must be switched to compare | One figure per combination of conditions multiplies with every condition added | The same walkthrough: toggle the causal mask, replace the last token, watch which rows change |

If none applies, draw the figure.

## When not to build a page

- **One figure or one ASCII diagram says it.** ASCII is the default (`KB-VISUAL-003`); a page is the exception.
- **One-off review pages and before/after comparisons.** They expire once reviewed and belong to the temporary layer of `Separate temporary work from durable knowledge`.
- **Working tools.** Pages that need a server, read many images or write data - review interfaces, labelling tools - do not run inside a note. The note records what the tool is for, where it lives and how to start it.

## How the note and the page divide the work

Claims, prose, ASCII diagrams and the core concept figures belong in the note. A page holds only the three kinds of content that answer its question:

| Content | What it is | Example |
|---|---|---|
| Elements | The things the reader identifies and picks | The 56 tables of a layered schema diagram; the notes listed in the section cards of a map-of-content overview |
| Relations | Lines between elements: directed, followed from either end, or undirected | Foreign keys, directed but followed from either end; a map-of-content overview's 15 relations, 7 directed and 8 undirected |
| Changes | How the same data changes between steps or conditions | In a walkthrough of a small language model, the same numbers widen from (5, 8) to (5, 32) and narrow back to (5, 8) |

"Does it move" cannot judge the still text on a page - the cards and groups of a map-of-content overview are all still; the three kinds can. This is the subtraction of `Fix the figure and its caption, do not add text around it` applied to HTML: the figure draws only its subject, and the explanation goes in the body text.

**Move-back test**: for each passage of text on the page, ask "if this moved to the note, what would the reader miss while working the page?" If nothing, it belongs in the note. For example, the language-model walkthrough's loss step shows only the loss value and the guessing baseline ln 8; why the model does worse than guessing is argument, and the note carries it. Two kinds of text stay on the page:

1. **Operating hints**: how to zoom, and what appears where you click. In the note they are not where the reader needs them.
2. **Legend and source**: the legend needed to read the drawing, and what produced the page and where to change it. The schema diagram's panel ends with both: which keys are deliberately not drawn is legend; the file the content comes from and the deck the layout follows are source.

**Removal test**: delete the embed line; the note's argument must still be complete. This is not a matter of style. Plugins live in `.obsidian/`, which is usually not synced, so on a machine or phone without the plugin the embed shows up as a bare link.

Text that the page reveals one item at a time - shown when a line is clicked or a step chosen - is read one item at a time. Each item must make sense on its own; never write "as above" or "same as before".

## Placement, naming and embedding

- **Location**: the `Interactive/` folder of the domain that the embedding note belongs to, beside `Pic/`. A page is an attachment, not a note: it does not go into a MOC, and the note that embeds it is what organises it. Create the folder when the first page arrives.
- **File name**: `{embedding note name}_{topic}.html`.
- **Reference**: every page is embedded by at least one note.

Rendering a local page with its scripts needs a plugin that places the page in a sandboxed iframe; plain Markdown rendering strips `<script>`. The embed syntax and size options belong to that plugin - see `docs/SETUP.md`, "Optional: interactive pages". The card is limited to the note's reading width, so treat it as a preview and work in the plugin's expanded view.

## What the page itself must meet

- One self-contained file, written by you or produced by your own generator. No external resources: no fonts, CDNs or image URLs.
- A page produced by a generator keeps its working copy beside the generator, outside the vault, and is copied into `Interactive/` **only when it is frozen**. Copying every regeneration commits a file of hundreds of kilobytes each time and syncs that history to every machine, for the same reason data tables stay out of the vault (`Separate temporary work from durable knowledge`).
- Change the layout in the generator, not in the produced HTML; a hand edit is overwritten by the next run.
- Links from the page to notes are written into the page as `obsidian://open?vault=...&file=...&paneType=tab`, not assembled by script. Obsidian rewrites links inside notes when a note is renamed or moved, but not URLs inside HTML; a literal URL is what lets `tools/check_interactive.py` report a target that no longer exists. Without `paneType`, Obsidian replaces the most recently used tab, so the note holding the page is replaced when the reader opens a link; `paneType=tab` opens a new tab.
- Render it before handing it over (`KB-VERIFY-006`), at the note's reading width (about 700 px) and at the expanded view's width, and operate it once at each.
- After adding or updating a page, run `python tools/check_interactive.py` and clear every error; confirm the layout on the two screenshots from `--render`, which renders the page in the same sandbox at those two widths.

## Enabling scripts

- Enable scripts only for pages you wrote or your own generator produced. Once enabled, a page can reach the network.
- If the plugin ties approval to the file's content, any change to the file revokes it; approve again after checking the change.
- Never let a plugin rewrite the vault's `AGENTS.md`. Some plugins offer to install agent instructions into it; `AGENTS.md` is the single authority for agent rules and changes to it go through review like any other rule change.

## Judgement question

Can one figure show this relation at a glance? Then draw the figure. If not, does the reader need to pick a part, watch it change, or compare conditions? If none of the three, the figure has probably not been fixed yet.

## Related

- `Fix the figure and its caption, do not add text around it` - the step before: fix the figure, and build a page only if that fails.
- `KB-VISUAL-003` (ASCII diagram alignment) - the default form; a page is the exception.
- `Separate temporary work from durable knowledge` - why generated pages enter the vault only when frozen.
- `KB-STRUCT-001` (vault directory structure) - where `Interactive/` sits in a domain.
- `KB-VERIFY-006` (generated documents require a render read-back) - the render check before handing over.
- `Lay out an interactive page so changes and hand-offs stay visible` - once a page is built: layout, navigation, hand-offs and copyable text.
