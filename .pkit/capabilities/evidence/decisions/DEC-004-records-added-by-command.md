---
id: DEC-004
title: A record is added through a command that writes it whole or not at all
status: accepted
date: 2026-11-29
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** `pkit evidence add` adds one evidence record to a scope's `evidence.yaml`, reading its excerpt from standard input. It writes into the scope the directory named lies in, or starts a file there where no scope holds it. It refuses a slug the scope already holds and a record the schema rejects, and then writes nothing. It adds the record at the end of the list and leaves the rest of the file as it stood. Before it replaces the file, it reads back what it is about to write, and writes nothing unless the new record reads back as given and every other record reads back unchanged. Several runs at once on one file each keep their record. Given several records in one call, it writes all of them or none, and a record the scope already holds unchanged counts as written. It fetches nothing and does not check the excerpt against its source. An author can still edit the file by hand. The command serves anyone who records evidence, and an agent that may write only through commands most of all.

## Context

A record reaches `evidence.yaml` today only by an edit of the file, which the capability's skill walks an author through ([evidence:DEC-002-evidence-record-schema]). Nothing checks a record until the validator runs ([evidence:DEC-003-validation-model]), so a duplicate slug or a missing field is found later than it was made.

Some agents write only through commands, their grant withholding every tool that edits a file. An agent that researches on the web and records what grounds each claim is one, and several such agents may record into one scope at the same time.

## Decision

**The capability ships `pkit evidence add`, which adds one record, or several all or none, to a scope's `evidence.yaml`, checked against the record schema and read back before it writes, and writes nothing where it refuses.**

### 1. What it writes

- **One record** the record schema accepts ([evidence:DEC-002-evidence-record-schema]).
- **The excerpt from standard input,** exactly as it arrives, its line breaks, spaces and final newline included. The other fields are options of the command.
- **Into the scope the directory lies in.** Named a directory, the command writes into the `evidence.yaml` of the scope that directory lies in, by the placement rule of [evidence:DEC-002-evidence-record-schema]. Where no scope holds the directory, it starts `evidence.yaml` there, with the schema's current version and the one record.
- **At the end of the list, and nothing else.** The rest of the file stays as it stood, its order, comments and formatting included, so a diff shows the one record. Where that cannot be done without rewriting records the file holds, it refuses.
- **Read back before it writes.** It writes nothing unless the new record reads back equal to what it was given and every earlier record reads back unchanged.
- **Runs at once each keep their record,** and a reader never sees half a file.
- **Several in one call, all or none.** Given several records as one document on standard input, it writes all of them or none: where it would refuse one, it writes nothing.
- **A record already held unchanged counts as written,** so a call sent again writes nothing new and refuses nothing.
- **It says what it wrote:** the slug, and the file it wrote it into.

### 2. What it refuses

It refuses each of these, writes nothing and says why:

- a slug the scope already holds for a record that differs from the one given, naming the slug;
- a record the schema rejects, such as a slug outside the form [evidence:DEC-001-citation-discipline] fixes or a required field missing;
- an empty excerpt;
- a scope's `evidence.yaml` it cannot parse, or whose `schema_version` it does not know;
- a file it could add to only by rewriting the records it holds;
- a text that does not read back as point 1 says.

### 3. What it leaves alone

- **The source.** It fetches nothing, and checks no excerpt against its source. The excerpt's fidelity stays the author's discipline, as [evidence:DEC-002-evidence-record-schema] says.
- **Other records.** It changes and removes none. Editing the file by hand stays open to an author.

## Rationale

**Why a command.** A command checks the record when it is made, not when the validator next runs. It also lets an agent with no file-editing tools record evidence, which the citation discipline needs from whoever makes the claim.

**Why standard input.** The excerpt is the one field that must survive unchanged, and the shell is the likeliest thing to change it: given as an argument, it would have a `$` expanded and break on a quote. Standard input carries any text as it is.

**Why the scope the directory lies in.** A record written where the validator would not look for it would leave the citation it grounds unresolved. Writing by the same placement rule keeps one rule for where a record lives.

**Why the end of the list, the rest untouched.** A reviewer reads the change as one added record. Rewriting the whole file would reorder or reformat what other authors wrote.

**Why read back.** The ways a YAML writer can change a text are many and hard to list. Comparing what the file will hold with what was given catches each of them in one place.

**Why runs at once keep their records.** Two runs that each read the file, add a record and write it back would lose one of the two records. A researcher's batch runs several at once on one file.

**Why all or none, and a held record counted as written.** A claim may rest on several records. A call that stopped halfway would leave some of them, and sent again it would be refused on its own records.

### Alternatives considered

- **The skill's edit alone.** Rejected: an agent without file-editing tools could record no evidence, and a mistake waits for the validator.
- **The excerpt as an argument.** Rejected, as the rationale says.
- **Fetching the source to check the excerpt.** Rejected, for the reasons [evidence:DEC-003-validation-model] gives for its validator.
- **Rewriting the whole file in one style.** Rejected: it would reformat what other authors wrote.
- **Commands to edit and remove records.** Not now: adding is the need today, and editing stays open by hand (COR-007).

## Implications

- **The command** is declared in the capability's `package.yaml` beside `validate`, as a script with PEP 723 metadata.
- **How it keeps point 1.** It takes an exclusive lock for the scope's file, re-reads the file under it, writes the new whole to a temporary file beside it, and renames that into place before it releases the lock. A caller that holds the scope's lock across a larger save, as a command saving its own file beside the records does, runs the command in a form that takes no lock of its own. An empty list in flow style, `records: []`, becomes a block list holding the one record; a flow-style list that already holds records is refused. The read-back parses the whole text it is about to write, which covers what YAML's quoting can change, such as leading or trailing spaces, tabs, a carriage return or the final newline.
- **The skill's add operation** names the command as the way to add a record, with editing the file by hand as the other way.
- **The README** lists the command under what the capability ships and in its setup. **The CLI reference** documents it, the excerpt on standard input among it.
- **Tests** hold:
  - a record written, and a file started where no scope held the directory;
  - an excerpt holding `$`, quotes, leading and trailing spaces, tabs and several lines, read back unchanged;
  - `records: []` turned into a block list, and a flow-style list with records refused;
  - each refusal leaving the file unchanged, and the rest of the file unchanged after a write;
  - runs started at once on one file each keeping their record;
  - several records written all or none, a held record unchanged counted as written, and one that differs refused with its slug named.
- **A changeset** of the capability declares the command.
