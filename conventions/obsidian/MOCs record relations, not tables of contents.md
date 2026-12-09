---
type: convention
rule_id: KB-STRUCT-002
applies_to: [all-agents]
triggers:
  - note-structure
  - note-write
  - wikilink
keywords:
  - map-of-content
  - relation-sentence
  - cross-moc-bridge
  - moc-reachability
enforcement: review
severity: warning
status: active
---
# MOCs record relations, not tables of contents

## In one line

> A MOC records the relations between notes and between maps, not a table of the notes it holds. If a link's sentence would still be true when moved to another MOC that collects the same note, it only summarises the target note, and the map has said nothing the note did not.

## The problem: every domain has a map, and the links still feel thin

An audit of one vault's 30 MOCs, 12 of them read in full, found that most maps had the parts the MOC template asks for - an opening, topic groups, a research angle, open questions. The thin feeling did not come from missing parts. It came from the one part least often done, the relations between concepts, and the gap showed at three levels:

| Level | What happens | Measured in that audit |
|---|---|---|
| Within a MOC | A link's sentence summarises the target note and says nothing about how it relates to the other notes of its section | Notes isolated within their own map: 18 of 46 in one MOC, 17 of 85 in another, against 1 of 34 in a well-written one |
| Between MOCs | Hub maps do not link out; two maps that share notes do not link each other | The hub map was linked from 13 maps and the home note but linked out to 4; 5 maps linked to no map at all; two maps shared 12 notes without linking each other |
| Type | A content note occupies a map's place | Two files named `_MOC` called themselves "this note" in their own text |

None of this raises an error. Every link resolves and every note is collected; the map simply says nothing that the notes do not. A template can reinforce it: a MOC example shaped "heading, link, one-line description" teaches exactly this.

Coverage was not the main problem. Of 693 notes, 125 were not collected by any MOC directly, yet a walk outward from the maps along links left only 14 unreachable. The rest were notes collected through a hub note at the second hop or later, which is how linked thinking is meant to work, not a defect.

## Six rules

### 1. Open with the question the map answers and how it divides work with neighbouring maps

After the opening, a reader should be able to say which questions come to this map and which go to which other map. Describing the domain's scope ("this MOC collects notes about X") is not enough, because scope does not tell anyone where a question belongs.

Examples: a statistics map opens with "can this batch of numbers support the sentence I want to write?" and lists what each of three neighbouring maps covers; a breeding map defines itself as "where lines come from" and hands "how existing lines compare" to a trial-methods map.

### 2. Link sentences state relations, not summaries

A link's sentence answers "what work does this note do for this map's question", or "which note in this section does it connect to, and how". Two tests:

- **Swap-map test**: move the sentence to another MOC that collects the same note. If it is still true there, it summarises the note; it is not this map's narrative.
- **Strip-links test**: remove every wikilink from a section. Does the remaining text still read as an argument? If only a list of nouns remains, the section is a table of contents.

The good sentences belong to no single note: a software map's hashing section ties JWT signatures, SSH fingerprints, natural keys, Git content addressing and rsync delta transfer into one mathematical object; a genomics map notes that transposons and structural variants are two views of the same events. The bad case is a tools section where three notes each get a one-line description of the tool and no sentence connects them.

Exception: index sections such as key-paper lists and references may be lists. Concept sections may not.

### 3. Write cross-map relations where the maps meet, not only at the end

When two MOCs collect the same note, that note is where the two maps meet. At least one map writes, at the place that note appears, how the two maps divide or hand over the work, and links the other map. A "Related MOCs" list at the end says two maps are related, not how; it cannot carry this alone.

An example: heritability appears in a breeding map (it decides the generation-advance strategy), a statistics map (it is a property of a population, not of a trait) and a genomics map (it caps what association mapping can find). Each map wrote one side, and no place put the three together.

Hub MOCs - the maps most other maps link to - link the other maps on the same row of the home note; otherwise a reader who starts at the hub cannot reach the rest of that line of work.

### 4. `Map/` holds maps only

`KB-STRUCT-001` (vault directory structure) puts only MOCs in `Map/`. This rule adds how to tell whether a file is a MOC: if its text calls itself "this note", or its body is an argument, data or a survey of methods rather than navigation, it is a content note, even if its name ends in `_MOC`.

Move it to `Note/` under a content note's name, and build a project MOC in its old place that collects it and its related notes. That is a rename: list every inbound link and confirm each one before executing, as `Enumerate every match before a batch replacement` and `Obsidian link safety` require.

### 5. A new note must be reachable from a MOC when it lands

When a note in `Note/` is created or substantially enriched, the same piece of work makes it reachable from some MOC: collect it in the MOC directly, or in a hub note the MOC already collects. Where it is collected, write a relation sentence that passes rule 2.

A note that belongs to several contexts is collected by the MOC of each. A folder can hold a note only once, while any number of maps can collect it; that is what maps are for. Collected in only one, the note is lost to readers of the other context.

### 6. What maintenance does not do

- Do not push down the "not collected" or "unreachable" counts by adding links in bulk. Each new collection gets its own relation sentence, for the same reason links are never injected because keywords match.
- Do not create an empty MOC with no narrative just to bridge two maps.
- Do not split a section, drop a collected note or regroup notes because a card is long; decide with the tests in rules 2 and 3.
- Do not read rules 1 to 5 as permission to rewrite every existing MOC; see "Scope".

## Writing an overview-ready MOC

In the introduction, explain how the sections are ordered. Stages of a process, parallel viewpoints, and questions for future work serve different reading purposes. A source sentence can support stage arrows, parallel bands, or commentary styling in the overview.

Use `## §1 Title` for numbered sections in document order, including sections with no notes yet. Leave introductory headings unnumbered. A long heading may use `Short name: explanation` or a full-width colon. Use a standalone bold group label above its list. For an inline subgroup, put its label and colon before two or more note links. In a bullet, separate the listed notes from the relationship sentence with ` —— `. Keep a relationship sentence on one source line so it can be quoted and located. Apply the format when creating or editing a map.

## Pictures of a MOC are derived views

A picture of a MOC - a graph view, a canvas, an interactive overview - is derived from the MOC's text and the notes' links. The text stays the only source: draw relations from the MOC's relation sentences and links from the notes, and do not write into the picture a relation the MOC does not state. Delete the picture and the map loses nothing; a relation the picture cannot draw is one the MOC has not written yet.

Card length is another clue. When a section collects far more notes than the five a card shows by default, do not enlarge the layout. Check the section with the two tests in rule 2, and check whether a neighbouring map already lays those notes out; where it does, follow rule 3 and write one sentence at the meeting point saying how the two maps divide the work, with a link, instead of listing the notes again. An upstream example from 2026-12-09: one section of a statistics map collected a whole group of quantitative-genetics notes that the genomics and breeding maps already collected, although the statistics map's opening says it does not repeat what other maps lay out. Length alone is not a violation and there is no cap; a long section in which every note has a relation sentence stays as it is.

Obsidian's graph view can colour notes by folder but not by which map collects them, so read a map's structure from its text, not from the graph.

The rendering and interaction rules are in [[Lay out an interactive page so changes and hand-offs stay visible]]. Use `tools/moc_overview.py` to build the derived page and `tools/check_interactive.py` to check its embed and source freshness.

## Judgement question

**Delete this MOC: what would the vault no longer say anywhere?**

If the answer is only a list of links, those links could be found through folders or search; the map has not started organising anything.

## How to check

```bash
python tools/moc_health.py
python tools/moc_health.py --home Home.md --list-unreachable
```

It prints four results: notes isolated within their own map (rule 2), notes unreachable from any MOC (rule 5), maps that share notes but do not link each other (rule 3), and maps that collect notes but link to no other map (rules 1 and 3). Definitions and method are in the script's header.

The numbers are leads, not verdicts. They say which map and which meeting point to read; whether a relation sentence is good still takes a person reading it - one of the judgements that `Fixed operation vocabulary for knowledge base access` says can only stay at the instruction layer. Rule 4's type test cannot be automated either.

The audit numbers above are a snapshot, not a baseline. A vault keeps changing; compare two numbers only when both come from the same run (`Confirm the measurement method before trusting numbers`).

## Scope

**Judging** applies to the whole vault: when reviewing MOCs, report every violation of these rules; an old MOC is not exempt for predating them.

**Fixing** looks forward: new MOCs and the sections being edited follow the rules; an old MOC opened for a question or an enrichment is fixed only where it is being edited. To clean up existing MOCs on purpose, list them for the person to choose from, a few at a time, with an outline for each (`Present the argument outline before writing`). A relation sentence is a semantic judgement; an agent rewriting many at once only turns a table of contents into another shape of empty prose.

## Boundaries with neighbouring rules

| Rule | What it governs |
|---|---|
| `KB-STRUCT-001` (vault directory structure) | Where a MOC lives and what it is named |
| `KB-WRITING-005` (technical explanation and note types) | The tone of a MOC's explanations |
| `Obsidian link safety` | The syntax of links and how to change them safely |
| This rule | What a MOC says, and how maps connect |

This rule is also the MOC form of item 4 of `Present the argument outline before writing`: the outline says which link carries which argument, and a MOC's relation sentence writes that into the text.

## Related

- `KB-STRUCT-001` (vault directory structure) - "folders do not organise knowledge, MOCs do"; this rule says what a MOC must write to do that.
- `KB-WRITING-002` (choose a narrative mode before enriching a note) - its rearrangement test asks the same as the strip-links test here: the paragraphs need arrows between them.
- `Present the argument outline before writing` - the outline handed over before rewriting a MOC; its item 4 is this rule's relation sentence.
- `Use an interactive page only when a static figure cannot carry the relation` - when a large MOC needs a picture at all, and what the picture may hold.
