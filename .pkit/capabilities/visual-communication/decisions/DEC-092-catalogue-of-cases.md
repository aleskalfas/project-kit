---
id: DEC-092
title: A catalogue draws a project's components in the cases its settings spread, and a piece may name all its modes
status: accepted
date: 2026-12-15
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a catalogue is a kind of piece, like a deck or a site, whose content lists a project's own components; it draws each. With no settings, each is drawn once, as it normally looks, in the default modes and the source language. Two switches spread a component's states and options, a third draws them in every combination or each alone, and the word `full` stands for all of it. Like any piece, it is drawn in each language and mode it names, and any piece may now name `all` on an axis, every mode its brand gives there. Say a board game lists its button, spreads states and names light and dark: the button is drawn as it normally looks and disabled, each in light and dark. The engine reads the cases from the components, so a state added to the button needs no edit to the catalogue. How the page looks is designed with the person.

## Context

The hand-off to code has a catalogue piece draw each component of the design in each of its states, options, sizes, value modes and languages, save the two exceptions it names, and this record gives the catalogue its form ([visual-communication:DEC-089-hand-off-to-code] point 3).

Terms:
- A *case* is one component drawn in one state or none, with one word for each of its options.
- The *normal case* is a component in no state, each option at the word its item gives, else its first word, its default.
- To *spread* a thing is to draw a case for each of its values.

## Decision

**A catalogue is a kind of piece whose content lists the components it draws and whose settings say whether it spreads their states and options, alone or together; the engine computes the cases from what the components declare, and every case is drawn in each language and mode the piece names, as any piece is.**

### 1. A catalogue is a kind of piece any project points at its own components

- **Its top is `catalogue`,** a top of the foundations beside the deck, the figure and the site.
- **Its content's list is what it draws.** The top marks one list field as its catalogue's, as a top marks the field that holds its pages ([visual-communication:DEC-005-engine-and-plugins] point 5). Each item names its component by `use` and gives its fields, in each language, as an item may ([visual-communication:DEC-001-visual-communication-discipline] point 6). A component is drawn for each item, in the list's order; two items naming one component are each drawn, with their own cases.
- **No item gives a state, nor does the list's component field,** since the cases choose it; an item's option words set the normal case. Its nested items, such as a pattern's, may carry states; the cases spread only the listed component's own. Each case is drawn from its item whole, so what the item names inside itself, such as a tie's end by key path, it names within that case.
- **A component that reads its place** in a list, by `:index` or `:count` ([visual-communication:DEC-038-size-by-place]), is drawn in each case as a list's one item, so each reads 1. A tie ([visual-communication:DEC-011-tie-ends]) cannot be drawn without its ends, so no item names one; a listed component that holds one shows it, such as a small diagram of two boxes and a connector.
- **What the list leaves out is stated.** The check states as a fact each component that no item names, of each library an item draws from, and of the brand where an item draws one of its parts. It counts no library those build on. It leaves out tops and a brand's drawings of layouts, which content never places ([visual-communication:DEC-009-layout-defaults] point 5), and ties (above).

### 2. Its settings lie in the piece's own file

- **Under one field, `cases`,** in the piece's own file, beside the piece's languages and modes, since each is a person's choice that no language changes:

  ```yaml
  cases:
    states: true
    options: true
    cross: alone
  ```

- **Each optional:** `states`, each state the component declares, and no state; `options`, each word of each option it declares as words, while an option that names something in the piece takes what the item gives; `cross`, point 3. `states` and `options` are false where left out, so a piece with no `cases`, no language but its source and no modes draws each listed component's normal case once, in the default modes.
- **Languages and modes are the piece's own** (DEC-005 point 6). On an axis, `modes` may name `all` in place of a list: every mode the brand, or a brand it builds on, gives on that axis, its default among them. One rule resolves it wherever the piece's modes are read against a brand, so nothing past that sees the word. On a size axis the brand gives none of, it draws the axis's default, as naming no mode does.

### 3. States and options are spread together or alone

- **`together`** draws every combination of the values spread.
- **`alone`,** the default, draws the normal case, then each other value of each thing spread, the rest as in the normal case.
- **For example,** a card spreads its options `fill` (plain, tint) and `bar` (none, top, left), in a piece named light and dark: together draws 6 cases, alone 4 (normal, tint, top, left), each in both modes.

### 4. `full` is one word for every case

- **`cases: full`** spreads states and options, together. A piece writes `full` or the switches, never both.
- **With every language the design needs and `all` on each axis but the font profile's,** it draws every case DEC-089 point 3 names of the components listed.
- **Two things are drawn only as the content gives them,** which narrows DEC-089 point 3: a tie, which a listed component holding it shows (point 1), and an option that names something in the piece, whose values are the content's, not words its component declares.

### 5. The engine computes the cases at each render, and the top lays them out

- **From the declarations.** A state or an option word added to a listed component is drawn with no edit to the catalogue, once the lock the piece reads takes its new version (DEC-001 point 7).
- **A top reads them as `:cases`,** a marked name the engine holds, as `:device` is, so no axis takes it ([visual-communication:DEC-021-size-and-shape] point 3), and repeats over it (DEC-005 point 2).
- **`:cases` holds an entry for each item** of the marked list, in its order. An entry holds `id`, the item's where it has one; `component`, as `<library>/<component>` by their names, the library being the word by which `use` names the piece for a local component; and `cases`. Each case holds `id`, `label`, and `case`, the item's component drawn in that case, which the drawing places.
- **A part that repeats over `:cases` shows the marked list,** so it takes that field's name at the drawing's top level, in the top's drawing and a brand's alike ([visual-communication:DEC-034-brand-drawings] point 5).
- **Its sources and findings name the item.** Each case's fields keep their item's key path in the content file, so their sources, `content:<field path>` (DEC-005 point 5), and the findings on them name the item; a fault in an item's content is reported once for each of its cases. A property that a case's state or option word sets names the case as its source.
- **A state's name, an option's name and its words take the one name shape** ([visual-communication:DEC-004-brands-and-notations] point 4), so none holds `_` and a case's id splits one way. The component schema already gives them that shape, so no library that validates today breaks it.
- **A case's id** is `normal` for the normal case. Any other's joins with `_` ([visual-communication:DEC-002-files-and-validation] point 4): `state` and its state's name where it has one, then each option whose word differs from the normal case's and that word, by option name in alphabetical order, as in `state_disabled_fill_tint`.
- **A case's trace.** An entry's trace step is its item's id, else its place in the marked list, so an item left out for a fault shifts no other's (DEC-005 point 5). Below the entry, the trace runs through the drawing's parts, so a case's full id holds within one drawing, as any item's does (DEC-034 point 5).
- **Its label names the case as code does:** its state where it has one, and each option spread with its word, such as `disabled, fill: tint`, untranslated, so a developer finds the case by one name in every language.
- **Fail validation:** `cases` on a piece whose top marks no list for its catalogue; `:cases` read anywhere but in such a top or a brand's drawing of one of its layouts, as `:as` is (DEC-021 point 7); a part that repeats over the marked list itself, which is drawn only through `:cases`; a state on an item of the marked list or on its component field; and an item that names a tie.

### 6. How the catalogue looks is the designer's, with the person

- **Its layout and how its cases are arranged** are drawn as variants, and the person chooses ([visual-communication:DEC-083-variants-and-rounds] point 1).
- **What the person chooses** becomes the `catalogue` top's layouts, released in the foundations.
- **A new catalogue under the brand whose values go to code as tokens** (DEC-089 point 3) needs no hand-off to the designer ([visual-communication:DEC-090-new-piece-to-designer] point 1): its form is its top's, chosen with the person, so an agent starting one makes no choice of form.

## Rationale

**Why a kind of piece, with cases the engine computes.** Every project that hands a design to code needs a catalogue of its own components (DEC-089 point 3), so a page of the starter's parts serves none of them, and a top is how the capability adds a kind of work (DEC-001 point 1). The starter's reference renders already spread cases by hand ([visual-communication:DEC-007-starter-library] point 3): a recurring need gives the engine a tool (DEC-001 point 4). Written by hand, a case drifts as soon as a component gains a state.

**Why the top marks the list.** The engine then reads no top's field by name (DEC-001 point 4), and chooses no item by what it holds (DEC-005 point 2). As the only selection, the list has no second setting to disagree with.

**Why only states and options are the catalogue's.** A piece already draws each language and mode it names. A setting of the catalogue's for them would name them twice, and spreading them alone would need scenes no other piece has.

**Why `all`.** Without it, a mode the brand gains shows only once the piece names it; with it, `full` stays every mode. Read under the lock, it changes only when a person moves the lock, as all a piece draws does.

**Why an id from what differs.** What is kept by a case's trace id, such as an accepted loss or a renderer's record of what it drew (DEC-005 point 11), stays with the case while its component grows: adding a state, an option or a later option word, or switching `options` on, moves no other case's id. Changing an option's first word, or the word an item gives, changes the normal case and so the ids that differ from it, and what one keeps then attaches to another picture. Not the component's place: an id holds no `/`, and a move rewrites places ([visual-communication:DEC-084-libraries-by-owner-and-kind] points 4 and 6). The label names every option spread, since a reader reads one case alone.

**Why `alone` by default.** Within a scene it grows as the sum of the values spread, together as their product.

**What it costs.** A catalogue multiplies its cases by its languages and modes, so `full` with every mode can be the largest piece a project has, each scene placed again at each candidate of the search for a lock (DEC-021 point 7). Its cases lie on one page, so forty components spread across their cases make one tall page in every export.

### Alternatives considered

- **Settings in the content.** Rejected: they would be written in each language and could differ between them, and the engine would read a top's own field to find them (DEC-001 point 4).
- **A command that writes the cases into the content,** with a check that finds them stale. Rejected: the cases would be copied into each language, rewritten in a noisy diff at each change to a component, and stale until the command ran.
- **Labels from the content,** a word for each state and option in each language. Not now: code reads the declared names, and a translated label hides them.

## Implications

- **Edits to accepted records,** made in place once this record is accepted, each bullet of a point ending "(refinement per [visual-communication:DEC-092-catalogue-of-cases])":
  - **DEC-089, narrowed by point 4's two exceptions,** its summary and Decision's line deferring to its point 3:
    - **Its opening summary.** Its sentence on the catalogue comes to read: "A catalogue piece draws each component in each of its states, options, sizes, modes and languages, save the two exceptions point 3 names, as the picture code builds to."
    - **Its Decision's line.** Its last clause comes to read: "and a catalogue piece draws each component in each case point 3 names, as the picture code builds to."
    - **Point 3, its bullet "What it draws".** It comes to read: "**What it draws:** each component of the design that code builds a built component from, in each of its states, options, sizes, value modes and languages, save two: a tie, shown within a component that holds it, and an option that names something in the piece, drawn as the content gives it."
    - **Point 3, its bullet "Its form is open".** It comes to read: "**Its form:** a catalogue, whose content lists the components and whose settings choose the cases it draws; [visual-communication:DEC-092-catalogue-of-cases] point 4 says when it draws all this point names. Its look is drawn with the person."
  - **DEC-005 point 2, its bullet "Repetition".** It comes to read: "**Repetition** draws a component once for each item of a list in the content. Over `:cases`, which the engine gives a top marking its catalogue's list, it draws once for each entry, an entry for each item of that list, and within an entry once for each of its cases."
  - **DEC-005 point 5, its bullet "Every element carries its trace".** Its second sentence comes to read: "Its id comes from the path of instances, parts and item ids, or an item's place where it has no id, and a case's id, never from the order of drawing." Its list of sources gains "a case" after "an option".
  - **DEC-005 point 6, its bullet "Each axis, its modes".** It gains, after its first sentence: "On an axis, it may name `all`, every mode its brand or a brand it builds on gives there, its default among them, read under the piece's lock ([visual-communication:DEC-092-catalogue-of-cases] point 2)."
  - **DEC-002 point 4, its bullet "Reserved keys".** It gains, at its end: "The format also fixes the keys of the list `:cases` gives a top, an entry's `id`, `component` and `cases` and a case's `id`, `label` and `case`, and how a case's id is spelled." Its bullet "Names hold no path marks" gains, at its end: "A state's name, an option's name and its words take the one name shape ([visual-communication:DEC-004-brands-and-notations] point 4), so none holds `_`."
  - **DEC-021 point 7, its bullet "The search for a lock".** It gains: "Where the piece names `all` on an axis, it reads the modes of each candidate's brand."
  - **DEC-034 point 5, its bullet "Named after the field".** Its sentence on when a part shows a field ends: "or repeats over its items, or, for the list a top marks as its catalogue's, repeats over `:cases`."
  - **DEC-090 point 1, its bullet "No trigger".** Its closing full stop gives way to: "; a new catalogue under the brand whose values go to code as tokens, since its top gives its form ([visual-communication:DEC-089-hand-off-to-code] point 3)."
- **Left as it stands:** DEC-084 point 4, as an item names its component as any content does, and `component` names libraries by name.
- **The build** follows acceptance, under the catalogue's Task ([project-kit#4011](https://github.com/aleskalfas/project-kit/issues/4011)): the `catalogue` top and its chosen layouts, the list's mark, `cases` and `all` in the piece's schema, the engine's cases, `:cases` and their checks, and the capability's pages and README.
