---
id: DEC-057
title: A brand's own axes carry the prefix `own-`, so every new shared axis is an addition
status: proposed
date: 2026-11-15
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a brand may add axes of its own, such as a season, beside the shared axes the foundations declare, such as the colour scheme. If the foundations later added a shared axis by a name a brand already uses, that brand would fail, so every new shared axis would need a major release of the foundations. So the name of a brand's own axis starts with `own-`, as `own-season` does, and no shared axis's name does. The two never meet, and a new shared axis is always an addition. A brand made under a release candidate, a trial version published before a final release, with an axis named `season` fails validation, which says to rename it `own-season`. The capability promises to keep accepting only what a final release accepted.

## Context

A brand that builds on no other may hold axes of its own ([visual-communication:DEC-004-brands-and-notations] point 2). The capability's release candidates let a brand hold them before any final release did. Once a brand can hold such an axis, a new shared axis of the foundations counts as a break, since its name may meet that axis (DEC-004 point 5). It would need a major of the foundations, which every library built on them, and every lock, would follow ([visual-communication:DEC-003-change-over-time] point 6).

One new shared axis is foreseen: a brand's font profiles are the modes of one (DEC-004 point 2).

A library's own roles are kept apart from the shared ones by a group named after the library (DEC-004 point 7). An axis's name has no group to lie under: it is part of one segment of a key, beside its mode (DEC-004 point 4).

## Decision

**The name of a brand's own axis starts with the prefix `own-`, and no shared axis's name does. So no brand's own axis can meet a shared axis by name, and every new shared axis of the foundations is an addition. The first final release of the capability that lets a brand hold axes of its own requires the prefix. The capability's promise to files written before counts what a final release accepted, never what only a release candidate did.**

### 1. A brand's own axis carries the prefix

- **The prefix.** A name takes the prefix where its first word is `own` and one word or more follow it, a name's words being those its hyphens join. The name of each axis a brand adds of its own takes it. An axis the brand only varies, a shared one or its base's own, keeps the name it has (DEC-004 points 1 and 6).
- **Refused without it.** An axis of a brand's own whose name does not take the prefix fails validation, one named `own` alone included, at the severity DEC-004 point 11 gives its findings. The message names the axis and says to rename it with the prefix. Where the name is a shared axis's, it also gives the other remedy: leave out the kind, to vary the shared axis.
- **Part of the name.** Whatever names the axis carries the prefix: a piece's modes, a key such as `own-season.winter`, and written code, such as the CSS attribute `data-own-season`. No code writer's spelling changes ([visual-communication:DEC-005-engine-and-plugins] point 8).

### 2. No shared axis carries the prefix

- **Kept out of the foundations.** An axis the foundations declare whose name takes the prefix, or is `own` alone, fails validation, at the same severity.
- **Kept out of the engine's marked names.** No marked name, one a component reads after `:`, such as `:width`, starts with the word `own` ([visual-communication:DEC-021-size-and-shape] point 3). So a marked name the engine comes to hold meets no brand's own axis.

### 3. Every new shared axis is an addition

The release's comparison reads a new shared axis of the foundations, with its default, as an addition. Once declared, it is compared as every axis is (DEC-004 point 5). This overturns DEC-004 in part, which counts a new shared axis as breaking once a brand can hold an axis of its own.

### 4. The promise to files written before counts what a final release accepted

- **What it counts.** The format refuses no value accepted before, and every file written before still meets it (DEC-003 point 3). That covers a value or a file only where a final release of the capability accepted it.
- **What only a release candidate accepted** may still change, or be refused, until a final release carries it. Such a change does not raise the format number (DEC-003 point 1).
- **A library's released version** stays as it was released all the same (DEC-003 point 6).

### 5. A brand made under a release candidate is renamed by hand

- **What the project renames:** the axis in the brand's Resolver document, in each brand built on it that varies the axis, in each piece that names its modes, and in code that reads it. Exports and written code that carry the old key are made again.
- **A version of the brand released under a candidate** comes over, when the project leaves the candidate, as one not yet released, with its axis renamed. A piece locked to it comes over as a draft, or as a copy where it is final (DEC-003 points 6 and 8).
- **No migration is owed** where this is built before a final release lets a brand hold axes of its own. A migration runs while a project moves between releases, and a project on a candidate moves to no other ([the upgrade flow, "A release candidate, only on request"](../../../lifecycle/upgrade-flow.md#a-release-candidate-only-on-request)). Where such a final release comes first, a migration is owed (COR-010), and this record is reconsidered.

## Rationale

**Why a prefix on a brand's own axes.** It settles the clash for every shared axis to come. It follows the rule for roles: the shared names stay bare, and what a library adds of its own is set apart in its name. The cost falls only on the brands that hold such axes, and on those built on them: four characters in each key and each name in code. The prefix prevents a clash of names, not of meaning: the foundations may still add a `season` beside a brand's `own-season`.

**Why `own-`.** It is the capability's own word for what a library adds apart from the shared ones, in the shape every name takes, so every code writer spells it. One fixed word is enough, since only a brand with no base adds an axis (DEC-004 point 6). Were a brand built on another ever to add one, the two could meet, and a further naming rule would be needed. Its one cost: in a brand built on another, it names an axis of the base's, so it reads as "not shared", not as "this brand's".

**Why from the first final release.** A brand's axes are public names, and a released brand never changes. A prefix required later would leave released brands without it, and could bind only from a new major of the foundations, the move it is meant to spare.

**Why a general rule for candidates, and not one exception.** A candidate is published so that a change can be tested before it ships. Were what it accepts promised for good, a fault the test finds in it could not be mended, and an exception for these axes alone would leave the next fault to another exception. The promise still covers every file that a final release accepted. The cost falls on those who try a candidate, which a project moves onto only when someone asks.

### Alternatives considered

- **Only the name of the font profiles' axis reserved, or a major of the foundations for each new shared axis.** Rejected. Every library and lock would still move for each later one.
- **The prefix on each new shared axis instead.** Rejected. Every brand, component and reader meets a shared axis, so all would carry the longer name, and it reverses how roles are kept apart.
- **A new shared axis that breaks only where a brand holds its name.** Rejected. The comparison reads two versions of the foundations, and cannot see the brands their owners release.
- **The brand's own name as the prefix,** as in `platform-season`. Rejected. A shared `colour-vision` would still meet the axis `vision` of a brand named `colour`, and the foundations cannot know every library's name.
- **Another fixed word.** Rejected. `brand-` already names a kind of library and a piece's field, and `local-` a piece's own component.

## Implications

- **Edits to accepted records,** made once this record is accepted. Accepting this record accepts them (COR-066 point 5). Each but DEC-004's top line carries the pointer `(refinement per [visual-communication:DEC-057-own-axis-prefix])`.
  - **DEC-003 point 1, "The format number",** after "It rises only on a change that older files cannot follow.", comes to add: "A file counts as older only where a final release of the capability accepted it."
  - **DEC-003 point 3, "So it waits",** after "and no value accepted before is refused.", comes to add: "Only what a final release accepted counts as written or accepted before. What only a release candidate accepted may change until a final release carries it."
  - **DEC-004's top line** comes to read as below. The passages it names stay as they stood.
    > **Partially superseded by [visual-communication:DEC-057-own-axis-prefix].** Overturned: in point 5's "Breaking changes", "once a brand can hold an axis of its own, a new shared axis, whose name may meet that axis"; in its "Not breaking", the condition "while no brand can hold an axis of its own"; and the last two sentences of the Rationale "Why a key leaves defaults out, names each axis, and sorts by name", which have such an axis wait for a major release. A brand's own axis takes the prefix `own-`, which no shared axis's name takes, so a new shared axis with its default is an addition. The rest stands.
  - **DEC-004 point 2, "The foundations name the shared axes"** comes to say that the name of each axis a brand adds takes the prefix `own-`, and no shared axis's does.
  - **DEC-004 point 11, "Fails validation"** comes to add an axis of a brand's own whose name does not take the prefix, and an axis of the foundations whose name does or is `own` alone.
  - **DEC-021 point 3, "A marked name"** comes to add that no marked name the engine holds starts with the word `own`.
  - **DEC-021 point 9, "A new shared axis is an addition while no brand can hold an axis of its own"** comes to say that a new shared axis is an addition, since each axis of a brand's own takes the prefix and no shared axis does.
  - **DEC-021's Rationale, "Why the axis does not hold the first release":** its sentence "The clash the record of brands guards against needs a brand's own axis, which format 1 refuses." comes to read "No brand's own axis can meet the name `device`, since each takes the prefix `own-`, which no shared axis's name takes."
  - **DEC-021's Implications, "Left open", "A brand's own axes"** comes to leave open only a mode a brand adds to a shared size axis, since it could meet a later shared mode.
- **Left as they stand:**
  - DEC-021's Context, and its Implications on DEC-004 point 5 and its Rationale, which tell what held when it was written.
  - [visual-communication:DEC-013-shipped-library-releases] point 6 and [visual-communication:DEC-055-smallest-text-size], which rest on DEC-003 point 3 and follow it as edited.
  - [visual-communication:DEC-091-written-token-files] point 1, since the token files and the modifiers written for an axis take its name as it is.
- **[project-kit#3274](https://github.com/aleskalfas/project-kit/issues/3274) builds points 1 to 3,** and lands before the first final release that lets a brand hold axes of its own.
  - **The check** refuses an axis of a brand's own without the prefix, and an axis of the foundations whose name takes it or is `own` alone.
  - **The release's comparison** reads every new shared axis as an addition.
- **Left open:** a mode a brand adds to a shared size axis could meet a later shared mode. The change that allows such a mode decides whether it takes a prefix too.
