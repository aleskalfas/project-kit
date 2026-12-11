---
id: DEC-015
title: The software-engineer proposes the project's declaration of kinds, in a change of its own, and a person accepts it there
status: proposed
date: 2026-12-11
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a project's declaration of kinds says which kinds of software its code is, such as a command-line tool or a web service, and which files each covers. No person writes it. The software-engineer, software-engineering's agent that builds code, writes it in a change that holds the declaration alone, and a person reads it and accepts it in that change, as an act of its own beside authorising the merge. Where it is wrong, the person says what differs, and the agent writes it again. The agent proposes it at two moments. New work that plans a foundation gets a Task for the declaration after its records and before its walking skeleton, so the skeleton is built and judged by the kinds' pages of good practice. Outside a foundation, a build that finds the declaration does not describe a file its change writes goes on as the declaration stands, and names a Task that proposes the declaration as a follow-up. No walking skeleton proposes it, since its own code would be judged without it.

Say a team plans a new booking product, a web service under `service/` and a web frontend under `web/`, as its architecture record places them. The foundation's Tasks run: the records, then the declaration, then the skeleton. The software-engineer builds the declaration's Task: a web service covering `service/**` and a web frontend covering `web/**`, each with the record it read them from. The person reads the two kinds in the pull request, accepts them, and the change merges. The skeleton is then built with the web service's and web frontend's pages binding on its files. A year later, a build that adds a command-line tool under `cli/` finds no kind covers it. It builds its Task as the declaration stands, and its result names a follow-up: a Task that adds the command-line tool covering `cli/**`.

## Context

[software-engineering:DEC-013-pages-by-kind-of-software] has a project declare once, in a file of its own, which kinds of software its code is and which files each kind covers, so that only those kinds' pages of good practice reach its agents (point 2). This record calls that file the *declaration*, and [pkit:ADR-116] decides how it is kept and read. DEC-013 reads everything at the change's base, so a declaration that code relies on lands in a change of its own first (point 4). It leaves open who writes the declaration, and when, naming among its undecided items whether a walking skeleton proposes it.

The person who will accept the declaration does not want to write it: "I will not write any file. This should be written by some agent." That requirement covers the declaration alone. Every other file the methodology asks a person to write stays as its records leave it.

Two records already have an agent write what a person then accepts. [software-engineering:DEC-004-skeleton-conventions-in-corpus] has the software-engineer write the conventions a walking skeleton settles, which a person accepts with the skeleton's change. [project-management:DEC-060-foundation-before-slices] has new work whose Tasks share an open choice build a foundation first, its records, then a walking skeleton, before the slices are planned.

## Decision

**The software-engineer proposes the project's declaration, in a change that holds the declaration alone, and a person accepts it in that change, never writing it. The agent proposes it in a foundation, in a Task between the records and the walking skeleton, and outside a foundation, as a follow-up of any build whose change writes a file the declaration does not describe.**

### 1. The software-engineer writes the declaration, and no person does

- **The declaration's author** is the software-engineer. It writes each kind, from software-engineering's list of names, with the files it covers by pattern, and the files it leaves out, each with its reason (DEC-013 point 2).
- **From what the base holds.** It reads each kind from what the code is to those who use it (DEC-013 point 1): the code at the change's base, and, for code not yet written, the accepted records that say what the work builds and where its parts live. In the change's description it names, for each kind, the files or the record it read it from.
- **A kind no name covers** gets no entry. The agent names it in its hand-off, with DEC-013 point 1's ways out: the project's conventions, or a page of the project's own.
- **No person writes the file.** A person who wants it otherwise says so in words, and the agent writes those words into it.

### 2. The declaration lands in a change of its own

- **A declaration's Task** is a Task whose change edits the project's file for the declaration and no other file. The software-engineer builds it. Its change writes the declaration where the project has none, or changes the one at its base.
- **It lands before the code that relies on it,** since the declaration binds from the next change on (DEC-013 point 4).
- **It can mend a broken declaration.** A change that edits that file alone is answered as though the file were empty where the declaration at its base cannot be read (DEC-013 point 5), so a declaration's Task is built and reviewed even then.

### 3. In a foundation, the declaration's Task comes between the records and the skeleton

- **Where it is asked.** Where software-engineering is installed and a foundation is planned ([project-management:DEC-060-foundation-before-slices] point 2), and the work brings code of a kind of software that the declaration at the foundation's base does not cover, the foundation's chain holds a declaration's Task after the records Task and before the walking skeleton. Where the skeleton is folded into the first slice, the declaration's Task still comes before it.
- **The plan shows it.** The first plan says, for each kind the work brings, whether the declaration covers it or the foundation's Task for the declaration declares it, so the person sees the judgement at the plan's approval gate (DEC-060 point 3).
- **Where the files go.** The agent takes each kind's patterns from where the accepted records place its parts. Where the work brings one kind and no record places its files, the kind covers the whole repository, and the agent leaves out what the records or the base show is no code of that kind. Where it brings two kinds or more, where each kind's files live is a boundary between parts, which the records Task decides by a record, as DEC-060 point 1 counts the architecture among the choices a foundation settles. Where the records leave it open, the agent makes no such choice in their place, and says so on its Task, as DEC-004 point 1 has it do for an architectural choice.
- **No new kind, no Task.** A foundation whose work brings no named kind, or only kinds the declaration covers with the files the work brings, has no declaration's Task.
- **The declaration alone calls for no foundation.** A kind the declaration lacks is no choice two Tasks would each make (DEC-060 point 1), so outside a foundation point 4 answers it.

### 4. Outside a foundation, a build that finds the declaration wrong names a follow-up

- **What it finds.** The software-engineer, building any Task but a declaration's Task, reads whether the declaration at its base describes each file its change writes. It does not describe a file where the file is code of a named kind that no declared kind covers, or a declared kind covers it and it is no code of that kind. Both are judgement calls, which it names as [software-engineering:DEC-008-senior-engineer-method] point 1 has it name any.
- **It builds as the declaration stands.** It neither edits the declaration in its change nor stops for it: the change is built and judged by the pages the answer gives at its base (DEC-013 point 2, "none stops for the absence").
- **It names a follow-up.** Its result names a declaration's Task to file, with the declaration it would write and what it read each kind from, as [project-management:DEC-063-task-builder] point 5 has a result name any follow-up. None is named where an open declaration's Task already proposes that change to the declaration.
- **Code that stood before the declaration** meets this the same way: in a project that installs software-engineering, or upgrades into the release that brings the declaration, with code already written, the first build whose change writes that code names the follow-up.
- **A person may file one at any time,** such as on installing software-engineering. The software-engineer builds it as points 1 and 2 say.

### 5. A person accepts the declaration in its change, as an act of its own

- **What the person reads.** The change's description shows the declaration as it stands, word for word, with what each kind was read from (point 1).
- **An act of its own.** The person accepts it having read it, beside authorising the merge, which accepts nothing, as DEC-004 point 3 has a person accept a skeleton's entries. The change merges only once the person has accepted the declaration as it stands at the head that merges, and a declaration changed after the acceptance, such as in a fix round, is accepted again.
- **A declaration the person refuses** is written again by the agent, as the person says, or the change closes unmerged where the person wants none. A person never edits the file to mend it (point 1).
- **Nobody to ask.** Where the agent cannot reach a person, it hands back as DEC-004 point 3 has it hand back the skeleton's entries, and the change waits in review until a person accepts the declaration.

## Rationale

**Why the software-engineer, and not the planner or the architect.** A kind is what code is to those who use it, read from the code and from the records that say what the work builds. The software-engineer reads both before it builds anything, and is software-engineering's own agent that writes, so the declaration it writes is the capability's data written by the capability's agent. The planner, whoever slices the work into Tasks, reads no code; it decides only that a Task comes and where, which is what DEC-060 has it decide. The architect's writes are the project's architecture records and documents ([pkit:COR-024]), and the declaration is neither: a record may place a kind's parts, and the declaration then follows it.

**Why a change of its own.** The declaration binds from the next change on (DEC-013 point 4). In a change with code, it would bind none of that code, and the person would accept it beside code judged without it. Alone, it is judged quickly, it lands under DEC-013 point 5's answer even where the file at its base is broken, and the person reads one thing.

**Why between the records and the skeleton, and not in the skeleton's change.** The skeleton sets the patterns every slice copies (DEC-060 point 2). Built before the declaration lands, its code would be built and reviewed without the kinds' pages, and the slices would copy patterns that break those pages' lines, which a later change would have to undo. Landed after the records, the declaration can place each kind's files where the records place its parts, and nothing decided by a record is decided again by a pattern.

**Why a build outside a foundation names a follow-up, and does not stop.** A project with no declaration, or a kind it lacks, is a valid state: its agents read the pages that carry no kind, and none stops for the absence (DEC-013 point 2). Stopping would hold every Task of a project that has not yet declared, or make it step back for a change it did not ask for. Named in the result, the declaration's Task reaches the person through the follow-ups a seat already files, and the code built before it lands is judged as the declaration then stood.

**Why the person accepts it as an act of its own.** The declaration selects the practice every later change of its files is judged by, so whoever chose it chose that practice. The agent chooses it, so the person's reading keeps the choice the person's, as DEC-004 keeps a skeleton's entries. A merge authorised before the run is read by no one, and one authorised after it judges the change as a whole, so neither accepts the declaration.

**Why a person never mends the file.** The person asked for it: the declaration is a file of patterns and reasons, and its form is the agent's to get right. A person who mends it by hand writes it, and the agent's next proposal would start from what it did not write.

**The cost.** A foundation that brings a kind gains a Task, and the skeleton waits for it. Code built before its declaration lands is judged without its kind's pages, and its later changes meet those pages' lines then. The person reads and accepts one more change for each declaration, and the agent's reading of a kind can be wrong, which only the person catches.

### Alternatives considered

- **The walking skeleton's change proposes the declaration,** as DEC-013 left open. Rejected: the skeleton's own code would be judged without it, and its patterns would carry that into every slice (Rationale).
- **The install or upgrade of software-engineering writes it.** Rejected: a command cannot judge what code is to those who use it, and a project's kinds are its own to declare ([pkit:ADR-116], which takes no capability's contribution as a declaration). A person may still file a declaration's Task then (point 4).
- **The first build that meets an undeclared kind narrows itself to the declaration, or steps back for it.** Not taken: the absence stops nothing (DEC-013 point 2), so the Task's work would be given up or delayed for a change it did not ask for.
- **The declaration written in the foundation's records Task.** Not taken: that Task holds records, and the declaration places files by the patterns the records may decide, so it follows them.
- **The planner or the architect writes it.** Rejected (Rationale).
- **A person writes it, an agent reviewing it.** Rejected: the person asked not to.

## Implications

- **What accepting this record authorises:** its five points, the edits below, and the Tasks.
- **No companion record in project-management.** Point 3 places the declaration's Task in a foundation's chain, which DEC-060 point 2 decides, and has the plan show it, which DEC-060 point 3 decides. Its reasons are this record's, so DEC-060 is refined in place, as DEC-004 refined it for a skeleton's entries, and that refinement is a decision of its own, which accepting this record accepts (the decisions README, "Refining an accepted record"). Point 4's follow-up needs no change of project-management's: a result already names follow-ups, and the seat already files them ([project-management:DEC-063-task-builder] points 5 and 7).
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown to that person first (COR-066 point 5):
  - **DEC-013's Implications,** completed: in its item "Not decided here", the clause "and whether a walking skeleton proposes the project's declaration of kinds, which would bind from the change after the skeleton's (point 4)" reads *and who proposes the project's declaration of kinds, and when, which [software-engineering:DEC-015-kinds-declared-by-engineer] decides: the software-engineer, in a change of its own, before the walking skeleton in a foundation and as a build's follow-up outside one, no skeleton proposing it (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer])*.
  - **DEC-060 point 2,** widened: after its bullet "The records first", a bullet titled *Then, where software-engineering is installed, the declaration of kinds* reads *Where the work brings code of a kind of software that the project's declaration of kinds at the foundation's base does not cover, a Task after the records Task writes that declaration, in a change of its own, before the walking skeleton is built on it. The software-engineer builds it, and a person accepts the declaration in that change, as an act of its own beside authorising its merge, which accepts none. The change merges only once it is accepted (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] point 3).*; and its sentence "The records still come first." reads *The records still come first, and the declaration's Task, where there is one, comes after them.*
  - **DEC-060 point 3,** widened: after its sentence "For each shared choice, the plan says whether it is settled and where, or whether the foundation settles it by a record or by the skeleton.", it adds *Where software-engineering is installed, it also says, for each kind of software the work brings, whether the project's declaration of kinds covers it or the foundation's Task for the declaration declares it (refinement per [software-engineering:DEC-015-kinds-declared-by-engineer] point 3).*
- **Tasks, filed under project-kit#3628,** each citing this record, each waiting on DEC-013's mechanism Task, since the declaration and its schema are built there:
  - **The software-engineer's,** software-engineering's: its definition says that it writes the declaration only in a declaration's Task, from what the base holds, naming what it read each kind from, and hands it to the person to accept as point 5 says; that, building any other Task, it names a declaration's Task as a follow-up as point 4 says; and its line on what it does not author admits the declaration. software-engineering's README and user guide say who writes the declaration and when.
  - **The foundation's,** project-management's: the pm skill's batch planning and the project-manager's definition add the declaration's Task to a foundation's chain, and the line at the plan's gate, as DEC-060 points 2 and 3 read once refined.
- **Not decided here:** how the landing holds a declaration's change that no person has accepted, which, like a skeleton's entries, no check holds yet (DEC-004, Implications; DEC-060, Implications).
- **Surface change:** each Task declares its changeset. **No migration:** no file a project owns changes.
