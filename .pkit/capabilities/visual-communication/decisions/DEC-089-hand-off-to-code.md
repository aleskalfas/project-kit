---
id: DEC-089
title: A design reaches code as tokens, component specs and a catalogue, where the capability's part ends
status: proposed
date: 2026-12-11
author: Aleš Kalfas <kalfas.ales@gmail.com>
nothing-to-carry-out:
  "1": "It decides where the capability's part ends, a boundary no artefact carries."
  "5": "It says how a code capability reads the hand-off and leaves that capability's process to it, so no artefact this capability ships carries it."
---

**In plain terms:** a website or an application's screens are code, built under the project's process for code, not drawn by this capability. What the capability gives that code is a *hand-off* of three things. A brand's values come as design tokens in the DTCG format, its type and sizes included, one set for each value mode, such as light and dark. Each component comes as a spec of its parts, sizes and states, whose names follow Open UI's where Open UI names the component, and whose values name tokens, never raw values. A catalogue piece draws every component in every state, size, value mode and language, as the picture the built component must match. Say a project's site needs a button: the code reads the button's spec for its parts and states, takes its colours and sizes from the tokens by name, and is done when it looks like the catalogue's button in each state, at each size, in light and dark and in each language. How the code is planned, built, tested and reviewed is the code's process, which this record leaves alone.

## Context

The founding record keeps *live views* outside the capability: a view that draws itself while it runs, such as a web application's screens or a game's board, is no projection of a scene. It may read a brand's values, which a code writer writes out as code ([visual-communication:DEC-001-visual-communication-discipline] point 9). A brand already keeps its values as design tokens in the DTCG format ([visual-communication:DEC-004-brands-and-notations] point 1). The names a brand exports are public, and one naming rule turns them into names in code (DEC-004 points 4 and 5). *Written code*, a brand written out by a code writer, is declared with a lock of its own that a person moves ([visual-communication:DEC-005-engine-and-plugins] point 7).

A design for a live view needs more than the brand's values. The capability designs web pages and their parts, such as a header, a form or a button, each with the states it declares ([visual-communication:DEC-022-web-site-and-parts] points 4 to 6). A developer who builds that page in code gets the values, but nothing that says which parts a button has, what each part's size and colour are in each state, or what the button must look like when it is done. The code writers write the values alone, and the CSS writer leaves out a brand's type and writes its sizes only at the default ([visual-communication:DEC-021-size-and-shape] point 8). So the code builds what its developer reads off a picture, and the design and the code drift apart. The Feature this record serves asks for a standard hand-off, so the code builds what was designed and one process governs code ([project-kit#3953](https://github.com/aleskalfas/project-kit/issues/3953)).

Terms:
- A *code capability* is a capability that builds a project's code under the project's process for code, such as software-engineering.
- A *value mode* is a mode of a value axis, such as dark on the colour scheme (DEC-004 point 2). A *size* is a mode of a size axis a piece can name, such as phone, as the record of web pages has it (DEC-022, Context).
- Open UI is a community group of the W3C that compares the components of public design systems, and names each one's parts and states.

## Decision

**The capability's part in a live view ends at a hand-off: a brand's values as DTCG design tokens, each component as a spec of its parts, sizes and states, and a catalogue piece that draws each component as the built one must look. The live view and its components are code, built under the project's process for code. A code capability reads the hand-off, and its own process stays its own.**

### 1. The capability's part ends at a hand-off

- **The live view is code.** A website, an application's screens and the components they are built from are code. They are built under the project's process for code, by a code capability such as software-engineering where one is installed. This extends DEC-001 point 9: a live view stays outside the capability, and reads more of the design than the brand's values.
- **The hand-off** is what the capability gives that code: the brand's tokens (point 2), a spec for each component (point 3) and a catalogue (point 4). The capability writes and draws these, and writes no code of the live view.
- **The design's source stays the capability's.** The libraries are the source of the look, as the logical layer is the source of every drawing (DEC-001 point 2). A look the code needs changed is changed in the libraries and handed off again, so the catalogue and the code stay one design.

### 2. A brand's values are handed off as DTCG design tokens, type and sizes included, one set for each value mode

- **In the DTCG format,** the format the brand's own token files follow (DEC-004 point 1), so a tool that reads design tokens reads them.
- **Every token the brand exports,** and none of its private tokens (DEC-004 point 5). Its type and its sizes are among them, not its colours alone, and so are the component tokens it exports ([visual-communication:DEC-044-brand-own-component-tokens] point 1).
- **One set for each value mode** the brand has, each holding the brand's values in that mode.
- **Named by the paths the brand exports,** so code names a token as a spec does (point 3), by the naming rule of DEC-004 point 4.
- **Written code.** A code writer writes them, under a declaration and its lock, as written code is written (DEC-005 point 7). So they change only when a person moves that lock.

### 3. Each component is handed off as a spec of its parts, sizes and states

- **A component spec** is a file, in a small format of the capability's own, that its schema checks as every file of the capability's is checked (DEC-001 point 3). It is written for a component a live view builds.
- **Its parts:** the parts the component is built from in code, such as a button's label and icon.
- **Its sizes:** each size at which the component changes, and what changes there (DEC-021 point 3).
- **Its states:** each state the component declares, and what each changes (DEC-001 point 6).
- **Names after Open UI.** A part's and a state's name follow Open UI's, where Open UI names the component. Where it does not, the spec names them in the capability's name shape (DEC-004 point 4).
- **Its values are token references.** Each value names a token the brand exports, by its path, a component token among them, and never a raw value (DEC-001 point 5). So the built component takes every value from the tokens of point 2.
- **Its names are public,** since code reads them, as a brand's exported names are (DEC-004 point 5). The names of the parts in the component's own file stay private to it, so its library may change them freely (DEC-005 point 3).

### 4. A catalogue piece draws every component in every state, size, value mode and language

- **A piece,** drawn by the engine and its renderers like any other (DEC-001 point 3), under a lock (DEC-001 point 7).
- **What it draws:** each component that has a spec, in each state, at each size, in each value mode and in each language the piece holds.
- **The preview the built component must match.** The catalogue is the look a built component is held to, in each state, size, value mode and language.
- **A comparison may come later.** The catalogue draws each component, state, size, value mode and language apart, so a later change can compare the built component against it. This record does not decide that comparison.

### 5. A code capability reads the hand-off, and its process stays its own

- **The tokens** are the values its code uses, read by the names the brand exports, in each value mode.
- **Each spec** says what a component holds: its parts, its sizes and its states, each value a token's name.
- **The catalogue** is the look each built component must match.
- **Its own process.** How a code capability frames, builds, tests, reviews and lands a component, and when it takes up a new version of the hand-off, are its own process's. This record decides none of it, and this capability starts no work in the code.
- **With no code capability installed,** the hand-off is the same, and the project builds from it under whatever process it keeps for code. The capability works with no other capability installed (DEC-001 point 10).

## Rationale

**Why the part ends at a hand-off.** A live view draws itself in its own runtime, from its own state, so drawing it would make the capability a runtime of its own (DEC-001, Rationale). Kept as code, it is built, tested and reviewed under the one process the project keeps for code. The capability gives it what the design decides, in forms code reads, and stops there.

**Why DTCG, with type and sizes.** The brand already keeps its values in DTCG (DEC-004 point 1), and design tools and token pipelines read it, so the hand-off adds no format. A component's look rests on its type and its spacing as much as on its colours, so tokens without them leave the developer to read sizes off a picture. One set for each value mode is how a token pipeline switches a theme.

**Why a spec of the capability's own, with Open UI's names.** No standard format holds a component's parts, sizes and states with values that name tokens. Open UI names the parts and states of the components design systems share, so a developer who knows those names, or a library built on them, reads the spec without a glossary. A format of the capability's own stays small, and its schema checks it like the capability's other files.

**Why token references, never raw values.** A raw value in a spec would be a second copy of a brand's value, which a change of the brand would leave behind. A spec that names tokens follows the brand, as a component does (DEC-001 point 5).

**Why a catalogue.** A spec says what a component holds, but not how it must look, and a developer then guesses at what the spec leaves unsaid, such as how a long German label wraps in a narrow button. The engine already draws every state, size, mode and language of a piece, so the catalogue costs a piece, and it gives the built component one picture to match in each case. Kept apart by case, it also leaves room to compare the built component with it later.

**Why the code capability's process is left alone.** The capability's records decide its own work. software-engineering already decides how its code is designed, built, tested and landed ([software-engineering:DEC-006-development-process], [software-engineering:DEC-010-design-before-code]). Deciding here when it builds, or how it checks a component, would decide that capability's process from outside it.

### Alternatives considered

- **The capability writes the components' code,** such as a library of web components. Rejected. It would make the capability a builder of code, under a process of its own beside the project's.
- **Tokens only, as written code holds them today.** Rejected. Code then reads parts, sizes and states off a picture, and the design and the code drift apart.
- **The brand's own token files read by the code.** Rejected. They hold private tokens, a base's values come from another library, and no lock says which version code reads (DEC-005 point 7).
- **A spec in a design tool's format, or as code, such as a component's types.** Rejected. The first ties every project to one tool, and the second writes the code this record leaves to the project's process.
- **Part and state names of the capability's own alone.** Rejected. Every developer would learn names that Open UI already gives the same parts.
- **The spec alone, with no catalogue.** Rejected, for the reason above.

## Implications

- **Edit to an accepted record,** made in place once this record is accepted, citing it. Accepting this record accepts it (COR-066 point 5).
  - **DEC-001 point 9, "Live views".** It comes to add: the live view and its components are code, built under the project's process for code; the capability's part ends at a hand-off of the brand's values as design tokens, each component's spec and a catalogue piece, which a code capability reads (refinement per [visual-communication:DEC-089-hand-off-to-code]).
- **Read against this record, and left as they stand:**
  - DEC-001 point 10, since the hand-off needs no other capability installed.
  - DEC-004 points 1, 4 and 5, since the tokens keep their format, their naming rule and the public names they hold.
  - DEC-005 point 7, since the tokens are written code under its declaration and lock.
  - DEC-021 point 8, since the CSS writer stays as it is, and the DTCG tokens of point 2 hold the sizes it leaves out.
  - DEC-022 point 6, since a spec and the catalogue hold the states a component declares, and no state of a moment of use, such as hover, focus or pressed.
  - [visual-communication:DEC-035-component-tokens] point 3, since a spec is neither a component nor a piece, and names tokens as written code reads them.
  - DEC-005 point 3, since a spec's names are its own, and the parts of a component's file stay private.
  - DEC-044 point 1, since a brand's own components' tokens are exported, and so handed off.
- **The builds that carry out points 2 to 4** follow this record's acceptance, under the Feature it serves ([project-kit#3953](https://github.com/aleskalfas/project-kit/issues/3953)): the code writer of the DTCG tokens, the spec's format and schema, and the catalogue piece. The capability's pages change with each: the outputs page's "Written code", the files page and the components page, and the README.
- **Left open:**
  - **How the tokens lie:** their files, whether an alias between exported tokens is kept or resolved, how the values a size axis changes lie among the sets of the value modes, and how a combination of the modes of two value axes, such as dark at high contrast, is given.
  - **The spec's format:** its fields, where a spec lies, whether a person writes it or the capability writes it from the component's file, and how it is kept true to that file.
  - **A spec's promise:** whether a release compares a spec, and how its names are promised, as a component's status promises its file (DEC-003 point 7).
  - **The catalogue's form:** its top and layouts, whether a project keeps one catalogue or one for each library, and whether it draws each word of a component's options.
  - **One version on both sides:** how the catalogue's lock and the tokens' lock are held to the same versions of the brand and the libraries.
  - **States of a moment of use,** such as hover, focus or pressed, which code needs and DEC-022 point 6 keeps out of a design.
  - **A comparison of the built component against the catalogue** (point 4).
