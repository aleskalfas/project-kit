---
id: DEC-015
title: The software-engineer writes the declaration of kinds, and a person accepts it
status: proposed
date: 2026-12-11
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the agents that write and review a project's code can follow written good practice for the kind of software at hand, such as a command-line tool or a page people open in a browser. They follow it only once a small file in the project says which kinds of software it holds, and in which folders. No person should have to write that file. So the agent that writes the code writes it too, and it counts only once a person has read it and accepted it. When work is about to add a project's first files of a new kind, the person is asked, in one line and before any code, whether to add that kind to the file first. If they say no, or nobody is there to ask, the work goes on, and adding it is suggested as later work.

Say a bicycle repair shop's project holds only a command-line tool, and a Task is to add its first web page, where customers see how far their repair is. Before any code, the session that starts the Task shows the person this text, and asks: "This is the project's first web page. Declare it first, so that the good practice for web pages applies to it?"

```yaml
web-frontend:
  covers: ["web/**"]
```

On a yes, a small change adds those lines and merges once the person authorises it. The page is then built and reviewed by that practice, such as staying usable on a small screen. On a no, the page is built without it, and a Task to declare it is suggested.

## Context

[software-engineering:DEC-013-pages-by-kind-of-software] has a project declare, in one file, which kinds of software its code is and which files each covers (point 2). This record calls that file the *declaration*, and the *software-engineer* is software-engineering's agent that writes code. Only a declared kind's page of good practice reaches the agents, and they read the declaration as it stood where a change began, so it must land before the code that relies on it (points 3 and 4). DEC-013 leaves open who writes it, and when.

Without an answer, a person has to learn the kinds' names and the form of a file pattern (project-kit#3968), or a project's first web page is built with no web practice and nobody is told (project-kit#4230).

Larger new work starts with a *foundation*: its accepted records, then a *walking skeleton*, a thin slice end to end whose code settles where things lie ([project-management:DEC-060-foundation-before-slices] point 2).

## Decision

**The software-engineer writes the declaration, in a change that holds no code, and that change merges only once a person has accepted its text. It comes before the first files of a kind: in a foundation, as a Task ahead of the walking skeleton; elsewhere, where the person says yes before the build starts.**

### 1. The software-engineer writes it

- **What it writes.** Each kind, by a name on software-engineering's list, with the files it covers, and the files it leaves out, each with its reason (DEC-013 point 2). It reads them from the code at the change's base and, for code not yet written, from the accepted records that place it. Where the person has said yes to a text (point 4), it writes that text and nothing more.
- **A kind the list lacks** gets no entry. The agent says so, with the ways out DEC-013 point 1 gives.
- **Whom this binds.** This record binds the software-engineer. What binds whoever plans, starts or lands the work goes into project-management's records (Implications). A person may still write the file.

### 2. It lands in a change of its own

A *declaration's Task* is one whose change edits the declaration and holds no code, so that it stands at the base of the code that relies on it.

### 3. In a foundation, it comes before the skeleton, and is corrected after it

- **Before.** Where the work brings a kind the declaration does not cover, a declaration's Task comes after the foundation's records and before its walking skeleton, or before the first slice the skeleton is folded into. The plan the person approves names the kind.
- **Only what the records place.** The Task declares each new kind in the folders the accepted records give it. A single new kind that no record places covers the whole repository, less what is already something else. Of two or more, one that no record places is left out, and the change says so.
- **After.** Where the skeleton's code puts a kind's files elsewhere, or holds a kind left out, its result names a second declaration's Task, which corrects the declaration from that code. The slices still to plan wait for it.

### 4. Outside a foundation, the person is asked before a kind's first files

Where a Task would write the project's first files of a kind of software, and the declaration does not cover them, the declaration comes first. Before any code is written, whoever starts the build shows the person the kind and the files it would cover, and asks in one line whether to declare it; on a yes, a declaration's Task lands first, and the Task that asked is built from a base that holds it. Where the person says no or cannot be reached, the build goes on as the declaration stands and names the follow-up.

- **What is shown** is the exact text the declaration would gain.
- **A yes** accepts that text, and has its Task filed and scheduled. It does not authorise the merge.
- **A no** declines to wait, and refuses no declaration, so the follow-up is still filed for the person to schedule.
- **Cannot be reached** means that no person answers in the session that starts the build. The question is not left waiting for one.
- **Found only while building.** A builder that comes upon a kind's first files goes on, and names the follow-up. So does one whose change writes other files the declaration describes wrongly, such as more files of a kind that already stands undeclared. That follow-up's Task declares every kind the code at its base shows, and none is filed where an open Task already proposes it.

### 5. It never merges without the person

- **An act of its own.** The person accepts the declaration's text, beside authorising the merge, which accepts nothing. The change merges only once the text at the head that merges is accepted. A yes under point 4 counts while the text is unchanged, and a changed text is accepted again.
- **At every level.** No delegate accepts it, and no setting that lets changes merge without a person lets this one ([pkit:COR-072] point 13, [pkit:COR-082] point 1).
- **A refusal lasts.** The agent writes a refused declaration again as the person says, or its change closes unmerged. What the person refused is not proposed again until a person asks. Files refused within a declared kind are left out there, with the person's reason, and any other refusal is recorded on the Task.
- **Nobody to ask.** The change waits in review until a person accepts it, as a skeleton's entries do ([software-engineering:DEC-004-skeleton-conventions-in-corpus] point 3).

## Rationale

**Why the software-engineer.** A kind is read from the code and the records, which it reads anyway before it builds. The person is left the one judgement that is theirs: whether this practice should bind.

**Why before the first files.** Later files copy the first ones, and a page declared afterwards binds only on later changes. Once a kind's files stand undeclared, that moment has passed, so a follow-up is enough.

**Why whoever starts the build asks.** A builder may run where nobody can answer, and by then the Task has started. Whoever starts it can still put another Task first.

**Why the work goes on without a yes.** A project with no declaration is a valid state (DEC-013 point 2). Work nobody watches should not stop for a page it can gain later.

**Why twice in a foundation.** Without a declaration, the skeleton that every slice copies would be built and judged without its kinds' pages. A full one would settle, before any code, where files lie, which is the skeleton's to settle. So the first holds only what is known, and the second follows the code.

**Why always a person.** The declaration decides what every later change to its files is judged by. Authorising a merge does not show that anyone read it. Where changes merge without a person, nothing else would surely stop this one: at the lighter settings no list of files holds a change, only what it does ([pkit:COR-082] point 3).

**The cost.** The person answers one question and authorises one more merge for each new kind, and the Task that asked waits for that merge. A no, or nobody to ask, leaves the first files built without their page. A foundation gains one Task, or two. Nothing but the person catches a kind misread.

### Alternatives considered

- **Every build goes on, and only a follow-up is named.** Rejected: a kind's first files would always be built without its page.
- **Every build stops until the kind is declared.** Rejected: it would halt work nobody watches, and projects that chose to declare nothing.
- **The builder adds the declaration to its own change.** Rejected: it would not bind there (DEC-013 point 4).
- **Installing software-engineering writes it or asks.** Rejected: a command cannot judge what code is to those who use it, and an install may run with nobody there.
- **The person writes it.** Rejected as the default: they would have to learn its form, for no judgement their acceptance does not already give.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record ([pkit:COR-066] point 5). Accepting this record accepts them:
  - **DEC-013 point 2,** narrowed: "and none stops for the absence." becomes *and none stops for the absence, save before the first files of a kind (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] point 4).*
  - **DEC-013's Implications,** "Not decided here": "and whether a walking skeleton proposes the project's declaration of kinds, which would bind from the change after the skeleton's (point 4)." becomes *and who writes the project's declaration of kinds, and when (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer]).*
  - **[project-management:DEC-063-task-builder] point 1,** widened by a last bullet: *__The first files of a kind of software take their declaration first,__ where software-engineering is installed. Outside a foundation, whoever starts a Task's first build, a lead or a session of a project with no topology among them, sees before any code is written whether the Task would write the project's first files of a kind that its declaration of kinds does not cover. They then show the person the exact text that would declare it, and ask in one line whether to. A yes accepts that text and has a Task for it filed and scheduled, but authorises no merge. That Task lands first, and the Task that asked is built from a base that holds it. On a no, or where no person answers in the session, the build goes on, and the follow-up is named (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] point 4).*
  - **DEC-063 point 7,** narrowed: in the bullet "Then the seat.", "files the follow-ups for the person to schedule," becomes *files the follow-ups for the person to schedule, save one that an open Task already proposes or that the person refused on an earlier Task, as whoever files them where no seat runs does too (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] points 4 and 5),*
  - **DEC-060 point 2,** widened: after the bullet "The records first.", a new bullet: *__Then the declaration of kinds,__ where software-engineering is installed and the work brings a kind of software that the project's declaration does not cover. A Task before the walking skeleton, or before the first slice it is folded into, declares that kind as [software-engineering:DEC-015-kinds-declared-by-engineer] point 3 says. Where the skeleton's code then differs, a Task after it corrects the declaration, and the slices still to plan wait for it. Each change merges only once a person has accepted the declaration's text, an act of its own beside authorising the merge (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] points 3 and 5).*
  - **DEC-060 point 3,** widened: after "or whether the foundation settles it by a record or by the skeleton.", it adds *Where software-engineering is installed, the plan also names each kind of software the work brings that the declaration of kinds does not cover (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] point 3).*
  - **[project-management:DEC-055-pr-lists-answers] point 3,** widened: at the end of its first paragraph, it adds *Likewise, where an accepted record of an installed capability has a person accept a text in the change as an act of its own, such as a declaration of kinds or an entry of the conventions corpus, the change merges only once a person has accepted that text as it stands at the head that merges. Neither authorising the merge nor a standing authorisation gives that acceptance, at any level or step of the stops ([COR-072](../../../decisions/core/COR-072-delegation-levels.md) point 13, [COR-082](../../../decisions/core/COR-082-stops-at-the-merge.md) point 1) (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] point 5).*
- **No companion record.** The edits to DEC-060 carry the foundation's part.
- **Tasks, filed under project-kit#3628:**
  - **software-engineering's:** the software-engineer's definition, the README and the user guide say who writes the declaration, when, and how a person asks for one.
  - **project-management's:** planning a foundation, starting a build and filing follow-ups do as DEC-060 and DEC-063 then say, a refusal being recorded through the mechanism for machine-read notes ([project-management:DEC-101-machine-notes-one-mechanism] point 1).
  - **The hold at landing,** project-management's: a check holds a change whose text no person has accepted, a declaration or a skeleton's entries alike. Until it is built, whoever lands the change holds it.
- **No migration:** no file a project owns changes. Each Task declares its changeset.
