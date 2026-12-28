---
id: COR-085
title: A revalidation keeps each deferral not named as settled
status: proposed
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a deferral is a note that a document is out of date in one respect, and which follow-up will mend it. The command that records a new check of the document keeps every such note, unless it is told that one is settled. The change check lists each note a change drops, and a reviewer checks that what it said is mended.

Say a README carries the note "the list of commands misses `export` until #12". A change to something else checks the README again. The note stays, with nothing for the author to do. Later, #12 adds `export`, and its author names the note settled. The change check lists it, and the reviewer sees that the list now has `export`.

## Context

A deferral postpones the friction of one anchor, with a reason that names a follow-up ([COR-050](COR-050-anchors-and-friction.md) points 3 and 4). A revalidation replaces each deferral it read and does not re-state ([COR-062](COR-062-answers-in-own-files.md) point 5). The writing command re-stated only those it was told to keep.

So an author who revalidated a document for their own change dropped notes they never looked at. The command printed what it dropped. The change check did not list it, so no reviewer saw it. The debt left the listing, while the document was still out of date.

In one project, on one day, three changes each dropped 40 or more deferrals they had not settled ([project-kit#4219](https://github.com/aleskalfas/project-kit/issues/4219)). Comparing the lists of debt by hand showed it.

**Terms.** A change **drops** a deferral that is live at its base where, at its head, no live deferral of that anchor on that artefact holds its reason word for word, whitespace apart. An artefact whose file moved counts as itself. A collection entry moved to another file does not, so its deferrals are dropped. A dropped deferral is **settled** where, for each thing its reason says is out of date, the artefact as the change leaves it is no longer so, whichever change mended it, or another live deferral on the artefact still says it.

## Decision

**A command that writes an answer keeps every live deferral, save those it is told are settled. The change check lists each deferral the change drops, and the reviewer of the change's answers blocks the merge where one is not settled.**

### 1. The command keeps what it is not told is settled

- **By default** it re-states each live deferral on the artefact in the same words. Where two of one anchor were made apart, one entry holds both reasons, each word for word, and counts as kept as it was, not as reworded.
- **Every command that writes an answer** does so. The one that defers an anchor replaces that anchor's deferral with the words it is given.
- **Settled** is said by naming the anchor to the command, which then leaves its deferral out.
- **Nothing new in the file.** An answer holds the keys COR-062 gives it, and what replaces what is unchanged.
- **What it cannot keep** it names: a deferral whose anchor the artefact no longer declares. An entry moved to another file takes no answer with it (COR-062 point 10), so its author defers again there.

### 2. The change check lists each deferral the change drops

- **Each with** its artefact, anchor and reason, word for word, and how it went: left out by an answer, given other words, which it shows beside the old, gone with its anchor or its artefact, or gone with an answer file the change removes.
- **Compared between the base and the head,** so it needs no word from the author, and holds for an answer written by hand.
- **Reported, never failed.** Whether a deferral is settled is a judgement, which the check cannot make.

### 3. The reviewer checks that each is settled

- The reviewer of the change's answers (COR-050 point 3) checks each deferral on that list, whether or not the change was asked for that answer, and blocks the merge where one is not settled.
- A closed follow-up does not show by itself that it is settled, nor does an open one refute it.
- Where the change deleted the artefact, nothing is left to be out of date. Where it moved an entry to another file, a deferral written there in the same words settles the old one.

## Rationale

**Why keeping is the default.** Forgetting then costs nothing. An author who knows nothing of a note leaves it standing, and only one who mended it has something to say. The other default asks every author about every note, and where a change meets dozens it is answered by rote.

**Why the check lists and does not fail.** Every loss seen came through a command that dropped what it was not told to keep. What is left is a settlement someone named or a change by hand, and both need reading. The list is what lets the reviewer see them.

**What this cannot hold.**
- A kept note may outlive what it said. It stays in the listing of debt with its age, which is the better error.
- A project that chose no reviewer of answers has the list alone.
- Where one change settles a deferral and another, made apart, keeps it, it stands after both land. The next revalidation may settle it.
- Notes dropped before this record stay lost, until someone finds the document out of date.

### Alternatives considered

- **The answer names each deferral it settles, and the check fails on one it does not name.** Not taken. It needs a new key in a file no later change may rewrite, a new failure, and a word on every note at each revalidation. A false name would pass as well.
- **The command refuses until each deferral is named kept or settled.** Not taken. An agent would paste the whole list into one of the two.
- **Readers treat every deferral not re-stated as kept.** Not taken. Each deferral an earlier answer dropped would come back, the settled ones among them.
- **The follow-up's state decides.** Not taken. A follow-up may close with the document unmended, and the check reads git alone.

## Implications

Each edit to an accepted record is made once this one is accepted, in place, ending *(refinement per COR-085)*:

- **COR-050 point 3,** after the sentence that opens "On an artefact the change was asked about, the reviewer checks each deferral": "The reviewer also checks each deferral live at the change's base that the head no longer holds in the same words, and blocks the merge where the artefact is still out of date in what it said and no other live deferral there says so."
- **COR-050 point 4:** "and an entry it keeps is kept deliberately and keeps its deferral point" becomes "and an entry it keeps keeps its deferral point". "The check warns about kept entries so that keeping them is a conscious act, not a habit." becomes "The writing command keeps each entry it is not told is settled, so that removing one is the conscious act, and the check lists the kept ones."
- **COR-050 point 12,** among what is reported only: "each deferral live at the base that the head no longer holds in the same words, with those words".
- **COR-050's Rationale,** "Why deferrals are per anchor and are re-stated on revalidation": "re-stating them makes every revalidation decide which of them it keeps in view as debt" becomes "re-stating them keeps them in view as debt".
- **COR-062 point 5,** after "It also replaces each deferral it read that it does not re-state": "The writing command re-states each one, unless it is told that what the deferral says is mended."
- **[project-management:DEC-055-pr-lists-answers] point 3,** after "It does not check a deferral the change keeps as it was.": "It checks each deferral the change removes or rewords, and blocks the merge where the document is still out of date in what it said and no other deferral there says so."
- **[project-management:DEC-056-drift-fixers] point 6,** what a proposal holds gains: "the deferrals the fixer proposes to remove because what they say is mended, where there are any, each other one being kept". The field is optional, and the list of those to keep stays, so no fixer has to change.
- **[software-engineering:DEC-002-code-review-panel] point 1,** among what the docs reviewer blocks on: "a deferral the change removes or rewords, where the artefact is still out of date in what it said and no other live deferral there says so".
- **The command's option that names what to keep** stays, and changes nothing for a live deferral. Whoever relied on silence to remove one names it settled. The release's notes say so.
- **No migration:** no file a project holds changes.
- **Stands on these records, all accepted:** COR-050 and COR-062.
