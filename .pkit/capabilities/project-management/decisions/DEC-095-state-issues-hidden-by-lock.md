---
id: DEC-095
title: A person hides state issues by their lock, and the seats' setup asks once about the seats' labels
status: proposed
date: 2026-12-05
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** pkit's own listings already leave state issues out, but the host's page of issues shows them among the work. Each state issue's conversation is locked when it is created, and the host's search filters by that, so `is:issue is:open is:unlocked` hides every seat's state issue, with no label at all. `create-seats` prints that filter when it creates state issues, and the project-management README names it. The filter also hides an issue of work a person locked by hand, and shows a state issue whose lock failed until someone locks it. Where the seats' setup uses the seats' own labels, which hold the owner summaries, it asks the person once, before it creates anything. It names each label, with what it gives, what the seats do without it, and the exact name and description to create it by. It reads first whether the person's account may create labels, so one who may not learns it in the question, and chooses to go on without them or to stop and ask the repository's manager. A run that sets something up asks; a run that sets nothing up asks nothing.

Say a person with triage access adds two worker seats and sets up owner summaries. `create-seats` reads the account's rights first. It then lists `seat:planner`, `seat:worker-1` and `seat:worker-2` as labels to create, each with what it gives and what the seats do without it, says that the account may not create labels, and prints each label's name and description, to be used word for word. On a no, nothing is created, and the person hands that text to the repository's manager; once the labels exist, the next run finds them there. On a yes, the run creates the state issues, records that owner summaries live in each Task's description, and prints `is:issue is:open is:unlocked`. Filtered by it, the host's list shows the person only the work.

## Context

A state issue holds one piece of shared state that changes while agents work, such as which clone holds a seat ([project-management:DEC-058-state-issues]). It sits outside the work hierarchy, and a hidden marker in its first comment and its description says what it holds (DEC-058 point 2). pkit's one read of issues leaves state issues out by that marker (DEC-058 point 3), so no listing, check or plan of pkit's counts them as work.

The host's own page of issues reads no hidden marker, and shows each seat's state issue among the issues of work, one for each seat the project declares. A person who reads that page to see the work wants to hide them with one filter.

- **The title**, `Seat <name>`, says what the issue is, but the host's search matches words, not a prefix, so it filters nothing out reliably.
- **A seat's label** (`seat:<name>`, [project-management:DEC-086-owner-summary] point 4) sits on a seat's state issue where the project keeps owner summaries on labels, but it sits on the issues of work that seat owns too, so filtering it out hides the work as well.
- **The lock** does serve. The state-issue seam locks each state issue's conversation as it creates it, so the host lets fewer accounts comment on it (the project-management README, "State issues"). The host's search filters by the lock: on a trial repository, `is:open is:locked` returned exactly its three seats' state issues.

The seats' setup creates labels of one kind: each seat's label, where owner summaries live on labels (DEC-086 point 4). It asked a question of its own for them, after the question that authorised the state issues, and tried each label once the person had said yes. It learned that the account might not create labels only from the host's refusal, partway through the work, and then recorded the description and rewrote the summary of every open issue. It gave no word of what to ask a repository's manager. And it read a refusal for want of rights from the host's answer `HTTP 403`, which the host also gives for a limit on the rate of calls and for an organisation's enforcement of single sign-on.

## Decision

**A person hides the seats' state issues from the host's list by their lock, with the filter `is:issue is:open is:unlocked`, and pkit adds no label for it. The seats' setup reads whether the account may create labels, then asks the person once, before it creates anything, about each seat's label it uses, with the exact text to create each by. Want of rights is read only from that read, never from a failure.**

### 1. A person hides state issues by their lock

- **The filter** is `is:issue is:open is:unlocked`. The lock is the one the state-issue seam makes as it creates a state issue. This record adds no lock, no label and no write on a state issue.
- **Where it is told.** `create-seats` prints the filter when it creates state issues, and the project-management README names it, beside what a state issue is.
- **What it costs.** The filter hides every locked issue, so it also hides an issue of work a person locked by hand. A state issue whose lock failed, which the run names as it creates it, shows in the filtered list until a person locks it on the host.
- **pkit judges no issue by the lock.** The hidden marker stays the one way pkit tells a state issue from an issue of work (DEC-058 point 2). A person who unlocks a state issue only brings it back into their own view.

### 2. The seats' setup asks once, before it creates anything

The seats' setup is a run of the command that creates the seats' state issues ([project-management:DEC-059-topology-of-seats] point 3) that creates a state issue or sets up the owner summaries (DEC-086 point 4). A run that sets something up asks; a run that sets nothing up asks nothing. So a later run that adds a seat, or sets up owner summaries, asks again, about what it sets up.

- **Which labels.** Each seat's label, where the run sets up owner summaries and the topology does not keep them in the description, or where the topology keeps them on the seats' labels already. Elsewhere the setup uses no label, and its question names none.
- **The rights first.** Where a seat's label is to be created, the setup reads, before it asks, whether the account may create labels on the repository, which takes write access, from the host's answer for the repository. That read answers that the account may, that it may not, or, where the answer holds no rights to tell by, as for a credential that is no person's, that it cannot tell. A read that fails stops the run before anything is created.
- **One question.** It names each label, whether it exists or is to be created, what it gives the person and what the seats do without it. With a seat's label, the listings name each Task's owner without replaying the Task's history. Without it, each Task's owner is kept in a block of its description, or, where the topology keeps owner summaries on the seats' labels, the run stops. For each label to create, the question gives its exact name and description, to be used word for word, since pkit uses a seat's label only where its description carries the seat's marker (DEC-086 point 4).
  - **Where the account may not create labels,** the question says so, and what each answer does: a yes goes on without them, and a no stops, so the person may ask the repository's manager with the text the question gave.
  - **Where the read cannot tell,** the question says so, and that a label the host refuses stops the run.

  The same question covers the state issues to create and the summaries to write, so the setup asks nothing after it. It replaces the question the owner summaries' setup asked of its own.
- **Where the topology keeps owner summaries on the seats' labels,** and the account may not create one that is missing, the run stops before it asks, and names each such label with its description for the repository's manager.
- **The labels come first.** On a yes, the setup creates the missing labels, save where the account may not create them, then the state issues, then the owner summaries.
- **A label that fails to be created stops the run,** whatever the host said, before anything else is created, each label created staying. The run records nothing from it, and prints each label's name and description, for the person to give the repository's manager where the credential turns out to lack the right. Want of rights is read only from the read of the rights.
- **Where owner summaries live.** The setup records the description where a seat's label is missing and the read says the account may not create labels, and the seats' labels where each exists or was created.
- **A label of a seat's name that lacks the seat's marker** is never adopted, since it may be the project's own ([project-management:DEC-036-substrate-pluggable-adoption] point 5): the run stops and names it, as DEC-086 point 4 has it.

## Rationale

**Why the lock.** Every state issue carries it from the moment it is created, in every repository, labels or none, and the host's list filters by it in one term. It takes no right beyond what creating the state issue takes, no write of its own and no question.

**Why its costs are accepted.** An issue of work locked by hand is rare, and the person who locked it knows it. A lock that fails is named when the state issue is created, so the person knows which issue to lock.

**Why one question, before anything is created, with the rights read first.** The person decides once, before any state issue exists, knowing what each label gives, whether they may create it, and the exact text a manager would need. A person who may not create labels learns it in the question, rather than from a refusal after their yes. Only the read before the question makes that true: a question asked without it could not say which labels the person may create.

**Why the setup reads the rights rather than testing the credential, as a take does.** Each take proves its summary write by a write of that kind ([pkit:ADR-108] point 8). That write is one the take needs anyway, and a proof that fails refuses that take alone, leaving nothing behind. At the setup, testing the credential would mean creating a label before asking, the very write the person is asked about. And the setup's answer lasts: it records where owner summaries live, for every clone. So the setup reads the rights, which writes nothing and can come before the question. The read tells the account's role, and a credential that grants less than its account's role fails at creation, which stops the run as any failure does.

**Why a failure never counts as want of rights.** The host answers a limit on the rate of calls, and an organisation's enforcement of single sign-on, with the same `HTTP 403` as a refusal for want of rights. Read as want of rights, one such minute would record owner summaries in the description for good. A failure passes, so the run stops, records nothing and is run again.

**Why the exact text, word for word.** pkit adopts a seat's label only where its description carries the seat's marker (DEC-086 point 4). A manager who creates `seat:worker-1` from its name alone makes a label pkit treats as the project's own, and the next run stops on it.

**Why a run that sets nothing up asks nothing.** Such a run is the kind a script repeats. A question there could only be refused off a terminal, so a rerun would fail for nothing it does.

### Alternatives considered

- **A label of its own on every state issue, such as `state-issue`, filtered out with `-label:state-issue`.** Set aside: it needs a right to create labels that many who run the setup lack, a write on each state issue, and a place in the question, for what the lock gives with none of them. A shared label for every bookkeeping issue pkit keeps, under one format for the names of pkit's labels, is a separate Task ([project-kit#3827](https://github.com/aleskalfas/project-kit/issues/3827)).
- **A word in the title, such as `[state]`.** Rejected: the host's search does not exclude by a title's prefix in one reliable filter.
- **An issue type for state issues.** Rejected: issue types exist only for an organisation's repositories, and a state issue takes none of the hierarchy's types (DEC-058 point 3).
- **Closing state issues so the open list hides them.** Rejected: a state issue in use stays open, and one closed is reopened by the next command that writes to it (DEC-058 point 3).
- **Try the labels after the yes, and read want of rights from the host's refusal,** as the setup did. Rejected: the person learns of it after deciding, and the host's answer does not tell want of rights from its own failures, as "Why a failure never counts as want of rights" says.
- **Test the credential before asking, by creating a label.** Rejected, as "Why the setup reads the rights rather than testing the credential" says.
- **A question of its own for each kind of label, at the step that uses it.** Rejected: the person would decide partway through the work, after the state issues exist.
- **Put the choice of owner summaries in the first question, so that the seats' setup is asked about once in all.** Rejected: a project sets up owner summaries when it chooses, with its own flag, and a run that sets them up asks about what it sets up.

## Implications

- **`create-seats`** prints the filter of point 1 when it creates state issues. At the seats' setup, it reads the account's rights where a seat's label is to be created, and asks the one question of point 2, before it creates anything, in place of the question it asked before creating the state issues and the one the owner summaries' setup asked. It creates the labels first, and stops at a label that fails to be created. Its dry run reads the labels and the rights to show the question, and writes nothing.
- **The project-management README's section on state issues and topologies of seats** names the filter, its costs, and the one question.
- **A surface change** of project-management: `create-seats` prints the filter, asks one question in place of two, reads the account's rights, and no longer records the description from a failed creation. It needs no migration: nothing a project stores changes.
- **The lock this record rests on** is the one the state-issue seam makes as it creates a state issue, which no record decides. A change that drops the lock revisits point 1.
- **[pkit:ADR-108] point 8 stands** as it is: a take still proves its summary write by a write of that kind.
- **Edits to accepted records, made once this record is accepted:**
  - **[project-management:DEC-086-owner-summary] point 4,** in its bullet "**The setup chooses.**", "It records the label where it created them all, and the description otherwise, and says which it chose and why." becomes "It reads first whether the account may create labels, and asks the person once, before it creates anything, giving each label's exact name and description. It records the label where every seat's label exists or was created, and the description where the account may not create labels, and says which it chose and why. A label that fails to be created, whatever the host said, records nothing and stops the setup (refinement per [project-management:DEC-095-state-issues-hidden-by-lock])."
