---
id: DEC-093
title: A row may wrap its items onto further lines, as words fill a paragraph
status: accepted
date: 2026-12-15
author: Aleš Kalfas <kalfas.ales@gmail.com>
nothing-to-carry-out:
  "8": "It decides that the scene, the seam and every renderer stay as they are, so nothing is built for it."
---

**In plain terms:** a row of items may say `flex-wrap: wrap`. It then lays its items in the content's order, as words fill a paragraph: where the next item does not fit in what is left of the line, it starts a new line below. Each item keeps its own width: a button stays as wide as its label, a tag stays small. An item that asks for no width, such as a card that takes whatever it is given, gets one width the row declares by a formula. The row is as tall as its lines and the gaps between them. For example, a row 1,500 px wide with `row: {gap: "=gap", sizes: "=cell", flex-wrap: wrap}`, where `gap` is 16 px and `cell` reads a role of 470 px, lays six cards three to a line on two lines, since a fourth would need 1,928 px, while a row of buttons under the same keys keeps each button its own width. A row that does not say `flex-wrap: wrap` lays out exactly as before.

## Context

[project-kit#4038](https://github.com/aleskalfas/project-kit/issues/4038) asks that a row of many items, such as the cases of a component a catalogue piece draws side by side ([visual-communication:DEC-089-hand-off-to-code] point 3), wrap onto further lines when it runs out of room. A page's list of tags, or a grid of cards, needs the same, so the need recurs, as DEC-005 point 2 asks before an operator is added. Today a row or a column lays its items on one line only, across or down ([visual-communication:DEC-005-engine-and-plugins] point 2). With `sizes: equal` each item gets the row's width less the gaps, divided by the count, so six cards in a row share it six ways, and their texts break into very short lines. With `sizes: own` each item gets what it asks for, and a card, which asks for no width, is reported as given none.

The engine places every box, and its layout operators take CSS's flexible layout's names where the meanings match (DEC-005 points 2 and 4). CSS wraps such a row by `flex-wrap: wrap`. A record decides the engine's operators, so this one decides wrapping before it is built.

Terms:
- A *row* is a part that repeats over a list and lays its items by `row`. Its *width* is its size along its items' line, CSS's main size, and *across* is at right angles to it, as in [visual-communication:DEC-038-size-by-place].
- A *line* of a row that wraps is one of the runs of items it lays one below another, CSS's flex line, each as wide as the row. A row that does not wrap has one line, which is the line DEC-038 names.
- An item *asks for a width* where its component's preferred size gives one along the line, and *asks for no width* where it gives none (DEC-005 point 3).

## Decision

**A row wraps where it declares `flex-wrap: wrap`. Each item that asks for a width gets it, and each that asks for none gets the one length the row may declare in `sizes`. The row fills each line in the content's order, starting a new line where the next item does not fit. A row that does not wrap lays out as before.**

### 1. A row declares `flex-wrap: wrap` to wrap

- **The key.** A row takes `flex-wrap`, a word: `nowrap`, the default, or `wrap`, with CSS's meanings. It may switch on an option, a size or `:as`, as any word of an operator may.
- **Only a row.** A column takes none, nor a part whose items are pages.
- **It needs its width.** A row that wraps breaks its lines against the width its part gives it. A row that wraps and is given none is reported as given no size (`no-size`).

### 2. Each item keeps its own width, or takes the row's length

- **Under `flex-wrap: wrap`, `sizes` gives `own` or a length, and the row takes no `cross-size`.** With `own`, each item gets the width it asks for, and one that asks for none is reported as given none (`no-size`), as in any row under `own`. With a length, a formula that gives one, each item that asks for no width gets that length, and each that asks for a width gets what it asks for, as under `own`: unlike `cross-size`, the length is a fallback, not every item's size. A row that wraps takes neither `equal` nor `shares`: they shrink every item to fit one line, so no line would ever overflow and nothing would wrap. Only a row that wraps takes a length in `sizes`.
- **What the length reads.** It reads what the part's other formulas read, and nothing an item carries. It may read its part's width, which the row is given (point 1), and never its height, itself or through a named value. `sizes` stays the one writer of an item's size along the line (DEC-005 point 3).

### 3. Items fill each line in the content's order

- **The break.** The first item starts the first line at the row's start. Each next item joins the line where the items on it, the gaps between them, one more gap and the item end within the row's width, compared at the scene's rounding of a length, to 1/100 px; otherwise it starts a new line. So a line holds at least one item, and items never change order.
- **One gap.** `gap` is the space between two items on a line, and between two lines, as CSS's `gap` sets both.
- **An item wider than the row** lies alone on its line at its full width, placed by `justify-content` as any line's items are (point 4), and runs past the row's width. It never shrinks, as text never shrinks to fit (DEC-005 point 4), and the check reports the row (point 9).

### 4. Each line is placed on its own

- **Along the line.** `justify-content` places the items of each line in what that line leaves free of the row's width, line by line, with CSS's meanings. So a short last line under `center` lies centred, and under `space-between` its items spread to the row's ends, under no item of the lines above. A row whose items all take its length, and so share one width, keeps its lines in columns under `start`; under `own`, `start` forms no columns.
- **Across.** A line is as tall as the tallest size its items ask for across, and grows by its share of any spare height (below). `align-items` places each item within its line, and `stretch` makes it as tall as its line, never as the row. What a stretch gives an item past what it asks for passes on as DEC-038 point 3 says. An item whose width reads the height it gets, such as a square badge, is under `stretch` a loop of references DEC-005 point 3 refuses (`loop`): its line's height rests on which items the line holds, and so on its width, so its width reads its own height through its line, and the engine names the item and its line's row. Every row that does not wrap is unchanged (point 7).
- **The lines** lie one below another from the row's top, with `gap` between them. Where the row is given more height than its lines and their gaps take, the lines share the rest equally, as under CSS's default `align-content: normal`: each line grows by the rest divided by the number of lines. So a row whose items fit on one line gives that line all its height, and draws as it would without wrapping.

### 5. What a row that wraps asks for

A row that wraps asks for the width of its widest item, and across for its lines' heights and the gaps between them, and for zero along and across where its list draws no item, as DEC-038 point 4 asks. Where its part gives no height, it is that height.

### 6. A place stays a place in the list

An item's place is its place in its list ([visual-communication:DEC-010-list-item-fields] point 6), whatever line it lands on; no name reads its line.

### 7. A row that does not wrap is unchanged

A row that leaves `flex-wrap` out or says `nowrap`, and every column, lay out exactly as before, so every file format 1 accepted reads and draws as before, and a pattern that comes to wrap changes only how a piece looks ([visual-communication:DEC-003-change-over-time] points 3, 6 and 8).

### 8. The engine places every item, and renderers draw them as given

Wrapping is the engine's: the scene holds each item's frame on its line as it holds any item's, and nothing new, so neither the seam's version nor any renderer's rises (DEC-005 points 5, 8 and 9).

### 9. What the checks report

No kind of finding is added, and each is graded as DEC-005 point 14 grades its kind.

- **When the component is read,** as a key its format does not allow (`component-shape`): `flex-wrap` on a column or on a part whose items are pages; a length in `sizes` on a row that does not wrap; and `flex-wrap: wrap` beside `sizes: equal`, `sizes: shares` or a `cross-size` that gives a size. A read of the length that point 2 refuses is a formula that reads what it may not reach (`formula-reach`). Each is judged for each set of options, sizes and `:as` that holds together, as DEC-038 point 7 judges its refusals, and a length is otherwise judged as any formula.
- **When the scene is computed:** a row that wraps and is given no width, and under `own` an item that asks for no width (`no-size`); an item whose width reads the height it gets under `stretch` (`loop`, point 4); a row given less width than its widest item, or less height than its lines (`gets-less`, as a list); and an item the length gives no more than zero (`gets-less`, as [visual-communication:DEC-073-zero-sizes-reported] point 1 says), its message naming the length. A row's own `gets-less` lies where a list's that gets less than it asks for lies today, at the content, at the row's trace (DEC-038 point 4), since what the row asks for rests on its items, often on the content's words, such as a long translated label.

## Rationale

**Why `flex-wrap`.** The operators take CSS's names where the meanings match (DEC-005 point 2), and `flex-wrap: wrap` means exactly this. A key of its own keeps every row that does not name it as it was.

**Why each item keeps its own width, and a length only for an item that asks for none.** An item that asks for a width needs it, as a button needs its label's, which may be wider in another language. A card asks for none, and what width reads well in a row of cards is the pattern's choice, since a pattern decides its items' sizes ([visual-communication:DEC-001-visual-communication-discipline] point 6), so the pattern declares it, from a role, and a brand's sizes reach it. The number of items on a line then follows the row's width, so a narrower slot takes fewer to a line rather than squeezing them again.

**Why the length never reads the row's height.** Widths come before lines, since where an item breaks rests on its width, and where the part gives no height the row's height comes from its lines. A length that read it would rest on its own result. Where the part gives its own height it would not, but one refusal for every row means a part that comes to give its height, or stops, never changes what its length may read. An item's width that reads the height a stretch gives it rests on its own result the same way, so it is refused as a loop.

**Why a formula in `sizes`, not a key of its own.** `sizes` already writes an item's size along the line. A second key for it would be a second writer, and need a check that the two never meet. A formula and a word never look alike, since a formula opens with `=`.

**Why the lines share spare height.** CSS shares it so by default, and a row that does not wrap already gives its one line all the height it is given. So switching wrapping on for a row whose items fit on one line changes nothing in how it looks; lines packed at the top would move a centred row's items up.

**A cost.** A tie between two items on different lines runs back across the line above, since a connector never routes around what lies in its way.

**Why one gap, rows only, a length only where a row wraps, no `cross-size` and no growing.** Each is the least wrapping needs, and each refusal can be lifted later as an addition, without refusing anything written before (DEC-003 point 3): a gap between lines of its own, CSS's `row-gap`; a column that wraps into further columns, which needs a given height a column rarely has; a length in a row or a column that does not wrap, which no case has asked for; `align-content`'s other values; a size by place, which serves a stepped form of one line; and items that grow to fill their line, which would give a short last line wider items than the lines above it.

**Why a place stays a place in the list.** An item's line follows from its width and the row's, so a formula that read it could not be computed before the item's own size. Colour by place would also change with the room a piece is drawn in.

### Alternatives considered

- **A length that every item gets, whatever it asks for.** Rejected: a strip of buttons under a length of 470 px would draw every button 470 px wide, and a button whose label asks for 520 px in another language would get less than it asks for.
- **A key of its own for a count of items to a line, such as `columns: 3`.** Rejected: a count holds in every slot, so in a narrower one it squeezes its items again, the fault this record mends. A pattern that means a count can still give a length from its row's width.
- **Offering only `own`, with no length.** Rejected: a card asks for no width, so every pattern that wraps cards would need a component around each card only to ask for a width.
- **A key of its own for the width an item gets, such as `main-size`.** Rejected: a second writer of the size `sizes` writes.
- **Items that grow to fill their line, as CSS's `flex-grow` or a grid's `auto-fill`.** Rejected for now: the width would follow how many items share a line, so a short last line would draw wider items than the lines above.
- **A short last line under `space-between` placed as `start`.** Rejected: it would give a CSS name another meaning, and `start` already keeps lines in columns where the items share one width.
- **A table of cases, by two of their options.** Rejected: it adds a second form of layout, where a row that wraps serves any list.

## Implications

- **Edits to accepted records,** made in this change once this record is accepted, each with a refinement pointer to this record. Accepting this record accepts them (COR-066 point 5).
  - DEC-005 point 2, "Layout operators", comes to add that a row may wrap its items onto further lines where the next does not fit, each item keeping the width it asks for, or taking one length its row declares where it asks for none (points 1 to 3). "No operator chooses" comes to add that in a row that wraps, the widths its items get and the width it is given decide on which line each item lies, as a text's width decides where its lines break (DEC-005 point 4), and never which parts are drawn or which values are chosen.
  - DEC-021 point 6, "The size is the page's, not the slot's", comes to say that a component answers to its slot by formulas on `:width`, which change numbers, and by a row that wraps, whose number of items to a line follows the width it is given, and which stays a row.
  - DEC-021's rejected alternative "A row that wraps" comes to add that a row may wrap, though not as a size's answer.
  - DEC-038 point 1, "`cross-size` gives each item its size across the line", comes to add, after "A part whose items are pages takes none", that nor does a row that wraps (point 2).
  - DEC-073 point 3, "No frame has a size below zero", comes to say, in "Where held items lie", that in a row that wraps an item's place advances so within its line, and in "What a list asks for", that a row that wraps asks as this record's point 5 says. DEC-073 point 4's "Its message" comes to add "or the row's length" to what gave the size.
- **Read against this record, and left as they stand:**
  - DEC-001 point 6, since a pattern still decides its items' sizes.
  - DEC-005 points 1, 3, 4 and 14, since a length in `sizes` reads what a part's formula reads, each size keeps one owner, text still never shrinks, and no kind of finding is added.
  - DEC-010 points 4 and 6, since a weight and equal sizes still share one line, and a place keeps its meaning.
  - DEC-016 point 6, "What stays unseen", since a longer label in one language may push an item to the next line, which no check sees.
  - DEC-046 point 3 and DEC-067 points 1 and 5, since items on different lines are siblings, so their near-aligned edges, and the uneven gaps `space-between` leaves, are measured as any siblings' are, and the reviewer judges each.
  - DEC-038 points 3, 4 and 7, since a stretch passes on as before within a line, an empty list still asks for zero, and this record's refusals are judged as that point judges its own.
  - DEC-073 points 1 and 4, since an item a length gives no room is reported and placed as they say.
  - DEC-038's rejected alternative "A formula along the line too", since a length in `sizes` reads no place.
- **[project-kit#4038](https://github.com/aleskalfas/project-kit/issues/4038)** builds points 1 to 7 and 9 in the engine and the component schema, and tests a row that fits on one line, one that wraps onto several, one given more height than its lines take, one that mixes items that ask for a width with items that take the length, one with an item wider than the row, and one whose item's width reads the height a stretch gives it, refused as a loop.
- **The capability's pages** change with that Task: on the page on components, the operator table's `sizes`, `gap`, `justify-content` and `align-items` rows and a row for `flex-wrap`, and "The part's own size"; on the page on checks, the rows `component-shape`, `no-size`, `gets-less`, `loop` and `formula-reach`.
