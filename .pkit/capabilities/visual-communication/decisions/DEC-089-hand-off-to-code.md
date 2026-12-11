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

**In plain terms:** a website or an application's screens are code, built under the project's process for code, not drawn by this capability. What the capability gives that code is a *hand-off* of three things, all written from its libraries at one lock. A brand's values come as design tokens in the DTCG format with a Resolver document, so every combination of its modes, such as dark at high contrast on a phone, resolves to the value the capability draws with. Each component comes as a spec written from the component's own file: its parts, its options, its sizes and its states, each value a token, a formula over tokens or a size measured from its content, and never a raw value. A catalogue piece draws every component in each word of its options, each state, size, value mode and language, as the reference the built component is held to. Say a project's site needs a button: the code reads the button's spec for its parts, its options, such as small, medium and large, and its states, takes its colours and sizes from the tokens by name, and holds what it built against the catalogue's button in each case. Hover, focus and pressed are not handed off, since a design shows a page at rest. How the code is planned, built, tested, reviewed and judged against the catalogue is the code's process, which this record leaves alone.

## Context

The founding record keeps *live views* outside the capability: a view that draws itself while it runs, such as a web application's screens or a game's board, is no projection of a scene. It may read a brand's values, which a code writer writes out as code ([visual-communication:DEC-001-visual-communication-discipline] point 9). A brand already keeps its values as design tokens in the DTCG format, and its modes as one Resolver document ([visual-communication:DEC-004-brands-and-notations] point 1). The names a brand exports are public, and one naming rule turns them into names in code (DEC-004 points 4 and 5). *Written code*, a brand written out by a code writer, is declared with a lock of its own that a person moves, and holds the engine's document of a brand's resolved values ([visual-communication:DEC-005-engine-and-plugins] point 7).

A design for a live view needs more than the brand's values. The capability designs web pages and their parts, such as a header, a form or a button, each with its options and the states it declares ([visual-communication:DEC-022-web-site-and-parts] points 4 to 6; DEC-001 point 6). A developer who builds such a part in code gets the values, but nothing that says which parts a button has, which options it takes, what each part's size and colour are in each, or what the button must look like when it is done. Of the values, the JSON writer already writes every token written code holds, its type and sizes included, under the key of every combination, each value in its DTCG form, but as a document of the capability's own, which a design-token tool does not read (the outputs page, "The JSON code writer"). The CSS writer leaves out a brand's type and writes its sizes only at the default ([visual-communication:DEC-021-size-and-shape] point 8). So the code builds what its developer reads off a picture, and the design and the code drift apart. The Feature this record serves asks for a standard hand-off, so the code builds what was designed and one process governs code ([project-kit#3953](https://github.com/aleskalfas/project-kit/issues/3953)).

The case the brand's format was tested against shows what the hand-off must carry: a platform for online board games, whose look varies by colour scheme, contrast, device and audience (DEC-004, Context). Its values differ by combination and by device, and its controls come in options, such as a small and a large button.

Terms:
- A *code capability* is a capability that builds a project's code under the project's process for code, such as software-engineering.
- A *value mode* is a mode of a value axis, such as dark on the colour scheme (DEC-004 point 2). A *size* is a mode of a size axis a piece can name, such as phone (DEC-021). A component's small, medium or large form is not a size: it is one of the component's *options*, a word from a list the component declares (DEC-001 point 6).
- The *hand-off* is what this record gives code. It is apart from the *hand-over*, what a producer receives while a piece is prepared (the outputs page, "The hand-over").
- Open UI is a community group of the W3C whose research compares the components of public design systems, and proposes names for the parts and states of some of them. Its pages are drafts, with no versions.

## Decision

**The capability's part in a live view ends at a hand-off, written from its libraries at one lock: a brand's values as DTCG design tokens with a Resolver document, each component as a spec written from its file, and a catalogue piece that draws each component as the built one is held to look. The live view and the components it builds are code, built under the project's process for code. A code capability reads the hand-off, and its own process stays its own.**

### 1. The capability's part ends at a hand-off

- **The live view is code.** A website, an application's screens and the components they are built from in code are code. They are built under the project's process for code, by a code capability such as software-engineering where one is installed. This extends DEC-001 point 9: a live view stays outside the capability, and reads more of the design than the brand's values.
- **The hand-off** is what the capability gives that code: the brand's tokens (point 2), a spec for each component (point 3) and a catalogue (point 4). The capability writes and draws these, and writes no code of the live view.
- **The design's source stays the capability's.** The libraries are the source of the look, as the logical layer is the source of every drawing (DEC-001 point 2). A look the code needs changed is changed in the libraries and handed off again, so the catalogue and the code stay one design. This, like the catalogue as the reference (point 4), is a requirement on what the code builds, not on how it builds it (point 5).

### 2. A brand's values are handed off as DTCG design tokens with a Resolver document

- **In the DTCG format, with its Resolver module,** as the brand's own files are (DEC-004 point 1), so a tool that reads design tokens reads them.
- **What written code holds.** The tokens are the document of resolved values under the hand-off's lock (DEC-005 point 7): every token the brand exports, and every other role of each library of components the lock names, at the brand's value or at its default ([visual-communication:DEC-008-library-role-defaults] point 5; [visual-communication:DEC-044-brand-own-component-tokens] point 1). Its type and its sizes are among them, not its colours alone. A component the hand-off specs is of a library the lock names (point 3), so every token its spec names is among them.
- **The brand's axes as modifiers.** The Resolver document holds each axis of the brand, value axes and size axes alike, as a modifier whose contexts are the brand's modes and whose default is the axis's. So resolving the tokens in any combination, such as dark at high contrast on a phone, gives the document of values' value there, and a tool switches each axis apart, as the brand does.
- **Named by the paths the brand exports,** so code names a token as a spec does (point 3), by the naming rule of DEC-004 point 4.
- **Written code.** A code writer writes them from the document of values, as every code writer writes (DEC-005 point 7), under a declaration and its lock, in a form whose version it keeps writing (DEC-005 point 8). So they are the values the capability draws with, and change only when a person moves that lock. The CSS writer and the JSON writer stay as they are.
- **One hand-off for each brand.** A declaration names one brand (DEC-005 point 7), so a project that hands off several brands has a hand-off for each.

### 3. Each component is handed off as a spec written from its file

- **A component spec** is a file, in a small format of the capability's own, that its schema checks as every file of the capability's is checked (DEC-001 point 3). The capability writes it from the component's file, as written code under the hand-off's declaration and lock, beside its tokens (point 2). Nobody edits it. The component's file is the source of the spec and of the catalogue alike, and a spec that differs from its file is a fault of whatever wrote it.
- **Which components.** The declaration names the components it hands off, each of a library its lock names, a brand's own components among them (DEC-044 point 1).
- **Its parts:** the component's exposed parts (DEC-005 point 3), the parts code builds it from, such as a button's label and icon. A part a spec names is one its component exposes, and the component's other parts stay private to it.
- **Its options:** each option the component declares, with its words and what each word changes, such as a button's small, medium and large, or its primary and secondary (DEC-001 point 6).
- **Its sizes:** each size at which the component changes, and what changes there (DEC-021 point 3). A component follows the size of the page, not of its slot (DEC-021 point 6), so a size in a spec is the page's.
- **Its states:** each state the component declares, and what each changes (DEC-001 point 6).
- **Its values, never raw.** Each value is what the component's file holds, and a component holds no raw value (DEC-001 point 5). A value is a token by its path, a component token among them; or a formula, as the component holds it, over tokens, the size the component gets and its parts' measures (DEC-005 point 1), such as a gap of `space.2 * 1.5`; or a size the component measures from its content, such as a button's width from its label's text and two insets (DEC-005 point 4). So the built component takes every value from the tokens of point 2, and computes the rest as the spec says.
- **The same under each brand.** A spec names tokens, never their values, so it reads the same under every brand that hands off its component.
- **Names after Open UI, where it has them.** The names are the component's own. Where Open UI names a part, an option or a state of the same component, a component meant for a hand-off takes that name when it first declares it. Elsewhere it takes a name of the capability's name shape (DEC-004 point 4). A name, once released, is the component's, and a later draft of Open UI's changes nothing.
- **Its promise is its component's.** A spec's names are public, since code reads them. They are the component's exposed parts, options and their words, and states, which a release of a library already compares as breaking where removed or renamed ([visual-communication:DEC-003-change-over-time] points 6 and 7). So a stable component's spec breaks only in a major release of its library.

### 4. A catalogue piece draws every component in each case

- **A piece,** drawn by the engine and its renderers like any other (DEC-001 point 3), under the hand-off's brand and at the hand-off's lock. So the tokens, the specs and the catalogue are one version of one design, and a project has a catalogue for each hand-off.
- **What it draws:** each component the hand-off specs, in each word of each option, in each state, at each size, in each value mode and in each language the piece holds. It covers what a component's reference renders cover ([visual-communication:DEC-007-starter-library] point 3), under the project's brand rather than the brand of the tests, with each state and each value mode added.
- **The reference the built component is held to,** in each of those cases. Judging whether a built component matches, and within what tolerance, is the code's process's (point 5). A browser breaks lines by its own rules, where the engine breaks them by its own (DEC-005 point 4), so no record of this capability can say what a match is in the code's runtime.
- **A comparison may come later.** The catalogue draws each case apart, so a later change can compare the built component against it. This record does not decide that comparison.

### 5. A code capability reads the hand-off, and its process stays its own

- **The tokens** are the values its code uses, read by the names the brand exports, each axis switched as the Resolver document gives it.
- **Each spec** says what a component holds: its parts, its options, its sizes and its states, each value a token, a formula over tokens or a measure.
- **The catalogue** is the reference each built component is held to.
- **What binds the code, and what does not.** That a look is changed in the libraries (point 1), and that the catalogue is the reference (point 4), are requirements on what the code builds. How a code capability frames, builds, tests, reviews and lands a component, how it judges a match, and when it takes up a new version of the hand-off, are its own process's. This record decides none of that, and this capability starts no work in the code.
- **States of a moment of use are not handed off,** such as hover, focus or pressed, since a design shows a page at rest (DEC-022 point 6). The code builds them under its own process, from the tokens, while no record of this capability designs them.
- **With no code capability installed,** the hand-off is the same, and the project builds from it under whatever process it keeps for code. The capability works with no other capability installed (DEC-001 point 10).

## Rationale

**Why the part ends at a hand-off.** A live view draws itself in its own runtime, from its own state, so drawing it would make the capability a runtime of its own (DEC-001, Rationale). Kept as code, it is built, tested and reviewed under the one process the project keeps for code. The capability gives it what the design decides, in forms code reads, and stops there.

**Why DTCG with a Resolver document.** The brand already keeps its values in DTCG and its modes in a Resolver document (DEC-004 point 1), and design tools and token pipelines read the format, so the hand-off adds no format. The board-game platform varies on several axes at once, a value may differ only in a combination, such as dark at high contrast, and its sizes vary by device. A set of tokens for each mode cannot hold either, and copies values for every combination, the file for each theme and mode DEC-004 turned down. Modifiers that mirror the brand's axes keep the hand-off the brand's own shape. Written from the document of values under the declaration's lock, the tokens hold what written code holds, component tokens at their defaults included, so no spec names a token the hand-off lacks.

**Why a spec written from the component's file.** A spec a person writes is a second source of the design, which drifts from the component the catalogue is drawn from. Written from the file, under the same lock as the tokens and the catalogue, it says what the component does, and the three stay one version. Its names then take the promise the component already makes: its exposed parts, its options and their words, and its states are what a release compares (DEC-003 points 6 and 7), so the spec needs no promise or check of its own. The cost is that a part named for code is exposed to a component that places it too, which may then read it. No standard format holds a component's parts, options, sizes and states with values that name tokens, so the format is the capability's own, kept small and checked by its schema.

**Why Open UI's names, where it has them.** Open UI's research names the parts and states of some components that design systems share, so a developer who knows those names reads the spec without a glossary. Its pages are unversioned drafts, and name only some components, so a name is taken when a component first declares it and is the component's from then on.

**Why never a raw value.** A raw value in a spec would be a second copy of a brand's value, which a change of the brand would leave behind. A spec that names tokens follows the brand, as a component does (DEC-001 point 5). A formula or a measure stays as the component holds it, since a number computed once holds at one size, in one language, alone.

**Why a catalogue.** A spec says what a component holds, but not how it must look, and a developer then guesses at what the spec leaves unsaid, such as how a long German label wraps in a narrow button. The engine already draws every option, state, size, mode and language of a piece, so the catalogue costs a piece, and it gives the built component one reference in each case. Kept apart by case, it also leaves room to compare the built component with it later.

**Why the code capability's process is left alone.** The capability's records decide its own work. software-engineering already decides how its code is designed, built, tested and landed ([software-engineering:DEC-006-development-process], [software-engineering:DEC-010-design-before-code]). Deciding here when it builds, how it checks a component, or how close a match must be, would decide that capability's process from outside it. Only the code's process knows its runtime, and so what a match is there.

### Alternatives considered

- **The capability writes the components' code,** such as a library of web components. Rejected. It would make the capability a builder of code, under a process of its own beside the project's.
- **Tokens only, in the forms written code has today.** Rejected. The JSON document holds every combination, but in a form of the capability's own that a design-token tool does not read, and the CSS leaves type out. Code would still read parts, options and states off a picture, and the design and the code drift apart.
- **One set of tokens for each value mode.** Rejected, for the reason above: it holds no value that differs only in a combination, nor any size.
- **The brand's own token files read by the code.** Rejected. They hold private tokens, a base's values come from another library, and no lock says which version code reads (DEC-005 point 7).
- **A spec a person writes, with names of its own apart from the component's file.** Rejected. It is a second source of the design, which drifts from the component the catalogue draws, and its names would need a promise and a check of their own.
- **A spec in a design tool's format.** Rejected. It ties every project to one tool.
- **A spec as code in one language, such as a component's types.** Rejected. The capability already writes code, as CSS and JSON, so writing code is no bar. But a spec in one language serves only the code written in it, where a file of data serves the code of any.
- **Part and state names of the capability's own alone.** Rejected. Every developer would learn names that Open UI already gives the same parts.
- **The components' reference renders as the catalogue.** Rejected as the catalogue, and taken as the cases it covers (point 4). They are drawn in the capability's own tests under the brand of the tests, so they show neither the project's brand nor the project's own components.
- **The hand-off declared as a connection point** (COR-053). Not taken now. A point is declared by the side that needs something, and the definer of a data point takes input, so the hand-off, which this capability gives, could only be an event that the command writing it offers. No code capability needs one yet, and the hand-off lies where its declaration names, with the record beside it that says when it is stale ([visual-communication:DEC-006-work-outside-the-engine-and-outputs] points 4 and 5), which a code process reads without a connection.
- **The spec alone, with no catalogue.** Rejected, for the reason above.

## Implications

- **Edits to accepted records,** made in place once this record is accepted, citing it. Accepting this record accepts them (COR-066 point 5).
  - **DEC-001 point 9, "Live views".** It comes to add: the live view and the components it builds are code, built under the project's process for code; the capability's part ends at a hand-off, written from its libraries at one lock, of the brand's values as DTCG design tokens with a Resolver document, each component's spec written from its file and a catalogue piece, which a code capability reads (refinement per [visual-communication:DEC-089-hand-off-to-code]).
  - **DEC-005 point 7, "Under a lock".** It comes to add: a declaration of written code may also name components, whose specs it writes from their files under its own lock, beside the brand's values, so a spec is written code too (refinement per [visual-communication:DEC-089-hand-off-to-code] point 3).
- **Read against this record, and left as they stand:**
  - DEC-001 point 2, since which part of the capability writes a spec is left open below, and a plugin of a new kind would be decided by a record of its own.
  - DEC-001 point 10, since the hand-off needs no other capability installed.
  - DEC-003 points 6 and 7, since a spec's names are its component's exposed parts, options and states, which a release already compares.
  - DEC-004 points 1, 2, 4 and 5, since the tokens keep the brand's format, axes, naming rule and public names.
  - DEC-005 point 1, since a spec gives a formula as its component holds it.
  - DEC-005 point 3, since a part a spec names is an exposed part, and the rest stay private.
  - DEC-005 point 4, since the engine still breaks lines by its own rules, and the catalogue shows them.
  - DEC-005 points 7 and 8, since the tokens are written code from the document of values, under its declaration and lock, in a form with a version of its own.
  - DEC-005 point 12, since every writer of the hand-off is the capability's.
  - DEC-005 point 13, since the catalogue is a piece the check reads as any other.
  - DEC-006 point 4, since the hand-off lies where its declaration names, with its record beside it.
  - DEC-007 point 3, since the catalogue covers what reference renders cover, and they stay the capability's tests.
  - DEC-021 points 3, 6 and 8, since a spec's sizes are the page's, read as a component reads them, and the CSS writer stays as it is.
  - DEC-022 point 6, since no state of a moment of use is designed, and so none is handed off.
  - [visual-communication:DEC-035-component-tokens] point 3, since a spec is neither a component nor a piece, and names tokens as written code reads them.
  - DEC-044 point 1, since a brand's own components' tokens are in the document of values, and so handed off.
- **The builds that carry out points 2 to 4** follow this record's acceptance, under the Feature it serves ([project-kit#3953](https://github.com/aleskalfas/project-kit/issues/3953)): the code writer of the DTCG tokens and their Resolver document, the spec's format, schema and writer, and the catalogue piece. The capability's pages change with each: the outputs page's "Written code", the files page and the components page, and the README.
- **Left open:**
  - **A value that differs only in a combination,** and how the Resolver document gives it: by a source for each such combination, or by tokens the hand-off adds for an alias to reach. So is whether an alias between exported tokens is kept, which the document of values does not hold today. Either way, resolving gives the document's value (point 2).
  - **The spec's format:** its fields, how a formula and a measure are spelled, where a spec lies, and which part of the capability writes it, a plugin of a new kind or a command of its own.
  - **A formula that reads a part its component does not expose:** whether the component exposes that part, or the spec gives the value as measured.
  - **The catalogue's form:** its top and layouts, and how a piece is drawn at a declaration's lock.
  - **The catalogue's cost.** It draws each component in each option word, state, size and language, the value modes of each sharing a scene (DEC-004 point 2). Whether that fits the check's bound (DEC-005 point 13), or needs a narrower draw, is found with its build.
  - **States of a moment of use,** such as hover, focus or pressed. Revisit once a project's live view needs them designed rather than built by its code, which would change DEC-022 point 6.
  - **A comparison of the built component against the catalogue** (point 4).
  - **A code capability's process coupled to the hand-off,** such as through an event offered when the hand-off is written (COR-053 point 2), decided with a code capability that asks for one.
