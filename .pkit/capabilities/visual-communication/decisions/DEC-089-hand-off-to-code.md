---
id: DEC-089
title: A design reaches code as tokens, component specs and a catalogue
status: proposed
date: 2026-12-11
author: Aleš Kalfas <kalfas.ales@gmail.com>
nothing-to-carry-out:
  "1": "It decides where the capability's part ends, a boundary no artefact carries."
  "5": "It says what the hand-off offers code and leaves code's process to it, so no artefact this capability ships carries it."
---

**In plain terms:** a running website, or an application's screens, is code, built under the project's process for code, not drawn by this capability. The capability gives that code a *hand-off* of three things, written from the same versions of its libraries. A brand's values come as design tokens in the standard format design tools read, with a file that says how each value changes with the brand's modes, such as dark, high contrast or a phone. Each component comes as a spec written from the component's own file: its parts and how it places them, its options, its sizes and its states, each value a token, a formula over tokens or a size measured from its content, never a raw number. A catalogue piece draws every component in each option, state, size, mode and language, as the reference for the component built in code. Say a site needs a button: the code reads the button's spec for its parts, options, such as small and large, and states, takes its colours and sizes from the tokens by name, and compares what it built with the catalogue's button in each case. Hover and focus are not handed off, since a design shows a page at rest. What code does with the hand-off is left to the process for code.

## Context

The founding record keeps *live views* outside the capability: a view that draws itself while it runs, such as a web application's screens or a game's board, is no projection of a scene. It may read a brand's values, which a code writer writes out as code ([visual-communication:DEC-001-visual-communication-discipline] point 9). A brand already keeps its values as design tokens in the DTCG format, and its modes as one Resolver document ([visual-communication:DEC-004-brands-and-notations] point 1). The names a brand exports are public, and one naming rule turns them into names in code (DEC-004 points 4 and 5). *Written code*, a brand written out by a code writer, is declared with a lock of its own that a person moves, and holds the engine's document of a brand's resolved values ([visual-communication:DEC-005-engine-and-plugins] point 7).

A design for a live view needs more than the brand's values. The capability designs web pages and their parts, such as a header, a form or a button, each with its options and the states it declares ([visual-communication:DEC-022-web-site-and-parts] points 4 to 6; DEC-001 point 6). A developer who builds such a part in code gets the values, but nothing that says which parts a button has, which options it takes, what each part's size and colour are in each, or what the button must look like when it is done. Of the values, the JSON writer already writes every token written code holds, its type and sizes included, under the key of every combination, each value in its DTCG form, but as a document of the capability's own, which a design-token tool does not read (the outputs page, "The JSON code writer"). The CSS writer leaves out a brand's type and writes its sizes only at the default ([visual-communication:DEC-021-size-and-shape] point 8). So the code builds what its developer reads off a picture, and the design and the code drift apart. The Feature this record serves asks for a standard hand-off, so the code builds what was designed and one process governs code ([project-kit#3953](https://github.com/aleskalfas/project-kit/issues/3953)).

The case the brand's format was tested against shows what the hand-off must carry: a platform for online board games, whose look varies by colour scheme, contrast, device and audience (DEC-004, Context). Its values differ by combination and by device, and its controls come in options, such as a small and a large button.

Terms:
- A *code capability* is a capability that builds a project's code under the project's process for code, such as software-engineering.
- A *value mode* is a mode of a value axis, such as dark on the colour scheme (DEC-004 point 2). A *size* is a mode of a size axis a piece can name, such as phone (DEC-021). A component's small, medium or large form is not a size: it is one of the component's *options*, a word from a list the component declares (DEC-001 point 6).
- A *built component* is a component as code builds it, such as a button in a website's code. A *component* alone is the capability's, data in a library (DEC-001 points 4 and 6).
- The *hand-off* is what this record gives code: the tokens, specs and catalogue of one declaration. It is no agent's report on its work, which other records call its handoff or hand-over ([visual-communication:DEC-071-sketch-and-rebuild] point 1; [visual-communication:DEC-088-designer-stages-fonts] point 4), nor what a producer receives while a piece is prepared (the outputs page, "The hand-over").
- Open UI is a community group of the W3C whose research compares the components of public design systems, and proposes names for the parts and states of some of them. Its pages are drafts, with no versions.

## Decision

**The capability's part in a live view ends at a hand-off, written from its libraries at one lock: a brand's values as DTCG design tokens with a Resolver document, each component as a spec written from its file, and a catalogue piece that draws each component as the reference for the built one. The live view and its built components are code, built under the project's process for code, and what that process does with the hand-off is its own.**

### 1. The capability's part ends at a hand-off

- **The live view is code.** A website as it runs in a browser, reflowing, following links and answering its reader, an application's screens and their built components are code. The capability's `site` piece is such a website's drawn design, not the website (DEC-022 point 1). The live view is built under the project's process for code, by a code capability such as software-engineering where one is installed. This extends DEC-001 point 9: a live view stays outside the capability, and reads more of the design than the brand's values.
- **The hand-off** is what the capability gives that code: the brand's tokens (point 2), a spec for each component (point 3) and a catalogue (point 4). The capability writes and draws these, and writes no code of the live view.
- **The look is decided in the libraries.** The hand-off is written from them, as the logical layer is the source of every drawing (DEC-001 point 2). So a look changed in the libraries and handed off again keeps the tokens, the specs and the catalogue one design.
- **One exception: states of a moment of use,** such as hover, focus or pressed. The capability designs none, since a design shows a page at rest (DEC-022 point 6), so none is handed off, and their look is the code's, built from the tokens.

### 2. A brand's values are handed off as DTCG design tokens with a Resolver document

- **In the DTCG format, with its Resolver module,** as the brand's own files are (DEC-004 point 1), so a tool that reads design tokens reads them.
- **What written code holds.** The tokens are the document of resolved values under the hand-off's lock (DEC-005 point 7): every token the brand exports, and every other role of each library of components the lock names, at the brand's value or at its default ([visual-communication:DEC-008-library-role-defaults] point 5; [visual-communication:DEC-044-brand-own-component-tokens] point 1). Its type and its sizes are among them, not its colours alone. A component the hand-off specs is of a library the lock names (point 3), so every token its spec names is among them.
- **The brand's axes as modifiers.** The Resolver document holds each axis of the brand, value axes and size axes alike, as a modifier whose contexts are the brand's modes and whose default is the axis's. So resolving the tokens in any combination, such as dark at high contrast on a phone, gives the document of values' value there, and a tool switches each axis apart, as the brand does.
- **Named by the paths the document of values names them by,** so code names a token as a spec does (point 3), by the naming rule of DEC-004 point 4.
- **Written code.** A code writer writes them from the document of values, as every code writer writes (DEC-005 points 7 and 9), under the hand-off's declaration and its lock, in a form whose version it keeps writing (DEC-005 point 8). So they are the values the capability draws with, and change only when a person moves that lock. The CSS writer and the JSON writer stay as they are.
- **One hand-off for each brand.** A declaration names one brand (DEC-005 point 7), so a project that hands off several brands has a hand-off for each.

### 3. Each component is handed off as a spec written from its file

- **A component spec** is a file of data that a command of the capability writes from the component's file, as written code under the hand-off's declaration and lock, beside its tokens (point 2). It is no plugin's output: a spec has one form, with no medium for a plugin to spell it in. Nobody edits it. The component's file is the source of the spec and of the catalogue alike, and a spec that differs from its file is a fault of its writer.
- **Its form has versions of its own,** apart from the format number of the files a project keeps, as the document of values has ([visual-communication:DEC-003-change-over-time] point 1; DEC-005 point 8). The declaration names the form beside the tokens' form, and the writer keeps writing every form it shipped. So a change of the capability's format rewrites no spec, and a spec moves to a new form only when its declaration does.
- **Which components.** The declaration names the components it hands off, each of a library its lock names, a brand's own components among them (DEC-044 point 1).
- **Its parts:** every part the component draws, in drawing order, each with how its component places it, such as the layout operator, its alignment and its stretch (DEC-005 point 2). The parts it exposes are marked as exposed (DEC-005 point 3).
- **Its options:** each option the component declares, with its words and what each word changes, such as a button's small, medium and large, or its primary and secondary (DEC-001 point 6).
- **Its sizes:** each size at which the component changes, and what changes there (DEC-021 point 3). A component follows the size of the page, not of its slot (DEC-021 point 6), so a size in a spec is the page's. At which window width a size starts is the code's choice, since the design answers no window's width (DEC-021 point 8).
- **Its states:** each state the component declares, and what each changes (DEC-001 point 6).
- **Its values, never raw.** Each value is what the component's file holds, and a component holds no raw value (DEC-001 point 5). A value is a token by its path, a component token among them; or a formula, as the component holds it, over tokens, the size the component gets and its parts' measures (DEC-005 point 1), such as a gap of `space.2 * 1.5`; or a size the component measures from its content, such as a button's width from its label's text and two insets (DEC-005 point 4). So the built component takes every value from the tokens of point 2, and computes the rest as the spec says.
- **The same under each brand.** A spec names tokens, never their values, so it reads the same under every brand that hands off its component.
- **Names are the component's own.** The capability's guidance for writing components advises taking Open UI's name for a part, an option or a state, where Open UI names one of the same component, when the component first declares it. A name, once released, is the component's, and a later draft of Open UI's changes nothing.
- **Its promise is its component's.** Its component's exposed parts, options and their words, and states are what a release already compares as breaking where removed or renamed (DEC-003 points 6 and 7). So for a stable component they change in the spec only in a major release of its library. Its other parts, how they are placed and every value promise what the component's look promises: a minor release may change them, and the code sees the change in the spec's diff when a person moves the hand-off's lock (DEC-005 point 7).

### 4. A catalogue piece draws every component in each case

- **A piece,** drawn by the engine and its renderers like any other (DEC-001 point 3), under the hand-off's brand. So the tokens, the specs and the catalogue are one version of one design, and a project has a catalogue for each hand-off.
- **At the hand-off's lock.** The declaration's lock is the hand-off's. A catalogue is a pinned draft, so only a person moves its lock (DEC-003 point 8), with the declaration's. A catalogue whose lock differs from its declaration's is a finding of the check that fails, since the project corrects it in its own files ([visual-communication:DEC-002-files-and-validation] point 7).
- **What it draws:** each component the hand-off specs, in each word of each option, in each state, at each size, in each value mode and in each language the piece holds. It covers what a component's reference renders cover ([visual-communication:DEC-007-starter-library] point 3), under the project's brand rather than the brand of the tests, with each state and each value mode added.
- **The reference for the built component,** in each of those cases. Judging whether a built component matches, and within what tolerance, is the code's process's (point 5). A browser breaks lines by its own rules, where the engine breaks them by its own (DEC-005 point 4), so no record of this capability can say what a match is in the code's runtime.
- **A comparison may come later.** The catalogue draws each case apart, so a later change can compare the built component against it. This record does not decide that comparison.

### 5. What the hand-off offers code

- **The tokens,** for code to take its values from by their names, each axis switched as the Resolver document gives it.
- **Each spec,** for code to build a component from: its parts and how they are placed, its options, its sizes and its states, each value a token, a formula over tokens or a measure.
- **The catalogue,** as the reference for each built component.
- **What stays the code's.** Whether code is bound to the libraries as where the look is decided (point 1), and to the catalogue as the reference (point 4), is for the code capability's records, or the project's, to decide. So are how a built component is framed, built, tested, reviewed and landed, how a match is judged, and when code takes up a new version of the hand-off. This record decides none of that, and this capability starts no work in the code.
- **With no code capability installed,** the hand-off is the same, and the project builds from it under whatever process it keeps for code. The capability works with no other capability installed (DEC-001 point 10).

## Rationale

**Why the part ends at a hand-off.** A live view draws itself in its own runtime, from its own state, so drawing it would make the capability a runtime of its own (DEC-001, Rationale). Kept as code, it is built, tested and reviewed under the one process the project keeps for code. The capability gives it what the design decides, in forms code reads, and stops there. The `site` piece draws a website's design, and the HTML renderer draws that design for a reviewer ([visual-communication:DEC-020-html-page-drawing] point 5); neither runs in a browser as the website does.

**Why DTCG with a Resolver document.** The brand already keeps its values in DTCG and its modes in a Resolver document (DEC-004 point 1), and design tools and token pipelines read the format, so the hand-off adds no format. The board-game platform varies on several axes at once, a value may differ only in a combination, such as dark at high contrast, and its sizes vary by device. A set of tokens for each mode cannot hold either, and copies values for every combination, the file for each theme and mode DEC-004 turned down. Modifiers that mirror the brand's axes keep the hand-off the brand's own shape. Written from the document of values under the declaration's lock, the tokens hold what written code holds, component tokens at their defaults included, so no spec names a token the hand-off lacks.

**Why a spec written from the component's file, by a command.** A spec a person writes is a second source of the design, which drifts from the component the catalogue is drawn from. Written from the file, under the same lock as the tokens and the catalogue, it says what the component does, and the three stay one version. A command writes it, as a command writes a producer's values (DEC-005 point 7), since there is one form of spec and no language to spell it in apart: a plugin kind would add a seam with nothing behind it. No standard format holds a component's parts, options, sizes and states with values that name tokens, so the form is the capability's own. Its versions are its own, as the document of values' are, since code reads it under a lock a person moves, and a capability upgrade must not rewrite it under that code.

**Why every part, with a promise only on the exposed ones.** Code builds every part a component draws, such as a button's fill box and border, not only those a placing component may read. So the spec carries them all, and their values with them. Its promise stays the component's, which a release already checks. The cost is plain: a minor release may rename, wrap or remove a part the component does not expose, such as a label put inside a new inset group, and code built from the old structure must be rebuilt when a person moves the hand-off's lock. No release flags it; the spec's diff in the change that moves the lock shows it, as the lock and the before-and-after protect a piece from a change of look (DEC-003 point 1).

**Why Open UI's names, as guidance.** Open UI's research names the parts and states of some components that design systems share, so a developer who knows those names reads the spec without a glossary. Its pages are unversioned drafts, and name only some components, so a name is taken when a component first declares it and is the component's from then on. Whether a component is meant for a hand-off is declared nowhere, so the advice belongs in the guidance for writing components, not in a rule a check could hold.

**Why never a raw value.** A raw value in a spec would be a second copy of a brand's value, which a change of the brand would leave behind. A spec that names tokens follows the brand, as a component does (DEC-001 point 5). A formula or a measure stays as the component holds it, since a number computed once holds at one size, in one language, alone.

**Why a catalogue, at the hand-off's lock.** A spec says what a component holds, but not how it must look, and a developer then guesses at what the spec leaves unsaid, such as how a long German label wraps in a narrow button. The engine already draws every option, state, size, mode and language of a piece, so the catalogue costs a piece, and it gives the built component one reference in each case. A draft's lock moves at each render (DEC-003 point 8), so a catalogue left a draft would drift from the tokens and specs; pinned, its lock moved with the declaration's, it keeps the three one version. Kept apart by case, it also leaves room to compare the built component with it later.

**Why the code capability's process is left alone.** The capability's records decide its own work. software-engineering already decides how its code is designed, built, tested and landed ([software-engineering:DEC-006-development-process], [software-engineering:DEC-010-design-before-code]). Deciding here when it builds, how it checks a component, or whether it must follow the catalogue, would bind that capability from outside it, which a capability's records do not do to another (COR-017; COR-053 point 6). Only the code's process knows its runtime, and so what a match is there.

### Alternatives considered

- **The capability writes the components' code,** such as a library of web components. Rejected. It would make the capability a builder of code, under a process of its own beside the project's.
- **Tokens only, in the forms written code has today.** Rejected. The JSON document holds every combination, but in a form of the capability's own that a design-token tool does not read, and the CSS leaves type out. Code would still read parts, options and states off a picture, and the design and the code drift apart.
- **One set of tokens for each value mode.** Rejected, for the reason above: it holds no value that differs only in a combination, nor any size.
- **The brand's own token files read by the code.** Rejected. They hold private tokens, a base's values come from another library, and no lock says which version code reads (DEC-005 point 7).
- **A spec a person writes, with names of its own apart from the component's file.** Rejected. It is a second source of the design, which drifts from the component the catalogue draws, and its names would need a promise and a check of their own.
- **A spec only of the exposed parts.** Rejected. Code builds parts a placing component does not read, and would guess their values.
- **A handed-off component exposes every part it draws.** Rejected. The spec's every name would then be promised, but restructuring a component, such as wrapping its label in an inset group, would become a major release, and every placing component could read every part.
- **A list of handed-off parts apart from `exposes`,** with its own entry in what a release compares. Not taken now. It promises code a structure without making placing components read it, but adds a field and a check, and the guidance for which parts to list, before any component has been handed off. It earns its place once code's need for a stable structure is shown.
- **A spec written by a plugin of a new kind.** Rejected. A spec has one form, so a seam would have nothing to choose between, and a new kind would change what the founding record and the engine's record say a plugin is (DEC-001 point 2; DEC-005 points 8 and 9).
- **A spec in a design tool's format.** Rejected. It ties every project to one tool.
- **A spec as code in one language, such as a component's types.** Rejected. The capability already writes code, as CSS and JSON, so writing code is no bar. But a spec in one language serves only the code written in it, where a file of data serves the code of any.
- **Part and state names of the capability's own alone.** Rejected. Every developer would learn names that Open UI already gives the same parts.
- **The components' reference renders as the catalogue.** Rejected as the catalogue, and taken as the cases it covers (point 4). They are drawn in the capability's own tests under the brand of the tests, so they show neither the project's brand nor the project's own components.
- **The hand-off joined to a code capability through a connection point** (COR-053). Not taken now. A code capability, the side that needs the hand-off, could define a data point, such as the hand-offs present in the project, which this capability contributes to (COR-053 points 2 and 3); or this capability could offer an event when the command that writes a hand-off completes. No code capability asks for either yet, and the hand-off lies where its declaration names, with the record beside it that says when it is stale ([visual-communication:DEC-006-work-outside-the-engine-and-outputs] points 4 and 5), which a code process reads without a connection.
- **The spec alone, with no catalogue.** Rejected, for the reason above.

## Implications

- **Edits to accepted records,** made in place once this record is accepted, citing it. Accepting this record accepts them (COR-066 point 5).
  - **DEC-001 point 9, "Live views".** It comes to add: the live view and its built components are code, and the capability's part ends at a hand-off that code reads (refinement per [visual-communication:DEC-089-hand-off-to-code]).
  - **DEC-001 Rationale, "Why live views stay outside".** Its last sentence, "Such a view needs only the brand's values, and the brand written out as code gives them", comes to read: such a view reads what the design decides from a hand-off written for code, the brand's values, its components' specs and a catalogue (refinement per [visual-communication:DEC-089-hand-off-to-code]).
  - **[visual-communication:DEC-002-files-and-validation] point 1, its bullet on a declaration.** It comes to read: a declaration of written code is a file of its own in the location, beside the pieces. It names where its code goes, a file or a folder of the project's own anywhere in its tree, and the record beside each file of that code lies with it (refinement per [visual-communication:DEC-089-hand-off-to-code]).
  - **DEC-005 point 7, "Under a lock".** Its definition of written code widens to what a declaration of written code writes: a brand's values, written out by a code writer, and the specs of the components the declaration names, written by a command of the capability. The declaration also names the version of the spec's form it follows (refinement per [visual-communication:DEC-089-hand-off-to-code] point 3).
- **Read against this record, and left as they stand:**
  - DEC-001 point 2, since a command, not a plugin, writes a spec, so the three kinds of plugin stay.
  - DEC-001 point 10, since the hand-off needs no other capability installed.
  - DEC-002 point 5, since the specs and tokens are written by a command, apart from what people write.
  - DEC-002 point 7, since the catalogue's finding on its lock fails under its policy.
  - DEC-003 points 1 and 2, since the spec's form has versions apart from the format number, so no migration rewrites a spec.
  - DEC-003 points 6 and 7, since a spec's promised names are its component's exposed parts, options and states, which a release already compares.
  - DEC-003 point 8, since a catalogue is a pinned draft, whose lock a person moves.
  - DEC-004 points 1, 2, 4 and 5, since the tokens keep the brand's format, axes, naming rule and public names.
  - DEC-005 point 1, since a spec gives a formula as its component holds it.
  - DEC-005 point 2, since a spec gives each part's placing in the layout operators' terms.
  - DEC-005 point 3, since a spec marks the exposed parts, and the rest stay private to a placing component.
  - DEC-005 point 4, since the engine still breaks lines by its own rules, and the catalogue shows them.
  - DEC-005 points 8 and 9, since the tokens are written by a code writer in a form with its own version, the spec's form has its own version too, and the seam and the three kinds of plugin stay as they are.
  - DEC-005 point 12, since every writer of the hand-off is the capability's.
  - DEC-005 point 13, since the catalogue is a piece the check reads as any other.
  - DEC-006 point 4, since the hand-off lies where its declaration names, with its record beside it.
  - DEC-007 point 3, since the catalogue covers what reference renders cover, and they stay the capability's tests.
  - DEC-020 point 5, since the HTML renderer draws the `site` piece for a reviewer, not the website as it runs.
  - DEC-021 points 3, 6 and 8, since a spec's sizes are the page's, read as a component reads them, the code chooses the window width each starts at, and the CSS writer stays as it is.
  - DEC-022 point 1, since the `site` piece stays a drawn design, and the running website is code.
  - DEC-022 point 6, since no state of a moment of use is designed, and so none is handed off.
  - [visual-communication:DEC-035-component-tokens] point 3, since a spec is neither a component nor a piece, and names tokens as written code reads them.
  - DEC-044 point 1, since a brand's own components' tokens are in the document of values, and so handed off.
- **The builds that carry out points 2 to 4** follow this record's acceptance, under the Feature it serves ([project-kit#3953](https://github.com/aleskalfas/project-kit/issues/3953)): the code writer of the DTCG tokens and their Resolver document; the spec's first form, its schema and the command that writes it; the declaration's shape for a hand-off's files; the catalogue piece and the check's finding on its lock; and the guidance to take Open UI's names, in the capability's guidance for writing components. The capability's pages change with each: the outputs page's "Written code", the files page and the components page, and the README.
- **Left open,** each decided by a record before a build rests on it:
  - **A value that differs only in a combination,** and how the Resolver document gives it: by a source for each such combination, or by tokens the hand-off adds for an alias to reach. So is whether an alias between exported tokens is kept, which the document of values does not hold today. Either way, resolving gives the document's value (point 2).
  - **The spec's form:** its fields, how a formula, a measure and a part's placing are spelled, and where a spec lies.
  - **What makes a spec stale.** A command writes it, so its record compares no plugin's version (DEC-006 point 5).
  - **Specs shared between brands.** With a platform's brand and a brand for each game built on it, each game's hand-off writes the same component's spec under its own lock, which may name another version of the library. Whether specs are keyed to the library's version instead, or every declaration of one chain must lock the same versions.
  - **Files that cross the boundary,** such as font files, the picture files a role names and icon outlines, which DTCG has no type for.
  - **The catalogue's form:** its top and layouts; who writes its content and its sample text in each language, since a file a command writes lies apart from content (DEC-002 point 5); and whether it crosses options, each word alone or every combination.
  - **The catalogue's cost.** It draws each component in each option word, state, size and language, the value modes of each sharing a scene (DEC-004 point 2). Whether that fits the check's bound (DEC-005 point 13), or needs a narrower draw, is found with its build.
  - **States of a moment of use,** such as hover, focus or pressed (point 1). Every website used from a keyboard needs focus, so revisit with the first hand-off to a website; designing them would change DEC-022 point 6.
  - **A comparison of the built component against the catalogue** (point 4).
  - **A connection between the hand-off and a code capability's process:** a data point the code capability defines, such as the hand-offs present in the project, which this capability contributes to, or an event offered when a hand-off is written (COR-053 points 2 and 3). Decided with a code capability that asks for one.
