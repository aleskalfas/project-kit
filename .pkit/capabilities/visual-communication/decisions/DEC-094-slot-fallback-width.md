---
id: DEC-094
title: A slot may give a width for a component that asks for none
status: accepted
date: 2026-12-21
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a slot, the part that places the one component the content names, may give a fallback width, used only where that component asks for no width of its own. Say a catalogue draws a "Send" button and a card, each in the same kind of cell. The button asks for a width, its label's, and keeps it. The card asks for none, so it gets the fallback. A slot that gives no fallback draws exactly as before.

## Context

A row that wraps gives each item the width it asks for or, where it asks for none, the length the row declares for such items ([visual-communication:DEC-093-row-wraps] point 2). A catalogue may draw each case in a *wrapper*, a component that shows the case's label and places the component drawn in a slot (what a case holds: [visual-communication:DEC-092-catalogue-of-cases] point 5). If the wrapper's slot gives a `width`, it widens a button to it. If it gives none, a card has no width at all, which the check reports (`no-size`). Nothing in the wrapper's data can tell the two apart, since a formula holds no condition ([visual-communication:DEC-005-engine-and-plugins] point 1).

A component *asks for a width* where its preferred size gives one, zero included ([visual-communication:DEC-073-zero-sizes-reported], Context).

## Decision

**A `slot` part may give `fallback-width`, a width its component gets only where that component asks for none.**

### 1. A `slot` part takes `fallback-width`, or `width`, or neither

It is a formula that gives a length, and reads and switches as the part's `width` may. A part that gives both is refused, since `width` holds whatever the component asks. So is the key on any other kind of part. Each is `component-shape`.

### 2. It is the part's `width` where the component asks for none, and nothing where it asks for one

- **Where the placed component asks for no width,** the part draws as though it gave `width` with the same formula.
- **Where the component asks for a width,** the part draws as though it gave neither: the component gets the width it asks for, and any stretch that reaches the part as the last its own component draws ([visual-communication:DEC-038-size-by-place] point 3).

So every other rule on a part's width holds as it stands.

### 3. The checks that exist cover it

No kind of finding is added. The formula is checked when the component is read, whatever the slot holds, and computed only in use, each as the part's `width` is. A finding that names what gave the width names the fallback's formula.

## Rationale

**Why the slot gives it.** Only the engine knows whether the placed component asks for a width, and only the component that holds the slot knows how much room suits one that does not. The catalogue is the first to need it, and every project's catalogue does. Any component that frames what the content names, without widening it, would need it too.

**Why only a slot, and only a width.** A part that places a component by `use` names it, so its author knows whether it asks for a width. A row that wraps has DEC-093's length for its own items. No component has needed a fallback for its height. Any of these can be added later without a break.

**Why the name.** No CSS property means this: `min-width` and `flex-basis` both act on an element that has a width too.

### Alternatives considered

- **Buttons and tags stretched to the cell.** Rejected: a catalogue would show a button at a width its design never gives it.
- **A wrapper that asks for no width where the component in its slot asks for none.** Rejected: the row's length would reach the wrapper, while the card in its slot would still be given none.

## Implications

- **One edit to an accepted record,** made once this record is accepted, and accepted with it: DEC-005 point 3, "Two sizes for each element", comes to add, after "by default the size it asked for": "A slot may give a width that the component placed in it gets only where that component asks for none (refinement per [visual-communication:DEC-094-slot-fallback-width] points 1 and 2)."
- **Read against this one, and still true:** DEC-005 point 1, that a choice is declared and never computed, since a component's file declares whether it asks for a width.
- **[project-kit#4038](https://github.com/aleskalfas/project-kit/issues/4038)** builds it in the engine and the component schema, with its tests and the capability's pages, and the catalogue's wrapper then uses it.
