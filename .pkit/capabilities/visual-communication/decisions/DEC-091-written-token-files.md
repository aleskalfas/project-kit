---
id: DEC-091
title: Written design tokens keep the brand's layers, a file for each set and mode under one Resolver document
status: accepted
date: 2026-12-12
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the DTCG code writer writes a brand as its own files lie: a Resolver document, the standard's index of modes, and a token file for each set and each mode that changes a value, aliases kept. A board-game brand with two sets, a colour scheme (light, dark), a contrast (standard, high) and a device (desktop, tablet, phone) gets seven token files for twelve combinations. Say `ink`, the colour role text is drawn in, aliases a private palette colour that the dark file changes: merged in the index's order, `ink` at dark comes out the dark colour, as the engine resolved it. The engine checks every combination so before the writer runs, and refuses, naming the token and the combination, where one comes out otherwise.

## Context

The hand-off to code sends a brand's values to code as DTCG design tokens, in every combination, and leaves open how the files lie ([visual-communication:DEC-089-hand-off-to-code] point 2), for the code writer the Feature builds ([project-kit#3953](https://github.com/aleskalfas/project-kit/issues/3953)). Writing a brand's own layers meets two accepted rules: a code writer reads only the document of resolved values, which holds no sets, modes or aliases ([visual-communication:DEC-005-engine-and-plugins] point 7), and a brand's private tokens, such as the palette its layers alias, are never exported ([visual-communication:DEC-004-brands-and-notations] point 5). This record relaxes both, keeping the promise they guard: code reads exactly the values a picture was made from.

A brand keeps its tokens as DTCG token files and its modes as one Resolver document, whose module merges the picked sources in order before aliases resolve (DEC-004 point 1; [resolver](https://www.designtokens.org/tr/2025.10/resolver/)).

## Decision

**The DTCG writer writes the brand's layers, its sets and its modes' contexts, as the engine hands them: a Resolver document, and a token file for each set and each mode that changes a value, aliases kept, the private tokens they alias marked. The engine hands them only once it has checked that, merged, they resolve to exactly the brand's values in every combination.**

### 1. A Resolver document, and a file for each set and mode beside it

- **The declaration's `out` names the Resolver document,** such as `design/brand.resolver.json`, and the writer refuses one that does not end in `.resolver.json`.
- **Its sets:** `defaults`, holding the defaults of the roles and component tokens it writes, and each brand's sets, named `<brand>.<set>`, a set's name taking the shape of DEC-004 point 4. No such name holds a `.`, so no brand's set takes the name `defaults`, and no two brands' sets meet.
- **One modifier for each axis,** value and size axes alike, with the brand's default and a context for each mode (DEC-004 point 2). A mode that changes nothing has an empty context.
- **Its order:** `defaults` first, then the brand's own order of its sets and modifiers, or point 3's for a brand built on another.
- **The token files lie in a folder beside it,** named as `out` without `.resolver.json`, such as `design/brand/`: `defaults.tokens.json`, `<brand>/<set>.tokens.json` for each set, and `<axis>.<mode>.tokens.json` for each mode that changes a value.

### 2. What the files hold

- **Every token the document of values holds** (DEC-005 point 7), at the brand's value or at its default, a default kept as its alias or, for a drawing's colour, as its value (refinement per [visual-communication:DEC-097-svg-drawings] point 2).
- **The private tokens they alias,** directly or through each other, each carrying the *private mark*, `"$extensions": {"pkit.visual-communication": {"private": true}}`, under the group DEC-004 point 7 reserves, as `private.<brand>.<path>`, `<path>` being its path in its brand's files.
- **Paths:** a private token's path, and every alias to it, is rewritten to that group. An exported token, and every alias to it, keeps its path.
- **Each token keeps its `$type`, `$value`, alias, `$description` and `$deprecated`.** A value is in its canonical DTCG form. No other extension goes out.

### 3. The engine checks that the layers resolve to exactly the document of values

- **The rule.** For each combination the document of values holds, the engine merges the layers by the Resolver, resolves their aliases, and checks that every token the document holds comes out exactly at its value there. Where one does not, the engine refuses the declaration as a loss known before the writer runs (DEC-005 point 9), naming the token and the combination, and nothing is written. So DEC-005 point 7's promise, that code reads exactly the values a picture was made from, holds each time written code is made.
- **A brand built on another is written whole, as one brand.** Code reads one brand's files, never its bases' (DEC-004 point 6). The *root* is the brand of the chain built on no other. The order is `defaults`, then the root's resolution order as the engine reads it, with each later brand's sets after the root's last set and a modifier for an axis only a later brand varies after the modifiers before it, both in chain order. Each mode's file holds what every brand gives in that mode, a later brand's value winning.
- **For example,** a base gives `accent` in high contrast, and the brand built on it only in dark. At dark and high contrast the chain has the brand win, but the contrast file, merged later, gives the base's, so the engine refuses until the brand gives `accent` in high contrast too.

### 4. The engine hands the writer the brand's layers, flattened and checked

- **Through the seam** ([visual-communication:DEC-005-engine-and-plugins] point 8), under the same lock, beside the document of values, and only to a code writer that declares it reads them (DEC-005 point 9). The engine computes them with the chain flattened as point 3 has it, in a form whose schema joins the seam's (DEC-005 Implications).
- **The writer writes only what it is handed,** and checks no equivalence of its own.
- **The seam's version does not rise** (DEC-005 point 8): the layers go only to a writer whose declaration asks for them, so no plugin that exists reads anything differently.

### 5. A value the writer has no form for is left out, and reported (refinement per [visual-communication:DEC-098-box-shadow] point 5)

- **A picture role,** such as the logo, is left out, reported as a loss known before the writer runs.
- **A font family** gives its names. Leaving its files out is reported the same way.
- **A colour's gradient** is left out, reported as approximated by its plain colour (refinement per [visual-communication:DEC-095-brand-gradients] point 7).
- **A box's shadow** is left out for now, though DTCG has a type for it (refinement per [visual-communication:DEC-098-box-shadow] point 5).
- **The blur and the tint of glass** are left out, reported as approximated by the plain colour (refinement per [visual-communication:DEC-100-glass-role] point 3).

### 6. The files the writer owns

- **The folder lies only where `out` may lie,** and holds the writer's files alone.
- **One record beside the code,** `<out>.record.yaml`, names the Resolver document and each token file, with its hash.
- **A file the brand no longer gives** the writer removes only where the record names it and its hash matches.
- **The writer refuses, naming the path,** where the folder holds any file the record does not name, where any file the record names was edited since it was written, or where the record is missing and the folder holds any file.
- **The check fails validation on a file in the folder that the record does not name,** as it fails a file of written code with no record ([visual-communication:DEC-006-work-outside-the-engine-and-outputs] point 8).

### 7. The writer and its form

- **A declaration names it as `writer: dtcg`,** and this layout is its form 1. It refuses a `prefix`, saying why, since a token keeps the path the brand exports.

## Rationale

**Why the brand's layers.** Files grow as the sum of the modes, not their product: seven for the board-game brand, against twelve combinations. Each is named by a set or a mode a person recognises. A modifier for each axis is the standard's own pattern, and the way design tools such as Figma model modes. Aliases keep each file readable and exact where two modes meet.

**What it costs, on purpose.** Private tokens go out, marked, under a group no library takes. The brand promises only what it exports (DEC-004 point 5), so code reading one risks its rename when a person moves the lock.

**Why the engine hands and checks the layers.** The chain's merge and the roles' defaults are the engine's (DEC-004 point 6), so only the engine can flatten the chain, and only it holds the document of values the layers must match.

**Why the equivalence is the rule.** The engine merges a base's whole result, then the brand's own sources in the brand's own order, while one Resolver document has one order. The two part wherever a brand's order is not its root's, or a brand varies an axis its root does not. A list of cases would miss the next one; checking the result holds whatever the brand's files are.

**Why a refusal, not a carried token.** A token of the writer's making would send code a name no brand gives, while the refusal sends the person to the brand's own file, where the fix makes brand and code agree.

### Alternatives considered

- **A complete file for each combination, named by its key.** Rejected: its file count grows as the product of the modes, and its names do not read.
- **One Resolver document with every token inline.** Rejected: a tool that reads only token files, and no Resolver document yet, could not read it ([style-dictionary#1590](https://github.com/style-dictionary/style-dictionary/issues/1590)).

## Implications

- **Edits to accepted records,** made in place once this record is accepted, each ending "(refinement per [visual-communication:DEC-091-written-token-files])":
  - **DEC-089 point 2, its bullet "How the files lie is open".** It comes to read: "**How the files lie:** a DTCG Resolver document with the brand's sets and one modifier for each axis, and, in a folder beside it, a token file for each set and for each mode that changes a value, aliases kept."
  - **DEC-004 point 4, its list of names that take the shape:** "axes, modes, and the names" comes to read "axes, modes, a brand's sets, and the names"
  - **DEC-004 point 5, its last sentence.** It comes to read: "A brand's other tokens, such as a palette its roles alias, stay private: never open, and never exported, save that a code writer that writes a brand's layers carries out those its exported tokens alias, marked private, under the group point 7 reserves. The brand promises only what it exports, and code that reads a private token takes the risk of its change."
  - **DEC-004 point 7,** a bullet after "A component token": "**Private tokens written out** lie under one group, `private`, then their brand's name and their path in it (point 5). No library, and no top group of the shared roles, takes the name `private`."
  - **DEC-004 point 11, its finding "a name that does not take the shape of point 4, or a library named after a top group of the shared roles".** It comes to read: "a name that does not take the shape of point 4, a library named after a top group of the shared roles, or a library or a top group of the shared roles named `private` (point 7)".
  - **DEC-004's alternative "Every token exported",** a last sentence: "A private token a code writer carries out, marked (point 5), makes none."
  - **DEC-005's plain terms,** a sentence after the one ending "comes with the scene instead (refinement per [visual-communication:DEC-032-ordered-colour-steps] point 5).": "A code writer that writes a brand's layers reads them instead, and they resolve to exactly that document."
  - **DEC-005's Decision,** "It also resolves a brand's values into one document." comes to read "It also resolves a brand's values into one document, and hands a code writer that asks for them the brand's layers, checked to resolve to exactly that document."
  - **DEC-005 point 7, the last sentence of "Who reads it".** It comes to read: "The code writer for JSON writes it out unchanged, and every other code writer writes it in its own language, save one that writes a brand's layers, which the engine hands it through the seam (point 8)."
  - **DEC-005 point 7, its bullet "No plugin reads another plugin's output".** It comes to read: "**No plugin reads another plugin's output.** Producers, helpers and code writers all read this document, or, for a code writer that writes a brand's layers, the layers the engine hands it, which the engine checks, each time written code is made, resolve to exactly this document. So a game's runtime reading written code reads, under the same lock, exactly the values a picture was made from."
  - **DEC-005 point 8, its bullet "The seam".** Its first sentence comes to read: "**The seam** is what the engine hands its plugins and takes back: the scene, a brand's layers for a code writer that declares it reads them (point 9), each plugin's declaration and the loss report."
  - **DEC-005 point 9, its sub-bullet on a code writer.** It comes to read: "A *code writer* writes a brand as code in one language, from the document of values or from the brand's layers the engine hands it (point 7), under the naming rule of the record of brands and notations ([visual-communication:DEC-004-brands-and-notations] point 4)."
  - **DEC-005 point 9, its bullet "Each declares what it supports":** "A code writer declares the kinds of value its language has a form for." gains ", and whether it reads a brand's layers (point 7)" before its full stop.
  - **DEC-005's Rationale,** "One document gives renderers, pictures and code the same values." gains ", and a brand's layers, checked to resolve to exactly it, keep code that reads them on those values" before its full stop.
  - **DEC-002 point 1, its bullet on a declaration of written code,** a sentence after its second: "A writer may also write a folder beside that file, named from that file's name, holding only the files the writer wrote." Its next sentence comes to read: "The check finds them all through the declaration."
  - **DEC-006 point 5, its first sentence.** It comes to read: "Each output of point 1, and each file of written code, carries a record beside it, save the files a code writer writes into a folder beside its file, which that file's record names with their hashes as written." Under "What it compares", a bullet after the one on values: "the brand's layers a code writer read, aliases included ([visual-communication:DEC-005-engine-and-plugins] point 7)", since layers that change while their values hold change the files written.
  - **DEC-006 point 8, under "They fail validation",** an item after the first: "a file in a code writer's folder beside its file of written code that the folder's record does not name".
- **Left as it stands:** DEC-035 point 3, as written code still reads the document of values; DEC-006 point 4, which defers to DEC-002 point 1.
- **The checks page and the outputs page** gain the writer, its checks and its files' fixed text form; the README lists it.
- **The build** follows acceptance, under the Feature, with a `minor` changeset for the new writer and an entry among the seam's schemas for the layers' form.
- **Left open:** files that cross over, such as a logo's picture or a font's files, as the hand-off left them.
