---
id: ADR-106
title: A run that may have ended keeps its slot, until a later reading or a person settles it
status: accepted
date: 2026-12-22
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** the project-manager agent may run only so many helpers, reviewers and fixers at once in one clone of a project. Each running one takes a *slot*, and the clone keeps a note for each run that holds one. To free a slot, a command checks whether the process behind it still runs. Sometimes it cannot find out. This record says what happens then:

- **The slot stays taken.** Not knowing is never read as "it has ended".
- **It is shown for what it is.** Each command that counts the slots lists it as "cannot tell", apart from the runs it sees running, with the reason and what a person can do.
- **It comes free** where a later check finds out, by the process or by a lock its run held, where the agent that started a helper ends its note, or where a person who has looked says it is over and removes the note that holds it. It never comes free by waiting, and the agent never frees it on its own judgement.
- **What is known to have ended is noted at once,** so a run that finished normally leaves nothing to ask about later.

**An example.** Two reviewers run in a virtual machine, and the machine restarts. Both are gone, but the methodology cannot be sure: a copied virtual machine can carry the same identity, so "this ran before the restart" does not prove it ran *here*. The next review says that two slots are held by runs it cannot tell of, which ran before a restart. The person knows it was this machine, tells the agent to remove that note, and the slots are free. On an ordinary Mac the restart itself settles it, and nobody is asked.

**What it leaves.** What a build does on "cannot tell", as it is resumed, recovered or brought back, stays under the cautious rule that already holds, until a record of its own decides it. How runs are counted where one command cannot see the processes of another, as inside a sandbox on Linux, [ADR-125](ADR-125-runs-told-by-lock.md) decides.

**Why an ADR.** Several commands share one register, and the backbone's reading decides what it counts. How those parts fit together is an architecture record's question ([COR-025](../../../.pkit/decisions/core/COR-025-adr-decision-space.md), "Distinct from PRJ").

## Context

- **The register.** A clone counts the runs that take its slots in one register ([ADR-100](ADR-100-runs-in-seat-clone.md) points 5 to 7). Each run of the review or the drift command on the agent's call has one entry, each helper has one, and a build's state file is its entry while it holds a slot. An entry counts while a process it names lives, and no time limit ends it.
- **The reading.** The backbone alone reads whether a recorded process runs, and answers *running*, *ended* or *cannot tell* ([ADR-103](ADR-103-process-liveness-reading.md)). Each part that asks says in its own record what *cannot tell* means for it, within one floor: none acts on it as on *ended* where that would end, replace or free what a live process holds (ADR-103 point 6).
- **What ADR-100 leaves open.** Its point 10, "When a reading cannot tell", has each part read it as a process that lives, and asks for a record on the register before the register is built ([project-kit#3462](https://github.com/aleskalfas/project-kit/issues/3462)).
- **When a reading cannot tell,** where commands can read each other's processes:
  - a read fails, or a name has a form the reader's release does not know;
  - the reader runs in another process space, such as a container that shares the clone's folder;
  - the process was named before the machine's last restart, and the machine's identity may repeat. As the backbone's reading is built, a process from before a restart reads as *ended* only on macOS that reports it does not run virtual. On Linux and on a virtual macOS it reads *cannot tell* for good.
- **How often.** On macOS outside the sandbox, the probe of ADR-103's reading read every process it asked of ([project-kit#3461](https://github.com/aleskalfas/project-kit/issues/3461)). So there a hold is rare: a failed read, or what ran in a virtual machine at a restart.
- **Where one command reads no process another named.** The probe of a working run found that on Linux the sandbox gives each command a process namespace of its own, on Claude Code 2.1.303 in the probe's environment ([project-kit#2289](https://github.com/aleskalfas/project-kit/issues/2289); [ADR-107](ADR-107-build-outside-seat-sandbox.md) point 2). There every reading by one command of a process another named cannot tell. No probe has said whether another release or environment does the same, and ADR-103's reading has not been measured on Linux. Inside the macOS sandbox the backbone does not read the machine's boot, so there too no command can tell of a process another named. The methodology's command runs outside that sandbox only where the installed `uv` needs it ([ADR-027](ADR-027-required-sandbox-exclusion-auto-apply.md)).
- **An agent's build.** The build command refuses every build on the agent's call, with exit 7 and before anything is taken (ADR-107 point 3). So no agent's build takes a slot until that refusal is lifted.

**Terms.** *Running*, *ended*, *cannot tell*, *a recorded process* and *a process space* are ADR-103's. *The register*, *an entry*, *the clone*, *the agent's call* and *a session's process* are ADR-100's. *A slot*, *the pace*, *the agent* and *a helper* are [project-management:DEC-082-pace-of-subagents]'s.

- **A hold** is an entry that keeps slots where no process it names reads as *running* and at least one reads as *cannot tell* or has no name, and no lock tells that its run goes on.

## Decision

**A process the backbone cannot tell has ended counts in the register as one that lives, and the hold is shown apart from a run. Only a later reading that tells, a run's lock found free, the lead of a helper that returned, or a person who has confirmed that the process ended, frees it. An end once learned is kept, so it is never asked again.**

**What it does not decide.** Where one command can read no process another named (Context), each entry would be a hold at every later count, and the clone would soon stop. How the register counts there, or whether a run is entered at all, [ADR-125](ADR-125-runs-told-by-lock.md) decides.

### 1. A process that cannot be told ended keeps its slot, and is shown apart

- **It keeps its slot.** The count reads *cannot tell* as it reads a process that lives. So an entry keeps the slots it holds (ADR-100 point 5). Once a review's or a drift run's command is read as ended, its entry holds one for each of its reviewers or fixers not read or recorded as ended (ADR-100 point 6). The count removes no entry while a process it names reads *cannot tell*, unless the entry's lock tells that they ended (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 2).
- **Shown apart.** Each command that counts the slots lists each hold it finds, whether or not a slot is free, apart from the runs that go on. So a hold that slows the clone is seen before it stops it. The command gives the hold's file, its processes' ids, the backbone's reason for each (ADR-103 point 1), and the way out of point 3.
- **Passed on by the agent.** The agent tells the person of each hold a command lists. Where holds leave no slot free, it reports a stop of its clone, as [project-management:DEC-081-delegation-between-seats] point 8 has it, or tells the person where its clone has no directing seat. It raises no escalation of a Task: the cause is the clone's, as a locked signing key's is, though the step it stops is a Task's ([project-management:DEC-099-stuck-tasks] point 1). It passes on no entry whose helper it still waits on, and while such a helper holds a slot, holds are no stop of its clone, since that slot comes free as the helper returns. It ends the entry of a helper it no longer waits on where it saw that helper end. Any other hold it passes on once in a session, and again where holds leave no slot free. An agent that itself works as a helper tells its lead of a hold instead, and reports no stop (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 3).

### 2. An end once learned is kept

- **By the run itself.** A run of the review or the drift command waits on each reviewer or fixer it started, so it knows each one's end with no reading (ADR-103 point 1). It takes each out of its entry as it ends, which lowers the entry's slots only as ADR-100 point 5 says, never while another waits to start. It removes the entry as its last act, once none is left.
- **By a helper's lead.** It waited on the helper, so it ends the helper's entry as the helper returns, and that is no judgement on a hold (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 3).
- **In a build's state.** Whoever makes a build's state final records there each process the state names whose end it learned, by having waited on it or from a reading that told. A later writer keeps what an earlier one recorded.
- **The writer's own name.** It leaves its own out, since it cannot record its own end and the build's lock tells of it while it lives (ADR-100 points 2 and 6). An earlier writer's it records as ended, since whoever holds that lock knows that no earlier writer lives (ADR-100 point 2, "The lock tells the writers gone").
- **Never read again.** A process so recorded counts as ended for every part that reads the file, with no reading. So a build that ended normally keeps no slot, and after a restart no command asks of its processes.
- **Safe in a folder a sandboxed command writes.** An ended process stays ended, so the record never goes stale. One forged frees no more than removing the file would, which ADR-100 point 5 already leaves to the folder.

### 3. A later reading, a run's lock, a helper's lead or a person frees a hold, and nothing else

- **A later reading.** Every count reads again, so a hold comes free at the first count whose reading tells: once a failed read works, or after a restart where the backbone reads a process of an earlier boot as ended (ADR-103 point 3).
- **A run's lock.** Where the entry's processes cannot be read, its lock found free in the entry's own boot tells that they ended (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 2).
- **The agent looks first.** Before it asks the person, the agent tells them what it can see of the hold: what the run was, when it started, whether the machine has restarted since, and what only the person can confirm.
- **A person.** A person who has confirmed that the processes ended removes the entry, as they remove one that cannot be read (ADR-100 point 10), or has the agent remove it on their word for that entry. A build's state file they remove as ADR-100 point 10 says for a slot held by a process that never ends.
- **Never the agent alone, and never time.** The agent removes no hold on its own reading, and no time limit frees one, as none ends an entry (ADR-100 point 6).

## Rationale

**Why "cannot tell" holds.** Read as *ended*, it would free a slot whose run may go on, and the clone would run past its pace with a run counted nowhere. ADR-103's floor forbids that. A slot held too long slows the clone, and a person can end it.

**Why shown apart.** A hold looks like a run that goes on, and waiting for a run is right while waiting for a hold is useless. Only a person takes its way out, and only once they can see that it is one.

**Why a person, and neither the agent nor a time limit.** The agent knows only what the backbone reads, so its judgement would be *cannot tell* taken for *ended*. So would a time limit's, since a run may outlast any bound. A person can look past the reading: at the machine, at the process list from elsewhere, or at their own memory of the restart.

**Why an end is kept.** Without it, a finished run's entry would stay until the next count. A restart in between, where the machine's identity may repeat, would make a hold of a run that ended well. The same goes for every build a clone ever finished. The writer knew the end when it wrote the file, so keeping it acts on *ended*, never on *cannot tell*.

**Why only the register.** The other parts that ask are the build's: the refusal of a build over an earlier state, and the call by which a recovery or a hand-back learns whether a run's caller lives. The cautious rule keeps them safe meanwhile. Their way out rests on facts still open: where a run's record lies on Linux ([project-kit#3427](https://github.com/aleskalfas/project-kit/issues/3427)), how a seat's agent starts a build that outlives its call ([project-kit#3550](https://github.com/aleskalfas/project-kit/issues/3550)), and how a build that [project-management:DEC-099-stuck-tasks] point 6 records lost from another clone meets a hold in its own.

### Alternatives considered

- **Free a hold after a time, or on the agent's reading.** Rejected (Rationale, "Why a person").
- **Decide here what every part does, the build's among them.** Not taken (Rationale, "Why only the register"): it would fix rules for a build command not yet built, on facts no probe has settled.
- **Start nothing where a command cannot find its own session's process.** Not taken here. It would stop every review and helper of an agent whose commands run inside the macOS sandbox, and on Linux it could still name the wrong process. The record on such places may weigh it.
- **Have the person state once that this machine's identity does not repeat,** so that a restart frees every hold. Not taken now: it changes how the backbone reads an earlier boot (ADR-103 point 2), for a case not yet seen often. Where holds after restarts prove common, a refinement of that record may add it.

## Implications

**Edits to accepted records,** made once this record is accepted ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5). They are to ADR-100, ADR-103 and ADR-107, and the person's acceptance covers them. Each to ADR-100 is quoted with its pointer:

- **ADR-100's Summary,** in its bullet "One register, each run entered once", the words "An entry counts while a process it names lives, a build's run and its checks among them," read "An entry counts while a process it names lives or cannot be told ended, a build's run and its checks among them,", and the bullet ends with the pointer "(refinement per [ADR-106](ADR-106-cannot-tell-holds.md) point 1)".

- **ADR-100 point 6's title** reads "An entry counts only while a process it names is not known to have ended, or its build's lock is held".

- **ADR-100 point 6,** after its bullet "An entry lives while any process it names lives.", gains two bullets:

  > **A process the backbone cannot tell has ended** counts as one that lives, so its entry keeps its slots, and the count removes no entry while one of its processes reads so. Each command that counts the slots lists apart each entry held only so, none of its processes read as running, with its file, its processes, the backbone's reason and the way out, whether or not a slot is free. It comes free once a later count reads its processes as ended, or once a person who has confirmed that they ended removes it, which the agent does only on their word for that entry (refinement per [ADR-106](ADR-106-cannot-tell-holds.md) points 1 and 3).

  > **An end once learned is kept.** A run of the review or the drift command takes each reviewer or fixer it waited on out of its entry as it ends, which lowers the entry's slots only as point 5 says, and removes the entry as its last act, once none is left. Whoever makes a build's state final records there each process the state names whose end it learned, by having waited on it or from a reading that told, and a later writer keeps it. It leaves out its own name, and records an earlier writer's as ended, since the build's lock tells of both. A process so recorded counts as ended for every part that reads the file, without a reading (refinement per [ADR-106](ADR-106-cannot-tell-holds.md) point 2).

- **ADR-100 point 10, the item "When a reading cannot tell",** reads:

  > **When a reading cannot tell.** The register's entry keeps its slots, and is shown apart and freed as point 6 says. What point 1's refusal and the run command's call that starts no agent (point 2, "A live caller") do, and the way out of each, a refinement of this record decides, which [project-kit#4068](https://github.com/aleskalfas/project-kit/issues/4068) asks for, accepted before the build command's refusal on the agent's call is lifted (ADR-107 point 3). Until it is accepted, each reads *cannot tell* as a process that lives: the call ends nothing, a recovery or a hand-back that hears so marks nothing, and a build of the Task is refused, naming the process it cannot read, as "A slot and a Task held by a process that never ends" has it. Where the machine's identity may repeat, on Linux and on macOS where it runs virtual, no restart changes the answer. On Linux, where the methodology's command runs inside the sandbox (ADR-014 point 2), the sandbox gives each command a process space of its own, as the probe of ADR-073 point 11 found on Claude Code 2.1.303 in its environment ([project-kit#2289](https://github.com/aleskalfas/project-kit/issues/2289)). There every reading by one command of a process another started cannot tell, and each such slot and Task stays held until a person acts. ADR-103's reading has not been measured there. How the register counts there, and inside the macOS sandbox, where no command can tell of a process another named either, is decided by the record [project-kit#3545](https://github.com/aleskalfas/project-kit/issues/3545) asks for, accepted before the register is built ([project-kit#3462](https://github.com/aleskalfas/project-kit/issues/3462)) (refinement per [ADR-103](ADR-103-process-liveness-reading.md), [ADR-107](ADR-107-build-outside-seat-sandbox.md) and [ADR-106](ADR-106-cannot-tell-holds.md)).

- **ADR-103's Implications,** in "The build", the words "has the register and the run command read through it, with the refinement of ADR-100 that point 10's item names." read "has the register read through it, as [ADR-106](ADR-106-cannot-tell-holds.md) decides, and the run command, as the refinement [project-kit#4068](https://github.com/aleskalfas/project-kit/issues/4068) asks for decides."

- **ADR-107, facts corrected,** with no pointer, since no decision changes. On Linux the backbone never reads a process of an earlier boot as ended, so a restart settles nothing there. The register's half of what ADR-107 waits for is decided here, and the build's half has its own Task:
  - In its Context, "What becomes of a build whose process ends", the words from "the entry and that refusal each read it as one that lives" to its first full stop read "the entry keeps its slot (ADR-100 point 6), and that refusal reads it as one that lives until a refinement of ADR-100 decides how it acts there ([project-kit#4068](https://github.com/aleskalfas/project-kit/issues/4068))." In the next sentence, "cannot tell until the machine restarts" reads "cannot tell, after a restart too".
  - In its point 2, "A process space for each command", the words "cannot tell, until the machine restarts" read "cannot tell, after a restart too", and "still measures it on the release it is built on" reads "has not measured it there".
  - In its point 3, "Paths no agent's build reaches", the Task named is [project-kit#4068](https://github.com/aleskalfas/project-kit/issues/4068) in place of project-kit#3535. In its Implications, "Beside the record on reading a process that cannot be told" gains at the end of its first paragraph: "ADR-106, project-kit#3535's record, replaced the item. The refusal is left to the record project-kit#4068 asks for."
  - In its Implications, the edit to ADR-100 point 10 loses its last sentence, on the words "until the machine restarts".

**What ADR-107 asked of this record.** It asked that the item above keep its finding and its pointer, which it does. It also gave a place to a refusal this record might add to the build command's exit 1. This record adds none.

**The builds:**

- **The register's** (project-kit#3462) builds points 1 and 3, and point 2 for the entries of review and drift runs, with a test of each: a hold listed apart with its reason, an end a build's state records honoured with no reading, a hold freed by a later reading and by a removed entry, and a run that ends normally leaving no entry. The project-manager agent's procedure says that it passes on each hold, and removes one only on the person's word. It is built no earlier than the record project-kit#3545 asks for is accepted. Its body cites this record.
- **The build command's** (project-kit#2287, beginning with the walking skeleton, [project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)) records in a build's final state the ends its writer learned (point 2). It rests on ADR-100 point 10's cautious rule for the rest until the refinement project-kit#4068 asks for is accepted.

**No changeset and no migration.** Nothing it changes is built yet, and each build declares its own changes (PRJ-002).
