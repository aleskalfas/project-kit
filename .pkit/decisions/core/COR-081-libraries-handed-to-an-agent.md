---
id: COR-081
title: A project may hand the choice of its libraries to an agent it names
status: accepted
date: 2026-12-23
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the person may name an agent, the *chooser of libraries*, to choose the project's libraries within bounds they set once. A library it approves needs no record of its own. Instead, the change that adds it adds a line to the project's *table*, one file listing each library chosen this way with one reason and what it beat, and the person reads there what was chosen in their place. Where the person also lets changes merge without them, a change to the files that declare and lock dependencies may merge without them too, once a check of every package it brings in passes and the reviewers approve. The packages the project's own checks run on, and the libraries the person keeps, stay the person's. A project that names no chooser changes nothing.

Say the person names the architecture agent, allows permissive licences only, keeps databases for themselves, and lets changes in the project's code merge without them. A change needs to read spreadsheets. In its design, the chooser approves a library, and the change adds its line to the table. The check finds the package real, a week public, free of known vulnerabilities and permissively licensed; the chooser and the merge reviewers approve the change's last commit, and it merges. The person reads the line afterwards. A change that wants another database, or a newer version of the test runner, stops and asks.

## Context

[COR-065](COR-065-records-and-projection.md) point 3 has a library start with an accepted record, and [COR-072](COR-072-delegation-levels.md) point 7 keeps the dependencies a project declares and locks on the floor at every level. Each library comes before a person twice, and is accepted unread both times, since judging a library takes knowledge of what else exists that the person may not have.

## Decision

**The person may name a chooser of libraries and the bounds it works within. At answer or higher, a library it approves within them needs no record of its own, and its line in the project's table records the choice. At land or higher, the parts of the files that declare and lock dependencies are freed from the floor for a change whose every changed package a stated check passes.**

### 1. The person declares the chooser and its bounds

- **The chooser.** The person's declaration in the delegation setting (COR-072 point 8) may name a *chooser of libraries*, the *chooser* in this record: a role, tested as COR-072 point 8 tests the others. A chooser that is the delegate counts as none.
- **Its bounds.** The licences allowed, every licence failing where none is listed; the minimum age of a version, seven days where none is stated; the libraries that stay the person's, by name; and kinds of library that stay the person's, in words.
- **Its places.** Where the project keeps its table (point 3), and, for each file, the parts point 5 frees.
- **Changing them.** Any change to the chooser, its bounds or its places is a change to a role, held and shown as a raise is (COR-072 point 8). Without a chooser, no library is chosen under this record and point 5 frees nothing.

### 2. The chooser decides a library within the bounds

- **At answer or higher.** This record places the choice of a library at answer (COR-072 point 13). Where the files that would declare it take answer or higher (COR-072 point 3), and the delegation hands anything on there, so a delegate is named (COR-072 points 2 and 8), the chooser decides a library within the bounds, and the library needs no record of its own. Elsewhere, or with no chooser declared, a library starts with its record (COR-065 point 3).
- **A direct dependency.** The chooser decides a package the project's files name. The packages it brings in are only checked (point 4). A library that also fixes an interface or a format others use stays a record's, and on doubt it is the person's.
- **Decided before work rests on it,** and never in a change the chooser authors. That approval decides the choice, as COR-072 point 6 has an acceptance come before work rests on a record.
- **Confirmed at the merge.** A change that adds a library chosen under this record, with its line in the table, carries the chooser's approval of the head it merges, a verdict that rests on no other session's word, as COR-072 point 5 counts a reviewer's; the approval given before work began counts for nothing there. At land, the component that merges requires it among the change's reviewers. Below land, the person who authorises the merge reads it. A library that starts with its record needs none.
- **No approval, no choice.** A library the chooser does not approve is outside this record: the author leaves it out, or it starts with its record, which the person accepts. The chooser refuses nothing in its own right.
- **What checks the choice.** The chooser judges whether the project needs the library and whether it fits. The check of point 4 judges each package. At land, the merge reviewers (COR-072 point 8) judge the change, and below land the person who authorises its merge does.

### 3. The table records each choice

Each library the chooser approves takes a line in the project's table, in the change that adds the library: the library, the need it serves, one reason, what it beat, the chooser, and the level and the area that let it. The chooser may also approve a line for a library the project's files already name. The line is the record COR-072 point 12 keeps of a decision made in the person's place. The component that runs the check of point 4 decides the table's format. The table configures nothing: it is neither a decision record, nor configuration of the backbone or of a component, nor a convention the reviewers judge by, and adding a line to it holds no change on the floor.

### 4. The check

A check reads each package the change adds to the *locked set*, the packages the project's lock files pin, and each package in it whose version the change moves. Packages that other packages bring in are read too. It passes only where each package, at least:
- exists under exactly the name the project's files give;
- where the change adds it to the locked set, has a name that is no near-spelling of a more used package's, by a measure the component that runs the check states;
- has had its version public for the bounds' minimum age;
- has no known vulnerability at that version;
- carries a licence the bounds allow;
- is no library the bounds keep for the person by name;
- is no *check tool*, a package the project's files declare for running its checks or its tests rather than for its own code, nor any package a check tool brings in, since those stay on the floor as the code that runs the checks (COR-072 point 7);
- declares no plugin into a check tool, and is loaded by no check tool whose configuration does not name it.

It fails where it cannot read a package, or a source it reads, such as a registry or a list of known vulnerabilities. A failing check frees nothing: the change waits for a person, as it did before.

### 5. The dependency declarations, freed at land

- **What the declaration frees.** For each file, the keys it frees, such as a manifest's dependency tables, or the whole file, which it may name only for a lock file holding nothing but locks.
- **Read without a language.** The backbone reads the freed keys by the file's generic format, knowing no language. It reads the declaration at the state the change lands onto and at the change's merge, and frees only what both free (COR-072 points 5 and 7).
- **Where it counts.** A change is not held for the freed parts only where all of these hold: its files take land or higher; it alters nothing else on the floor; every package it changes comes from a registry the check reads, so vendored code stays on the floor; and the component that merges reads a passing result of the check for the head it merges.
- **Versions too.** A new version of a library with a line in the table is freed under the same check, and needs no approval of the chooser. Replacing a library is choosing another.
- **At few and off.** No floor holds a file there, so nothing needs freeing, and COR-082 point 2 says when a change that takes something from outside waits for a person (refinement per COR-082).

### 6. The person is told, and may overrule

Each library the chooser approves is recorded by its line (point 3), and each merge point 5 lets through as COR-072 point 12 records a merge. The words COR-072 point 11 shows once in each clone (refinement per COR-084) name the chooser, its bounds and the parts point 5 frees. The person may overrule a library, which becomes work to replace it, narrow the bounds, or remove the chooser.

## Rationale

**What guards the merge.** The check and the reviewers. The chooser keeps the project to libraries it needs and that fit; it is no security boundary. The minimum age lets reports of a hijacked release arrive first. A release compromised and unreported for longer gets past it, as it would past a person's look.

**Why the floor may be narrowed here.** COR-072 rejected a floor the person narrows, because a change could rewrite what checks it. The freed parts are keys read from the diff, never a judgement of what a change does, and a check tool, or a package that plugs into one, fails the check and stays the person's. A library the project's own code runs under its tests is judged by the check and the reviewers, as that code is. Once point 7's floor no longer holds these parts, no question point 7 keeps is placed here (COR-072 point 13).

**Why answer, and land for the merge.** Choosing a library merges nothing. Below land the person still sees each library at the merge, without a record to accept. The merge itself is freed only where the person already lets changes merge without them.

**Why the chooser refuses nothing.** Its missing approval leaves the library to its record and the person, as a withheld verdict leaves a merge to a person, so the chooser's judgement holds nothing the person cannot decide.

**Why version changes are freed too.** A library with a line in the table needs no new choice to move version, and most fixes for known vulnerabilities arrive that way.

### Alternatives considered

- **Keep the floor, drop only the record.** Not taken: the person would still judge at each merge what the check reads better.
- **The delegate accepts a record per library, at accept.** Not taken: a record carries at length what one line carries, and accept hands on whole kinds of record, not libraries alone.
- **Hold every change to a lock file.** Not taken: most library changes would wait. Only the packages the checks run on are held.
- **Any kind of choice, not only libraries.** Not taken: only libraries are in view ([COR-007](COR-007-pattern-extraction.md)).
- **A reader of each language decides the freed parts.** Rejected: the backbone would run a capability's code, and the floor would no longer be read from the diff.
- **A capability's record naming a chooser for every project.** Rejected: no person in the adopting project agreed.

## Implications

- **Edits to accepted records,** made once a person accepts this one ([COR-066](COR-066-accepted-before-landing.md) point 5):
  - **COR-065,** overturned in part. Its note gains a second line: *"**Partially superseded by [COR-081](COR-081-libraries-handed-to-an-agent.md).** Where the files that would declare a library take answer or higher and a delegate is named, a library the chooser of libraries a person declared approves within its bounds needs no record of its own; its line in the project's table records the choice. Overturned, for such a library: point 3's first sentence and its example "a library", and the plain-terms summary's "such as a library … starts with its record". Every other choice stands, a library chosen any other way, or at ask, among them."*
  - **COR-072,** overturned in part. It takes the note: *"**Partially superseded by [COR-081](COR-081-libraries-handed-to-an-agent.md).** At land or higher, a change to the parts of the files that declare and lock dependencies that the person's declaration frees is not held for them, where it alters nothing else on the floor, every package it moves comes from a registry the check reads, the merging component reads a passing result of a check of every such package for the head, and a library it adds carries the chooser's approval of that head. Overturned, for those parts: point 5's "alters no file on its floor"; point 7's "A change that alters a file on the floor waits at its merge for a person at every level, whatever it means", "the dependencies it declares and locks", "Nothing narrows it" and "The setting may add files to the floor, and take none away"; and the rejected alternative "A floor the person may narrow". Every other choice stands, the floor's other roles and the check tools among them."*
  - **COR-072 point 1,** refined: *the setting also holds the chooser of libraries, its bounds, the place of its table and the parts it frees (COR-081).*
  - **COR-072 point 5,** refined: *at land, a change that adds a library chosen under COR-081 needs, among its reviewers, the chooser's approval of the head (COR-081 point 2).*
  - **COR-072 point 8,** refined: *the chooser of libraries, its bounds, the place of its table and the parts it frees (COR-081) join what the person declares; the chooser is a role tested as the others are, a chooser that is the delegate counts as none, and a change to any of it is a change to a role.*
  - **COR-072 point 9,** refined: *validation also fails a chooser that names no agent of the project.*
  - **COR-072 point 11,** refined: *the words also name the chooser of libraries, its bounds and the parts it frees (COR-081).*
  - **COR-072 point 12,** refined: *a library a chooser approves (COR-081) is recorded by its line in the project's table, which names what was decided, what decided it, and the level and the area that let it.*
  - Each refinement takes *(refinement per COR-081)*.
- **Edit to a rule,** RS-OPS-023, after "Nor does a choice an accepted record already makes.": *Nor does a library your project's chooser of libraries approves within its bounds, where its delegation hands that choice on: add its line to the table (COR-081).* It relaxes what the rule asks, which needs no new major version of its set (COR-051 point 7), and its anchors gain COR-081 points 2 and 3. The rules file is at its budget, so the person accepting this record accepts a raise of the budget by the words the sentence adds (COR-069 point 4).
- **The agent named as chooser** says in its definition that it plays the role and reads this record, as COR-072 asks of each agent it names.
- **Documents that state what changes,** such as the decision-record specification's statement of COR-065 point 3, show the lag until the build lands (COR-065 point 6).
- **An architecture record,** by the architect, realizes point 5: the declaration's shape, the freed keys and their generic reading, the reading at the base, and the tie to the check's result.
- **Built by planned work:** validation of the declaration, the backbone's reading of freed keys, and a capability's check. Point 5 frees nothing before the floor's own declaration can be read (COR-072 point 7), which is the order of the work, not a deferred build.
- **No migration:** no file a project owns changes.
