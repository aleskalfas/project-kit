---
id: DEC-095
title: A state issue carries a label of its own, so a person can hide state issues from the host's list
status: proposed
date: 2026-12-05
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** pkit's own listings already leave state issues out, but the host's page of issues shows them among the work. Where the repository allows labels, each seat's state issue carries a label of its own, `state-issue`, so a person hides every state issue with one filter, `-label:state-issue`. The command that creates the seats' state issues creates the label, and has the code that writes to state issues put it on them. pkit never judges an issue by the label: it still tells a state issue by its hidden marker, as before.

Say a project adds two worker seats. `create-seats` creates their state issues, then, as its last step, creates the label `state-issue` and puts it on each seat's state issue. The person's issue list, filtered with `is:open -label:state-issue`, then shows only the work. In a repository that cannot create labels, the run says so and creates the state issues without it, as today.

## Context

A state issue holds one piece of shared state that changes while agents work, such as which clone holds a seat ([project-management:DEC-058-state-issues]). It sits outside the work hierarchy, and a hidden marker in its first comment and its description says what it holds. The marker needs no label, so a repository that cannot create labels holds state issues too (DEC-058 point 2). pkit's one read of issues leaves state issues out by that marker (DEC-058 point 3), so no listing, check or plan of pkit's counts them as work.

The host's own page of issues reads no hidden marker, and shows each seat's state issue among the issues of work, one for each seat the project declares. A person who reads that page to see the work wants to hide them with one filter. Nothing a state issue carries today lets them:

- **Its title**, `Seat <name>`, cannot be filtered out reliably: the host's search matches words, not a prefix.
- **A seat's label** (`seat:<name>`, [project-management:DEC-086-owner-summary] point 4) sits on a seat's state issue where the project keeps owner summaries on labels, but it sits on the issues of work that seat owns too, so filtering it out hides the work as well.

## Decision

**Where the repository allows labels, each seat's state issue carries the label `state-issue`, which pkit creates with a marker in its description. It is for the person's view of the host's list alone, and pkit judges no issue by it.**

### 1. The label, and its marker

- **The name** is `state-issue`, so the filter that hides state issues is `-label:state-issue`. It shares no prefix with a seat's label or with an axis's labels, such as `state:`.
- **The marker.** The label's description carries `(pkit:label=state-issue)`, a text of its own that differs from the hidden marker of a state issue. The description also says what the label is for and how to filter it out. pkit treats a label of that name, in any case, as its own only where its description carries the marker.

### 2. pkit judges no issue by it

The label is a view for people, like a state issue's description (DEC-058 point 4). The hidden marker stays the one way pkit tells a state issue from an issue of work (DEC-058 point 2). No command decides from the label whether an issue is a state issue or what one holds, and none reads which issues carry it. So a state issue without the label is still a state issue, an issue of work that carries it is still work, and the label is never an input to a gate, a move of the lifecycle or the cascade (DEC-058 point 3). The one read of it is the setup's read of the repository's labels, which learns whether the label exists and is pkit's (point 3).

### 3. The command that creates the seats' state issues sets it up

- **When.** The command that creates the seats' state issues ([project-management:DEC-059-topology-of-seats] point 3) puts the label on the state issue of each seat in use the topology names, as its last step, after it creates the new state issues and after any other step of its run. So it labels the state issues it creates, and those of seats already in place, the first time it runs after this record. A label a person removes by hand returns at the next run.
- **It reads no issue's labels.** It adds the label to each of those state issues whether or not it carries it, since adding a label already there changes nothing. So each run asks to label every seat's state issue, not only those that lack the label.
- **Through the state-issue seam.** Adding the label is a write to a state issue, so the code that writes to state issues makes it ([project-management:DEC-086-owner-summary] point 8). The label is no state: adding it reopens no state issue a person closed.
- **The person authorises it,** as they authorise creating the state issues, since it creates a label in their repository and writes on issues.
- **It creates the label** where the repository has none of that name.
- **It never adopts a label of that name that lacks the marker,** which may be the project's own ([project-management:DEC-036-substrate-pluggable-adoption] point 5). It labels nothing, and names the label for the person to rename.
- **A repository that cannot create the label** keeps its state issues unlabelled. The run says why, and does not fail for it, since a state issue needs no label (DEC-058 point 2).
- **A failure stops no other step.** A read of the repository's labels or an add that GitHub fails, and a person's refusal, end the run as they end it in the run's other steps, each label added staying, and the next run adds the label again. Since the step comes last, none of them stops another step of the run, such as the owner summaries' setup.
- **A state issue is created first and labelled after,** in a write of its own, so a label that cannot be added never stops a seat from getting its state issue.

## Rationale

**Why a label.** A label is the one mark the host's list both shows on every issue and filters out in one term, in every repository that allows labels. The same reason put owner summaries on seats' labels ([project-management:DEC-086-owner-summary], "Why a label where it can be created").

**Why a label of its own, not a seat's label.** A seat's label marks the issues a seat owns, issues of work among them, so filtering it out hides work. One label for every state issue hides all of them, whatever their seats, with one filter.

**Why pkit judges no issue by it.** The marker already tells a state issue in every repository, labels or none. A second sign that pkit judged by would have to agree with the first, and a label anyone with triage access can add or remove would make a state issue's status depend on it. As a view alone, a wrong label costs a person's filter, never a listing or a write.

**Why it reads no issue's labels.** The state-issue seam reads no state issue's labels ([pkit:ADR-071] point 7), and a read of them from a listing outside the seam would make a second reader of a state issue ([pkit:ADR-108] point 7). An add changes nothing where the label is there already, so the setup needs no read to stay idempotent. The cost is a question that names every seat's state issue at each run, and one write for each.

**Why the seam writes it.** DEC-086 point 8 keeps the state-issue seam the one code that writes to a state issue, so a person or a guard looks for a state issue's writes in one place. The label's name and marker, and its creation in the repository, which writes to no issue, stay with the setup.

**Why last.** The label serves a person's filter alone, so no other step of the run waits on it. Run last, a failed label step, or one the person does not authorise, leaves every other step done.

**Why the setup, and why it labels seats already in place.** The setup is the reviewed step that already creates the state issues and, under DEC-086, the seats' labels, so it learns once what the repository allows. Labelling the state issues already in place lets a project with seats get the filter by running the setup again, as DEC-086's summaries reach a project with seats in place.

### Alternatives considered

- **A word in the title, such as `[state]`.** Rejected: the host's search does not exclude by a title's prefix in one reliable filter.
- **An issue type for state issues.** Rejected: issue types exist only for an organisation's repositories, and a state issue takes none of the hierarchy's types (DEC-058 point 3).
- **Closing state issues so the open list hides them.** Rejected: a state issue in use stays open, and one closed is reopened by the next command that writes to it (DEC-058 point 3).
- **Read the label as the mark of a state issue.** Rejected: DEC-058 point 2 keeps state issues in repositories that cannot create labels, and two signs could disagree.
- **Read which state issues lack the label, and ask to label only those.** Rejected, as "Why it reads no issue's labels" says.
- **Write the label from a module of its own, outside the state-issue seam.** Rejected: DEC-086 point 8 keeps the seam the one writer of a state issue.
- **Stop the run where the label cannot be set up,** as DEC-086 stops where a seat's label cannot be created once labels are recorded. Rejected: a seat's label carries the owner summaries the listings read, while this label serves only a person's filter, so its absence costs nothing pkit needs.

## Implications

- **`create-seats`** creates the label and labels the seats' state issues as point 3 says, with its own question to the person, as its last step, after the creation of the state issues and the owner summaries' setup. Its dry run says that it would label them, and reads nothing.
- **The state-issue seam** gains one write: it adds a label its caller names to a state issue, in a write of its own, reading none of the issue's labels first. It still creates a state issue with no label (ADR-071 point 5), and reads no label (ADR-071 point 7). The label's name and marker, and its creation in the repository, live in a module of the setup's.
- **The project-management README's section on state issues and topologies of seats** names the label and the filter.
- **A surface change** of project-management: `create-seats` creates a label and writes on issues it left alone before. It needs no migration: a project with seats in place gets the label when it runs `create-seats` again, and nothing reads it.
- **Edits to accepted records, made once this record is accepted:**
  - **[project-management:DEC-058-state-issues] point 2,** after "so a repository that cannot create labels holds state issues too ([project-management:DEC-043-ownership-substrate-selection] point 2).", adds "Where the repository allows labels, a seat's state issue also carries a label of its own, which lets a person hide state issues from the host's list and by which pkit judges no issue (refinement per [project-management:DEC-095-state-issue-label])."
  - **[project-management:DEC-058-state-issues] point 3,** after "and one closed by hand while its state is in use is reopened by the next command that writes to it.", adds "Adding the label a person filters state issues by reopens none, since the label is no state (refinement per [project-management:DEC-095-state-issue-label])."
  - **[pkit:ADR-071] Summary,** after "**Its writes:** a new state issue, one comment for each change, the description's region rewritten whole, and a reopen or a close.", adds "Where the setup asks, it also adds the label a person filters state issues by (refinement per [project-management:DEC-095-state-issue-label])."
  - **[pkit:ADR-071] point 5,** after its bullet "**A new state issue** …", adds the bullet "**The label a person filters by.** Where the setup asks, the seam adds to a state issue the label its caller names, in a write of its own, and reads none of the issue's labels first, since an add of a label already there changes nothing. The label is no state, so its add reopens no closed state issue (refinement per [project-management:DEC-095-state-issue-label])."
  - **[pkit:ADR-108] point 7,** in its bullet "**One writer of a state issue.**", after "built by the ownership seam's constructor (point 4).", adds "Its writes also include the label a person filters state issues by, which the setup asks it to add (refinement per [project-management:DEC-095-state-issue-label])."

  [project-management:DEC-086-owner-summary] point 8 stands as it is, since the seam stays the one code that writes to a state issue.
