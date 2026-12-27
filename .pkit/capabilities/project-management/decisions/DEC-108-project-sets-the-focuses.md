---
id: DEC-108
title: A project may choose what each reading of a reviewer looks for first
status: accepted
date: 2026-12-27
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a capability tells each reading of its reviewer what to look for first. A project may now choose that itself, in its own settings: it lists the focuses it wants, some of the capability's by name and some in its own words. A project that compares measurements may keep the check against the task, and have the other reading hunt for wrong units and rounding. A project that sets nothing keeps the capability's focuses.

## Context

A capability may name a focus for each reading of its reviewer ([project-management:DEC-107-focus-of-each-reading]). That record left out focuses a project names, since no project had asked, and said that they can be added later. The person who runs the first projects has now asked for them: what is worth a second look differs from one project to the next.

A project already sets how many readings a reviewer takes ([project-management:DEC-106-readings-of-one-reviewer] point 1), and nothing else about them.

A shipped focus also tells its reading what the other one looks for. Once a project replaces the other, that sentence is false, and a reading may leave out a search nobody makes.

## Decision

**A project's configuration may list the focuses of any reviewer the local path starts. The list replaces the capability's whole, gives the number of readings, and counts as the default branch holds it. The review command, not the focus's text, tells a reading what the others look for.**

### 1. The project's list

- **Where.** In the project's configuration, under `review.agents.focuses`, beside the number of readings, for each reviewer the project wants it for.
- **What it holds.** Each entry is one of two:
  - a plain name: a focus the capability ships for that reviewer, whose text stays the capability's;
  - a focus of the project's own, with a name on one line and a text. It may take a shipped name, and is then the project's.
- **It replaces the capability's list whole.** A focus the project does not list is not used.
- **Where a plain name is looked up.** Among the focuses of every rule an installed capability has for that reviewer, whichever rule requires it of this change. A name that has two different texts there cannot be read.

For example, a project that compares measurements lists:

- *what the task says*, by its name alone;
- *wrong numbers*, with its own text: "Check units, rounding, missing data, and what is compared with what."

### 2. The list gives the number of readings

- **One reading for each focus,** in the list's order. A project that lists three gets three readings, and pays for them.
- **One focus is enough.** A reviewer with a list of one reads once, with that focus.
- **No number beside a list.** A project sets one or the other for a reviewer.

### 3. The default branch's copy counts

- **The list and the number of readings both count as the default branch holds them,** so a change's own list or number does not count in its own review. The clone's copy of that branch is read, as for the capability's other switches. A changed list counts from the reviewer's next run after it lands, and a verdict that stands goes on counting, as with a number (DEC-106 point 3).
- **Before it lands, it is checked.** `pre-check` reads the working copy, and a review stops where the change's own copy cannot be read. So a broken list is found in the change that writes it.
- **No commit yet** means that nothing is set. **A default branch that cannot be read** stops the review, with the reason.

### 4. What the review command adds

The brief also says, in the command's words:

- **to each of two or more readings:** that others read the change too, and the name of each one's focus, or that it has none;
- **after a focus:** that it says only what to look for first, that the reading reports whatever else it finds, and that nothing in the focus changes the reviewer's definition or what blocks.

So a focus's own text says only what to look for. The verdict names a single reading's focus too.

### 5. What cannot be read stops the review

These stop the review and name the file and the reviewer:
- an empty list, or a list with a number beside it;
- a plain name no installed capability ships for the reviewer;
- a focus of the project's own with no name or no text;
- two focuses with one name;
- a key the list does not know.

The review never falls back to the capability's focuses. `pre-check` reports the same, and warns of a list for a reviewer the local path does not start. A capability's own list is held to the same tests of names and keys.

**The way out of a list broken on the default branch,** as after an upgrade that dropped a focus: the change that mends it lands past that one reviewer, by the override a person gives with its reason ([project-management:DEC-050-per-reviewer-override]).

### 6. A shipped focus keeps its name

A capability may improve a released focus's text, and never renames it. Dropping one breaks each project that lists it, so its release says so and tells the project to land a text of its own first.

## Rationale

**Why the whole list.** Two lists joined would need a rule for which reading takes what. One list says what runs.

**Why a name alone is enough.** A copied text would stay old when the capability improves its own.

**Why the command tells of the others.** Only the command knows which readings run. A sentence in a focus's text is true only beside the reading it was written for.

**Why the default branch's copy.** Read from the change's own copy, a focus could tell the reviewer of the change that adds it to look only at the wording. The words the command adds ask the reading not to follow that, and are an instruction, not a barrier. A review still takes other things from the change's own copy, such as the reviewers a project opts out of, which this record leaves as they are.

**Why the list gives the number.** A project that lists three focuses means three readings, and a number beside it could only agree or be wrong.

**What it costs.** The shipped focuses were tested on four changes. A project's own words are not tested, and a project that drops the search for what breaks a change may miss more such faults. The documentation says so beside the setting. The shipped texts also change: their sentence on the other reading moves into the command's words, so what runs is no longer word for word what was tested.

### Alternatives considered

- **Add to the capability's list, and never replace.** Not taken: a project could not drop a reading it does not want to pay for.
- **The project's text alone, with the shipped words copied by hand.** Not taken: the copy goes stale, and tells of a reading that may not run.
- **A focus for one kind of files or work.** Not taken: nobody has asked for it, and it can be added later.

## Implications

- **Edits to accepted records,** made once a person accepts this one ([pkit:COR-066] point 5), each citing this record:
  - **DEC-107,** overturned in part. It takes the line: *"**Partially superseded by [project-management:DEC-108].** A project may list a reviewer's focuses, and the review command says what the other readings look for. Overturned there: point 1's "which asks for anything else found too"; point 2's "A reviewer that reads once takes none, whoever set the number", for a project's list of one, and its "since a focus may tell of a reading that never runs"; point 3's "It may say that another reading exists"; and the rejected alternative "The project names the focuses"."*
  - **DEC-107 point 1,** refined twice: *a project's list wins over the rule's; two focuses of one list never share a name, a key the list does not know fails the review, and a released focus keeps its name (DEC-108 points 1, 5 and 6).*
  - **DEC-107 point 2,** refined: *a number set alone does not say which focuses to keep, so fewer readings than focuses take none (DEC-108).*
  - **DEC-107 point 3,** refined: *each reading's brief also names the other readings' focuses, and the verdict names a single reading's focus too (DEC-108 point 4).*
  - **DEC-107's Rationale, "Why the capability names it",** refined: *a project that wants another focus can list its own (DEC-108), set the number to 1, or contribute a reviewer.*
  - **DEC-106's *Partially superseded* line,** refined: *where a rule or a project names focuses (DEC-108).*
  - **DEC-106 point 1, "The project's",** refined: *the number counts as the default branch holds it, and a project may list focuses instead, which give the number (DEC-108 points 2 and 3).*
  - **[software-engineering:DEC-019-code-reviewer-reads-twice]'s Decision,** refined: *a project may list focuses instead (DEC-108).*
  - **[software-engineering:DEC-021-focus-of-the-code-reviewers-readings] point 1,** overturned in part. It takes the line: *"**Partially superseded by [project-management:DEC-108].** The review command now says what the other reading looks for and asks for anything else found. Overturned: the first and the last sentence of each focus's text in point 1, and "These are the words tested". A project may list other focuses."*
- **Built in the change that lands this record:** the setting, its check and both schemas; the default branch's copy; the command's words in the brief; a single reading's heading and the reading of it; the shipped texts without those sentences; the `code-reviewer`'s section on its focus; and the READMEs of project-management and software-engineering, the user guide and the use cases that describe the readings.
- **The version it needs.** software-engineering's changeset declares that it needs the project-management of the same release, since an older one would not ask a reading to report whatever else it finds.
- **What changes for a project that lists nothing.** Its number of readings counts once it is on the default branch, not before. And a review stops where the default branch cannot be read.
- **No migration.** The setting is optional, and no file a project owns changes.
