---
id: DEC-095
title: A state issue carries a label of its own, so a person can hide state issues from the host's list
status: proposed
date: 2026-12-05
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** pkit's own listings already leave state issues out, but the host's page of issues shows them among the work. Where the repository allows labels, each seat's state issue carries a label of its own, `state-issue`, so a person hides every state issue with one filter, `-label:state-issue`. The seats' setup asks the person once, before it creates anything, about every label the seats use: this one, and the seats' own labels where owner summaries live on them. It says what each gives the person and what the seats do without it. Where the repository refuses a label for want of rights, the setup prints its exact name and description for whoever manages the repository, and the seats work without it. No later run asks about labels: it only puts on the state issues a label the repository already holds. pkit never judges an issue by the label: it still tells a state issue by its hidden marker, as before.

Say a project adds two worker seats and sets up owner summaries. Before it creates anything, `create-seats` lists three labels to create, `seat:worker-1`, `seat:worker-2` and `state-issue`, each with what it gives and what the seats do without it, and asks once. On a yes it creates the labels, then the state issues, then the summaries, and last puts `state-issue` on each seat's state issue. The person's issue list, filtered with `is:open -label:state-issue`, then shows only the work. In a repository where the person may not create labels, the run names the three labels with their descriptions for the repository's manager, keeps owner summaries in each Task's description, and leaves the state issues unlabelled. Once the manager creates `state-issue`, the next run of `create-seats` puts it on them, asking nothing.

## Context

A state issue holds one piece of shared state that changes while agents work, such as which clone holds a seat ([project-management:DEC-058-state-issues]). It sits outside the work hierarchy, and a hidden marker in its first comment and its description says what it holds. The marker needs no label, so a repository that cannot create labels holds state issues too (DEC-058 point 2). pkit's one read of issues leaves state issues out by that marker (DEC-058 point 3), so no listing, check or plan of pkit's counts them as work.

The host's own page of issues reads no hidden marker, and shows each seat's state issue among the issues of work, one for each seat the project declares. A person who reads that page to see the work wants to hide them with one filter. Nothing a state issue carries today lets them:

- **Its title**, `Seat <name>`, cannot be filtered out reliably: the host's search matches words, not a prefix.
- **A seat's label** (`seat:<name>`, [project-management:DEC-086-owner-summary] point 4) sits on a seat's state issue where the project keeps owner summaries on labels, but it sits on the issues of work that seat owns too, so filtering it out hides the work as well.

The setup already creates one kind of label: each seat's label, under DEC-086 point 4, which it tries under a question of its own, and replaces by the description wherever one cannot be created. A second label asked for at a second question, at another step, would leave the person deciding about labels twice, each time partway through the work, and with no word of what to ask of a repository's manager who can create them.

## Decision

**Where the repository allows labels, each seat's state issue carries the label `state-issue`, which pkit creates with a marker in its description. It is for the person's view of the host's list alone, and pkit judges no issue by it. The seats' setup asks the person once, before it creates anything, about every label the seats use, and later runs ask nothing about labels.**

### 1. The label, and its marker

- **The name** is `state-issue`, so the filter that hides state issues is `-label:state-issue`. It shares no prefix with a seat's label or with an axis's labels, such as `state:`.
- **The marker.** The label's description carries `(pkit:label=state-issue)`, a text of its own that differs from the hidden marker of a state issue. The description also says what the label is for and how to filter it out. pkit treats a label of that name, in any case, as its own only where its description carries the marker.

### 2. pkit judges no issue by it

The label is a view for people, like a state issue's description (DEC-058 point 4). The hidden marker stays the one way pkit tells a state issue from an issue of work (DEC-058 point 2). No command decides from the label whether an issue is a state issue or what one holds, and none reads which issues carry it. So a state issue without the label is still a state issue, an issue of work that carries it is still work, and the label is never an input to a gate, a move of the lifecycle or the cascade (DEC-058 point 3). The one read of it is the read of the repository's labels, which learns whether the label exists and is pkit's.

### 3. The seats' setup asks once, before it creates anything, about every label the seats use

The seats' setup is a run of the command that creates the seats' state issues ([project-management:DEC-059-topology-of-seats] point 3) that creates a state issue or sets up the owner summaries (DEC-086 point 4).

- **Which labels.** `state-issue`, and each seat's label where the run sets up owner summaries, save where the topology keeps them in the description, or where the topology keeps them on the seats' labels already.
- **One question, first.** Before it creates any label, state issue or summary, the setup reads the repository's labels and asks the person once. The question names each label, whether it exists or is to be created, what it gives the person and what the seats do without it:
  - **a seat's label:** with it, the listings name each Task's owner without replaying the Task's history; without it, each Task's owner is kept in a block of its description, or, where the topology keeps owner summaries on the seats' labels, the run stops.
  - **`state-issue`:** with it, the filter `-label:state-issue` hides the seats' state issues from the host's list; without it, they show there among the work, and pkit's own listings leave them out either way.

  The same question covers the state issues to create and the summaries to write, so the setup asks nothing after it. It replaces the question the owner summaries' setup asked of its own.
- **A refusal stops the run** before anything is created, so a person who reads what the labels need may first ask the repository's manager for them.
- **The labels come first.** On a yes, the setup creates the missing labels, then the state issues, then the owner summaries, and last puts `state-issue` on the seats' state issues (point 5).
- **A label GitHub refuses for want of rights** leaves the seats to work without it. The run prints each such label's exact name and description, for the person to give whoever manages the repository, and says what the seats do without each. Where it is a seat's label, owner summaries live in the description (DEC-086 point 4), save where the topology keeps them on the seats' labels, where the run stops before it creates anything else. Where it is `state-issue`, the state issues stay unlabelled, and the run does not fail for it, since a state issue needs no label (DEC-058 point 2).
- **Any other failure is GitHub's,** not the repository's: a read of the labels that fails, or a creation that fails for any cause but want of rights, such as the network. The run stops at once with exit 3, each label created staying, and records nothing from it. A failure of GitHub's is never read as a repository that cannot hold a label.
- **A label of that name that lacks the marker is never adopted,** since it may be the project's own ([project-management:DEC-036-substrate-pluggable-adoption] point 5). For `state-issue`, the run names it for the person to rename and labels nothing. For a seat's label, the run stops and names it, as DEC-086 point 4 has it.

### 4. Later runs ask nothing about labels

A run that creates no state issue and sets up no owner summaries asks no question and creates no label. It puts `state-issue` on the seats' state issues where the repository holds it with its marker (point 5), and where it does not, says so, with the label's exact name and description for whoever may create it, and exits 0. So a rerun from a script never stops on a question nobody is there to answer, and a label a manager creates later reaches the state issues at the next run. A label a person removes by hand returns there too.

### 5. The label goes on the seats' state issues last, through the state-issue seam

- **Last, at every run,** after every other step of the run, so a failed or refused label step leaves every other step done.
- **Through the state-issue seam.** Adding the label is a write to a state issue, so the code that writes to state issues makes it ([project-management:DEC-086-owner-summary] point 8). The label's name and marker, and the creation of the labels in the repository, which write to no issue, stay with the setup.
- **Only on a state issue of that seat.** The seam takes the open state issues from the one read of issues, and adds the label only to a number the topology names whose description's marker names that seat. A number that names an issue of work, or a state issue a person closed, is said and not labelled, and fails nothing. So the label is never put on an issue of work by a wrong number, and its add reopens no state issue, since the label is no state.
- **It reads no issue's labels.** It adds the label to each of those state issues whether or not it carries it, since adding a label already there changes nothing.
- **A state issue is created first and labelled after,** in a write of its own, so a label that cannot be added never stops a seat from getting its state issue. An add that GitHub fails ends the run with exit 3, each label added staying, and the next run adds the label again.

## Rationale

**Why a label.** A label is the one mark the host's list both shows on every issue and filters out in one term, in every repository that allows labels. The same reason put owner summaries on seats' labels ([project-management:DEC-086-owner-summary], "Why a label where it can be created").

**Why a label of its own, not a seat's label.** A seat's label marks the issues a seat owns, issues of work among them, so filtering it out hides work. One label for every state issue hides all of them, whatever their seats, with one filter.

**Why pkit judges no issue by it.** The marker already tells a state issue in every repository, labels or none. A second sign that pkit judged by would have to agree with the first, and a label anyone with triage access can add or remove would make a state issue's status depend on it. As a view alone, a wrong label costs a person's filter, never a listing or a write.

**Why one question, before anything is created.** The person decides about the labels once, knowing what each gives and what the seats do without it, before any state issue exists. One who may not create labels learns it there, with the exact text to give the repository's manager, rather than partway through the work. A question per step would ask about labels twice, and each answer after the first would come once the work had begun.

**Why later runs ask nothing.** A run with nothing to set up is the kind a script repeats. A question there could only be refused off a terminal, so a rerun would fail for a label the seats do without. A label the repository lacks is told, never asked for, and reaches the state issues once someone creates it.

**Why want of rights alone sends the seats to their fallbacks.** GitHub refusing for want of rights holds at every retry, so the fallback is the lasting answer, and the manager's text is what changes it. A failure of the network or of GitHub's service passes, so the run stops and is run again. Read as a repository that cannot hold labels, such a failure would record owner summaries in the description for good, from one bad minute.

**Why only a state issue of that seat.** The topology names each seat's state issue by a number a person can mistype. Checked against the listing's marker, a wrong number puts the label on no issue of work, which a person filtering by it would then lose from their view. The listing is one call, and reads no label.

**Why it reads no issue's labels.** The state-issue seam reads no state issue's labels ([pkit:ADR-071] point 7), and a read of them from a listing outside the seam would make a second reader of a state issue. An add changes nothing where the label is there already, so the setup needs no read to stay idempotent.

**Why the seam writes it.** DEC-086 point 8 keeps the state-issue seam the one code that writes to a state issue, so a person or a guard looks for a state issue's writes in one place.

**Why last.** The label serves a person's filter alone, so no other step of the run waits on it. Run last, a failed label step leaves every other step done.

### Alternatives considered

- **A word in the title, such as `[state]`.** Rejected: the host's search does not exclude by a title's prefix in one reliable filter.
- **An issue type for state issues.** Rejected: issue types exist only for an organisation's repositories, and a state issue takes none of the hierarchy's types (DEC-058 point 3).
- **Closing state issues so the open list hides them.** Rejected: a state issue in use stays open, and one closed is reopened by the next command that writes to it (DEC-058 point 3).
- **Read the label as the mark of a state issue.** Rejected: DEC-058 point 2 keeps state issues in repositories that cannot create labels, and two signs could disagree.
- **A question of its own for each kind of label, at the step that uses it.** Rejected, as "Why one question, before anything is created" says.
- **Ask at every run where a label is missing.** Rejected, as "Why later runs ask nothing" says: in a repository that cannot create labels, every rerun would ask.
- **Read which state issues lack the label, and ask to label only those.** Rejected, as "Why it reads no issue's labels" says.
- **Write the label from a module of its own, outside the state-issue seam.** Rejected: DEC-086 point 8 keeps the seam the one writer of a state issue.
- **Label each number the topology names, unchecked.** Rejected, as "Why only a state issue of that seat" says.
- **Stop the run where `state-issue` cannot be created,** as DEC-086 stops where a seat's label cannot be created once labels are recorded. Rejected: a seat's label carries the owner summaries the listings read, while this label serves only a person's filter, so its absence costs nothing pkit needs.

## Implications

- **`create-seats`** asks the one question of point 3 at the seats' setup, before it creates anything, in place of the question it asked before creating the state issues and the one the owner summaries' setup asked. It creates the labels first, as point 3 says, and puts the label on the seats' state issues last at every run, as points 4 and 5 say. Its dry run reads the repository's labels to show the question, and writes nothing.
- **The state-issue seam** gains one write: it adds a label its caller names to an open state issue whose description's marker names the seat, from the rows of the one read of issues, in a write of its own, reading none of the issue's labels first. It still creates a state issue with no label (ADR-071 point 5), and reads no label (ADR-071 point 7). The label's name and marker, and the creation of the labels in the repository, live in a module of the setup's.
- **The project-management README's section on state issues and topologies of seats** names the label, the filter and the one question.
- **A surface change** of project-management: `create-seats` asks one question in place of two, creates a label, and writes on issues it left alone before. It needs no migration: a project with seats in place gets the label when the label exists and `create-seats` runs again, or at its next setup, and nothing reads it.
- **Edits to accepted records, made once this record is accepted:**
  - **[project-management:DEC-058-state-issues] point 2,** after "so a repository that cannot create labels holds state issues too ([project-management:DEC-043-ownership-substrate-selection] point 2).", adds "Where the repository allows labels, a seat's state issue also carries a label of its own, which lets a person hide state issues from the host's list and by which pkit judges no issue (refinement per [project-management:DEC-095-state-issue-label])."
  - **[project-management:DEC-058-state-issues] point 3,** after "and one closed by hand while its state is in use is reopened by the next command that writes to it.", adds "Adding the label a person filters state issues by is no such write: it goes only on an open state issue and reopens none, since the label is no state (refinement per [project-management:DEC-095-state-issue-label])."
  - **[project-management:DEC-086-owner-summary] point 4,** in its bullet "**The setup chooses.**", after "and says which it chose and why.", adds "It asks the person once, before it creates anything, in the one question that covers every label the seats use, and creates the labels before anything else. It records the description only where GitHub refuses a seat's label for want of rights, and then names each such label, with its description, for whoever manages the repository. Any other failure records nothing, and stops the run (refinement per [project-management:DEC-095-state-issue-label])."
  - **[pkit:ADR-071] Summary,** after "**Its writes:** a new state issue, one comment for each change, the description's region rewritten whole, and a reopen or a close.", adds "Where the setup asks, it also adds the label a person filters state issues by (refinement per [project-management:DEC-095-state-issue-label])."
  - **[pkit:ADR-071] Summary,** in its bullet "**What it never reads:**", "The caller passes the issue's number, the key, the members, and the clone's key and place." becomes "The caller passes the issue's number, the key, the members, the clone's key and place, and the label to add (refinement per [project-management:DEC-095-state-issue-label])."
  - **[pkit:ADR-071] point 5,** after its bullet "**A new state issue** …", adds the bullet "**The label a person filters by.** Where the setup asks, the seam adds to a state issue the label its caller names, in a write of its own, and reads none of the issue's labels first, since an add of a label already there changes nothing. It adds it only to a number that the one read of issues lists open with a description whose marker names the state's key, so it never labels an issue of work (refinement per [project-management:DEC-095-state-issue-label])."
  - **[pkit:ADR-071] point 5,** in its bullet "**Reopen and close.**", after "A write to a closed state issue reopens it first (DEC-058 point 3).", adds "The label a person filters by is no such write: the seam adds it only to an open state issue and reopens none, since the label is no state (refinement per [project-management:DEC-095-state-issue-label])."
  - **[pkit:ADR-071] point 7,** in its bullet "**The topology, any other configuration and the clone's runtime file.**", "The caller passes the issue's number, the key, the members, the gate's mode, and the clone's key and place." becomes "The caller passes the issue's number, the key, the members, the gate's mode, the clone's key and place, and the label to add (refinement per [project-management:DEC-095-state-issue-label])."

  [project-management:DEC-086-owner-summary] point 8 stands as it is, since the seam stays the one code that writes to a state issue. [pkit:ADR-108] point 7 stands as it is: its list of the seam's writes is not closed, and ADR-071 point 5 is the one home of this write.
