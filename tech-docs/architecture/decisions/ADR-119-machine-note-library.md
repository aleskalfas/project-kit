---
id: ADR-119
title: The machine-note library lives in project-management's code, below the seams that judge each note
status: proposed
date: 2026-12-11
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** [project-management:DEC-101-machine-notes-one-mechanism] has every note project-management's commands read in the tracker written and read through one mechanism. This record decides where its library lives and how it fits the code around it. It lives in project-management's own library code, not in the backbone, so the Tasks that build on it need a version of project-management and no backbone floor. It sits below the seams that already own each kind of note, such as the ownership seam that judges a claim, and offers them building blocks only: the parser, the checks, the escaper and the writers. Each seam keeps deciding what a note means and whom to trust. One registry, a schema of project-management's own, lists every kind of note, and tests built from real old notes hold every move onto the library to the answers the readers give before it.

Say the trip planner's build of "Cache flight prices" ends and its hand-back is posted. The build command writes the hand-back through the library's writer for that kind; every checkout reads it through the library's parser; and the seam that decides whether the build's commits may start programs judges it, as it did before. A newer pkit's hand-back that this checkout cannot read reaches that seam as an unreadable note of that kind, not as nothing, so the seam holds the programs back.

## Context

- **What the record above decides.** DEC-101 gives the mechanism one grammar, one parser for every form, a writer for each kind, a shared check of whose comment counts as the person's decision, a check against a record copied or quoted from another comment, an escaper of typed words, and a reader of a label's mark. It leaves where they live, and how they meet the seams, to this record (DEC-101 point 1).
- **Seams already own the notes.** The ownership seam is the one code that judges a claim ([ADR-041](ADR-041-instance-ownership-substrate-contract.md) point 1, [project-management:DEC-086-owner-summary] point 8), and builds and reads every owner summary ([ADR-108](ADR-108-owner-summary-reads.md) point 4). The state-issue seam is the only reader of a state issue ([ADR-071](ADR-071-state-issue-seam.md)). The provenance footer has one seam that strips and reissues it ([ADR-037](ADR-037-provenance-write-path-contract.md)), and an issue's waits one seam that reads them ([ADR-109](ADR-109-issue-waits-read-write.md)). Each also decides whose comment it trusts.
- **Each seam parses on its own rules.** Several kinds share the grammar's spelling, but one refuses an extra field, one gives up on a duplicate field, one takes the first of two, and one takes fields in any order. A newer version reads as nothing in the audit-log parser, before the parser reads the event's type, which is what keeps the ownership fold and the build hand-back open on a newer note (DEC-101 point 6).
- **Who reads the notes.** project-management's scripts read and write them. software-engineering counts the person's answers and rulings on a piece only as the tracking role counts them ([software-engineering:DEC-014-design-round-limit] point 5). The backbone's channel for reports upstream writes a marker of its own in another repository. The backbone imports no capability, and project-management's scripts run self-contained from the project's tree, importing nothing from the backbone's installed runtime ([project-management:DEC-017-prerequisites-bootstrap-migrate-discipline]); a capability reaches the backbone's code only through its commands ([ADR-057](ADR-057-backbone-engines-and-command-limits.md) point 1).
- **The rendering half is open.** [ADR-054](ADR-054-comment-render-seam.md), proposed, has every comment composed through one render seam. It binds nothing, so this record rests on none of it.

## Decision

**The library lives in project-management's own library code, below the seams. It offers primitives, never verdicts: each seam keeps its sole writer, its sole reader and its trust decision, and calls the library for parsing, checks, escaping and writing. One registry, a schema of the capability's own, lists every kind. An unreadable stamp is a value of its own, carrying its kind and event type. Tests from real old notes and frozen copies of the readers hold every move.**

### 1. Its home is project-management's library code

- **Not the backbone.** Every reader and writer of these notes is project-management's, and the notes live in the tracker project-management provides. Each computation has one home ([ADR-057](ADR-057-backbone-engines-and-command-limits.md) point 2), and a capability reaches the backbone's code only through its commands (ADR-057 point 1), so a library in the backbone would serve project-management's scripts only by a command per parse or check, for code no other component runs. A shared code home would need a record of its own, as [ADR-003](ADR-003-permission-core-code-home.md) decided one for the permission core. So the Tasks that build on the library, the walking skeleton's build records, the step-back and escalation records and their label among them, need a version of project-management and declare no backbone floor.
- **The backbone's report channel keeps its own reader.** It writes into a fixed repository other than the project's, grants nothing, and the backbone cannot import a capability, so it is no second home.
- **When it moves.** The library moves to a home more than one component imports only once code outside project-management must parse, build or check one of its notes itself. DEC-101 point 9 keeps that from happening: project-management alone writes the notes, and another capability only reads them, by running the reader command project-management fills its point with, which runs the library, so it never imports it.

### 2. Below the seams: primitives, never verdicts

- **What it offers:**
  - a parser that returns every stamp in a text, each earlier form of a kind, and an explicit *unreadable* value, never nothing, each kind parsed by its own rules, moved in unchanged; the audit-log facility's builder and parser become the library's writer and parser of the audit stamp;
  - a reader of lines that knows fenced code;
  - trust primitives: the account's own and unedited, the author against a login, the account's kind, whether a comment is a free-form note, the write check moved unchanged out of the state-issue seam, which then calls it from the library, and DEC-101 point 4's decision-author check built on it. Each comparison of two accounts calls the backbone's comparison of accounts through its reading command, and keeps no copy of it ([ADR-094](ADR-094-acting-account-reading.md) point 3);
  - DEC-101 point 5's frame check and narrow quarantine, and its comparison of a record with the first comment that carries it;
  - the escaper of typed words (DEC-101 point 7);
  - a writer for each kind, which builds the note's exact bytes for its seam to post;
  - a helper for a body's regions, which finds, replaces and strips one;
  - the reader and the writer of a label's mark.
- **What reads GitHub.** The trust primitives read GitHub. The parser, the reader of lines, the frame check, the escaper, the writers and the region helper read no GitHub and import nothing that does, so a function that must read none, such as the state-issue marker's (ADR-071 point 6), can call them.
- **What it does not.** It answers no question of meaning: not whether a Task is claimed, an answer stands or a build waits. Each seam calls the primitives it needs, then applies its own filter and its own fold: the ownership seam still judges a claim (ADR-041 point 1, DEC-086 point 8), and the state-issue seam still reads a state issue (ADR-071), its points 1, 3 and 6 refined so it calls the library (Implications). The decision-author check reports facts GitHub keeps about a comment; the seam that calls it decides what a passing comment counts as.
- **The folds take the narrow quarantine.** The ownership fold and the state-issue seam pass over every event in a comment the free-form comment command closed with its marker (DEC-101 point 5), through the library, before their own filter.
- **Each seam stays the sole writer of its kind.** A seam that writes a note builds it through the library's writer for that kind, and no other code writes that kind. ADR-041 point 3's sole constructors stand, now calling the library.

### 3. One registry lists every kind

- **Where.** A schema of the capability's own, the registry of machine-read notes, added through the schema procedure. Not the audit-log schema, since a label's mark, a body's region, the state-issue marker and the verdict marker are no audit events ([project-management:DEC-044-audit-log-facility]); and not the comment house style's, which is about presentation alone.
- **What it holds,** for each kind: its name, its spelling and its version, its reader category (DEC-101 point 6), the hidden lines a released writer of the kind writes after its stamp, which the frame check accepts, and the readers that match it, a prompt that names its marker among them. It also holds the bare markers the comment commands let through (DEC-101 point 7), each with the reader of it, if any, and when that reader ends.
- **Read at run time by the library alone, and by tests.** The library's frame check reads from it each granting kind's released hidden lines, and the comment commands' refusal, through the library, its bare markers let through, so no command keeps a copy of either. The seams never read it and keep deciding in code; a test reads it to fail a seam whose reader does not behave as its declared category says.
- **A kind another capability declares** is declared in that capability's own files, its type carrying the declaring capability's prefix, and reaches the registry through `<methodology>::work-tracking:note-kinds`, the tracking role's data point project-management accepts (DEC-101 point 9).

### 4. Nothing below the provenance footer

The region helper writes nothing after a body's provenance footer, and reads nothing there as a region, so the footer's seam may keep stripping from its first line to the body's end (ADR-037).

### 5. An unreadable stamp is a value of its own, and carries its kind

- **The value.** Where a stamp's version is newer than the parser knows, a field its kind refuses stands in it, or it cannot otherwise be read, the parser returns it as unreadable, with its kind, and, for an audit stamp, its event type where that field can be read. A seam can then hold on an unreadable note of a kind it restricts by.
- **The ownership seam's reading.** An unreadable ownership stamp from the author the fold trusts is a claim the fold cannot judge, which counts for no one and frees nothing (ADR-041 point 1, as extended below).
- **The state-issue seam's reading.** An unreadable state-issue stamp from an author who may write makes the read incomplete, and the outcome names the cause, an upgrade, as ADR-071 point 3 has a read it cannot complete; from an author who may not write it is passed over (ADR-071 point 3, as refined below).
- **From the holding release.** The seams read an unreadable stamp so from project-management's holding release (DEC-101 point 6). Code before it reads a later version as no event, so the rule against a new version stands until no clone that writes runs such code (ADR-108 point 3, as refined below).

### 6. Old notes are the tests' input, and the readers before the move their oracle

- **A corpus of real old notes,** one or more of each form a released pkit wrote, every tail a granting kind was ever posted with among them. It is gathered from the writers' own history in the repository, each form taken from the code of the released tags that wrote it and kept with that tag and writer, never scraped from a tracker. The registry's list of each granting kind's released hidden lines is generated from it, so the frame check accepts every tail ever released.
- **The readers frozen as oracles.** Each reader's pattern before its move is kept in the tests. A reader moved onto the library gives the oracle's answer on the whole corpus, save for the behaviour changes DEC-101 point 3 names, whose tests name each case they now treat otherwise. Each writer moved onto the library writes the oracle's bytes, save DEC-101 point 3's two additions, listed by writer.
- **Every literal is registered.** A test over every capability's scripts, agent definitions and prompts finds each hidden pkit literal and each prefix a reader matches by, and fails where one is missing from the registry, where one is written outside the library save named exceptions, or where code outside it calls GitHub's endpoint for an account's permission on the repository, which only the write check calls.

## Rationale

**Why project-management, not the backbone or a shared home.** The library's readers and writers are all project-management's, so a home elsewhere adds an import boundary and moves nothing. Hoisting it for software-engineering would hand that capability the primitives, and it would then build its own fold of the person's answers: two codes counting one answer, which DEC-014's "only as the tracking role counts" would rest on keeping in step. The reader command project-management fills that capability's point with keeps one counting code (DEC-101 point 9).

**Why primitives below the seams.** Accepted records give the seams their judgements: the ownership seam is "the one code that judges a claim", and the state-issue seam the only reader of a state issue. A library that answered "the trusted claims on this issue" would move those judgements out of them, overturning both. Primitives move only the mechanics every seam repeats, and leave each seam's decision where its record put it; the edits to ADR-071 below say only where its mechanics now come from, and how it reads a stamp it cannot read.

**Why each kind keeps its own parse rules.** One parser with one set of rules would change what some reader counts on notes already posted. Moved in unchanged, each kind's rules keep every old answer, and the oracles prove it.

**Why an unreadable value, not nothing.** A reader that restricts must know an unreadable note is there, and of its kind, to hold on it; nothing reads the same as no note, which is what leaves the ownership fold and the build hand-back open.

**Why a registry of its own, read by the library and the tests.** A kind's category and released lines are facts a test can hold the seams to, and a new kind registered there is seen by the test that finds every literal, so a reader cannot quietly grow outside the mechanism. The frame check and the refusal need the released lines and the markers let through when they run; reading them from the registry, through the library, keeps one list where a second copy could drift. Most kinds are no audit events, so the audit-log schema would hold them only by stretching what it is.

**The cost.** Every existing reader and writer is touched once, with a test corpus to gather and keep. A component outside project-management that one day needs a note's parser waits for the library to move, through a record of its own. One state-issue stamp of a newer version, from an author who may write, leaves every clone on code from the holding release that cannot read it unable to confirm its seat ([project-management:DEC-059-topology-of-seats] point 6) until it upgrades; this is rare, since ADR-108 point 3 takes no new version while older writers live, and it fails closed, where reading the stamp as nothing would let a clone write past a holder it cannot see.

### Alternatives considered

- **The library in the backbone.** Not taken: project-management's scripts would reach the backbone's code by a command per parse or check, for code only they run.
- **A library both project-management and software-engineering import.** Not taken: two folds of the person's answers, as the Rationale says.
- **A library that answers which notes are trusted.** Not taken: it would move the seams' judgements out of them.
- **One parser with one set of rules for every kind.** Not taken: it would change what some reader counts on notes already posted.
- **The registry in the audit-log schema.** Not taken: a label's mark, a body's region, the state-issue marker and the verdict marker are no audit events.
- **The registry in the comment house style's schema.** Not taken: that schema is about presentation, and nothing in it is read to decide.
- **The state-issue seam reading an unreadable stamp as no event.** Not taken: a newer clone's claim would read as nothing on older code, and a clone could take a seat another holds.

## Implications

- **Accepted with** [project-management:DEC-101-machine-notes-one-mechanism], whose points it places; nothing rests on either until both are accepted.
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown to that person first, and accepted with it (COR-066 point 5). The person authorised them by their choices that every note goes through one library and that a note a copy cannot read never widens what its reader lets happen:
  - **ADR-108 point 3,** refined: in its bullet "No new version.", "The stamp's parser reads a stamp of a later version as no event, for both seams' events, and the ownership seam's reader of events reads only the fields it knows." reads *On code before project-management's holding release ([project-management:DEC-101-machine-notes-one-mechanism] point 6), the stamp's parser reads a stamp of a later version as no event, for both seams' events. From that release on, the ownership seam reads one from the author its fold trusts as a claim the fold cannot judge ([ADR-041](ADR-041-instance-ownership-substrate-contract.md) point 1, as [ADR-119](ADR-119-machine-note-library.md) point 5 extends it), and the state-issue seam reads one from an author who may write as a read it cannot complete, naming an upgrade as its cause ([ADR-071](ADR-071-state-issue-seam.md) point 3, as ADR-119 point 5 refines it). The ownership seam's reader of events reads only the fields it knows (refinement per ADR-119 point 5).*
  - **ADR-041 point 1,** extended: after "those that point 7 lists for a project with a topology (refinement per [ADR-094](ADR-094-acting-account-reading.md))." it adds *The claims it cannot judge include an ownership stamp it cannot read, a later version's among them, from the author it trusts; one from any other author is ignored, as any stamp of theirs is. The fold passes over every event in a comment the free-form comment command closed with its marker ([project-management:DEC-101-machine-notes-one-mechanism] point 5) (refinement per [ADR-119](ADR-119-machine-note-library.md) points 2 and 5).*
  - **ADR-071 point 1,** refined in two bullets:
    - **"The module.":** after "No other code reads a state issue's log, builds its marker or writes its description." it adds *The module builds and parses them through the machine-note library's writers and parser, as its primitives, which is no other code building or reading them (refinement per [ADR-119](ADR-119-machine-note-library.md) point 2).*
    - **"The guard":** "no code outside the seam and the shared builder builds" reads *no code outside the seam, the shared builder and the machine-note library's writers builds*.
  - **ADR-071 point 3,** refined in two bullets:
    - **"What counts.":** after "The seam judges the stamp first, and asks about an author only for a comment that carries one." it adds *An audit stamp the machine-note library reads as unreadable, a later version's among them, whose event type is a state-issue event's or cannot be read, is judged as a stamp too: from an author who may write, it makes the read incomplete, and the outcome names the cause, an upgrade; from an author who may not write, it is passed over. A stamp in a comment the free-form comment command closed with its marker counts for nothing ([project-management:DEC-101-machine-notes-one-mechanism] point 5) (refinement per [ADR-119](ADR-119-machine-note-library.md) points 2 and 5).*
    - **"Who may write, where the gate is open":** "The seam asks GitHub once for each such author in a run, and the run keeps the answer." reads *The seam asks through the machine-note library's write check, which asks GitHub once for each such author in a run, and the run keeps the answer (refinement per [ADR-119](ADR-119-machine-note-library.md) point 2).*
  - **ADR-071 point 6,** refined: in its bullet "The function.", "No other code parses the marker, and the marker is no event, so the fold passes over it." reads *No other code parses the marker, save the machine-note library's parser, which the function calls and which parses it by the marker's own rules and reads no GitHub; the marker is no event, so the fold passes over it (refinement per [ADR-119](ADR-119-machine-note-library.md) point 2).*
- **ADR-054 is not edited here.** It is proposed and binds nothing; its revision, where its render seam goes ahead, cites this record for the reading half.
- **The library Task** DEC-101 names builds points 2 to 6 here, with no change of behaviour: the library, the registry, the corpus and the oracles. The collection of the kinds another capability declares is the tracking role's Task, which DEC-101 names. The seams' moves onto the library are the Tasks DEC-101 names after it.
- **No surface change and no migration** from this record: the library is internal code, and the registry is a schema the capability alone reads, which no project fills.
