---
id: DEC-007
title: A variant is handed to the work that builds it as a specification exported into a folder
status: accepted
date: 2026-12-05
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** whoever builds what a variant describes, such as a designer, an agent or a colleague, needs what the method learned about it, in a form they can read without the capability. So a person hands the variant over: `pkit lean hand-off <variant>` writes a specification of it into the folder `handoff/<idea>--<variant>/`, or another the person names. The specification holds the goal and who the variant is for, its canvas, the desk verdicts, the ranked assumptions with what tested them, the experiments and their decisions, the research with its sources, and what is still unproven. It comes as a readable document, a file for commands and a page that prints. Each hand-off is a numbered version that lists what changed since the one before. The capability records each version as the person's act, so its status says when the variant has moved on since, and running the command again hands over the next. The capability never names who reads the folder, and reads nothing back.

## Context

The capability carries the method from the first canvas toward product/market fit (DEC-001 point 1). Building the smallest version that tests a variant happens inside that loop, and building what a variant describes is the work of others: understanding the product, designing its pieces, grounding its design in principles, writing its code. That work needs to know what the method found about the variant. Today it can find out only by reading the idea's files, which are laid out for the capability's commands, not for a reader, and which hold judgements without the readings worked out from them (DEC-002 point 2).

The work that builds may be done by another capability, an agent or a colleague, none of whom need read a file of this capability. DEC-001 point 8 names three seams: work tracking, evidence, and a view beyond the terminal. Handing a variant to the work that builds it is a fourth.

## Decision

**A person hands a variant to the work that builds it as a numbered, versioned specification the capability exports into a folder, and the status says when the variant has moved on since.**

### 1. The hand-off is the person's act, at any point of the loop

- **On the person's word.** `pkit lean hand-off <variant>` asks at a terminal, and with no terminal it acts only on the explicit flag that says the person decided, as every act of the person's does (DEC-003 point 5).
- **Any variant, at any point.** A person may hand over a variant to build an experiment's mock-up, or once a cycle's review perseveres on it. A shelved or split variant draws a warning, never a refusal. A variant whose canvas or assumptions file cannot be read as the data its schema describes is refused, naming what cannot be read. The hand-off may name its purpose, an experiment or the product, and a product hand-off refuses while an open assumption says nothing of what the first build needs (refinement per [lean-business:DEC-008-first-build-needs] point 3).
- **No state of the method.** The hand-off moves no subject, and no process gains a state for it, since each process declares all its states from the start (DEC-003 point 6). A variant may be handed over many times.
- **Nothing new, nothing written.** Where the specification worked out now matches the latest version, and its folder still holds each of its files as the command wrote them, the command writes nothing, records nothing, gives no new number, and says the version is current. Where only the folder's files differ, edited by hand or removed, it writes them anew under the same version and records nothing. A change of the hand-off's purpose is a change of its content (refinement per [lean-business:DEC-008-first-build-needs] point 3).
- **What the method advises,** in the skill and never as a refusal: until a cycle's review perseveres on a variant, build only what an experiment needs to test an assumption, such as a mock-up or a landing page. Where a stage gate is recorded for an idea (DEC-001 point 2), the gate, not this advice, says what the idea has reached.

### 2. The specification

**Three files of one content.** The command writes the specification as three files, each written from the same content model and each named by the idea, the variant and the version in three digits, such as `<idea>--<variant>--v003`, so a copy taken out of the folder still says what it specifies and which version it holds:
- **a readable document,** the `.md` file, for a person or an agent;
- **a file for commands,** the `.json` file, the specification's only contract with a machine reader. It has a `schema_version` of its own, raised by a change that would break a reader and left by an added field, as the status's structured form is (DEC-002 point 15). It names the capability and the kind of file it is, the idea and the variant it specifies, and the fingerprint of the hand-off it holds. No schema of the capability binds to it, so it is no idea file (DEC-002 point 1) and validation never reads it as one;
- **a page that prints,** the `.html` file, self-contained, loading no outside resource, so a person can save it as a PDF from any browser. Every text in it is escaped, web text from research among it, and a link to a source is a link, never a resource the page loads.

The readable document and the page open with a line saying the command wrote them and that a change belongs in the idea, never in the file. Their layout is for reading, and only the `.json` file's fields are promised; the README gives them.

**Its heading.** Each file opens with the version, the day and the person: "version 3, handed over <day> by <name>". The `.json` file carries them as fields.

**What changed since the version before.** Each file has a section listing what changed since the previous version (point 4). It compares the content with the `.json` file the folder held before the command wrote, where that file is the command's own for this idea and variant (point 3):
- where that file holds the previous version, the section lists each subject the specification holds that was added, removed or changed, by its kind and its id, and for an assumption a move in rank, since the rank bounds what is built. A subject has changed where its serialized form differs;
- where it holds the version being written again (point 1), the section is carried over from it as it stands;
- where the folder held no `.json` file of this kind, or one that is not its own, or one whose `schema_version` the command cannot read, the section says the changes cannot be listed, and why. The first version says it is the first.

The comparison is written only into the specification, never into the idea's files.

**What it holds.** The content is what the method learned about the variant, worked out from the idea's files when the command runs: where the variant stands, the goal and who the variant is for, the canvas entry by entry with its links, the desk verdicts with their reasons, the hand-off's purpose, where one is named, the assumptions in rank order with what tested them, their outcomes and, for each open one, what the first build needs (refinement per [lean-business:DEC-008-first-build-needs]), the experiments and the cycles' decisions on the variant, the research with its sources, the check's findings, and what is still unproven, riskiest first, which bounds what the first build should be built to test. The README lists the parts. Whatever parts it holds, these rules bind:
- **Nothing read against today.** It holds stored dates and the person's acts, never a position that moves with the date, such as a cycle running or an experiment due.
- **Each estimate made alone.** A draft still waiting on an estimate gives no bar and no estimate, so no one estimates after reading another's guess (DEC-002 point 9), and a research finding held back while an estimate waits (DEC-006 point 6) is left out.
- **Sources in full.** Each source is given with its link, the day it was read and its excerpt, never as a citation token, which would resolve against whatever evidence lies around the folder.
- **What does not hold is shown.** A verdict the check finds stale is marked so, and the check's findings on the variant are included.
- **The credit line.** The Lean Canvas credit line (DEC-001 point 5) is included, since the specification travels without the README.
- **One way of writing a subject.** A subject that both the specification and the status's structured form carry, such as a canvas entry, an assumption or a verdict, is written in both the same way.

### 3. The folder

- **A default folder, so none needs naming.** Without `--to`, the command writes into `handoff/<idea>--<variant>/` at the repository's root, the same folder for every version of the variant. A person runs `pkit lean hand-off <variant>`, naming its purpose only where they choose (refinement per [lean-business:DEC-008-first-build-needs] point 3), and a reader always finds a variant's latest specification in the same place.
- **The latest version only.** The folder holds the latest version's files. An earlier version lives in the repository's history, where the person committed it; its "what changed" section and the records of point 4 say what each version held.
- **Inside the repository, and only on ground the project owns outright.** `--to` names another folder, read against the repository's root. The command refuses a folder outside the repository, since the capability keeps an idea in the repository it runs in, so a private idea stays private (DEC-002 point 1). It refuses too each place whose owner would bind its own rules on generated files or overwrite them: the ideas' location, which holds only what a person wrote or decided (DEC-002 point 2); the methodology's own folder, which sync overwrites; a hidden folder; a documentation root the project records (COR-049); and a working folder another capability records. It never writes through a link. A person who wants the specification in another repository copies the folder there, as their own act.
- **The command's own folder.** It creates a folder that is missing. Its own is a folder whose `.json` file is of this kind and names this idea and variant. It refuses a folder whose `.json` file names another idea or variant, naming whose it is, and a folder that holds files but no `.json` file of this kind. In a folder that is empty or its own, it writes only the specification's files, removes the files it wrote for the version before, and leaves every other file as it is.
- **As public as the repository.** The specification carries the idea's content. The command says where it wrote, and that the folder is as public as the repository.
- **Committed with the idea's files.** The coach commits the files a hand-off wrote with the idea's, on the person's word ([lean-business:DEC-004-lean-business-coach] point 10). The person may instead commit the folder, or leave it out of version control.

### 4. The record of a hand-off, and when it no longer matches

- **One file per version,** in a hand-offs folder beside the variant's canvas, named as that version's specification is, such as `<idea>--<variant>--v003.yaml`, its number in three digits so the files sort in order. It holds who handed the variant over, when, its purpose where one was named, with the experiment's id for an experiment (refinement per [lean-business:DEC-008-first-build-needs] point 3), the folder relative to the repository's root, the version of the specification's fingerprint form, and the fingerprint of what was handed over. A new version takes the number after the highest the folder holds. It is the person's act, so it counts as their last act (DEC-002 point 2), and it changes no file the person modelled.
- **The fingerprint** is taken over the specification's content, its heading and its "what changed" section aside, since those differ for every version by design, by the same canonical form's code as DEC-002 point 13's fingerprints. What it covers, and the version of that coverage, are the specification's own, apart from what point 13's form covers, and no migration takes a hand-off's fingerprint again. The `.json` file carries the same fingerprint, so a reader can tell which hand-off it holds.
- **Two numbers, two jobs.** The `.json` file's `schema_version` is the contract with a reader, raised when a reader would break. The fingerprint form's version is what the fingerprint covers, raised when the specification gains or loses a part. Only the second is recorded with a hand-off.
- **No longer matching** where the specification worked out now differs from the latest version. Since the content holds nothing read against today, the passing of days alone never makes a hand-off differ. The status says it on the variant's line, naming the version: "hand-off version 3 differs from what was handed over", with its day, and never among what waits on the person. Where the recorded form version is older than the current one, it adds that a release changed what the specification covers. It names no other cause: a release may also change how a reading is worked out, and the status cannot tell that from the person's own edit.
- **No finding.** An idea moves on after a hand-off as a matter of course, so a hand-off that no longer matches is neither an error nor a warning of the check (DEC-002 point 14).
- **Refreshed by running the command again,** which writes the folder anew as the next version and records it. The records of the earlier versions stay.

### 5. Neither side names the other

The capability writes a folder and reads nothing back: it never names who reads the specification, and holds no file of theirs. The specification is a snapshot handed to another's work, not the capability's view of an idea, so it is no view in DEC-001 point 8's sense, and that view still reads the status's structured form. The work that builds reads the folder: the `.json` file for its structure, the `.md` file for its prose. It may say in its own files which specification, by its fingerprint, it started from, and compare it with the new `.json` file when the folder is refreshed. A reader whose documents are checked for friction (COR-050) may instead anchor on the folder's `.md` file by a pattern that matches whichever version the folder holds, so a refresh, which replaces the file, asks it to look again. Such a change owes answers on the reader's documents only when a refreshed folder is committed, and the coach commits one only where it owes none ([lean-business:DEC-004-lean-business-coach] point 10). A capability that grounds a design in principles reads, for instance, the value proposition and the segments as the start of the experience the product means to create, and the unproven assumptions as what that design must still bear out.

### 6. Any drawn form comes from the same content

A drawn form of the specification, such as a PDF laid out as a report, is written from the same content model as its files, never worked out from the idea's files apart, so every form of one version says the same. This record adds no drawn form and no dependency.

## Rationale

**Why an export, not a link.** The work that builds needs what the method found, in a form it can read without knowing the capability's layout. A folder of files carries the whole of it, can be copied anywhere, and asks nothing of the reader: no capability installed, no command run. A link that only names a variant leaves every reader to dig the content out of files laid out for commands.

**Why a file, where DEC-001 rejected the briefing kept as one.** DEC-001 rejected keeping the briefing in a file, a second home for facts that would drift from the idea's files. The specification is for readers who cannot read those files, and its drift is not left silent: its fingerprint lets the status say when it no longer matches, and one command refreshes it.

**Why it holds what is worked out.** An idea's files hold judgements and leave the readings to be worked out (DEC-002 point 2). A reader needs the readings: an assumption's outcome, an estimate, what is still unproven. The specification is where they are written down, for a reader, at the moment of the hand-off, as a snapshot the status tracks. This narrows DEC-002 point 2's rule rather than overturning it: that rule is about an idea's files, and the specification is none.

**Why nothing read against today.** A position such as running or due moves with the date. Put in the specification, it would make every hand-off differ by the calendar alone, and the status would say it was out of date with nothing changed.

**Why a record of the hand-off, with a fingerprint.** Without it, nothing tells a person that the variant moved on after they handed it over. A fingerprint kept with the variant lets the status compare what was handed over with what would be handed over now, from the idea's files alone. Handing over is the person's decision of what the building starts from, so it is recorded as their act, with who and when, as DEC-002 point 2 asks of every act.

**Why one file per version.** A hand-off belongs to one variant, as its verdicts do, so it lies with the variant. Kept in the canvas, every hand-off would join the history of the file the person models. Kept in one file that grows, two branches handing over the same variant would clash inside it, as DEC-002 found of one file per idea. A file for each, in a folder of its own, follows DEC-002's rule that a kind with many files takes a folder. Two branches that each hand over the variant both write the next number, and the merge shows the clash at once, as two files of one name, which a person resolves by renumbering one; a clash that shows is better than versions that silently share a number.

**Why numbered versions.** A reader and a person need to name which specification they mean: "the design was built from version 2". A fingerprint names it exactly but is no name a person says, and a day may hold two versions. A number that counts up names it, orders it and says how many came before. The fingerprint stays beside it, so a reader can still tell which version a folder holds when the folder was copied. Three digits keep the record files in order on any file system, since a name sorted as text puts `v10` before `v2`, and a variant handed over after every change could pass ninety-nine.

**Why the latest version only, with what changed.** A reader working from version 2 needs to know what to redo for version 3, and a list of what changed tells them directly; a folder for each version would leave them to compare two folders, and the folders would pile up. The repository's history keeps every committed version whole, so nothing is lost. The comparison is with the `.json` file the folder held, not with the idea's files as they stood at the last version, because the idea keeps no worked-out reading (DEC-002 point 2), and the folder's file is the specification the reader actually has. Where a hand-edited folder is written again under the same version, its "what changed" section is carried over, since that version's comparison was already made.

**Why the change list keeps no rule per field.** A subject is listed as changed where its serialized form differs, and the one way of writing a subject (point 2) fixes that form. A rule per field would say which changes matter, which is the reader's to judge for their own work; the list names the subject and leaves the judgement to them. The one exception, an assumption's move in rank, is named because the rank is what bounds the build.

**Why the specification's own coverage, by the same canonical form's code.** DEC-002 point 13's form covers what a person modelled, and a release that changes it takes every fingerprint again through a migration. The specification grows as readers need more of it; under that form, each new part would run that migration over every verdict and declaration. Its own coverage lets it grow, and lets its fingerprints differ instead, which the status names as a release's doing. The canonical form's code stays one, so the capability keeps it in one place.

**Why the status names no cause but the form.** A release may change how a reading is worked out, such as a fix to the estimate, and the specification then changes for unchanged idea files. Holding every such fix to a raise of the form would make each one move every hand-off's form. The status says only what it knows: the specification differs, and, where the recorded form is older, that a release changed what it covers.

**Why inside the repository.** The capability keeps an idea in the repository it runs in, so a private idea stays private (DEC-002 point 1). A specification carries the whole idea, so writing it into another repository would carry the idea out of it by a command, from a coach session among others. Copying the folder is a step a person sees and takes.

**Why the status, not the check.** A verdict gone stale may mean a decision now rests on what changed, so the check warns of it. A hand-off that no longer matches means only that the person learned more since, which is the method's normal course; a warning on every validation would teach people to ignore it. For the same reason it is no task waiting on the person.

**Why each file carries its full name.** A file leaves its folder: it is mailed, attached or saved among others. A name holding the idea, the variant and the version says what it is and which version it holds, so a reader with version 1 in hand sees that version 2 is newer. The record of a hand-off takes the same name, so one search finds both.

**Why three files, one contract.** A person, an agent and a command read the specification, each best in another form. A person reads a page more easily than Markdown, and a page that prints gives a PDF with no tool beyond a browser, so the capability adds no dependency for it. Only the `.json` file is a contract, so the readable files may change their layout freely. Since no schema of the capability binds to it, a release that raises its `schema_version` never makes a committed `.json` file fail validation, and no migration touches it.

### Alternatives considered

- **Citations by anchor kinds this capability registers and resolves, so work cites a variant, an entry or an assumption and is flagged when it changes.** Rejected:
  - every edit to a cited variant would owe answers on each piece of work that cites it, in the same change (COR-050 point 6); the coach writes no answers (DEC-004 point 5), so once anything cited a variant, no coach session could commit its work;
  - a visual piece's brief is a YAML file, and friction reads only Markdown documents, so the visual work the hand-off most serves could not cite at all.
- **Readers read the status's structured form.** Rejected as the hand-off: it gives an assumption's id and rank without its statement, and no links, learning or research, and it needs the capability installed where it is read. It stays the view's seam (DEC-001 point 8).
- **`--to` into another repository.** Rejected: it would carry a private idea out of its repository by a command (DEC-002 point 1), and change another repository from this one, which needs the person's confirmation each time (COR-039). The person copies the folder instead.
- **Fixed names, such as `spec.md`.** Not taken: a copy taken out of its folder would say neither what it specifies nor which version it holds.
- **No record of the hand-off; the stamp only in the `.json` file.** Rejected: the folder may be moved or left uncommitted, so nothing could say a hand-off no longer matches.
- **The hand-offs in the variant's canvas, or in one file per variant.** Not taken: as the rationale says.
- **Every version kept in a folder of its own,** with the latest also at a fixed place. Not taken: the folders pile up, a reader compares two folders by hand, and the repository's history already keeps each committed version.
- **Version numbers of two digits.** Not taken: a variant handed over after every change could pass ninety-nine, and a third digit costs nothing.
- **No numbers, versions named by their day or fingerprint.** Rejected: a day may hold two versions, and a fingerprint is no name a person says.
- **Every change to the specification for unchanged idea files raises the form, held by a test of fixed inputs.** Not taken: every fix to a reading would move every hand-off's form, as the rationale says.
- **A state of the method, "handed off".** Rejected: a hand-off is no stage the variant passes, a variant may be handed over many times, and each process declares all its states from the start (DEC-003 point 6).
- **A PDF made by the capability itself.** Rejected: it adds a PDF library. A drawn form joins only as point 6 says.

## Implications

**Edits to accepted records,** made after this record is accepted, word for word as below, each carrying "(refinement per [lean-business:DEC-007-hand-off])" where shown:

- **DEC-001:**
  - point 8's heading, "Independent, with three seams", reads "Independent, with four seams (refinement per [lean-business:DEC-007-hand-off])";
  - point 8 gains, after its "Evidence" bullet: "- **Building what a variant describes.** A person hands a variant to the work that builds it as a specification the capability exports into a folder, and the capability never names who reads it, nor reads anything back (refinement per [lean-business:DEC-007-hand-off])."
  - The note at its top and its summary stay as they stood: the note's "What stands: the three seams of point 8" stays true, since those three still stand, and the summary's sentence on seams is text DEC-006 overturned, which the note quotes.
- **DEC-002:**
  - point 2's first bullet gains, at its end: "A variant's hand-offs lie in a folder of their own beside its canvas, one file for each (refinement per [lean-business:DEC-007-hand-off])."
  - point 2's "Stored or worked out" gains, at its end: "What is worked out is written down in one place only, outside the idea's files: a hand-off's specification, a snapshot the status tracks (refinement per [lean-business:DEC-007-hand-off])."
  - point 2's "Every judgement and act a command records" list, "…a suspension and its resumption, and a cycle's decision.", reads "…a suspension and its resumption, a cycle's decision, and a hand-off (refinement per [lean-business:DEC-007-hand-off])."
  - point 13's "Over the content alone" gains, at its end: "A hand-off's fingerprint is taken by the same canonical form's code over the specification it handed over, with a coverage and a version of its own, so what this point says of the form, its version and the migration holds for the fingerprints above and never for a hand-off's (refinement per [lean-business:DEC-007-hand-off])."
  - point 13's "What validation catches" gains the item: "- a hand-off that no longer matches is no finding: the status says it differs (refinement per [lean-business:DEC-007-hand-off])"
  - point 15's first bullet gains, at its end: "For each variant handed over, its line names the latest hand-off's version and day, and says where the specification worked out now differs from it, never among what waits on the person (refinement per [lean-business:DEC-007-hand-off])."
  - point 15's "A structured form with a version" gains, at its end: "It carries each variant's hand-offs as an added field, and a subject it shares with a hand-off's specification is written in both the same way (refinement per [lean-business:DEC-007-hand-off])."
  - the Implications' "The capability's migrations" bullet, ending "…each only once it matched under the form it was taken with (point 13).", reads "…each only once it matched under the form it was taken with (point 13), and never a hand-off's (refinement per [lean-business:DEC-007-hand-off])."
- **DEC-003:** point 5's "The person's acts that take no move of their own" list, "…an assumption's rank, a cycle's plan…", reads "…an assumption's rank, a hand-off (refinement per [lean-business:DEC-007-hand-off]), a cycle's plan…".

DEC-004 is not edited here: `hand-off` is a `pkit lean` command, the only writes its shell limit allows, and it writes only inside the repository. Its point 10 decides the coach's commit of a hand-off's files. DEC-005 and DEC-006 are not edited.

**Builds:**
- **The command** `pkit lean hand-off <variant> [--to <folder>]`: the default folder, the person's word, the folder's rules and refusals, the specification's files, the next version's number and record, the warning on a shelved or split variant, and the run that writes nothing when current.
- **The hand-off file's schema**, its name, and the hand-offs folder's place in the layout.
- **The specification:** one content model; its heading; the "what changed" section; its fingerprint coverage and version over the shared canonical form's code; one way of writing a subject, shared with the status's structured form; the files' names; the `.json` file's fields; the generated line of the `.md` and `.html` files; the `.html` file's print styles and escaping.
- **The status:** each variant's line, and the structured form's added field.
- **The skill:** a hand-off step, with the advice of point 1, where the folder lies, how public it is, and that copying it elsewhere is the person's.
- **The README:** a section on handing a variant over, the specification's parts, the files' names, the fields of the `.json` file, and anchoring on the `.md` file by a pattern; the command in the commands' reference; the CLI reference.
- **Tests** of each rule above, among them: the default folder; each refused `--to`; a draft's estimates withheld; nothing written when current; a hand-edited folder rewritten under the same version; the files' names, and the version before's files removed; the change list, its first version and its "cannot be listed" cases; matching after today moves with nothing changed; the `.html` file loading no outside resource and escaping web text; and no schema of the capability binding to the `.json` file.
- **A changeset**, since the command is a surface change. No migration: the hand-offs folder is new and optional.
