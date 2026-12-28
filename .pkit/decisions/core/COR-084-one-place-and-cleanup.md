---
id: COR-084
title: The methodology's tools write in the project's folder, and clean up old work by default
status: accepted
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the methodology's tools keep what they write inside the project's folder, unless a person names another place. They also clear old work away: finished work at once, abandoned work later, or sooner when space is short. Committed work stays on its branch, and uncommitted changes are saved first. Not saved are a throwaway repository, and finished work's scratch files. A project can turn this off. It holds in every project that uses the methodology.

Say a change merges: its working tree, a second copy of the project's files, goes too. Another, left half done, goes after some days, and one command brings it back.

## Context

[COR-078](COR-078-standing-removal-consent.md) lets old work go unasked only once a person consents. One clone where nobody had was far past its limit, mostly merged work. Tools also kept copies in the person's home.

**Terms.** *The project's folder* is the main checkout with its git folder, or the latter alone in a clone without one. A *tree* is a linked working tree. Other terms are COR-078's.

## Decision

**A tool writes inside the project's folder, unless a person names another place. A cleanup that saves uncommitted work first is on unless turned off. It goes by age, and sooner past the size limit.**

### 1. One place

- **Inside the project's folder** lies all a tool leaves behind, and every checkout it makes.
- **The system's temporary folder** may hold scratch a run removes before it ends.
- **What a tool makes for one run** it removes as the run ends, or a later run does if it was killed.
- **What must lie out of agents' reach,** such as what judges later work, may lie in the person's own folder, where its record says so. A tool that cannot keep agents out says so.
- **The mark that the delegation setting's words were shown** lies in the clone's git folder, so each clone shows them once.

### 2. Cleanup is on by default

- **Absent means yes** for a kind that first saves the uncommitted work it removes, once the default branch records a version of the methodology that holds this record. `false` turns it off.
- **A kind that loses work with no copy starts off,** and only `true` turns it on. Such is the one for old scratch files, perhaps drafts awaiting a person.
- **Only in the project's folder.** A tree elsewhere, such as `../release-1.x`, goes only where the entry says `true`.
- **On counts as a consent** wherever an accepted record speaks of one.
- **A fault still removes nothing,** nor does a project with no shared remote.

### 3. Age and size decide when

- **Finished work goes at once,** unfinished work once untouched for a time an architecture record sets. What the cleanup removes is no touch.
- **Past the size limit,** the folders a tool rebuilds go first, then unfinished trees, the longest untouched first, where that brings the clone under the limit.
- **Otherwise it warns.** Size never takes from a tree touched in the last day, or an entry of the main checkout's scratch folder. The count leaves out what size can never remove.
- **The limit that removes** is the default branch's, and one that cannot be read removes nothing. A change to the limit waits as a consent does (COR-082 point 2). The words state it, and show again for a lower one.

### 4. What stands of COR-078

Before its first removal, each clone still shows the words and waits for the next landing. Anyone may stop it, and only checks in code decide. The words also name what is not saved: a throwaway repository, and a finished tree's scratch files.

### 5. A project that already uses the methodology

The upgrade removes nothing and writes no setting. A given yes or no stands, and its report says what an absent entry now means. The words are new, so every clone waits again. A tool that writes elsewhere goes on until a change moves it.

## Rationale

**Why on by default.** Consent guarded against a loss nobody could undo. Here uncommitted work is saved first, and people were left removing by hand.

**Why size may remove.** Size says only when, age says which. The default limit stays low, since a wrong removal costs one command.

## Implications

Each edit is made once a person, never the delegate, accepts this record. The architecture record names the documents that go stale.

- **COR-078, overturned in part:** *"**Partially superseded by [COR-084](COR-084-one-place-and-cleanup.md).** Cleanup is on by default, and past the size limit it removes. Overturned:*
  - *"size limit only warns" in the opening, the Decision and point 10; point 10's "Passing the limit only warns", "It removes nothing", "It errs low, since a limit too low costs a warning", "Its writers are those COR-048 point 5 gives any key" and "that it removes nothing"; and the rejected "A size limit that removes";*
  - *as to the limit, point 1's "The kind's bounds are the only bounds of such a run", point 2's "No configuration sets or widens them", the Rationale's "Why one entry per kind, holding only yes or no" and the rejected "Bounds the configuration sets";*
  - *as to a kind on by default, point 3's "The key's default, and each entry's, is no consent" and "An absent key", point 4's "Only a person gives it", and the Rationale's "So the consent is explicit, given by the person alone";*
  - *point 9's "another repository's work inside the item", where a kind's record lets it go;*
  - *for a removal, point 10's "from a working tree too, never only at the default branch" and "A fault reads as the default", and the Rationale's "Why the limit is read from a working tree";*
  - *"COR-072 point 11 keeps its mark", in the Rationale and the rejected alternatives."*
- **[COR-072](COR-072-delegation-levels.md), overturned in part:** *"**Partially superseded by [COR-084](COR-084-one-place-and-cleanup.md).** Each clone shows the words once, its mark in its git folder. Overturned: point 11's "Each person's machine shows the words once", "on that person's machine", "in the person's own configuration on the machine, outside every repository" and "from any clone of the project", the Rationale's "Why each person's machine shows the words", and "each machine" wherever it is said of that stop."*
- **[COR-081](COR-081-libraries-handed-to-an-agent.md) point 6,** refined in place: "shows once on each machine" reads *"shows once in each clone (refinement per COR-084)"*.
- **RS-OPS-008's** last sentence reads: *"An unattended run of `pkit workspace clean` needs none, for the kinds that are on at the default branch and nothing a caller names (COR-084)."* Its `why` gains: *"A kind that saves work first is on until turned off (COR-084)."*
- **RS-OPS-016's** `why`: "on a standing consent the user gave in the project's configuration" reads *"of a kind that is on for the project"*.
- **Both** gain the anchor `"COR-084#2"` and a new date, their set a minor version.
- **Stands on,** all accepted: COR-048, COR-054, COR-072, COR-078, COR-081 and [COR-082](COR-082-stops-at-the-merge.md).
