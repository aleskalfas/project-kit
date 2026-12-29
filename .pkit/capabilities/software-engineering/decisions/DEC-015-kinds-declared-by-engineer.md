---
id: DEC-015
title: The software-engineer writes the declaration of kinds, and a person accepts it
status: accepted
date: 2026-12-11
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the agents that write and review a project's code can follow written good practice for the kind of software at hand, such as a command-line tool or a page people open in a browser. They follow it only once a small file says which kinds of software the project holds, and in which folders. The agent that writes the code writes that file, and a person accepts it. Whoever asks the person to schedule work that would add a project's first files of a new kind asks in the same question whether to add that kind to the file first. On a no, the work goes ahead without it. Larger new work, which starts from a plan the person approves, names its kinds in that plan instead.

Say a bicycle repair shop's project holds only a command-line tool, and a new Task adds its first web page. The session asks the person: "Shall I schedule the repair page? It will be the project's first web page, in `shop/`. Declare that kind first, so that good practice for web pages applies?" On a yes, the agent that writes the code first makes a small change that adds:

```yaml
web-frontend:
  covers: ["shop/**"]
```

The person reads those lines when they authorise its merge, which accepts them. The page is then built by that practice.

## Context

[software-engineering:DEC-013-pages-by-kind-of-software] has a project declare, in one file, which kinds of software its code is and which files each covers (point 2). That file is its *declaration*. Agents read only a declared kind's page of good practice, and take the declaration from the change's base, so it must land before the code that relies on it (points 3 and 4). DEC-013 leaves open who writes it, and when. So a person has to learn the form of the file (project-kit#3968), or a project's first web page is built with no web practice (project-kit#4230).

The *software-engineer* is software-engineering's agent that writes code. Larger new work starts with a *foundation*: its accepted records, then a *walking skeleton*, a thin slice end to end whose code settles where things lie ([project-management:DEC-060-foundation-before-slices] point 2).

## Decision

**The software-engineer writes the declaration, in a change that holds no code and merges only once a person has accepted its text. It comes before the first files of a kind: in a foundation, ahead of the walking skeleton; elsewhere, where the person says yes when asked to schedule the Task.**

### 1. The software-engineer writes it

- **What it writes.** Each kind, by a name on software-engineering's list, with the files it covers and the files it leaves out, each with its reason (DEC-013 point 2). It reads these from the code at the change's base and, for code not yet written, from the accepted records that place it. After a yes (point 4), it declares that kind in that folder, and no other.
- **A kind the list lacks** gets no entry and brings no question. The agent says so, with the ways out DEC-013 point 1 gives.

### 2. It lands in a change of its own

The declaration changes only in a change that holds no code, which lands before the code that relies on it (DEC-013 point 4). A *declaration's Task* is one that makes such a change.

### 3. In a foundation, it comes before the skeleton, and is corrected after it

- **Before.** Where the work brings a kind the declaration does not cover, a declaration's Task comes between the foundation's records and its walking skeleton, or the first slice the skeleton is folded into. The plan the person approves names the kind.
- **Only what the records place.** The Task declares each new kind in the folders the accepted records give it. A single new kind that no record places covers the whole repository, less what is already something else. Of two or more, one that no record places is left out, and the change says so.
- **After.** Where the skeleton's code puts a kind's files elsewhere, or holds a kind left out, a second declaration's Task in the foundation's Feature corrects the declaration from that code. Where the skeleton is folded into the first slice, the later slices wait for that Task.

### 4. Outside a foundation, the person is asked when the Task is scheduled

Where a Task would add the project's first files of a kind the declaration does not cover, whoever asks the person to schedule it asks in the same question whether to declare that kind first, naming the files and the folder. A Task already scheduled is not stopped: it is built as the declaration stands, and a declaration's Task for the kind is filed as its follow-up, unless an open Task already proposes the kind or the person refused it.

- **A yes** is to the kind and the folder, not to a text or a merge. A declaration's Task is filed and scheduled, and the Task that asked waits on it ([project-management:DEC-085-issue-waits] point 1). Where the person refuses the declaration's change, the wait is removed.
- **A no** has the Task built as the declaration stands, and is written on it as a comment.
- **Not asked again** where an open scheduled Task proposes the kind, whose landing the new Task awaits, or where the person said no to the kind or refused it.

### 5. It never merges without the person

- **One act, shown as such.** The person accepts the declaration's text in authorising its change's merge. They are shown the text as it stands at the head that merges, and told that authorising the merge accepts it. Until then the change waits in review.
- **At every level.** No delegate accepts it ([pkit:COR-072] point 13), and no setting merges it without a person, which project-management makes a condition of its own ([pkit:COR-072] point 5).
- **A refusal lasts.** The agent rewrites a refused declaration as the person says, or its change closes unmerged. What the person refused is recorded on its Task, and not proposed again until they ask.

## Rationale

**Why the software-engineer.** It reads the code and the records anyway, and the person still judges whether the practice binds.

**Why before the first files.** Later files copy the first ones, and a page declared afterwards binds only on later changes.

**Why at scheduling.** The person decides there already. Later, an agent may pick a Task and start it in one step, with nobody asked.

**Why twice in a foundation.** The skeleton that every slice copies needs its kinds' pages, yet its code settles where files lie.

**Why always a person.** The declaration decides what every later change to its files is judged by.

**The cost.** Each new kind costs the person one more merge. After a no, or in a Task already scheduled, the first files are built without their page.

### Alternatives considered

- **Every build stops until the kind is declared.** Rejected: it would halt work nobody watches.
- **The builder adds the declaration to its own change.** Rejected: it would not bind there (DEC-013 point 4).

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record, which accepts them ([pkit:COR-066] point 5):
  - **DEC-013's Implications,** "Not decided here": the passage from "and whether a walking skeleton proposes" to its end becomes *and who writes the project's declaration of kinds, and when (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer]).*
  - **[project-management:DEC-006-state-machine-and-cascade],** widened: under the table of authorisations, the paragraph on the Todo → Backlog gate ends with *Where software-engineering is installed, and a Task would add the first files of a kind of software the declaration of kinds does not cover, the user is asked with this move whether to declare it first (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] point 4).*
  - **[project-management:DEC-063-task-builder] point 7,** narrowed: in the bullet "Then the seat.", "files the follow-ups for the person to schedule," becomes *files the follow-ups for the person to schedule, save one to declare a kind of software that an open Task already proposes or the person refused (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] point 4),*
  - **DEC-060 point 2,** widened: after the bullet "The records first.", a new bullet: *__Then the declaration of kinds,__ where software-engineering is installed and the work brings a kind of software the project's declaration does not cover. A Task before the walking skeleton, or before the first slice it is folded into, declares that kind, which the first plan names. Where the skeleton's code then differs, or holds a kind left out, a later Task of this Feature corrects the declaration. Where the skeleton is folded into the first slice, the later slices wait for that Task (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] point 3).*
  - **[project-management:DEC-055-pr-lists-answers] point 3,** widened: at the end of its first paragraph, it adds *A change to the project's declaration of kinds of software waits for a person at every level, as a condition of this capability's own ([COR-072](../../../decisions/core/COR-072-delegation-levels.md) point 5). It merges only where the person who authorises it was shown the declaration as it stands at the head that merges, and told that authorising the merge accepts it (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] point 5).*
  - **project-management's DEC-109 point 5,** on the signs a merge reads, widened: a last bullet, *__The declaration of kinds changed__ (always waits): any difference in the project's file for it ([project-management:DEC-055-pr-lists-answers] point 3).*
- **Tasks.** The software-engineer's definition, the README and the user guide say this. Project-management's planning, scheduling, follow-ups and hold at landing do as the edited records then say. Until that hold is built, whoever lands the change keeps point 5.
- **A page a script writes** is a web frontend's, so the kind covers the script.
- **No migration:** no file a project owns changes.
