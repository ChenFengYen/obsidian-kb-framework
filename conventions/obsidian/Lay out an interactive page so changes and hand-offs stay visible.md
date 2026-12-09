---
type: convention
rule_id: KB-VISUAL-006
applies_to: [all-agents]
triggers:
  - figure-or-table
keywords:
  - page-code
  - interactive-html
  - page-layout
  - step-walkthrough
  - zoom-pan
enforcement: review
severity: warning
status: active
---
# Lay out an interactive page so changes and hand-offs stay visible

## In one line

> An interactive page is laid out so the reader can see each change and how one step hands over to the next: the reader advances the changes, every step sits on one zoomable board, one step's output is drawn as the next step's input, and text on the page can still be copied.

## Scope

Pages come in three kinds, and the rules apply differently:

| Kind | What the reader does | Example | Applies |
|---|---|---|---|
| Step-by-step walkthrough | Follows one data flow step by step to see how it changes | An eight-step walkthrough of a minimal language model, from text to loss | General rules and walkthroughs |
| Explorer | Picks a part of a whole picture to see its detail | A layered database ERD where clicking a foreign key shows when it is written | Only "General rules" |
| MOC overview | Start with sections, then inspect a note and its evidence | A radial map of a domain MOC | General rules and MOC overviews |

Whether to build a page at all, and where it lives, is `Use an interactive page only when a static figure cannot carry the relation`; this rule covers only how the page is laid out and behaves.

## General rules

1. **Text can still be selected and copied.** When the page pans by dragging, panning happens only on the empty space outside the cards, or while the middle mouse button is held; dragging inside a card selects text. Using the same left-button drag for both produces one of two failures: every drag highlights text, or numbers cannot be copied.
2. **Usable in a note card about 700 px wide.** In the narrow layout the navigation shrinks to one line or moves to the top instead of taking the content's space. Real work happens in the expanded view, but the card's preview must still show the whole.
3. **Precise wording.**
   - Fix the subject and the object. For attention, "word i = the word collecting information, word j = the word being compared"; a score is always "i to j", a weight always "i gives j". Avoid names like "the asking word" and "the word looked at", which do not say which way the relation runs.
   - Do not explain with implementation terms. "The target is the input shifted left by one" describes an array shift, while the reader sees the target to the right of its word in the sentence; write "each position's target is the next word".
   - Use one word per concept across the page.

Font and external-resource limits are in `Use an interactive page only when a static figure cannot carry the relation`, "What the page itself must meet".

## Step-by-step walkthroughs

4. **The reader advances the changes; animation stays between them.** Each step is split into several changes that move forward or back only on a key press or click. The captions of all of a step's changes stay on screen, with the current one highlighted. Lines, cells and bars animate between changes, so the reader sees what turned into what.
5. **One navigation, and the navigation is the architecture diagram.** It draws the whole data flow with the shape of the data on each link; clicking a block opens that step. It is both the overview and the menu; there is no separate tab bar.
6. **One board.** Every step is laid out on the same board:
   - A step not yet opened shows as an outline with its title, so the whole map is visible from the start.
   - Opening a step fills it in place; other steps do not move and the view does not scroll down. The view pans only when the opened step is outside it.
   - Wheel zoom, drag to pan, and a fit-to-view control; the page opens fitted. An HTML page can be zoomed, unlike a static PNG, so a single step may be drawn small and read by zooming in.
7. **Hand-offs.** One step's output is the next step's input: the same kind of data is drawn the same way across the page (for example, data of shape $(T, d)$ always as $T$ rows of $d$ coloured cells), and a band between two steps shows the data actually passed on, with its shape. The next step starts its drawing from that data instead of switching to a different kind of chart.

## Building and checking

8. **Steps already passed are set straight to their final state, not reached through transitions.** Only the step the reader is on animates. A final state that appears only after a transition finishes stays in its initial form in a headless screenshot, and on the reader's machine it depends on timing.
9. **The page accepts a URL hash that opens a given step** (for example `#step=8`), and before handing it over two states are captured: the state on open, and the state with the last step reached and every earlier step filled in, each at about 700 px and about 1600 px. Looking at the screenshots is the acceptance (`KB-VERIFY-006`, generated documents require a render read-back):

```bash
python tools/check_interactive.py --render <page> --hash "#step=8"
```

## MOC overviews

Read sections, group labels and note membership from the map as described in [[MOCs record relations, not tables of contents]]. Render its numbered sections clockwise from the top, with the MOC at the center and one card per section. Use a short label in the section circle. On the card, display the number and full heading on one line. Size the card to the larger of the list width and the heading's measured font width including padding.

Start with five notes per card. Group labels retain their nesting and do not count toward the five. Several cards can expand together. Side cards add columns away from the center; top and bottom cards add rows. Move cards outward as needed to keep them distinct. The toolbar offers zoom-to-fit, and the canvas supports wheel zoom and panning. Do not add layout mechanisms for sections that collect many notes; a long card is handled in the MOC, see [[MOCs record relations, not tables of contents]], "Pictures of a MOC are derived views".

Use document order by default. Draw stage arrows, parallel bands, or commentary styles only where a quotation from the MOC supports that reading. Selecting a note shows its MOC relations with their source sentences and the actual incoming and outgoing links with their line numbers. Keep the two sources distinguishable. Store reviewed decisions in the page and reuse them when rebuilding. A missing source quotation stops the build. A representative may be explicit in the map or supported by a documented judgement. Open notes in a new Obsidian tab, or in a split with Shift.

Check the initial view, all cards expanded (`#expand=all`), and a selected note (`#note=Name`) at approximately 700 and 1600 px. Include a long heading, grouped notes and a cross-section relation. Verify complete headings, distinct cards and a traceable source in the selection panel.

## Rejected alternatives

| Alternative | Why it was rejected |
|---|---|
| Captions that advance on a timer | The caption changes while it is being read |
| Slide-style whole-page switching | The motion between changes is lost, so the reader cannot see what turned into what |
| A long page that grows downward as steps open | Constant scrolling; the whole is never in view, and two adjacent steps are not on screen together |
| A tab bar beside the architecture navigation | Two entrances to the same thing; the reader has to decide which to use |
| A different kind of chart for the same data in each step | The cells of one step do not line up with the lines of the next, so the steps do not connect |
| Enlarging the MOC overview layout for sections that collect many notes | Five notes per card plus expansion already show a whole section. A long card points to the MOC: in an upstream example from 2026-12-09, one section of a statistics map relisted a whole group of notes that two neighbouring maps already collected; absorbing that in the layout would hide it from the page |

## Judgement question

When the reader is on step k, can they see step k−1's output without scrolling or switching pages, and recognise it as step k's input?

## Related

- `Use an interactive page only when a static figure cannot carry the relation` - decides whether to build a page and where it lives; this rule covers what the page looks like.
- `Fix the figure and its caption, do not add text around it` - the same subtraction: explanation stays in the note; what the page holds is judged by the three kinds of content in `Use an interactive page only when a static figure cannot carry the relation`, "How the note and the page divide the work".
- `KB-VERIFY-006` (generated documents require a render read-back) - the basis of rule 9.
