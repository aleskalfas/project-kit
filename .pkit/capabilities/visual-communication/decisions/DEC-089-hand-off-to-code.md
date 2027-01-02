---
id: DEC-089
title: A design reaches code as design tokens and a catalogue
status: accepted
date: 2026-12-11
author: Aleš Kalfas <kalfas.ales@gmail.com>
nothing-to-carry-out:
  "1": "It says how the work is split between the design and the code, a boundary no artefact carries."
---

**In plain terms:** a website or an application's screens, as they run, are code, and so are the components built for them. The capability designs them and hands the design over; code builds what was designed. Two things go across. A brand's values go out as design tokens in the standard DTCG format, so code uses the same colours, type, spacing and sizes in every mode the brand has, such as dark or phone. A catalogue piece draws each component in each of its states, options, sizes, modes and languages, save the two exceptions point 3 names, as the picture code builds to. Say a game platform needs a button: code takes its colours and sizes from the tokens by name, and builds it to look as the catalogue draws it, small and large, enabled and disabled, light and dark, in English and in German. Specs of each component, checking a built component against the catalogue, and hover and focus wait until the first component is handed to code.

## Context

The founding record keeps live views outside the capability, and lets one read a brand's values, which a code writer writes out as code ([visual-communication:DEC-001-visual-communication-discipline] point 9). A brand keeps its values as DTCG design tokens ([visual-communication:DEC-004-brands-and-notations] point 1). The code writers write them out as CSS, which gives sizes only at the default ([visual-communication:DEC-021-size-and-shape] point 8), or as a JSON document of the capability's own form ([visual-communication:DEC-005-engine-and-plugins] point 7), which a design-token tool does not read. And a developer who builds a button gets values, but no picture of how the button must look in each of its options and states. So code builds what its developer reads off a picture of a page, and the design and the code drift apart.

The first project to meet this is a platform for online board games, to be designed with this capability and built as code, whose look varies by colour scheme, contrast and device (DEC-004, Context). The Feature this record serves asks that code build what was designed ([project-kit#3953](https://github.com/aleskalfas/project-kit/issues/3953)).

Terms:
- A *live view* is a view that draws itself while it runs (DEC-001 point 9), such as a website as it runs in a browser, or an application's screens.
- A *code capability* is a capability that builds a project's code, such as software-engineering.
- A *built component* is a component as code builds it, such as a button in a website's code. A *component* alone is the capability's, data in a library (DEC-001 points 4 and 6).
- A *value mode* is a mode of a value axis, such as dark (DEC-004 point 2), and a *size* is a mode of a size axis, such as phone (DEC-021). A component's small or large form is one of its *options* (DEC-001 point 6).
- The *hand-off* is what a design gives code: its tokens and its catalogue. It is no agent's report on its work, which other records call a handoff or a hand-over ([visual-communication:DEC-071-sketch-and-rebuild] point 1; [visual-communication:DEC-083-variants-and-rounds], Context; [visual-communication:DEC-088-designer-stages-fonts] point 4).

## Decision

**The capability designs a live view and hands the design off; code builds what was designed. A brand's values go to code as DTCG design tokens in every mode the brand has, and a catalogue piece draws each component in each case point 3 names, as the picture code builds to.**

### 1. The capability designs, code builds

- **The live view is code,** and so are its built components. The project's code capability, such as software-engineering, builds them from the visual design.
- **The capability designs them,** in its pieces and libraries as for any other piece, and hands the design off to code (points 2 and 3). It writes none of the live view's own code, only the brand's values written out as code (point 2).

### 2. A brand's values go to code as DTCG design tokens

- **In the DTCG format,** the format the brand's own files take (DEC-004 point 1), so code reads the colours, type, spacing and sizes the pieces are drawn with, by the names the brand exports (DEC-004 point 5). A colour's gradient is approximated by its plain colour, and reported (refinement per [visual-communication:DEC-095-brand-gradients] point 7). A box's shadow is left out, and reported (refinement per [visual-communication:DEC-098-box-shadow] point 5). Glass is approximated by its plain colour, and reported (refinement per [visual-communication:DEC-100-glass-role] point 3).
- **In every mode the brand has,** value modes and sizes alike, and in each combination of them, such as dark at high contrast on a phone.
- **As written code.** A code writer writes them, under a declaration whose lock a person moves (DEC-005 point 7), so the values code reads change only when that person moves it. The CSS and JSON writers stay as they are.
- **How the files lie:** a DTCG Resolver document with the brand's sets and one modifier for each axis, and, in a folder beside it, a token file for each set and for each mode that changes a value, aliases kept (refinement per [visual-communication:DEC-091-written-token-files]).

### 3. A catalogue piece draws each component, as the picture code builds to

- **A piece,** drawn by the engine like any other, under the brand the tokens come from, so the tokens and the catalogue show one design.
- **What it draws:** each component of the design that code builds a built component from, in each of its states, options, sizes, value modes and languages, save two: a tie, shown within a component that holds it, and an option that names something in the piece, drawn as the content gives it (refinement per [visual-communication:DEC-092-catalogue-of-cases]).
- **The picture code builds to,** in each of those cases.
- **Its form:** a catalogue, whose content lists the components and whose settings choose the cases it draws; [visual-communication:DEC-092-catalogue-of-cases] point 4 says when it draws all this point names. Its look is drawn with the person (refinement per [visual-communication:DEC-092-catalogue-of-cases]).

## Rationale

**Why code builds the live view.** A live view draws itself in its own runtime, from its own state, so drawing it would make the capability a runtime of its own (DEC-001, Rationale). As code, it is built, tested and reviewed as the project builds the rest of its code.

**Why DTCG tokens, in every mode.** The brand already keeps its values in DTCG, and design-token tools and code pipelines read the format, so code gets the brand's own values in no new format. The board-game platform varies on several axes at once, and a value missing from one mode or combination is a value code guesses.

**Why a catalogue.** Tokens give values, but not how a component must look, so a developer guesses the rest, such as how a long German label wraps in a small button. The engine draws a piece's sizes, modes and languages, and computes each component's cases from what it declares ([visual-communication:DEC-092-catalogue-of-cases] point 5), so the catalogue costs a piece and one tool, and gives each built component one picture in each case.

**Why the rest waits.** No component has been handed to code yet. A spec's form, its versions and what it promises, and how a built component is compared, are each shaped by what code turns out to need. Decided now, each would be a guess.

### Alternatives considered

- **The capability writes the live code itself,** such as a library of web components. Not now: it would make the capability a builder of code beside the way the project builds its own.
- **Tokens only, no catalogue.** Not now: code would still read how a component looks off a picture of a page, and the design and the code would drift apart.
- **Full component specs now,** written from each component's file, with forms, versions and promises. Not now: with no component handed to code, their shape would be guessed. They are the first item left open.

## Implications

- **Edits to accepted records,** made in place once this record is accepted, each citing it:
  - **DEC-001 point 9, its bullet "Live views".** Its last sentence comes to read: "It may read a brand's values, which a code writer writes out as code (point 2), so it shares the brand with the pieces; where the capability designs it, the code that builds it and its components builds them to the pictures the capability draws of them (refinement per [visual-communication:DEC-089-hand-off-to-code])."
  - **DEC-001 Rationale, "Why live views stay outside".** Its last sentence comes to read: "Such a view needs only what the design decides, the brand's values, which the brand written out as code gives, and, where the capability designs it, the pictures of its components that a catalogue piece draws, to which its code builds them (refinement per [visual-communication:DEC-089-hand-off-to-code])."
- **Left as they stand:** DEC-005 point 7, since tokens a code writer writes are a brand written out by a code writer, which is what written code is; and [visual-communication:DEC-022-web-site-and-parts] point 6, since hover, focus and pressed stay undesigned (below).
- **The builds that carry out points 2 and 3** follow this record's acceptance, under the Feature it serves: a code writer of DTCG tokens, and the catalogue piece. The capability's pages on written code and its README change with them.
- **Left open, until the first component is handed to code:**
  - A spec of each component, written from its file: its form and its versions.
  - Comparing a built component with the catalogue.
  - Specs shared between brands, such as a platform's and each game's built on it.
  - Files that cross over, such as fonts, pictures and icons, which DTCG has no type for.
  - Hover, focus and pressed, which a design at rest does not show (DEC-022 point 6).
