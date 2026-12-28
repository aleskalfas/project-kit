---
id: DEC-015
title: The software-engineer writes the declaration of kinds, and a person accepts it
status: proposed
date: 2026-12-11
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the agents that write and review a project's code can follow written good practice for the kind of software at hand, such as a command-line tool or a page people open in a browser. They follow it only once a small file in the project says which kinds of software it holds, and in which folders. The agent that writes the code writes that file too, and it counts only once a person has read and accepted it. Before work adds a project's first files of a new kind, the person is asked, in one line, whether to add that kind to the file first. If they say no, or nobody is there to ask, the work goes on, and adding it is suggested for later.

Say a bicycle repair shop's project holds only a command-line tool, and a Task adds its first web page, where customers follow their repair. Before the Task starts, the session asks the person: "This will be a web page in `shop/`, the project's first. Declare it first, so that the good practice for web pages applies to it?" On a yes, the software-engineer writes a small change that adds:

```yaml
web-frontend:
  covers: ["shop/**"]
```

The person reads those lines when they authorise its merge, which accepts them. The page is then built and reviewed by that practice, such as staying usable on a small screen. On a no, it is built without, and a Task to declare the kind is suggested.

## Context

[software-engineering:DEC-013-pages-by-kind-of-software] has a project declare, in one file, which kinds of software its code is and which files each covers (point 2). That file is its *declaration*. The *software-engineer* is software-engineering's agent that writes code. Agents read only a declared kind's page of good practice, and take the declaration from the change's base, so it must land before the code that relies on it (points 3 and 4). DEC-013 leaves open who writes it, and when.

Without an answer, a person has to learn the kinds' names and the form of a file pattern (project-kit#3968), or a project's first web page is built with no web practice and nobody is told (project-kit#4230).

Larger new work starts with a *foundation*: its accepted records, then a *walking skeleton*, a thin slice end to end whose code settles where things lie ([project-management:DEC-060-foundation-before-slices] point 2).

## Decision

**The software-engineer writes the declaration, in a change that holds no code, and that change merges only once a person has accepted its text. It comes before the first files of a kind: in a foundation, as a Task ahead of the walking skeleton; elsewhere, where the person says yes before the Task starts.**

### 1. The software-engineer writes it

- **What it writes.** Each kind, by a name on software-engineering's list, with the files it covers, and the files it leaves out, each with its reason (DEC-013 point 2). It adds each exclusion another kind's entry then needs. It reads all this from the code at the change's base and, for code not yet written, from the accepted records that place it. After a yes (point 4), it declares that kind in that folder, and no other kind.
- **A kind the list lacks** gets no entry and brings no question. The agent says so, with the ways out DEC-013 point 1 gives.
- **Whom this binds.** The software-engineer. Project-management's records bind whoever plans, starts or lands the work (Implications). A person may still write the file.

### 2. It lands in a change of its own

A *declaration's Task* is one whose change edits the declaration and holds no code, so that it stands at the base of the code that relies on it.

### 3. In a foundation, it comes before the skeleton, and is corrected after it

- **Before.** Where the work brings a kind the declaration does not cover, a declaration's Task comes after the foundation's records and before its walking skeleton, or before the first slice the skeleton is folded into. The plan the person approves names the kind.
- **Only what the records place.** The Task declares each new kind in the folders the accepted records give it. A single new kind that no record places covers the whole repository, less what is already something else. Of two or more, one that no record places is left out, and the change says so.
- **After.** Where the skeleton's code puts a kind's files elsewhere, or holds a kind left out, its result names a second declaration's Task, which corrects the declaration from that code. The slices still to plan wait for it.

### 4. Outside a foundation, the person is asked before a kind's first files

Where a Task would add the project's first files of a kind, and the declaration does not cover them, whoever starts it asks the person before it moves to In Progress. The question is one plain line: what the files will be, in which folder, and whether to declare the kind first.

- **A yes** is to the kind and the folder, not to a text or a merge. A declaration's Task is filed and scheduled, and the Task that asked waits on it ([project-management:DEC-085-issue-waits] point 1). The Task that asked then puts the kind's files in the declared folder, or another declaration's Task corrects the declaration first. Where the person refuses the declaration's change, the wait is removed, and the Task is built as the declaration stands.
- **A no, or nobody to ask,** lets the build go on as the declaration stands, and a follow-up to declare the kind is filed for the person to schedule.
- **Nobody to ask** is told as [software-engineering:DEC-004-skeleton-conventions-in-corpus] point 3 tells it: from the question itself, never from the task's wording, and a session another agent started cannot ask, unless the adapter declares that its question reaches the person. A session that can ask waits for the answer.
- **Asked once.** Nobody asks where an open Task already proposes the kind: the new Task waits on that one if it is scheduled, and goes on if not. Nor where the person said no to the kind or refused it: the build goes on.
- **Written down.** The yes or the no is a comment on the Task that asked, so another session sees it.
- **A page a script writes.** Files a browser runs or shows are a web frontend's, whatever writes them. Where only a script holds the page, the kind covers that script.
- **Found only while building.** A builder that comes upon a kind's first files, or writes other files the declaration describes wrongly, goes on and names the follow-up, which declares every kind the code at its base shows. None is filed where an open Task already proposes it, or the person refused it.

### 5. It never merges without the person

- **One act, shown as such.** The person accepts the declaration's text in authorising its change's merge. They are shown the text as it stands at the head that merges, and told that authorising the merge accepts it. Any other authorisation does not merge it.
- **At every level.** No delegate accepts it ([pkit:COR-072] point 13). No setting lets it merge without a person, since project-management makes the person's acceptance a condition of its own (Implications), which a standing authorisation must meet ([pkit:COR-072] point 5).
- **A refusal lasts.** The agent rewrites a refused declaration as the person says, or its change closes unmerged. What the person refused is not proposed again until they ask. Files refused within a declared kind are left out there, with the person's reason. Any other refusal is recorded on the declaration's Task.
- **Nobody to ask.** The change waits in review until a person accepts it.

## Rationale

**Why the software-engineer.** It reads the code and the records anyway. The person is left the judgement that is theirs: whether this practice should bind.

**Why before the first files, and before the Task starts.** Later files copy the first ones, and a page declared afterwards binds only on later changes. A builder may run where nobody can answer, and too late to put another Task first.

**Why the work goes on without a yes.** A project with no declaration is a valid state (DEC-013 point 2). Work nobody watches should not stop for a page it can gain later, nor for a follow-up nobody has scheduled.

**Why twice in a foundation.** Without a declaration, the skeleton that every slice copies would be built without its kinds' pages. A full one would settle where files lie, which is the skeleton's to settle.

**Why always a person.** The declaration decides what every later change to its files is judged by. Where changes merge without a person, nothing else would surely stop this one: the list of what always waits does not name it ([pkit:COR-082] point 2).

**The cost.** For each new kind, the person answers a question, reads a text and authorises one more merge. The session waits for the answer, and its Task for a whole change to land. Another folder than the one agreed costs one more change. A no, or nobody to ask, leaves the first files, which later ones copy, built without their page. A foundation gains one Task, or two, and its slices wait for the second. A script that writes a page is bound whole, its other work included. Nothing but the person catches a kind misread, and nothing a question not asked. Until the hold at landing is built, only whoever lands the change keeps an unread text out.

### Alternatives considered

- **Only a follow-up is named.** Rejected: a kind's first files would always be built without its page.
- **Every build stops until the kind is declared.** Rejected: it would halt work nobody watches.
- **The builder adds the declaration to its own change.** Rejected: it would not bind there (DEC-013 point 4).
- **Installing software-engineering writes it.** Rejected: a command cannot judge what code is to its users.
- **The person writes it, or accepts its exact text when asked.** Rejected: they would have to learn its form, for no judgement the merge does not ask.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record ([pkit:COR-066] point 5). Accepting this record accepts them:
  - **DEC-013 point 2,** narrowed: "and none stops for the absence." becomes *and none stops for the absence, save before the first files of a kind (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] point 4).*
  - **DEC-013's Implications,** "Not decided here": "and whether a walking skeleton proposes the project's declaration of kinds, which would bind from the change after the skeleton's (point 4)." becomes *and who writes the project's declaration of kinds, and when (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer]).*
  - **[project-management:DEC-063-task-builder] point 1,** widened by a last bullet: *__The first files of a kind of software take their declaration first,__ where software-engineering is installed. Outside a foundation, whoever starts a Task, a lead or a session of a project with no topology among them, sees before it moves to In Progress whether it would add the project's first files of a kind that software-engineering names and the declaration of kinds does not cover. If so, they ask the person whether to declare that kind first, in the folder the files go in, save where an open Task already proposes it, or the person said no to it or refused it. On a yes, a Task for the declaration is filed and scheduled. The Task that asked waits on it, as a Task does on a scheduled one that already proposes the kind, until it lands or the person refuses it. Otherwise the build goes on, and the follow-up is named. The yes or the no is a comment on the Task (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] point 4).*
  - **DEC-063 point 7,** narrowed: in the bullet "Then the seat.", "files the follow-ups for the person to schedule," becomes *files the follow-ups for the person to schedule, save one to declare a kind of software that an open Task already proposes or the person refused (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] point 4),*
  - **DEC-060 point 2,** widened: after the bullet "The records first.", a new bullet: *__Then the declaration of kinds,__ where software-engineering is installed and the work brings a kind of software that the project's declaration does not cover. A Task before the walking skeleton, or before the first slice it is folded into, declares that kind, which the first plan names. Where the skeleton's code then differs, a Task after it corrects the declaration, and the slices still to plan wait for it (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] point 3).*
  - **[project-management:DEC-055-pr-lists-answers] point 3,** widened: at the end of its first paragraph, it adds *Two texts wait for a person at every level, as a condition of this capability's own ([COR-072](../../../decisions/core/COR-072-delegation-levels.md) point 5). A change to the project's declaration of kinds of software merges only where the person who authorises it was shown the declaration as it stands at the head that merges, and told that authorising the merge accepts it. A change that writes an entry of the conventions corpus which [project-management:DEC-060-foundation-before-slices] point 2 or 5 has a person accept merges only once they have (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] point 5).*
- **Tasks, filed under project-kit#3628:**
  - **software-engineering's:** the software-engineer's definition, the README and the user guide say all this, and how a person asks for a declaration.
  - **project-management's:** planning a foundation, starting a Task and filing follow-ups do as DEC-060 and DEC-063 then say. A comment a command reads back goes through the mechanism for machine-read notes ([project-management:DEC-101-machine-notes-one-mechanism] point 1).
  - **The hold at landing,** project-management's: the landing command does as DEC-055 then says. Until it is built, whoever lands the change does.
- **No migration:** no file a project owns changes. Each Task declares its changeset.
