---
id: ADR-112
title: A mark sits beside an artefact's anchors, a record's names sit in its own front matter, and two reading commands answer for deferred builds
status: proposed
date: 2026-12-01
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** this record is how project-kit builds the parts of [COR-067](../../../.pkit/decisions/core/COR-067-decision-debt.md) and [COR-076](../../../.pkit/decisions/core/COR-076-deferred-builds-named.md) that later work reads: where an artefact writes that it carries a point out, where a record writes what kind of commitment each of its points makes, and how a component asks about both without reading records or artefacts itself.

- **A mark** is an entry of a `marks` field in the artefact's friction block, beside its anchors. It is keyed by the point it marks, as an anchor names a point, and holds those of the artefact's anchors that name what carries the point out, in the same layout as the anchors. Say a design page carries out point 3 of a project's record PRJ-NNN in one module: its block anchors `PRJ-NNN#3` and the module, and its `marks` holds `PRJ-NNN#3` with the module's path under it.
- **A record's names** are four fields of its own front matter, beside `supersedes` and `retired-points`. Two name the record's own points, each keyed by the point's id with one sentence: `nothing-to-carry-out`, with why, and `deferred-builds`, with its start. Two name other records' points, as an anchor names them: `overturns` and `takes-up`.
- **Where each is stated.** The decision-record specification states the names in its Schema, and the reference of the backbone's files states the mark in its friction block. This record decides both layouts, and those references are where they are fixed for every author and checker.
- **Two reading commands.** `pkit decisions deferred-builds` lists the deferred builds of the project's own records at a state, each with its record, point and start, and whether it is owed there or what ended it. `pkit friction marks` answers, for each point it is given, which artefacts mark it at a state, or that it cannot tell.

## Context

**What stands.**

- **Marks** (COR-067 point 1). An artefact in a declared place, not under an excluded path, marks a point of an accepted record when it names that point in a field beside its anchors, with those of its anchors that name what carries the point out. Each such anchor is one of the artefact's, and none is an anchor on a record. A mark names no anchor where the artefact's own text carries the point out. A record marks nothing. A record tracked whole is marked whole. Friction's change check lists each mark a change adds or removes, for a reviewer to check against what its anchors name.
- **Names** (COR-067 point 2, COR-076 points 2 to 4). A record's front matter names each of its points that needs nothing to carry it out, with a sentence saying why, and each that is a deferred build, with its start in one sentence. A record tracked whole is named as needing nothing only whole. A later accepted record names in its own front matter each point of another record it overturns whole, and each deferred build it takes up. A name keys a point by a permanent id, so a record in list form is converted first. No anchor on a record stands on its names ([COR-050](../../../.pkit/decisions/core/COR-050-anchors-and-friction.md), its lead).
- **Where the layout is fixed.** COR-067's Implications have an architecture record realize the mark's field and the front matter of names, and the decision-record specification give that front matter. COR-076 point 2 has the specification fix the field and layout of its names with those of COR-067, so that they read as one.
- **What validation checks of them.** COR-067 point 2 warns of a mark or a name for a point its record does not hold as a live point, of a point both marked and named as needing nothing or as overturned, and of a mark or a name of the whole of a record whose points have headings. COR-076 point 6 fails a name of a deferred build with no point id or no start, and a name of a point taken up that names no record's point. It warns of a name for a point that is not live, of a point named both as a deferred build and as needing nothing, and of a point named as taken up that its record does not name as a deferred build. The record that owns a check decides the severity of its findings ([COR-055](../../../.pkit/decisions/core/COR-055-validation.md) point 4).
- **What a component asks.** COR-076 point 4 has a component that reads the issue tracker read which deferred builds are owed, and which artefacts mark a point, from the backbone, never from the records. COR-076 point 5 has a check read "not shown built" where the backbone gives no answer. [project-management:DEC-087-deferred-builds-claimed] asks both at a change's base and head and at the default branch's tip (points 4 to 6), and its reader reads no record or artefact itself (its Implications).
- **The friction block** is the backbone's, inside the methodology's container, and its schema refuses a key it does not know (COR-050 points 1 and 2). An artefact's answers live in answer files of their own ([COR-062](../../../.pkit/decisions/core/COR-062-answers-in-own-files.md)); its anchors stay in its block.
- **One home per computation** ([ADR-057](ADR-057-backbone-engines-and-command-limits.md) point 2). A record's points are read in one home, which also reads `retired-points`. Artefact discovery reads every artefact's friction block, and its reading command, `pkit friction artefacts`, gives a component each artefact's anchors at the working tree or at a commit. A reading document may gain keys within its version, and a key means one thing for good ([ADR-097](ADR-097-machine-output-contract.md)).
- **A seam says what is, and each caller decides how hard to react** ([ADR-043](ADR-043-seam-disposition-vs-consumer-severity.md)).

**Terms.** A *mark*, a *name*, a record *tracked whole*, a *deferred build* and its *start*, *owed*, *taken up* and *overturned* are COR-067's and COR-076's. A *state* is the working tree, the files git sees, or one commit. A *reading command* prints a document for a program to read, as `--json` does (ADR-097).

**What this record leaves out.** COR-067's Implications also name the command that lists the decision debt, the key that turns tracking on, and the lookup from a path to the points its marks carry out. This record decides none of them. They read the fields it fixes.

## Decision

**An artefact marks a point with an entry of `marks` in its friction block, keyed by the point and holding the anchors that carry it out, in the anchors' layout, and it anchors each point it marks. A record names its points in four fields of its own front matter: its own points keyed by id with a sentence, other records' points as an anchor names them. The decision-record specification states the names and the reference of the backbone's files states the mark, as this record decides them. Two reading commands answer what a component asks: one lists a state's deferred builds and whether each is owed, the other which artefacts mark a point, saying where it cannot tell.**

### 1. A mark is an entry of `marks` in the friction block, keyed by the point it marks

An artefact's friction block holds its marks in one field, `marks`, beside `anchors`:

```yaml
pkit:
  friction:
    anchors:
      path:
        - src/cache/read_path.py
        - src/cache/settings.py
      record:
        - "PRJ-NNN#3"
        - "PRJ-NNN#4"
    marks:
      "PRJ-NNN#3":
        path:
          - src/cache/read_path.py
      "PRJ-NNN#4": {}
```

- **The key** names the point marked, as a record anchor names it (COR-050 point 2): the record's id, `#` and the point's id, such as `PRJ-NNN#3`, or a capability's record with its capability, such as `<capability>:DEC-NNN#2`. A record tracked whole is marked by its id alone. One key to a point, so an artefact marks a point once.
- **The value** holds the mark's anchors grouped by kind, in the layout of `anchors`, each value written as the artefact's anchor is written. It holds any kind but `record`. An empty mapping, `{}`, is a mark whose artefact's own text carries the point out, such as a specification that states a rule.
- **Each anchor of a mark is one of the artefact's,** of the same kind and value, as a deferral names an anchor of its artefact (COR-050 point 4).
- **The artefact anchors each point it marks,** on that point or on its record whole. A mark says the artefact carries the point out as the point reads, and friction asks again only through anchors, so a change to the point's text asks whether the mark still holds. An artefact with no anchors, accepted with `unanchored-because`, therefore holds no mark.
- **A mark is no anchor.** It sits inside the container, so it is no part of the artefact's content, and adding, changing or removing one changes nothing an anchor stands on and asks no revalidation. The change check lists each mark a change adds or removes for the reviewer (COR-067 point 1), who checks it against what its anchors name.
- **What fails validation,** each breaking an invariant this record or COR-067 owns: a `marks` field out of this shape; a mark whose key is no record or point in anchor form; a mark that names an anchor the artefact does not hold, or a `record` anchor; a mark of a point the artefact does not anchor; and a mark on an artefact whose file is a decision record. A mark that fails one of these marks nothing. The warnings stay as COR-067 point 2 gives them.

### 2. A record names its points in four fields of its own front matter

A record's names are fields of its own, at the top level of its front matter beside `supersedes` and `retired-points`, outside the methodology's container:

```yaml
retired-points:
  "2": ["5"]
nothing-to-carry-out:
  "1": "It decides what counts as a mark, a principle no artefact carries."
deferred-builds:
  "6": "once measurements show the same reads repeating"
overturns:
  - "PRJ-NNN#4"
takes-up:
  - "PRJ-NNN#7"
```

- **A name of the record's own point** is keyed by the point's id, as `retired-points` keys a retired id, one to a line in id order, with one non-empty sentence:
  - **`nothing-to-carry-out`:** each point that needs nothing to carry it out, with why (COR-067 point 2).
  - **`deferred-builds`:** each deferred build, with its start, as the point's text gives it (COR-076 point 2).
- **A name of another record's point** is that point as a record anchor names it, a capability's record with its capability, one to a line in a sorted list:
  - **`overturns`:** each point with a heading that this record overturns whole (COR-067 point 2). A record replaced whole is named by `supersedes`, never here.
  - **`takes-up`:** each deferred build this record takes up (COR-076 point 4).
- **A record tracked whole** that needs nothing to carry it out writes one sentence as the value of `nothing-to-carry-out`, in place of the mapping. No other name takes a record whole: a deferred build is a point of its own (COR-076 point 2), and only a point with a heading is named as overturned or taken up.
- **What fails validation:** a field out of this shape, as a malformed `retired-points` fails. Out of shape are a key that is no point id in a form COR-058 point 1 gives, a missing or empty sentence, and a value of `overturns` or `takes-up` that names no point of a record. These include what COR-076 point 6 fails of its own names. The warnings stay as COR-067 point 2 and COR-076 point 6 give them.

### 3. The references state each layout, and one home reads each

- **The decision-record specification** states the names in its Schema, beside `retired-points`, with their example. That is where COR-076 point 2 has the layout fixed, and where COR-067's Implications have the specification give it. This record is the decision that statement follows.
- **The reference of the backbone's files,** in its friction block, and the container's schema state the mark's field, as they state the rest of the block.
- **A record's names are read in the home of a record's points** (ADR-057 point 2), which reads `retired-points` and the ids the names key. Validation, the check of a change on records, the list of point 4 and every later reader of names call it, and no other module reads a name from front matter.
- **Marks are read by artefact discovery,** as it reads anchors, for the working tree and for a commit alike. Its reading document, `pkit friction artefacts`, gives each artefact's marks beside its anchors, a key added within its version. Whether one artefact marks one point, the rules of point 1 applied, is computed once, and validation, the change check and the lookup of point 5 call it.

### 4. `pkit decisions deferred-builds` lists the deferred builds at a state, and whether each is owed

```
pkit decisions deferred-builds [--at <rev>] [--json]
```

- **What it lists:** each name in `deferred-builds` of each record the project authors, at the state read. A record received by sync is left out, as its claims are owed where it is kept (COR-076 point 4).
- **For each,** its record and the record's file, its point, its start as written, the record's status, and whether the build is **owed** there.
- **Owed** means all of these hold at the state:
  - its record is accepted;
  - the name keys a live point of that record (COR-058 point 6);
  - no accepted record names the point in `overturns` or `takes-up`.

  A record superseded whole is not accepted, so its builds are not owed. An ending record ends a build only while it is accepted, so where it is superseded, the build is owed again (COR-076 point 4).
- **Where a build is not owed,** the entry says why: its record is proposed; its record is replaced whole, with each record that replaces it, read both ways as the specification's Schema reads `supersedes`; its point is not live; or it is overturned or taken up, with each accepted record that names it so.
- **What it does not read.** The key that turns tracking on (COR-067 point 4), since a deferred build is owed whatever it says (COR-076 point 4); whether an artefact marks the point, which point 5 answers; and any issue tracker.
- **Whether its answer is whole.** A record of the project's own whose front matter does not read at the state may hold names, or end a build, so the document names each such file and says the answer is not whole. What a caller does with an answer that is not whole is the caller's (ADR-043).

### 5. `pkit friction marks` answers which artefacts mark a point, or that it cannot tell

```
pkit friction marks <point>... [--at <rev>] [--json]
```

- **What it takes:** one or more points, each as a record anchor names it, or a record's id alone for a record tracked whole. A value in no such form is a usage error.
- **What counts** for a point: each artefact the state's places walk, not under an excluded path, whose file is no decision record, that holds a mark keyed by the point and failing none of point 1's checks. For a point of a record, a mark of the record whole counts too, as COR-067 point 2 counts it for each of the record's points until it is moved to them, and the answer says it is whole. For a record's id alone, only a mark of the record whole counts. A synced copy is never walked, so it marks nothing here.
- **For each point,** one verdict:
  - **marked:** at least one mark counts. Each is given with its artefact, as `pkit friction artefacts` names it, its type, and the anchors the mark names.
  - **not marked:** no mark counts, and every file the places match at the state was read.
  - **cannot tell:** no mark counts, and some file a place matches could not be read, so it may hold a mark. This is COR-076 point 5's case where the backbone gives no answer, which a caller reads as not shown built.
- **What does not count** is listed apart, with why: a mark that fails a check of point 1, one on an artefact under an excluded path, and one on a decision record. None shows the point carried out.
- **What it does not read:** the record, so it does not say whether the point is live or the record accepted, which point 4 answers for deferred builds; friction's state, so a mark gone stale still marks, staleness being friction's and the decision debt's to report (COR-067 point 3); answer files; and history.

### 6. Both read a state as the other reading commands do

- **The state.** The working tree by default. `--at <rev>` reads one commit from git objects, its configuration, records and artefacts, as `pkit friction artefacts --at` reads it, and what that command reads from the working tree at any state, such as the folder of architecture records and which files arrive as synced copies, these read there too. A caller that compares two states, as a change's base and head, runs the command at each.
- **The document.** With `--json`, one stable document with keys sorted, its `schema_version` `1`, under ADR-097. Without it, lines for a person.
- **Exits.** `0` when answered, an answer that is not whole or a point that cannot be told among them. `1`, with nothing on standard output, where the configuration does not read, `<rev>` names no commit, or the command runs outside a project, which a caller reads as no answer at all. `2` on a usage error.

## Rationale

**Why a mark is keyed by its point.** COR-067 puts the mark beside the anchors, and the friction block is where an artefact's anchors are. Keyed by the point, one artefact cannot mark a point twice, so no check is needed for it, and two changes that mark different points add different keys, which merge cleanly.

**Why a mark holds its anchors in the anchors' layout.** A mark names a subset of the artefact's anchors. Written in the same layout, a writer copies the lines that apply, a reader compares the two by kind and value, and no reference form, such as an index into the list, goes stale when the anchors are reordered.

**Why an artefact anchors each point it marks.** A mark is a claim about the point as it reads. Friction asks an artefact again only when what an anchor stands on changes, so a mark on a point the artefact does not anchor would stay unasked when the point's text changes and the claim no longer fits it. Requiring the anchor keeps one list as what friction reads, rather than making marks a second kind of anchor.

**Why a mark asks no revalidation.** A revalidation says the artefact's content still holds against its anchors, and a mark changes neither. What a new mark needs is a reviewer reading it against what its anchors name, which the change check's listing asks for. A revalidation as well would be an answer with nothing behind it.

**Why the names are the record's own fields.** A name is part of the choice the person accepts with the record (COR-067, "Why the name sits in the record"), as `supersedes` and `retired-points` are, so it sits among the record's own fields. The container holds the methodology's functionalities on any artefact, read by the commands of that functionality, and COR-050 already leaves the names out of what an anchor stands on wherever they sit.

**Why two shapes for four names.** A name either keys one of the record's own points with a sentence, or names another record's point. The first is keyed by id, as `retired-points` keys its ids, so the same reading checks the id against the record's points. The second is what an anchor already names, so the same lookup resolves it. Four fields with two shapes read as one family, and each field holds one kind of name, so a reader takes what it needs without telling kinds apart inside an entry.

**Why a sentence in place of the mapping for a record tracked whole.** Such a record has no point id to key, and a reserved key would read as an id. A sentence alone says the whole record needs nothing, and its shape tells it from the mapping without a further field.

**Why a field out of shape fails.** A name or a mark out of shape is read as nothing, so the point it meant to name or mark would count as debt, or a deferred build would go unlisted, with no sign of why. The shape is an invariant of the project's own files, which COR-055 point 1 has validation fail. COR-076 point 6 fails its own names on the same ground.

**Why the references state the layouts.** Authors and checkers read the specification and the backbone's reference, never the records that decided them. Stated there, each layout has one place a reader looks, and this record holds why it is so. So COR-067's architecture record and COR-076's specification are one decision and its statement.

**Why two commands in two groups.** The names are records' fields, read by the home of a record's points, and the marks are friction's, read by artefact discovery. Each command reads its own home, under the name of the functionality that owns it. A caller asks both at the same state, the points it wants from the first passed to the second in one run.

**Why owed reads neither the key nor the marks.** COR-076 point 4 has the duty to claim hold whatever the tracking key says. Whether a build is owed is a matter of records, and whether it is built is a matter of marks. Kept apart, a caller that needs only one asks only one, and neither answer hides the other.

**Why the lookup reads no friction state.** COR-076 point 5 counts a build as built once an artefact marks it, the sign on which the debt stops listing it. Staleness is reported where friction reports it, and a stale mark is listed in the decision debt. Reading no history also keeps the lookup as quick as discovery, for checks run at every merge.

**Why one mark settles a point, and only a full read settles none.** A mark found is a mark, whatever else could not be read. That nothing marks a point holds only where every file that could mark it was read. Saying "cannot tell" there keeps a caller from reading a gap as an answer, which COR-076 point 5 forbids.

### Alternatives considered

- **Marks as a list of entries, each naming a point and its anchors.** Not taken. A list lets one artefact mark a point twice, which validation would then have to refuse, and parallel changes that append to it conflict.
- **A mark names its anchors as a deferral does,** each by kind and value in an entry of its own. Not taken. A deferral names one anchor, a mark several, and the anchors' own layout lets a writer copy them.
- **A mark counts as an anchor on its point,** so no record anchor need be written. Rejected: friction would read anchors from two fields, and what an artefact stands on would no longer be one list.
- **A functionality block of its own for marks.** Rejected: COR-067 puts the mark beside the anchors, and two blocks would split what friction reads under one name.
- **The names in the methodology's container,** as a block of their own. Rejected, as "Why the names are the record's own fields" says.
- **One field holding every name,** each entry giving its kind. Not taken. A kind inside each entry is a second key for a reader to check, and the flat fields sit as `supersedes` and `retired-points` do.
- **A name written in the point's section,** such as a line under its heading. Rejected: COR-067 and COR-076 put names in the front matter, and a line in the section would be text the point's anchors stand on.
- **One command answering both,** each deferred build with its marks. Not taken. It would tie the records' reading to discovery for a caller that needs only one, and the lookup serves points that are no deferred build, such as the decision debt's.
- **A key for owed that follows the tracking key.** Rejected by COR-076 point 4.
- **A lookup that leaves out a stale mark.** Rejected, as "Why the lookup reads no friction state" says.
- **A lookup that answers "not marked" over a read that was not whole.** Rejected, as "Why one mark settles a point, and only a full read settles none" says.

## Implications

**This change lands this record, and builds nothing.** Each build below is work of its own, which rests on this record once it is accepted.

- **The decision-record specification** states the four names in its Schema, with the example of point 2, says in "Writing a record" to name each deferred build with its start, says in "Checking a record's points" what validation fails and warns of, and lists a change to the names among an accepted record's edits in "Checking a change's numbering". **Validation's member for decision records** and **the check of a change on records** check the names as point 2, COR-067 point 2 and COR-076 point 6 say, through the home of a record's points.
- **The container's schema and the reference of the backbone's files** gain `marks` in the friction block. **Artefact discovery** reads it, **`pkit friction artefacts`** gives each artefact's marks within its version, **validation's friction member** checks them as point 1 says, and **the change check** lists each mark a change adds or removes for the reviewer. Friction's documentation says how an artefact declares a mark.
- **The CLI reference** documents `pkit decisions deferred-builds` and `pkit friction marks`, their documents' keys and their exits, as points 4 to 6 decide them.
- **The authors of records and the reviewer of a record's disciplines** write and check the names in the fields of point 2.
- **The command that lists the decision debt, the tracking key, and the lookup from a path to the points its marks carry out** are decided by a record of their own, which reads the fields this record fixes and the computation of point 3.
- **No migration.** An artefact's friction block and a record's front matter gain optional fields, and no installed state changes shape.
- **No accepted record is edited** by this record.
