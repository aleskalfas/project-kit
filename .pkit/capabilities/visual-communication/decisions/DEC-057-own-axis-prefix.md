---
id: DEC-057
title: A brand's own axes carry the prefix `own-`, so every new shared axis is an addition
status: proposed
date: 2026-11-15
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a brand may add axes of its own, such as a season, beside the shared axes the foundations declare, such as the colour scheme. If the foundations later added a shared axis by a name a brand already uses, that brand would fail, so every new shared axis would need a major release of the foundations. So the name of a brand's own axis starts with `own-`, as `own-season` does, and no shared axis's name does. The two never meet, and a new shared axis is always an addition. When this was decided, only release candidates, the trial versions published before a final release, let a brand hold axes of its own. A brand made under one, with an axis named `season`, fails validation, which says to rename it `own-season`.

## Context

A brand that builds on no other may hold axes of its own ([visual-communication:DEC-004-brands-and-notations] point 2). When this was decided, the capability's release candidates carried this, and no final release did. Once a brand can hold such an axis, a new shared axis of the foundations counts as a break, since its name may meet an axis a brand holds of its own (DEC-004 point 5). It would need a major of the foundations, and every brand and component library built on them, and every lock, would follow into majors of their own ([visual-communication:DEC-003-change-over-time] point 6).

The first new shared axis is already foreseen: a brand's font profiles are the modes of one (DEC-004 point 2), whose details [project-kit#3275](https://github.com/aleskalfas/project-kit/issues/3275) is to settle.

A library's own roles are kept apart from the shared ones by a group named after the library (DEC-004 point 7). An axis's name has no group to lie under: it is one segment of a key, beside its mode (DEC-004 points 3 and 4).

## Decision

**The name of a brand's own axis starts with the prefix `own-`, and no shared axis's name does. So no brand's own axis can meet a shared axis by name, and every new shared axis of the foundations is an addition. The first final release of the capability that lets a brand hold axes of its own requires the prefix.**

### 1. A brand's own axis carries the prefix

- **The prefix.** A name takes the prefix where its first word is `own` and one word or more follow it, a name's words being those its hyphens join. The name of each axis a brand adds of its own takes it. A modifier that declares no kind names an axis the brand only varies, a shared one or its base's own, by the name that axis has (DEC-004 points 1, 2 and 6).
- **Refused without it.** An axis of a brand's own whose name does not take the prefix fails validation, one named `own` alone included, at the severity DEC-004 point 11 gives its findings. The message names the axis and says to rename it with the prefix.
- **Part of the name.** Whatever names the axis carries the prefix: a piece's modes, a key such as `own-season.winter`, and written code, such as the CSS attribute `data-own-season`. No code writer's spelling changes ([visual-communication:DEC-005-engine-and-plugins] point 8).

### 2. No shared axis carries the prefix

- **Kept out of the foundations.** An axis the foundations declare whose name takes the prefix, or is `own` alone, fails validation, at the same severity. A name whose first word is `owner`, say, does not take the prefix.
- **Kept out of the engine's names.** No name the engine holds, such as `width`, which a component reads as `:width`, starts with the word `own` ([visual-communication:DEC-021-size-and-shape] point 3). So a name the engine comes to hold meets no brand's own axis.

### 3. Every new shared axis is an addition

- **Read as an addition.** The release's comparison reads a new shared axis of the foundations, with its default, as an addition, whatever its name. Once declared, it is compared as every axis is (DEC-004 point 5).
- **DEC-004 overturned in part:** its point 5 counts a new shared axis as breaking once a brand can hold an axis of its own, and its Rationale has such an axis wait for a major release.

### 4. A brand made under a release candidate is renamed by hand

- **What happens to it.** An axis of its own without the prefix fails validation, and the brand is not read until the axis is renamed. The project renames it in the brand's Resolver document, in the modes of each piece that names it, and in code that reads the brand's written code.
- **No migration is owed.** No final release lets a brand hold an axis without the prefix, and a project enters each candidate fresh, from a final release. So no project meets this change while it moves from one release to the next, which is when a migration runs. The names are also words the project wrote, which a version transition does not rewrite (DEC-003 point 2, COR-059 point 10), and code outside the project may read them.
- **A version of the brand released under a candidate** never changes (DEC-003 point 6), and a release compares a version with the one before it, which must be readable. So the project does not carry that version over. It takes its files up as a version not yet released, renames the axis there, and releases that.

## Rationale

**Why a prefix on a brand's own axes.** It settles the clash for every shared axis to come. It follows the rule for roles: the shared names stay bare, and what a library adds of its own is set apart in its name. The cost falls only on the brands that hold such axes, and on those built on them: four characters in each key and each name in code. Keeping the prefix out of the shared axes costs nothing, since the foundations have one author.

**Why `own-`.** It is the capability's own word for what a library adds apart from the shared ones. It takes the shape every name takes, so every code writer spells it. One fixed word is enough, since only a brand with no base adds an axis (DEC-004 point 6), so no two brands of one chain each add one. Its one cost: in a brand built on another, it names an axis of the base's own, so it reads as "a brand's own, not shared", not as "this brand's".

**Why from the first final release.** A brand's axes are public names, and a released brand never changes. So a prefix required later would leave released brands without it, and their axes could still meet a new shared one. It could bind only from a new major of the foundations, the very move it is meant to spare. Required from that release, it refuses only what candidates made. And it can be undone: dropping the rule later refuses no brand.

### Alternatives considered

- **Only the name of the font profiles' axis reserved.** Rejected. Each later shared axis would still need a major of the foundations.
- **The prefix on each new shared axis instead.** Rejected. Every brand, component and reader meets a shared axis, so all would carry the longer name, and it reverses how roles are kept apart.
- **A major of the foundations for each new shared axis.** Rejected. Every library and lock would move for each one.
- **A new shared axis that breaks only where a brand holds its name.** Rejected. The comparison reads two versions of the foundations, and cannot see the brands their owners release.
- **The brand's own name as the prefix,** as in `platform-season`. Rejected. A shared `colour-vision` would still meet the axis `vision` of a brand named `colour`, and the foundations cannot know every library's name.
- **Another fixed word.** Rejected. `brand-` already names a kind of library and a piece's field, and `local-` a piece's own component.

## Implications

- **Edits to accepted records,** made once this record is accepted, each citing it. Accepting this record accepts them (COR-066 point 5).
  - **DEC-004's top line** comes to read as below. The passages it names stay as they stood.
    > **Partially superseded by [visual-communication:DEC-057-own-axis-prefix].** Overturned: in point 5's "Breaking changes", "once a brand can hold an axis of its own, a new shared axis, whose name may meet that axis", and the last two sentences of the Rationale "Why a key leaves defaults out, names each axis, and sorts by name", which have such an axis wait for a major release. A brand's own axis takes the prefix `own-`, which no shared axis's name takes, so a new shared axis with its default is an addition. The rest stands.
  - **DEC-004 point 2, "The foundations name the shared axes"** comes to say that the name of each axis a brand adds of its own takes the prefix `own-`, which no shared axis's name takes.
  - **DEC-004 point 11, "Fails validation"** comes to add an axis of a brand's own whose name does not take the prefix, and an axis of the foundations whose name does or is `own` alone.
  - **DEC-021 point 3, "A marked name"** comes to add that no name the engine holds starts with the word `own`.
  - **DEC-021 point 9, "A new shared axis is an addition while no brand can hold an axis of its own"** comes to say that a new shared axis is an addition, since each axis of a brand's own takes the prefix, which no shared axis's name takes.
  - **DEC-021's Implications, "Left open", "A brand's own axes"** comes to say that their names take the prefix, so a new shared axis is an addition, and that only a mode a brand adds to a shared size axis stays open there, since it could meet a later shared mode.
  - **DEC-003 point 3, "So it waits",** which lets no value accepted before be refused, comes to except an axis of a brand's own without the prefix, which only release candidates accepted.
- **Left as they stand:**
  - DEC-004 point 5's "Not breaking", since what it says of a new shared axis while no brand can hold an axis of its own stays true.
  - DEC-021's Context, its Rationale "Why the axis does not hold the first release" and its Implications on DEC-004 point 5 and its Rationale, since they tell what held when that record was written.
  - [visual-communication:DEC-091-written-token-files] point 1, since the token files and the modifiers written for an axis take its name as it is.
- **[project-kit#3274](https://github.com/aleskalfas/project-kit/issues/3274) builds points 1 to 4,** and lands before the first final release that lets a brand hold axes of its own.
  - **The check.** The finding that refuses an axis of a brand's own by a shared axis's name comes to refuse one whose name does not take the prefix. A finding refuses an axis of the foundations whose name takes it or is `own` alone. No name is kept apart for the font profiles' axis.
  - **The release's comparison** reads every new shared axis as an addition.
  - **The capability's pages** come to say so where they describe a brand's own axes, the axes the foundations declare, the shared axis the foundations' releases added, what a release compares, and the check's findings. The page on outputs needs no edit, since it spells each axis by its name.
  - **The release's pending note on a brand's own axes** comes to say that their names take the prefix, that a new shared axis breaks nothing, and how a project that tried a candidate renames an axis.
  - **The tests** name each axis of a brand's own with the prefix. They show one without it failing, an axis of the foundations with it failing, a new shared axis read as an addition, and no name the engine holds starting with `own`.
  - **No brand changes.** Neither a brand the capability ships nor one its source repository holds has an axis of its own.
- **Left open:** a mode a brand adds to a shared size axis could meet a later shared mode in the same way. The change that allows such a mode decides whether it takes a prefix too.
