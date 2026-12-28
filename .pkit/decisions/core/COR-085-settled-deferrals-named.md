---
id: COR-085
title: An answer names each deferral it settles
status: proposed
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a deferral is a note on a document that says it is out of date in one respect, and which follow-up will mend it. A new answer on the document removes every such note it does not repeat, and nothing says so. With this record, an answer that removes a note because the matter is settled says that by name. The change check lists each note a change removes, and fails where one goes without a word.

Say a README carries the note "the list of commands misses `export` until #12". A change to something else re-checks the README and does not repeat the note. The check then fails and shows the note's words. The author either keeps the note, or names it settled because the list now has `export`. A reviewer checks that it does.

## Context

A deferral postpones the friction of one anchor, with a reason that names a follow-up ([COR-050](COR-050-anchors-and-friction.md) point 4). A revalidation re-states the deferrals it keeps, and replaces each other deferral it read ([COR-062](COR-062-answers-in-own-files.md) point 5). So silence removes a deferral, whether its author settled it, forgot it or never saw it.

Both checks then read the document as current, since the revalidation answered every anchor. The debt leaves the listing, while the document is still out of date and its follow-up still open. The change check lists the deferrals a revalidation keeps, and says nothing of those it drops. So neither the reviewer nor the person who authorises the merge can see it.

It happens often where many deferrals sit on a few documents that many changes answer on. In one project, three changes in a row each dropped 40 to 70 deferrals they had not settled, on some 20 documents. Only a comparison by hand of the lists before and after showed it ([project-kit#4219](https://github.com/aleskalfas/project-kit/issues/4219)).

**Terms.** An answer **drops** a deferral where the deferral is live at the change's base and not at its head, because a revalidation the change adds read it and does not re-state it. A new deferral of the same anchor, in that revalidation or beside it, rewords the old one (COR-062 point 6), so nothing is dropped. A dropped deferral is **settled** where the artefact, as the change leaves it, is no longer out of date in what the deferral's reason says, whichever change mended it.

## Decision

**A revalidation names each deferral it settles. The change check lists each deferral the change drops, and in enforcing mode fails on one that no answer of the change names settled. A writing command drops no deferral it was not told to. The reviewer of the answers checks that each deferral named settled is settled.**

### 1. A revalidation names each deferral it settles

- **The key.** A revalidation may carry `settled`, a list of the anchors whose deferrals it settles, each written as its kind and value, as a deferral writes its anchor.
- **What a name covers.** Every deferral of that anchor the revalidation read, where two were made apart.
- **No reason beside it.** The deferral's own reason says what was out of date. The change and the artefact show whether that is mended.
- **One word for each anchor.** Validation fails a revalidation that names one anchor settled twice, or both names it settled and defers it.
- **A name that finds nothing** says nothing, and fails nothing. A change that takes in its base may find that another change dropped the same deferral first.
- **What replaces what stands.** A deferral dropped without a word is still replaced (COR-062 point 5). The name records why it went, and changes no point or state that either check computes.

### 2. The change check lists what the change drops

- **The list.** The check lists each deferral the change drops, with the artefact, the anchor, the reason word for word, and the answer that dropped it. It tells the settled from those dropped without a word, in its machine-readable output too.
- **The finding.** A deferral dropped without a word fails the check in enforcing mode, as friction does, whether or not the change was asked for that answer. In warning mode it is reported.
- **Any answer the change adds may say it.** A name counts in an answer that a later one of the same change replaced, since the author said it in this change.
- **What is no drop.** A deferral that leaves with its anchor or its artefact is not dropped, nor is one whose answer file the change removes, as a revert does. An answer file put back (COR-062 point 3) writes no answer, so nothing is asked of it.

### 3. A writing command drops nothing it was not told to

- **Told for each.** The command that writes a revalidation takes, for each live deferral on the artefact, whether it is kept or settled. It writes the settled ones under `settled`.
- **Nobody to ask.** Where it cannot ask, it refuses to write while a deferral is neither, and names each with its reason. Consent to the write is no word on a deferral.
- **A person to ask.** It asks about each such deferral, and takes no answer as keeping it.

### 4. The reviewer checks what is named settled

The reviewer of the change's answers (COR-050 point 3) checks each deferral the change names settled, from the change check's list. The deferral holds as settled only if the artefact is no longer out of date in what its reason says. A closed follow-up does not show it by itself, nor does an open one refute it. The reviewer blocks the merge where one is not settled.

## Rationale

**Why the answer says it.** Only its author knows whether a deferral went by intent. The word sits with the answer, since no check reads a pull request's description (COR-050 point 6).

**Why a name and no reason.** One change may meet dozens of deferrals. A sentence for each would be written by rote, and the reviewer would judge the sentence in place of the document.

**Why the check fails, and does not only report.** Each of the changes that lost deferrals passed its checks and its review. A line reported among many would go the same way. The mend is small: keep the deferral, or name it.

**Why the writer refuses too.** The writer is where silence dropped them. Refusing there names them while the author still has the document open, and the check holds answers written by hand.

**What this cannot hold.**
- A false name passes the check. Only the reviewer stands against it, and a project that chose no such reviewer has none.
- A change that takes an anchor out of an artefact still takes its deferral along unlisted.
- Keeping is as cheap as settling, so a deferral may outlive what it said. It stays in the debt listing, where it can be seen, which is the better error.

### Alternatives considered

- **Silence keeps a deferral, and only a name removes it.** Not taken, though nothing could then vanish unseen. Which answers replace which is read from every answer file ever landed, and none written before this record names what it settled. Each deferral an earlier answer dropped would come back, settled ones among them, or each reader would have to tell older answers from newer.
- **The check only reports what is dropped.** Not taken, for the reason above.
- **The follow-up's state decides.** Not taken. A follow-up may close with the document unmended, or stay open with this part done, and the check would need the tracker, where it reads git alone.
- **The word in the pull request's description.** Rejected by COR-050 point 6.

## Implications

Each edit to an accepted record is made once this one is accepted (COR-066 point 5), in place, each *(refinement per COR-085)*:

- **COR-050:**
  - **point 3** gains, after the sentence on targets revisited by changing them: "The reviewer checks too that each deferral the change names settled is settled, and blocks the merge where one is not."
  - **point 4,** on re-stating the deferrals a revalidation keeps, gains: "It names each deferral it settles, and drops none without a word."
  - **point 12** gains, among what the change check finds, "a deferral the change drops without naming it settled", on which enforcing mode also fails. It gains, among what is reported only, "the deferrals the change names settled, each with its words".
- **COR-062:**
  - **point 1,** "Its keys", gains: "A revalidation may add `settled`."
  - **point 5:** "It also replaces each deferral it read that it does not re-state." gains: "It names each of those it settles."
  - **point 10** gains, among what validation fails, "a revalidation that names one anchor settled twice, or both names it settled and defers it", and among what the change check fails on, "a deferral the change drops without naming it settled".
- **[project-management:DEC-055-pr-lists-answers] point 3:** the reviewer it describes also checks that each deferral the change names settled is settled.
- **Answers already landed** owe nothing: the change check judges only the answers a change adds.
- **A change open when a project takes this up** may hold an answer that dropped a deferral without a word. It defers the anchor again with the same reason, which keeps the deferral's point (COR-062 point 6), or adds the name to its own answer file, which it may rewrite (COR-062 point 3).
- **No migration:** the key is optional, and no answer file a project holds changes.
- **Stands on these records, all accepted:** COR-050, COR-062 and COR-066.
