---
type: convention
rule_id: KB-VISUAL-004
applies_to: [all-agents]
triggers:
  - figure-or-table
  - note-write
keywords:
  - figure-caption
  - visual-encoding
  - subtraction
enforcement: review
severity: warning
status: active
---
# Fix the figure and its caption, do not add text around it

## In one line

> When a figure cannot be read, fix the figure and its caption; do not add text around it. The figure's visual encoding carries the core information; the caption holds only the encoding needed to read it and the one result the body has not stated - and each result is stated once in the whole note.

## An unreadable figure is a defect in the figure or the caption

When readers finish a figure without catching the point, there are two usual causes: the figure does not expose what is being compared, or the caption mixes in material the reader does not need, burying the result. A paragraph added before or after the figure fixes neither. The defect stays, and every figure gains one more layer of text.

So check in this order, and stop at the first step that solves it:

1. Does the figure expose the core information? If not, change the figure.
2. Does the caption contain sentences that can go? If so, delete them.
3. Neither, and readers still cannot read it? Only then add - inside the caption, not as a new paragraph or section.

## The encoding carries the core information

- Put the things being compared next to each other, on shared axes.
- Emphasise the subject with colour or line width; turn the rest grey.
- Mark the criterion with a reference line or band - for example a grey band showing the true width of each synthetic ridge in a filter-scale figure.
- Do not draw explanation, inference or conclusions into the figure. Enlarging the canvas to fit text shrinks the plot itself; text inside an image cannot be searched, and changing one word means re-running the plot. Axis labels, legends and very short marks stay.

A figure produced by code is checked after every change by looking at the rendered result (`KB-VERIFY-006`, generated documents require a render read-back), to confirm the core information really shows.

## The caption keeps two kinds of content

| Content | What to write | When it can go |
|---|---|---|
| Reading encoding | What each panel or row is; what colours and symbols stand for | The labels on the figure already say it |
| Result | The one result this figure shows | The adjacent body text already states it |

The result may sit in the caption or in the adjacent body text, but only once. Abbreviations and tone in a caption follow the same rule as the body (`KB-WRITING-004`, plain objective prose and self-contained terminology): any short code must be defined earlier in the note.

**Deletion test**: delete the caption one sentence at a time; if readers can still get the encoding and the result without a sentence, it goes. What usually goes: a paraphrase of the original paper's caption, metaphors, a repeat of the body's conclusion, an account of how the figure was made.

## Examples

- Good: a filter-scale figure with a two-sentence caption. The first sentence is the encoding (four synthetic dark ridges of known width, a grey band marking each true width); the second is the result (below a threshold scale the response peak splits to both sides, above it a single peak returns).
- Good: an overlay sample whose caption gives only the encoding (what each row is, what the colours, hollow circles and filled dots mean). The finding - most arrows point the same way as the reference leaf - is in the body before the figure, and the caption does not repeat it.
- Bad: an image embedded inside an H2 heading, followed by a separate section that opens with "the core of this passage is", paraphrases the original paper's caption at length, and adds metaphors and emoji. After the deletion test each figure keeps only its encoding and one result.

## When it does not apply

- An operation screenshot directly after the command or step that produced it needs no caption; its position already says what it shows.
- Legend format and placement for ASCII diagrams follow `KB-VISUAL-003` (ASCII diagram alignment); this rule only decides what a caption keeps.
- Layout of several figures side by side follows `KB-TABLE-001` (Markdown tables and multi-image layout).

## A rejected alternative

**Add a claim-bearing lead sentence before every figure.** Proposed upstream and rejected: readers miss the point because the figure does not expose the core information or the caption is too long, and a lead sentence fixes neither while adding one more layer of text per figure.

## Judgement question

Cover the caption and look only at the figure: can you say what it compares? If not, change the figure. Read the caption: is there a sentence whose removal would not hurt understanding? If so, delete it.

## Related

- `KB-VISUAL-003` (ASCII diagram alignment) - owns legend format and placement; this rule owns caption content.
- `KB-WRITING-004` (plain objective prose and self-contained terminology) - applies to codes and tone inside captions.
- `Notes teach, they do not log edits` - the same subtraction: keep only what the reader needs.
- `KB-VERIFY-006` (generated documents require a render read-back) - confirm on the rendered result that the core information shows.
- `Use an interactive page only when a static figure cannot carry the relation` - the next step when fixing the figure is not enough.
