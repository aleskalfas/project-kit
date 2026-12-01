---
id: ADR-112
title: Where marks and a record's names are written, and the two commands that read them
status: proposed
date: 2026-12-01
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** this record is how project-kit builds the parts of [COR-067](../../../.pkit/decisions/core/COR-067-decision-debt.md) and [COR-076](../../../.pkit/decisions/core/COR-076-deferred-builds-named.md) that later work reads: where an artefact writes that it carries a point out, where a record writes what kind of commitment each of its points makes, and how a component asks about both without reading records or artefacts itself.

- **A mark** is an entry of a `marks` field in the artefact's friction block, beside its anchors. It is keyed by the point it marks, as an anchor names a point, and holds those of the artefact's anchors that name what carries the point out, in the same layout as the anchors. Say a design page carries out point 3 of a project's record PRJ-NNN in one module: its block anchors `PRJ-NNN#3` and the module, and its `marks` holds `PRJ-NNN#3` with the module's path under it.
- **A record's names** are four fields of its own front matter, beside `supersedes` and `retired-points`. Two name the record's own points, each keyed by the point's id with one sentence: `nothing-to-carry-out`, with why, and `deferred-builds`, with its start. Two name other records' points, as an anchor names them: `overturns` and `takes-up`. Say PRJ-NNN's point 6 builds a cache once measurements show the same reads repeating: its front matter holds `deferred-builds:` with `"6": "once measurements show the same reads repeating"`, and a later record that decides how the cache is built holds `takes-up:` with `PRJ-NNN#6`.
- **Where each is stated.** The decision-record specification states the names in its Schema, and the reference of the backbone's files states the mark in its friction block. This record is the decision those statements follow.
- **Two reading commands.** `pkit decisions deferred-builds` lists the deferred builds of the project's own records at a state, each with its record, point and start, and whether it is owed there or what ended it. `pkit friction marks` answers, for each point it is given, which artefacts mark it at a state, or that it cannot tell.

## Context

**What stands.**

- **Marks** (COR-067 point 1). An artefact in a declared place, not under an excluded path, marks a point of an accepted record when it names that point in a field beside its anchors, with those of its anchors that name what carries the point out. Each such anchor is one of the artefact's, and none is an anchor on a record. A mark names no anchor where the artefact's own text carries the point out. A record marks nothing. A record tracked whole is marked whole. Friction's change check lists each mark a change adds or removes, for a reviewer to check against what its anchors name.
- **Names** (COR-067 point 2, COR-076 points 2 to 4). A record's front matter names each of its points that needs nothing to carry it out, with a sentence saying why, and each that is a deferred build, with its start in one sentence. A record tracked whole is named as needing nothing only whole. A later accepted record names in its own front matter each point of another record it overturns whole, and each deferred build it takes up. A name keys a point by a permanent id, so a record in list form is converted first. No anchor on a record stands on its names ([COR-050](../../../.pkit/decisions/core/COR-050-anchors-and-friction.md), its lead).
- **When a build is owed** (COR-076 point 4). The duty to claim a deferred build ends once the part is built, once a claim closes as completed, once a later accepted record takes the point up, or once one overturns it whole or replaces its record whole. It holds again where the record that took the point up, overturned it or replaced its record is itself overturned or replaced whole. A record replaces only a record of its own namespace (the decision-record specification, "Statuses"), so a record of another namespace overturns a record whole only by naming each of its points.
- **Where the layout is fixed.** COR-067's Implications have an architecture record realize the mark's field and the front matter of names, and the decision-record specification give that front matter. COR-076 point 2 has the specification fix the field and layout of its names with those of COR-067, so that they read as one. COR-050 decides the friction block's keys, since people write them (its point 1), and COR-067's Implications have it refined in place for marks, which COR-076's Implications leave to the work that builds marks.
- **What validation checks of them.** COR-067 point 2 warns of a mark or a name for a point its record does not hold as a live point, of a point both marked and named as needing nothing or as overturned, and of a mark or a name of the whole of a record whose points have headings. COR-076 point 6 fails a name of a deferred build with no point id or no start, and a name of a point taken up that names no record's point. It warns of a name for a point that is not live, of a point named both as a deferred build and as needing nothing, and of a point named as taken up that its record does not name as a deferred build. The record that owns a check decides the severity of its findings ([COR-055](../../../.pkit/decisions/core/COR-055-validation.md) point 4).
- **What a component asks.** COR-076 point 4 has a component that reads the issue tracker read which deferred builds are owed, and which artefacts mark a point, from the backbone, never from the records. COR-076 point 5 has a check read "not shown built" where the backbone gives no answer. [project-management:DEC-087-deferred-builds-claimed] asks both at a change's base and head and at the default branch's tip (points 4 to 6), and its reader reads no record or artefact itself (its Implications).
- **The friction block** is the backbone's, inside the methodology's container, and its schema refuses a key it does not know (COR-050 points 1 and 2). An artefact's answers live in answer files of their own ([COR-062](../../../.pkit/decisions/core/COR-062-answers-in-own-files.md)); its anchors stay in its block.
- **The front-matter reader** refuses a key written twice in one mapping, so front matter that holds one does not read, which validation reports, for a record and for an artefact's block alike.
- **One home per computation** ([ADR-057](ADR-057-backbone-engines-and-command-limits.md) point 2). A record's points are read in one home, which also reads `retired-points`. Artefact discovery reads every artefact's friction block, and its reading command, `pkit friction artefacts`, gives a component each artefact's anchors at the working tree or at a commit. Both read where the architecture records lie, and which files arrive as synced copies, from the working tree at any state. A reading document may gain keys within its version, and a key means one thing for good ([ADR-097](ADR-097-machine-output-contract.md)).
- **A seam says what is, and each caller decides how hard to react** ([ADR-043](ADR-043-seam-disposition-vs-consumer-severity.md)).

**Terms.** A *mark*, a *name*, a record *tracked whole*, a *deferred build* and its *start*, *owed*, *taken up* and *overturned* are COR-067's and COR-076's. A *state* is the working tree, the files git sees, or one commit. A *reading command* prints a document for a program to read, as `--json` does (ADR-097).

**What this record leaves out.** COR-067's Implications also name the command that lists the decision debt, the key that turns tracking on, and the lookup from a path to the points its marks carry out. This record decides none of them. They read the fields it fixes.

## Decision

**An artefact marks a point with an entry of `marks` in its friction block, keyed by the point and holding the anchors that carry it out, in the anchors' layout, and it anchors each point it marks. A record names its points in four fields of its own front matter: its own points keyed by id with a sentence, other records' points as an anchor names them. The decision-record specification states the names and the reference of the backbone's files states the mark, as this record decides them. Two reading commands answer what a component asks: one lists a state's deferred builds and whether each is owed, a name ending a build only while its record stands, and the other which artefacts mark a point, saying where it cannot tell.**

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

- **The key** names the point marked in the form the specification gives an anchor's value ("Citing"): the record's id, `#` and the point's id, such as `PRJ-NNN#3`, or a capability's record by its capability and its id without its slug, such as `<capability>:DEC-NNN#2`. A record tracked whole is marked by its id alone. Keys are compared as written, so this one form is the only one a key takes, and one key holds a point. A key written twice leaves the front matter unread, as the reader refuses it.
- **The value** holds the mark's anchors grouped by kind, in the layout of `anchors`, each value written as the artefact's anchor is written. It holds any kind but `record`. An empty mapping, `{}`, is a mark whose artefact's own text carries the point out, such as a specification that states a rule.
- **Each anchor of a mark is one of the artefact's,** of the same kind and value, as a deferral names an anchor of its artefact (COR-050 point 4).
- **The artefact anchors each point it marks,** on that point or on its record whole, an anchor counting wherever it resolves to that point. A mark says the artefact carries the point out as the point reads, and friction asks the artefact again only through its anchors, so a change to the point's text asks for the artefact's revalidation, in which its writer judges whether the mark still holds. An artefact with no anchors, accepted with `unanchored-because`, therefore holds no mark.
- **A mark is no anchor.** It sits inside the container, so it is no part of the artefact's content, and adding, changing or removing one changes nothing an anchor stands on and asks no revalidation. The change check lists each mark a change adds or removes for the reviewer (COR-067 point 1), who checks it against what its anchors name.
- **Order.** Marks are written one key to a line, in the order of point 2's lists. Order is a writing convention, and validation fails none on it, as for `retired-points`.
- **What fails validation:** a `marks` field that is not a mapping; a key not in the form above; a value that is not a mapping of kinds to lists; a mark that names an anchor the artefact does not hold, or a `record` anchor; a mark of a point the artefact does not anchor; and a mark on an artefact whose file is a decision record. A mark that fails one of these marks nothing, and the artefact's other marks still read. A field that is not a mapping marks nothing at all. The warnings stay as COR-067 point 2 gives them. Of these fails, a key in another form, a mark of a point the artefact does not anchor and a mark on a decision record go beyond COR-067 point 1, which says what a mark is and sets no severity for these cases: this record owns the field's checks, as "Why the field's checks go beyond COR-067" says.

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

- **A name of the record's own point** is keyed by the point's id, as `retired-points` keys a retired id, with one non-empty sentence:
  - **`nothing-to-carry-out`:** each point that needs nothing to carry it out, with why (COR-067 point 2).
  - **`deferred-builds`:** each deferred build, with its start, as the point's text gives it (COR-076 point 2).
- **A name of another record's point** is that point in the form of point 1's key, one point to an entry of a list:
  - **`overturns`:** each point with a heading that this record overturns whole (COR-067 point 2). A record replaced whole is named by `supersedes`, never here.
  - **`takes-up`:** each deferred build this record takes up (COR-076 point 4).
- **A record tracked whole** that needs nothing to carry it out writes one sentence as the value of `nothing-to-carry-out`, in place of the mapping. No other name takes a record whole: a deferred build is a point of its own (COR-076 point 2), a record replaced whole is named by `supersedes`, and only a point with a heading is named as overturned or taken up.
- **Order.** Each field is written one entry to a line. A mapping's keys follow the order of the record's ids, a number by its value and a label by its letters and then its number. A list's points follow their records, by namespace and number, and then their ids the same way. Order and the style of a list are a writing convention, and validation fails none on them, as for `retired-points`.
- **What fails validation:**
  - a field of the wrong type: `deferred-builds` that is not a mapping, `overturns` or `takes-up` that is not a list, `nothing-to-carry-out` that is neither a mapping nor a sentence;
  - in a mapping, a key that is no point id in a form COR-058 point 1 gives, or a missing or empty sentence;
  - in a list, a value not in the form of point 1's key with a point's id, a record's id alone among them; a value written twice; and a value naming a point of the record itself.

  These hold what COR-076 point 6 fails of its own names: this record reads its fail of a name that "names no record's point" as this test of form. A name in that form whose record or point the state does not hold is warned of, as a name for a point that is not live is (COR-067 point 2). A field of the wrong type is read as nothing. An entry out of shape is read as nothing, and the field's other entries still read. The warnings stay as COR-067 point 2 and COR-076 point 6 give them.

### 3. The references state each layout, and one home reads each

- **The decision-record specification** states the names in its Schema, beside `retired-points`, with their example. That is where COR-076 point 2 has the layout fixed, and where COR-067's Implications have the specification give it. This record is the decision that statement follows.
- **The reference of the backbone's files,** in its friction block, and the container's schema state the mark's field, as they state the rest of the block. The key's name is COR-050's to decide, by the refinement of its point 1 the Implications name; this record proposes `marks`, and decides the entry's layout.
- **A record's names are read in the home of a record's points** (ADR-057 point 2), which reads `retired-points` and the ids the names key. Validation, the check of a change on records, the list of point 4 and every later reader of names call it, and no other module reads a name from front matter.
- **Marks are read by artefact discovery,** as it reads anchors, for the working tree and for a commit alike. Its reading document, `pkit friction artefacts`, gives each artefact's marks beside its anchors, a key added within its version. Whether one artefact marks one point, the rules of point 1 applied, is computed once, and validation, the change check and the lookup of point 5 call it.

### 4. `pkit decisions deferred-builds` lists the deferred builds at a state, and whether each is owed

```
pkit decisions deferred-builds [--at <rev>] [--json]
```

- **What it lists:** each name in `deferred-builds` of each record the project authors, at the state read. A record received by sync is left out, as its claims are owed where it is kept (COR-076 point 4).
- **For each,** its record and the record's file, its point, its start as written, the record's status, and whether the build is **owed** there.
- **Which records' names count.** Every record the state holds may end a build, the project's own and those it receives by sync alike, since a name means the same wherever its record is kept. A record never ends a build of its own by naming it.
- **A record stands** at a state where it is accepted and not overturned whole. A record is overturned whole where each of its live points is named in `overturns` by another record that stands. A record tracked whole is overturned only by being replaced, since only a point with a heading is named so. A record overturned in part still stands.
- **A record is replaced** where it is superseded and a record that stands replaces it. The records that replace one are read both ways, as the specification's Schema reads `supersedes`, and where such a record is itself superseded, each record that replaces it replaces the first in turn, through any number of steps.
- **Owed** means both of these hold at the state:
  - its record is accepted, or is superseded and not replaced;
  - no record that stands names the point in `overturns` or `takes-up`.

  So a name ends a build only while its record stands, and where the record that took a build up or overturned it is itself overturned whole, by points named from any namespace, or replaced by a record that does not repeat the name, the build is owed again (COR-076 point 4). The same holds where every record that replaced the build's record has ceased to stand. Where whether a record stands turns on a cycle of names, such as two records each naming every point of the other in `overturns`, each record on the cycle is read as not standing, so a build their names would end is owed, and its entry says the cycle was met.
- **Where a build is not owed,** the entry says why, each reason with its records: its record is proposed; its record is replaced, with each record that stands among those that replace it; it is overturned; or it is taken up, with each record that stands and names it so.
- **A name for a point that is not live** keeps its build owed: a key in a valid form that is no live point of its record, such as an id retired into another point, or any key of a record in list form. The entry says the point is not live, and validation warns of the name (COR-076 point 6). The name says a promise was made, and nothing in COR-076 point 4 ends one because its key went stale.
- **What it does not read.** The key that turns tracking on (COR-067 point 4), since a deferred build is owed whatever it says (COR-076 point 4); whether an artefact marks the point, which point 5 answers; and any issue tracker.
- **Whether its answer is whole.** In a record of the project's own at the state, front matter that does not read, or a `deferred-builds`, `overturns` or `takes-up` field or entry out of point 2's shape, may hide a build or a name that ends one. The document names each such file with its field, or with none for front matter, and says the answer is not whole. An entry of `deferred-builds` whose key is a point id and whose start is missing is still listed, with no start, so a missing start hides no build. A record received by sync whose front matter does not read can hide only a name that ends a build, so a build reads owed for it, the side a caller can act on, and the answer stays whole. What a caller does with an answer that is not whole is the caller's (ADR-043).

### 5. `pkit friction marks` answers which artefacts mark a point, or that it cannot tell

```
pkit friction marks <point>... [--at <rev>] [--json]
```

- **What it takes:** one or more points, each in the form of point 1's key, or a record's id alone for a record tracked whole. A value in no such form is a usage error.
- **What counts** for a point: each mark keyed by that point, on an artefact the state's places walk, not under an excluded path, whose file is no decision record, failing none of point 1's checks. For a record's id alone, a mark keyed by the record's id. A synced copy is never walked, so it marks nothing here.
- **A mark of the whole record, for a point,** is given apart, with its artefact, and never makes the point's verdict marked. COR-067 point 2 counts such a mark for each of the record's points in the decision debt, which the debt's own command reads from this list. A deferred build is built only once an artefact marks its point (COR-076 point 5), and it is a point of its own so that what is built of the rest never shows it built (COR-076, "Why a point of its own").
- **For each point,** one verdict:
  - **marked:** at least one mark counts. Each is given with its artefact, as `pkit friction artefacts` names it, its type, and the anchors the mark names.
  - **not marked:** no mark counts, and every file the places match at the state was read.
  - **cannot tell:** no mark counts, and some file a place matches could not be read, so it may hold a mark. This is COR-076 point 5's case where the backbone gives no answer, which a caller reads as not shown built.
- **What does not count** is listed apart, with why: a mark that fails a check of point 1, one on an artefact under an excluded path, and one on a decision record. None shows the point carried out.
- **What it does not read:** the record, so it does not say whether the point is live or the record accepted, which point 4 answers for deferred builds; friction's state, so a mark gone stale still marks, staleness being friction's and the decision debt's to report (COR-067 point 3); answer files; and history.

### 6. Both read a state alike, and print a fixed document

- **The state.** The working tree by default. `--at <rev>` reads one commit from git objects, its configuration, records and artefacts, as `pkit friction artefacts --at` reads it. Where the architecture records lie, and which files arrive as synced copies, are read from the working tree at any state, as the homes these commands call read them. A caller that compares two states, as a change's base and head, runs the command at each.
- **The document.** With `--json`, one stable document with keys sorted, its `schema_version` `1`, under ADR-097. Without it, lines for a person. Its own keys, and the values of its sets, are these, and the CLI reference states each with its meaning (ADR-097 point 6):
  - **`pkit decisions deferred-builds`:** `schema_version`; `whole`, true or false; `unread`, a list of `{path, field, why}`, `field` null for front matter that does not read; and `builds`, a list in the order of their records and points, each `{record, path, point, start, status, owed, ended, notes}`. `start` is null where none is written. `status` is the record's as written. `ended` is a list of `{by, records}`, empty where the build is owed, `by` from the set `proposed`, `replaced`, `overturned`, `taken-up`. `notes` is a list from the set `not-live`, `cycle`, `out-of-shape`.
  - **`pkit friction marks`:** `schema_version`; `unread`, a list of `{path, why}`; and `points`, one for each point given, in the order given, each `{point, verdict, marks, whole_marks, not_counted}`. `verdict` is from the set `marked`, `not-marked`, `cannot-tell`. Each of `marks` and `whole_marks` is a list of `{artefact, path, type, anchors}`, `anchors` in the layout of point 1's value. `not_counted` is a list of `{artefact, path, why}`, `why` from the set `fails-check`, `excluded`, `decision-record`.
  - **A value a caller does not know** in any of these sets reads as could not tell (ADR-097 point 3), so a verdict it does not know reads as cannot tell, and the point as not shown built.
- **Exits.** `0` when answered, an answer that is not whole or a point that cannot be told among them. `1`, with nothing on standard output, where the configuration does not read, `<rev>` names no commit, or the command runs outside a project, which a caller reads as no answer at all. `2` on a usage error.

## Rationale

**Why a mark is keyed by its point.** COR-067 puts the mark beside the anchors, and the friction block is where an artefact's anchors are. Keyed by the point, a mark is found by the point it marks, and a second mark of one point cannot be written beside the first: the reader refuses a key written twice, so that front matter does not read, which validation already reports.

**Why one form of a point, compared as written.** The resolver of record ids reads a capability's record with its slug or without, so one point could be written two ways. Two spellings of one key would hold two marks of one point, and a name in `overturns` written one way would miss a build keyed the other way. The form the specification gives an anchor's value is already the one every reader writes, so taking only that form keeps comparing as written correct, with no resolving at each comparison. The check whether an artefact anchors a point it marks resolves, since an anchor may be written however the resolver reads it.

**Why a mark holds its anchors in the anchors' layout.** A mark names a subset of the artefact's anchors. Written in the same layout, a writer copies the lines that apply, a reader compares the two by kind and value, and no reference form, such as an index into the list, goes stale when the anchors are reordered.

**Why an artefact anchors each point it marks.** A mark is a claim about the point as it reads. Friction asks an artefact again only when what an anchor stands on changes, so a mark on a point the artefact does not anchor would stay unasked when the point's text changes and the claim no longer fits it. With the anchor, a change to the point makes the artefact stale, and its revalidation is where the writer judges whether the mark still holds. Requiring the anchor keeps one list as what friction reads, rather than making marks a second kind of anchor. COR-067 point 3 lists in the debt a mark stale on one of the mark's own anchors, which a record anchor never is; whether the debt also lists a mark whose artefact is stale on the point it marks is for the record that decides the debt's command.

**Why the field's checks go beyond COR-067.** COR-067 point 1 says what a mark is and what it names, and leaves its field to an architecture record (its Implications). A check of the field's shape and of what it may name is a check of the layout this record fixes, so its severity is this record's (COR-055 point 4). Each fail here guards a case in which a mark would say something untrue without a sign: a key in another form misses its point, a mark of a point not anchored goes unasked, and a mark on a record contradicts COR-067's "a record marks nothing". The same holds for point 2's fails of a value naming the record itself, which no later record could be, and of a record's id alone in `overturns` or `takes-up`, which COR-067 and COR-076 give no meaning, since a record replaced whole is named by `supersedes`.

**Why a mark asks no revalidation.** A revalidation says the artefact's content still holds against its anchors, and a mark changes neither. What a new mark needs is a reviewer reading it against what its anchors name, which the change check's listing asks for. A revalidation as well would be an answer with nothing behind it.

**Why the names are the record's own fields.** A name is part of the choice the person accepts with the record (COR-067, "Why the name sits in the record"), as `supersedes` and `retired-points` are, so it sits among the record's own fields. The container holds the methodology's functionalities on any artefact, read by the commands of that functionality, and COR-050 already leaves the names out of what an anchor stands on wherever they sit.

**Why two shapes for four names.** A name either keys one of the record's own points with a sentence, or names another record's point. The first is keyed by id, as `retired-points` keys its ids, so the same reading checks the id against the record's points. The second is what an anchor already names, so the same lookup resolves it. Four fields with two shapes read as one family, and each field holds one kind of name, so a reader takes what it needs without telling kinds apart inside an entry.

**Why a sentence in place of the mapping for a record tracked whole.** Such a record has no point id to key, and a reserved key would read as an id. A sentence alone says the whole record needs nothing, and its type tells it from the mapping. Since the field holds one or the other, a record cannot name itself whole and name its points as well, a contradiction a field of its own would let be written. The one reader of names (point 3) is the only code that tells the two apart.

**Why order is a convention.** A fixed order lets a person find an entry and keeps a diff stable. Failing a record or an artefact on it would add a finding with nothing wrong in what is named, which `retired-points` already declines to do.

**Why a field out of shape fails, and an entry is read alone.** A name or a mark out of shape is read as nothing, so the point it meant to name or mark would count as debt, or a deferred build would go unlisted, with no sign of why. The shape is an invariant of the project's own files, which COR-055 point 1 has validation fail. COR-076 point 6 fails its own names on the same ground. Reading the other entries keeps one bad line from hiding the rest, as a mark that fails marks nothing while the artefact's other marks stand.

**Why a field out of shape makes the answer not whole.** Validation fails it, but a check of a change may run before validation does. A `deferred-builds` entry read as nothing drops a build from the list, so a caller asking which builds a change makes owed would find none and refuse nothing. Saying the answer is not whole, with the file, lets the caller hold, as ADR-043 leaves to it. An `overturns` or `takes-up` value read as nothing leaves a build owed, which errs to the side a caller can act on, and is named too, since the person mending it needs the file.

**Why a name ends a build only while its record stands.** COR-076 point 4 has the duty hold again where the record that took the point up, overturned it or replaced its record is itself overturned or replaced whole. Being superseded changes a record's status, but being overturned whole does not: an accepted record whose every point another record overturns is still `accepted`, and across namespaces naming each point is the only way to overturn one whole. Counting a name while its record is accepted would leave such a build ended for good, and a caller that refuses an unclaimed owed build would refuse nothing. The test applies to the names of overturning records too, so a chain of them is read through, and a cycle, which no single reading settles, is read as not standing, so the build stays owed and a person sees it.

**Why replacement is followed through every step.** A record that replaces a replacing record carries on what it decided, so the first record stays replaced. Reading only the first step would make each supersession of a replacing record bring back the builds of the record it replaced, and ask for claims of promises no standing record makes. A record that takes over another's `takes-up` or `overturns` names repeats them, since a name is a record's own decision (COR-067 point 2), and a successor that drops one brings the build back where a person checking its claims sees it.

**Why a name on a point that is not live keeps the build owed.** COR-076 point 4 lists how the duty ends, and a key gone stale is none of them. A retired point's text lives on in its successors, and a record in list form keeps its promise in its prose. Ending the build there would let a promise slip with only a warning. Keeping it owed makes a caller ask for a claim, while validation's warning asks a person to move the name to the live point, after which the build is listed there.

**Why the overlay is read from the working tree at every state.** The homes these commands call, the reading of records and artefact discovery, read where the architecture records lie and which files arrive as synced copies from the working tree, as the numbering check's `--head` and `pkit friction artefacts --at` do. One reading for every command keeps the answers of the numbering check, discovery and these commands from differing on which file is a record. The landing check reads them from each commit because it judges what a merge lands, which may move them. A change that moves the folder of architecture records is rare, and read with the working tree's folder at its base it finds no architecture records there, so their builds read newly owed at the head: a caller then asks for claims that already exist, and refuses nothing it should let through. Reading the overlay from each commit is a change to those homes, for every command that calls them, where one comes to need it.

**Why two commands in two groups.** The names are records' fields, read by the home of a record's points, and the marks are friction's, read by artefact discovery. Each command reads its own home, under the name of the functionality that owns it. A caller asks both at the same state, the points it wants from the first passed to the second in one run.

**Why owed reads neither the key nor the marks.** COR-076 point 4 has the duty to claim hold whatever the tracking key says. Whether a build is owed is a matter of records, and whether it is built is a matter of marks. Kept apart, a caller that needs only one asks only one, and neither answer hides the other.

**Why a whole mark is given apart.** COR-067 point 2 counts a mark of a whole record with headed points for each point until it is moved to them, in the debt it lists, and warns of it. COR-076 makes each deferred build a point of its own, so that a part built now cannot show a part built later as built, and point 5 counts a deferred build built only once an artefact marks its point. A whole mark counted in the verdict would release a hold on a deferred build because a page marked its record whole. Giving it apart lets the debt's command count it as COR-067 says, and keeps the verdict to marks of the point.

**Why the lookup reads no friction state.** COR-076 point 5 counts a build as built once an artefact marks it, the sign on which the debt stops listing it. Staleness is reported where friction reports it, and a stale mark is listed in the decision debt. Reading no history also keeps the lookup as quick as discovery, for checks run at every merge.

**Why one mark settles a point, and only a full read settles none.** A mark found is a mark, whatever else could not be read. That nothing marks a point holds only where every file that could mark it was read. Saying "cannot tell" there keeps a caller from reading a gap as an answer, which COR-076 point 5 forbids.

**Why the documents' keys are fixed here.** A caller in another component is built against them, and a key means one thing for good once it ships (ADR-097 point 5). Fixing the keys and the values of each set here lets the command and its callers be built apart, against one statement, which the CLI reference then carries.

### Alternatives considered

- **Marks as a list of entries, each naming a point and its anchors.** Not taken. A list lets one artefact mark a point twice, which validation would then have to refuse, and a reader would look a point up by searching rather than by key.
- **A mark names its anchors as a deferral does,** each by kind and value in an entry of its own. Not taken. A deferral names one anchor, a mark several, and the anchors' own layout lets a writer copy them.
- **A mark counts as an anchor on its point,** so no record anchor need be written. Rejected: friction would read anchors from two fields, and what an artefact stands on would no longer be one list.
- **A functionality block of its own for marks.** Rejected: COR-067 puts the mark beside the anchors, and two blocks would split what friction reads under one name.
- **Keys and names compared after resolving,** so a capability's record may be written with its slug. Not taken. Every comparison would call the resolver, and two spellings of one key could still both be written.
- **The names in the methodology's container,** as a block of their own. Rejected, as "Why the names are the record's own fields" says.
- **One field holding every name,** each entry giving its kind. Not taken. A kind inside each entry is a second key for a reader to check, and the flat fields sit as `supersedes` and `retired-points` do.
- **A field of its own for a record tracked whole that needs nothing,** such as `nothing-to-carry-out-whole`, so each field has one type. Not taken. It would let a record be named whole and by its points at once, a contradiction needing a check of its own, and it adds a fifth field for the case only a record in list form or with no points meets. The one reader of names tells the two types apart.
- **A name written in the point's section,** such as a line under its heading. Rejected: COR-067 and COR-076 put names in the front matter, and a line in the section would be text the point's anchors stand on.
- **A name counts while its record is accepted.** Rejected, as "Why a name ends a build only while its record stands" says: a record overturned whole stays accepted.
- **A name on a point that is not live ends its build,** or the build is listed under the points that took its text, followed through `retired-points`. Not taken. The first lets a promise slip on a stale key. The second would list a build under points no claim names, since a claim names the point as the record's name keys it, and a retired id may go to several points or none; the name is mended to the live point instead.
- **A mark of the whole record makes a point's verdict marked.** Rejected, as "Why a whole mark is given apart" says.
- **One command answering both,** each deferred build with its marks. Not taken. It would tie the records' reading to discovery for a caller that needs only one, and the lookup serves points that are no deferred build, such as the decision debt's.
- **A key for owed that follows the tracking key.** Rejected by COR-076 point 4.
- **A lookup that leaves out a stale mark.** Rejected, as "Why the lookup reads no friction state" says.
- **A lookup that answers "not marked" over a read that was not whole.** Rejected, as "Why one mark settles a point, and only a full read settles none" says.
- **The overlay read from each commit,** as the landing check reads it. Not taken here, as "Why the overlay is read from the working tree at every state" says: it is a change to the homes these commands call.
- **The documents' keys left to the CLI reference.** Not taken, as "Why the documents' keys are fixed here" says.

## Implications

**This change lands this record, and builds nothing.** Each build below is work of its own, which rests on this record once it is accepted.

- **COR-050 is refined in place for marks,** citing COR-067 and this record, in the change that builds marks, before or with the schema gaining the key: its point 1 names `marks` among the friction block's keys, an artefact's marks each naming a point and anchors of its own, and its change check lists each mark added or removed for the reviewer (COR-067's Implications). A person accepts the refinement in that change. COR-050 decides the key's name, and this record the entry's layout; the reference of the backbone's files states both.
- **The decision-record specification** states the four names in its Schema, with the example of point 2, says in "Writing a record" to name each deferred build with its start, says in "Checking a record's points" what validation fails and warns of, and lists a change to the names among an accepted record's edits in "Checking a change's numbering". **Validation's member for decision records** and **the check of a change on records** check the names as point 2, COR-067 point 2 and COR-076 point 6 say, through the home of a record's points.
- **A name added to an accepted record alone** is listed among that record's edits by the numbering check, whose list a landing command shows the person. It is not among what the landing check lists as made accepted, since its record was accepted before. A person accepts it in that change, and the delegate never does (COR-067 point 2, [COR-072](../../../.pkit/decisions/core/COR-072-delegation-levels.md)). The work that builds the names keeps such a name from passing on a delegate's acceptance.
- **The container's schema and the reference of the backbone's files** gain `marks` in the friction block. **Artefact discovery** reads it, **`pkit friction artefacts`** gives each artefact's marks within its version, **validation's friction member** checks them as point 1 says, and **the change check** lists each mark a change adds or removes for the reviewer. Friction's documentation says how an artefact declares a mark.
- **The CLI reference** documents `pkit decisions deferred-builds` and `pkit friction marks`, the keys and sets of their documents as point 6 fixes them, and their exits, as points 4 to 6 decide them.
- **The authors of records and the reviewer of a record's disciplines** write and check the names in the fields of point 2.
- **The command that lists the decision debt, the tracking key, and the lookup from a path to the points its marks carry out** are decided by a record of their own, which reads the fields this record fixes and the computation of point 3. It decides whether the debt lists a mark whose artefact is stale on the point the mark names.
- **No migration.** An artefact's friction block and a record's front matter gain optional fields, and no installed state changes shape.
- **No accepted record is edited** by this record.
