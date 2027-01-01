---
id: ADR-133
title: A build that may still run holds its Task until a reading tells, or a person's word frees it
status: accepted
date: 2026-12-31
author: Aleš Kalfas <kalfas.ales@gmail.com>
nothing-to-carry-out:
  "6": "it says what the other points leave open."
---

## Summary

**In plain terms:** a build works on one Task in the background. When a later command finds a build that never said it finished, it checks whether the build's processes still run. Sometimes it cannot find out. Today the Task is then stuck, and the only way out is to remove files by hand, which can lose work. This record gives a proper way out:

- **Not knowing is never read as "it has ended".** The Task stays held, and the command says what it cannot tell of, and which command helps.
- **One command frees it.** `pkit pm build-task <N> --recover` looks again. Where it still cannot tell, a person who has looked says "it is over" by adding `--force`. That word is posted on the Task first. The build is then closed as any dead build is, and its copy of the code is kept.
- **A process seen running is never overruled,** by a person's word or by anything else.
- **A build that ended normally never asks.** It notes that it is done, as its last act.
- **A build once closed brings nothing back,** even if it was still running after all. Its copy of the code is kept for a person to look at.
- **A damaged record is no proof either.** Where the methodology's own record of a build cannot be read, the Task is held in the same way. Until now such a build was closed as lost, though it might still run.

**An example.** You start a build of Task 412 on a Linux machine, and the machine restarts half way. The next build of Task 412 is refused: it cannot tell whether the build from before the restart is over, since a copied virtual machine can carry the same identity. You know it was this machine. You run `pkit pm build-task 412 --recover --force`. The Task's page notes it, the old build is closed as lost with its copy of the code kept, and you can build Task 412 again. On an ordinary Mac the restart itself settles it, and nobody is asked.

**What it leaves.** An agent starts no build yet ([ADR-107](ADR-107-build-outside-seat-sandbox.md)). How a later command learns that such a build has ended is for the record that lets it ([project-kit#3550](https://github.com/aleskalfas/project-kit/issues/3550)).

**Why an ADR.** The backbone's record of a run and the build command's state decide together what a dead build leaves. How those parts fit is an architecture record's question ([COR-025](../../../.pkit/decisions/core/COR-025-adr-decision-space.md), "Distinct from PRJ").

## Context

- **What asks.** Two parts of a build ask whether a process lives ([ADR-100](ADR-100-runs-in-seat-clone.md) points 1 and 2). The build command refuses a build of a Task whose earlier state names one that does. The run command's call that starts no agent ends what is left of a build's runs, but only once the caller of the latest run has ended.
- **What they do on *cannot tell*.** Each reads it as a process that lives (ADR-100 point 10, "When a reading cannot tell"). That is safe. The way out it gives is to remove the build's state, which leaves a waiting question or hand-back with no build to go on from.
- **Where it arises.** While ADR-107's refusal stands, a build is one a person starts at a terminal, and a later command at a terminal of that machine can read its processes. *Cannot tell* is left for a restart where the machine's identity may repeat, as on Linux and on a Mac that runs virtual ([ADR-103](ADR-103-process-liveness-reading.md) point 2), for a command inside a sandbox or a container that shares the folder, for a read that failed, and for a process the backbone could write no name for.
- **A record that cannot be read.** Where the backbone cannot read its latest record of a build's runs, it cannot say who the caller was, so the caller may live. Yet a recovery then marks the build lost (ADR-100 point 2, "How it is reached").

**Terms.** *Running*, *ended* and *cannot tell* are ADR-103's. *The call* is the run command's call that starts no agent. *A run's caller* is the build's detached process. *The latest record* is the backbone's record of the latest run for a clone and a Task (ADR-100 point 2), and *the latest caller* is the caller it names. *The agent's call* is ADR-100 point 9's. A process **cannot be told ended** where it reads as *cannot tell* or has no name, and no end of it is recorded. **The latest caller cannot be told ended** also where the latest record cannot be read whole. A record whose run's id cannot be read counts as the latest. Where no record is found, there is no caller to ask of (ADR-100 point 2, "Where none is found").

## Decision

**Where the latest caller of a build cannot be told ended, a build that is not final is neither ended nor marked, and its Task takes no other build in that clone. It comes free at a later reading that tells, or by one command, `build-task <N> --recover`, to which a person who has confirmed that the build is over adds `--force`. That word is posted on the Task first, and never goes past a process read as running. A build's detached process says in the backbone's record that it is done, so a build that ended normally asks nobody. A build whose ending is posted on the Task brings nothing back.**

### 1. What each command does depends on which process cannot be told

| What cannot be told ended | A new build of the Task | A recovery of a build not final | `--hand-back` |
|---|---|---|---|
| The latest caller | refused (exit 1) while the state is not final | marks nothing and ends nothing | refused (exit 1) |
| The harness or a check the state names | refused (exit 1), final or not | goes on as ADR-100 point 2 has it, where the caller can be told | goes on with its own checks, where the caller can be told |

- **A build's writers are told by the build's lock.** Once that is free, no other process the state names counts, whether the command that wrote it first, the detached process or a hand-back (ADR-100 point 2, "The lock tells the writers gone"). The call's reading of the latest caller stays as the guard against a lock whose file was removed.
- **A record whose run's id cannot be read** refuses a new build too, final or not, since it would be taken for the latest in place of the new build's own.
- **`--answer`** is not held by this, save where the latest record cannot be used (point 4). It resumes only a build whose state is final and whose lock is free.
- **`--wait <N>`** says so and exits 1 at once where a recovery marks nothing, since waiting would end nothing. A `--wait` that names no Task lists such a build and waits on the others. Another command that finds one lists it and goes on with its own work.
- **What each says.** It lists what it cannot tell of apart from what runs, with its processes, the backbone's reason and the command of point 3 (ADR-106 point 1).
- **Who tells the person.** The agent looks first, then tells them, as ADR-106 point 3 has it. Such a stop is the Task's. Where a session that holds the Task's claim needs the build and cannot have the person's word, the Task escalates, as for any act only the person may confirm ([project-management:DEC-099-stuck-tasks] point 1).

### 2. A build's detached process says that it is done, as its last act

- **Its last word.** Once it has made the build's state final, and before its lock goes, the detached process tells the call that it writes and posts nothing more. The call keeps that in the record of the run it asked for, told by the run's id, which the run command gives its caller as the run starts. So it works where the backbone can write no name for a process. Where that record is gone, the word is kept nowhere, and nothing asks for it.
- **A reading that told.** Where the call itself reads that a caller has ended, it keeps that too.
- **Not read again.** A caller so recorded counts as ended for every later call, after a restart too. So a build that waits on its question or its hand-back is held by no caller that closed it.

### 3. One command frees a build, and takes a person's word

- **`build-task <N> --recover`** reads again, recovers a build that is not final where point 1 lets it, and says what is left that cannot be told ended. It starts no build, so it is not refused on the agent's call. With nothing left it exits with the state's code. Otherwise it exits 1, and says what the person's word would do and what work would not come back by itself.
- **`--force`** gives it a person's word that what it lists is over, by the override convention for a firm stop ([project-management:DEC-046-override-flag-convention] point 2). The person gives it, or the agent does on their word for that build, never on its own reading.
- **In this order:**
  1. It confirms that it can write what it must keep. Where it cannot, as inside the sandbox on Linux (ADR-100 point 10, "The run's folders on Linux"), it changes nothing, tells the person to run it at their own terminal, and exits 1.
  2. It posts on the Task what it takes as ended on a person's word, and which record it sets aside (point 4). That is one of the build's records and no write as the Task's owner, so a claim the clone no longer holds does not stop it. Where it cannot post, it changes nothing (exit 3).
  3. It keeps the word, marked as a person's: for a caller in the backbone's record, for a harness or a check in the build's state. Each counts as ended from then on, save where a later reading says *running*, which goes before the word.
  4. It recovers a build that is not final, as one whose caller ended (ADR-100 point 2). A final build keeps its ending. One that waits on its hand-back then takes a `--hand-back`.
- **What it never goes past:** a build's lock that is taken, any process of the build that reads as running, and for a hand-back, a claim the clone no longer holds and each of its checks. Where one of the first two stands, it says so, changes nothing and exits 1. A running process that never ends, or is not the build's, keeps the way out ADR-100 point 10 gives it, "A slot and a Task held by a process that never ends".
- **It ends only** what the backbone's record confirms as the build's.

### 4. A latest record that cannot be used is set aside on the person's word

- **One that cannot be read whole** holds what point 1 says of the latest caller. A recovery marks nothing.
- **On the person's word** the backbone sets the record aside. It keeps the file for a person to read, and takes no caller, clone, session or commit from it, nor from an earlier record in its place. The build goes on as where no record is found: a hand-back is given up, an answer goes to a fresh builder, and any other build not final is lost, save one whose event is not recorded as posted, which goes as ADR-100 point 2's "Recovered before its event" has it. The kept clone stays.
- **One that names another head** than the one the build's start names keeps a question from being resumed (ADR-100 point 10, "A question `--answer` cannot resume"). `--recover` reports it, and `--force` sets it aside too.

### 5. A build with an ending brings nothing back

- **Checked at the hand-back.** Each hand-back, the detached process's own among them, reads the Task's records before it moves the branch. Where the first ending posted for the build's latest run is any but the exit 9 that waits on this hand-back, it moves nothing and posts nothing. The state becomes final with that ending, and the clone is kept. So a build recorded lost, by another clone or on a person's word, brings nothing back even where it still ran.
- **Where the records cannot be read,** it moves nothing. The build waits on its hand-back (exit 9), and a `--hand-back` exits 3.
- **A branch already moved.** Where the Task's branch already holds the hand-back's commits, the hand-back event is posted whatever ending stands, since the provenance check reads it ([ADR-073](ADR-073-builder-runs.md) point 9).
- **An ending frees no process.** A build recorded lost since its claim no longer counts ([project-management:DEC-099-stuck-tasks] point 6), by any clone and its own among them, says nothing of its processes. In its own clone, points 1 and 3 hold as before. Once recovered there, it takes the ending that was posted and posts none.
- **A build closed while it ran** stays closed. The detached process posts an event or writes the state only while the state names its own run and is not final. Otherwise it writes and posts nothing more, save the hand-back event of a branch it has already moved.

### 6. What stays open

- **A person who is wrong.** A build closed on a person's word may still run, in its own clone. It brings nothing back (point 5), and costs its time.
- **Two moments that no check closes.** A build may be recorded lost, by another clone or on a person's word, between point 5's read and the move of the branch. The branch then holds commits of a build recorded lost, named by its hand-back event. And a build wrongly closed may post or write once in the moment after it checked its state.
- **An earlier record that is the latest again,** once a hand-back removed the later one. Where its caller never gave its last word, a later build that dies before it has a record of its own is held by it. Point 3's command frees it.
- **A guard, not a boundary.** An agent set on it can pass `--force` with no person's word, as any override. The comment on the Task shows it.

## Rationale

**Why not close on the lock's word.** A free lock says the build's writers are gone, unless a sandboxed command removed its file. The reading of the caller guards that case. Where neither tells, closing the build could write over the state of one that runs, and post a second ending for it. A harness or a check that cannot be told is another matter: it writes no state and posts nothing, so the build is closed around it, as ADR-100 decided.

**Why the word is kept.** An ended process stays ended. Were the word for one command only, a person would give it again at the hand-back and at the next build. A reading of *running* goes before it, so a wrong word is mended once anything can see the process.

**Why the last word lies in the backbone's record.** It decides whether a run's processes may be ended, and a sandboxed command can write the state (ADR-100 point 5). Without it, each build that waits on its hand-back when a Linux machine restarts would need a person, though its process closed it long before.

**Why an unreadable record holds.** It is the only place that names the caller. ADR-100 had a recovery mark the build there, which acts on *cannot tell* as on *ended*, which ADR-103 point 6 forbids.

### Alternatives considered

- **Free a build after a time, on the agent's own judgement, or on any restart.** Rejected, as ADR-106 point 3 and ADR-103 point 2 already have it.
- **Remove files by hand, as today.** Not taken: it leaves a waiting question or hand-back with nothing to go on from, and no trace that a person decided.
- **`--force` on each form of the build command,** so a new build replaces a held one in one step. Not taken: one act would both close a build and start another, and the person would not see what the first became.

## Implications

**What it authorises:** its points, and the edits below. The part of the builder's epic that builds a build's recovery builds them, after the walking skeleton ([project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)), with tests of each case of points 1 to 5. Until `--recover` is built, a person removes the build's state as before. The condition that ADR-100 point 10 sets on lifting ADR-107's refusal, that this record be accepted, is then met. Another condition stands: before an agent may start a build, the record that lets it decides how a later command learns that such a build's processes have ended (ADR-125 point 4).

**Edits to accepted records,** made once this record is accepted ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5), and covered by the person's acceptance. *P* stands for "(refinement per [ADR-133](ADR-133-held-builds-freed.md) point N)", with the points named, at the end of the words edited or added; a pointer already there gains this record.

- **ADR-100 is overturned in part,** where point 2 has a recovery mark a build whose latest record cannot be read. Its top line reads:

  > **Partially superseded by [ADR-133](ADR-133-held-builds-freed.md).** Where the backbone cannot read its latest record of a build's runs, a recovery marks nothing until a person's word sets that record aside. Overturned: point 2's "and the recovery then marks the build as it does where it cannot confirm that none is left (above)", in "How it is reached". Refined in place: points 1 to 4, 6 and 10. The rest stands.

- **ADR-100 point 1,** in "One for each Task", gains after "the entries that hold the slots.":

  > A build is refused too (exit 1) where its Task's earlier build is not final and that build's latest run's caller cannot be told ended, where the earlier state names a harness or a check that cannot be told ended, or where the backbone keeps a record for the clone and the Task whose run's id it cannot read. That refusal names the command that frees the Task.

  *P*, points 1 and 3.

- **ADR-100 point 2:**
  - "How it is reached": the words "and where they give none, says that the question waits until a person acts (point 10)." read "and the command by which a person sets that record aside." *P*, point 4.
  - "The detached process alone" gains at its end:

    > It posts an event or writes the state only while the state names its own run and is not final. Otherwise it writes and posts nothing more, save the hand-back event of a branch it has already moved.

    *P*, point 5.
  - "A lock for each build", in its list of writers, gains: "the command that keeps a person's word in the state, and frees the build (point 10)". *P*, point 3.
  - "A live caller" gains at its end:

    > A caller that cannot be told ended is read as one that lives, and the call says that it cannot tell, and why, unless the record keeps that caller's end: its last word, a reading that told, or a person's word, which counts only while no reading says that the caller runs.

    *P*, points 1 to 3.
  - After it comes a bullet:

    > **A caller's last word.** Once it has made the build's state final, and before its lock goes, the detached process tells the call that it writes and posts nothing more. The record of the run it asked for keeps that, told by the run's id, and the caller then counts as ended for every later call, with no reading.

    *P*, point 2.
  - "How long it lives" gains at its end:

    > A latest record set aside on a person's word is kept for a person to read, and counts as none found.

    *P*, point 4.

- **ADR-100 point 3** gains a bullet:

  > **A build that no recovery marks,** since its latest run's caller cannot be told ended, is waited on by no `--wait`. One that names its Task says so and exits 1, and one that names none lists it.

  *P*, point 1.

- **ADR-100 point 4** gains a bullet:

  > **Not once the build has another ending.** Each hand-back reads the Task's records before it moves the branch. It moves nothing where the first ending posted for the build's latest run is any but the exit 9 that waits on it, whichever clone posted it. It then posts nothing, no given-up event among them, makes the state final with that ending, and keeps the clone. Where the branch already holds its commits, it posts the hand-back event all the same. Where it cannot read the records, it moves nothing, and the build waits on its hand-back.

  *P*, point 5.

- **ADR-100 point 6:**
  - In "A process the backbone cannot tell has ended": the words "removes it, which the agent does only on their word for that entry" read "removes it, or frees a build by its own command (point 10), which the agent does only on their word for that entry". *P*, point 3.
  - "An end once learned is kept" gains at its end:

    > A person's word that a build's harness or check has ended is kept there too, marked as theirs, and counts only while no reading says that it runs.

    *P*, point 3.
- **ADR-100 point 10:**
  - "A question `--answer` cannot resume": its last sentence reads:

    > A person's word given to `build-task <N> --recover` sets that record aside, and the answer then goes to a fresh builder. Until then the question waits, its claim kept as a waiting question's is (ADR-073 point 5, "The claim"), and a build of its Task refused (point 1).

    *P*, point 4.
  - "When a reading cannot tell": its text from "What point 1's refusal" to "is read the same." reads:

    > Where the caller of a build's latest run cannot be told ended, a recovery marks nothing, a `--hand-back` is refused, and so is a build of its Task while that build is not final. Where its harness or a check cannot be told, a build of its Task is refused, final or not, and so is one while a record's run id cannot be read. `build-task <N> --recover` frees it once a reading tells, or on the word of a person who has confirmed that it ended (`--force`), posted on the Task. A process the backbone could write no name for is read the same.

    *P*, points 1 and 3.
- **ADR-066 point 1:**
  - The line on its record of each working run gains at its end: ", and it sets a latest record aside on a person's word, keeping the file". *P*, point 4.
  - The line on the call that starts no agent: "ends nothing of a run whose caller lives, nor anything for them while the latest record's caller lives," reads "ends nothing of a run whose caller lives or cannot be told ended, nor anything for them while the latest record's caller does or that record cannot be read, counting as ended a caller whose end its record keeps, save one kept on a person's word that reads as running,". Its words "takes each command's word given after the run" gain ", a caller's last word and a person's word among them". *P*, points 1 to 4.
- **ADR-066 point 2,** in "The caller gets back", the line on what a working run gives as it starts gains the run's id, by which its caller's last word finds its record. *P*, point 2.
- **ADR-073:**
  - Point 5's "Recovery" gains a bullet:

    > **Where its latest caller cannot be told ended,** a build is not recovered until a reading tells or a person gives their word to `--recover`.

    *P*, points 1 and 3.
  - Point 6, exit 1: after "a build of a Task whose earlier state still names a process that lives" comes ", or one refused since a process of the earlier build cannot be told ended (ADR-100 point 1)"; "a `--hand-back` that hears that the run's caller lives" gains "or cannot be told ended"; and the row gains "At `--wait` with a Task: a build that no recovery marks. At `--recover`: a build that runs, or something of it that still cannot be told ended." Exit 3 gains "; a person's word that could not be posted; a `--hand-back` that cannot read the Task's records". Exit 9 gains "; the detached process's hand-back could not read the Task's records". *P*, points 1 and 3 for exit 1, points 3 and 5 for exit 3, and point 5 for exit 9.
  - Point 8 gains the bullet "**Not once the build has another ending** (ADR-100 point 4).", and its "A hand-back given up" gains after "Wherever a hand-back finds" the words ", save where the build has another ending (ADR-100 point 4)," *P*, point 5.
  - Point 9's list of a build's records gains:

    > **a person's word,** which `--recover` posts before it keeps it: what it takes as ended, and a record it sets aside. It names no ending, and is no write as the Task's owner;

    *P*, point 3.
- **ADR-103:**
  - Point 1, "One reading", gains at its end: "So does one that keeps the last word of a build's caller, or a person's word, which a later reading of *running* goes before (ADR-100 point 2)." *P*, points 2 and 3.
  - Its Implications, "The build": "as the refinement [project-kit#4068](https://github.com/aleskalfas/project-kit/issues/4068) asks for decides" reads "as [ADR-133](ADR-133-held-builds-freed.md) decides".
- **ADR-106:**
  - Its Summary's "What it leaves": the first sentence reads "What a build does on "cannot tell", as it is resumed, recovered or brought back, [ADR-133](ADR-133-held-builds-freed.md) decides."
  - Point 3's "A person": the sentence "A build's state file they remove as ADR-100 point 10 says for a slot held by a process that never ends." reads "A build they free by its own command." *P*, point 3.
- **ADR-107:**
  - Its Context: " until a refinement of ADR-100 decides how it acts there ([project-kit#4068](https://github.com/aleskalfas/project-kit/issues/4068))" reads ", and [ADR-133](ADR-133-held-builds-freed.md) decides the way out".
  - Point 3, "The refusal": "`--hand-back` and `--wait` start no build, and are not refused." reads "`--hand-back`, `--wait` and `--recover` start no build, and are not refused." *P*, point 3.
  - Point 3, "Paths no agent's build reaches": the sentence that begins "Nor, where the record the Task on reading a process that cannot be told" goes, since this record adds no such refusal.
  - Its Implications, "Beside the record on reading a process that cannot be told": "The refusal is left to the record project-kit#4068 asks for." reads "[ADR-133](ADR-133-held-builds-freed.md) adds no such refusal.", and the item below it that begins "Either way, point 3's" goes.
- **ADR-125 point 4:**
  - "Its harness, its checks and its run's caller": "are told by reading the process" gains ", or by an end that is kept: the caller's last word, or a person's word". *P*, points 2 and 3.
  - "Where they cannot": its last sentence reads "[ADR-133](ADR-133-held-builds-freed.md) decides the way out."
