---
id: ADR-125
title: A run holds a lock until it ends, which shows its end where its process cannot be read
status: accepted
date: 2026-12-23
author: Aleš Kalfas <kalfas.ales@gmail.com>
nothing-to-carry-out:
  "4": "it leaves to later records what they decide of a build, within a limit it sets them, and changes nothing a build does today."
  "5": "it says what the other points leave open."
---

## Summary

**In plain terms:** the project-manager agent may run only so many reviewers, fixers and helpers at once in one clone of a project, and each running one takes a *slot*. To free a slot, a command checks whether the process behind it still runs. Inside the sandbox that check cannot see the process, so a finished run whose note was left behind would keep its slot until a person freed it. This record gives the count another way to find out:

- **A run holds a lock.** The review and the drift command each hold a lock on a small file while they run, and the operating system lets it go when they end, however they end. A later command that cannot see the process tries the lock: taken means the run goes on, free means it ended.
- **A helper's slot** cannot be told by a lock, since a helper is no command of the methodology's. The agent that started the helper removes its note when the helper returns. Where that agent's session died first, a person is asked, as [ADR-106](ADR-106-cannot-tell-holds.md) has it.

**An example.** On Linux, in a clone with no seat, the agent starts a review with three reviewers, and the review is killed half way. Its note still says three slots. The next review cannot see whether those three still run, so it tries their lock. It is free, so the note is removed and the review starts. Without the lock, the three slots would have stayed taken until the person said they were free.

**What it leaves.** How a build's own processes are told where an agent starts the build waits for the record that lets an agent start one ([project-kit#3550](https://github.com/aleskalfas/project-kit/issues/3550)). Until then a build is a person's, started at a terminal (point 4).

**Why an ADR.** The register, the review and drift commands and the backbone's run command share the lock. How those parts fit together is an architecture record's question ([COR-025](../../../.pkit/decisions/core/COR-025-adr-decision-space.md), "Distinct from PRJ").

## Context

- **The register.** A clone counts the runs that take its slots in one register ([ADR-100](ADR-100-runs-in-seat-clone.md) points 5 to 7). An entry keeps its slots while a process it names lives or cannot be told ended, and one held only by processes that cannot be told is a *hold*, which a later reading or a person frees (ADR-106 points 1 and 3).
- **What was left open.** ADR-106 left to this record how the register counts where one command can read no process another named.
- **Where that is:**
  - **On Linux,** the sandbox gives each command a process space of its own, as the probe of a working run found on Claude Code 2.1.303 in its environment ([project-kit#2289](https://github.com/aleskalfas/project-kit/issues/2289); [ADR-107](ADR-107-build-outside-seat-sandbox.md) point 2). The processes a command started there end with it.
  - **Inside the macOS sandbox,** the backbone cannot read which boot of the machine it runs in, so it reads no process space whole, and every reading cannot tell ([ADR-103](ADR-103-process-liveness-reading.md) point 3). The methodology's command runs outside that sandbox only where the installed `uv` needs it ([ADR-027](ADR-027-required-sandbox-exclusion-auto-apply.md)).
  - **Where the machine's identity reads nowhere,** as in a plain Linux container, or the repository has no remote to derive names for, the backbone writes no name at all, inside a sandbox or out of it.
- **Locks already tell of a build.** A build's state is written under a lock its writer holds for life, so whoever takes that lock knows that no writer lives, with no process read (ADR-100 point 2, "The lock tells the writers gone").

**What was measured,** on 23 December 2026, with the sandbox package Claude Code's sandbox is made with (`@anthropic-ai/sandbox-runtime` 0.0.84) alone and no session of the harness, on macOS and in a Debian container on a Mac ([project-kit#3545](https://github.com/aleskalfas/project-kit/issues/3545)). The lock was `flock`'s, on a file in a local folder both commands could write, opened for reading only:

| | macOS | Linux |
|---|---|---|
| held by one sandboxed command, tried by another | taken | taken |
| the same, tried from outside the sandbox | taken | taken |
| held outside, tried from inside | taken | taken |
| tried again once its holder was killed | free | free |
| passed to a child, its first holder ended | taken until the child ended | the child ended with the command |

- **Between a Mac and a container on it** that share the folder, a held lock read as **free**, in both directions. Between two containers of one system that share it, a held lock read as taken, and both read one boot.
- **A process space's number is used again.** Two sandboxed commands on Linux, one run after the other, read the same number for their process space, though each had its own.
- **What names the boot, inside.** On Linux the boot's identity read the same from two sandboxed commands and from outside. On macOS it was refused, but the start time of the system's first process read there, to the microsecond, and read the same outside.

**Terms.** *Running*, *ended*, *cannot tell*, *a process space* and *a recorded process* are ADR-103's. *The register*, *an entry*, *the clone*, *the agent's call* and *a session's process* are ADR-100's. *A hold* is ADR-106's. *The run command* is [ADR-066](ADR-066-unattended-agent-runner.md)'s. *The agent*, *the pace*, *a slot*, *a helper* and *a lead* are [project-management:DEC-082-pace-of-subagents]'s.

- **The first process** is the one the operating system starts at boot, with the id 1, which runs until the machine stops.
- **A run's lock** is the lock of point 1.

## Decision

**A run of the review or the drift command holds a lock from before it is counted until it ends, and passes it to the run command of each reviewer or fixer it starts. Where the backbone cannot read a process the run started, the lock tells the register whether the run goes on, a free one only within the boot the run was entered in. A helper's entry is ended by the lead that entered it. What none of these tells stays a hold, as ADR-106 decides.**

### 1. A review's or a drift run's entry has a lock, held until the run ends

- **One lock for each entry.** The command that writes the entry (ADR-100 point 5) first makes a lock file beside it and takes its lock, both under the register's lock, and holds it until the command ends. The operating system releases the lock when its last holder ends, however it ends.
- **Passed to the run command of each reviewer or fixer.** Each one the command starts holds the same lock by a descriptor it inherits, through any process that only hands the call on, as where a project pins another release of the backbone. The run command passes it to nothing it starts, and the file is not opened for writing. So the lock is taken while the command or any of those run commands lives, and no reviewer's harness, nor a program it runs, holds it.
- **A file of the runtime folder like the others.** What ADR-100 point 5 says of the register's files and locks holds for it: a regular file inside the folder, reached through no link, made once and never replaced. Only the command that writes the entry makes it. A count that finds it missing makes none.
- **Removed with its entry,** the entry first, only under the register's lock, by the run as its last act (ADR-106 point 2) or by a later count. A count also removes a run's lock file that has no entry and is free, which a command killed between the two leaves.
- **Tried, never waited on.** A count tries a run's lock without waiting and lets it go at once, as it tests a build's (ADR-100 point 7). A run waits for the register's lock while it holds its own. No command waits for a run's lock, so the two never block each other.

### 2. The lock answers only for what cannot be read, and within one boot

The register tries a run's lock itself, as it tests a build's. That reads no process, so the backbone's reading stays as it is.

- **A process that reads as running or as ended stands as read,** whatever the lock says.
- **The lock answers for the rest,** the processes that read *cannot tell* and those the backbone could write no name for:
  - **Taken:** the run goes on, they count as going on, and the entry is no hold. Where the command's own process is among them, the entry keeps the slots it last wrote.
  - **Free, in the entry's own boot:** they have ended.
  - **Anything else** cannot tell: a lock that is missing, that is no regular file or cannot be tried, an entry of another boot, or a boot that cannot be read. Where no process of the entry reads as running, it is a hold.
- **The entry names its boot.** The backbone gives a command the boot it runs in, by a source that reads the same inside the sandbox and outside it: on Linux the boot's own identity, on macOS the first process's start time. It needs neither the machine's identity nor a remote. It is kept in the entry and compared there, and never goes on the tracker or into a process's name.
- **Why only in one boot.** Two systems that share a folder may not see each other's locks, so a lock held in one looks free in the other (Context). A boot is named anew each time a system starts, so two systems started apart never share one. Point 5 names where that is not enough.
- **For the count alone.** The lock lies where a sandboxed command can remove it and make it again (ADR-100 point 10, "A lock removed while held"). So it decides only whether a slot is taken, which ADR-100 point 5 leaves to that folder. No command ends a process, replaces a session's record or acts on a build on what a run's lock says.

### 3. A helper's entry is ended by its lead

A helper's entry names its session's process (ADR-100 point 6). No command of the methodology is shown to live as long as a session, so none holds a lock for it.

- **Named only where it is the session's.** The harness gives its session's process by an id of its own process space. Inside a sandbox with another space, that id may be another process's. So the command that enters a helper names the session's process only where it finds it among the processes it descends from, and shows by more than the id that it is the harness's. The first process of a process space never counts as it, since each command in a sandbox descends from one. Otherwise the entry holds no name for it, and is read as one whose process cannot be read.
- **Where the process can be read,** the entry ends with its session at the latest, as ADR-100 point 6 has it.
- **Where it cannot,** as inside either sandbox (Context) or where the entry holds no name, the entry is a hold until its lead ends it as the helper returns (ADR-100 point 5). The lead waited on the helper, so that is an end learned, as a run learns its reviewers' (ADR-106 point 2), and no judgement on a hold. An entry whose session ended first waits for a person.
- **Listed for what it may be.** The count lists it with when it was entered and what its lead called the helper, and says that the helper may still be at work, in another session of the clone.
- **Told once.** The agent passes on to the person no entry whose helper it still waits on. While such a helper holds a slot, holds are no stop of the clone, since that slot comes free as the helper returns. It ends the entry of a helper it no longer waits on where it saw that helper end. Any other hold it passes on once in a session, and again where holds leave no slot free, so an entry whose helper it lost sight of reaches the person. An agent that itself works as a helper tells its lead of a hold instead, and reports no stop.

### 4. A build's processes are told by reading them, never by a lock in the runtime folder

- **Its writers** are told by the build's lock, as ADR-100 point 2 has it.
- **Its harness, its checks and its run's caller,** which the refusal of a build over an earlier state and the run command's call ask of (ADR-100 points 1 and 2), are told by reading the process, or by an end that is kept: the caller's last word, or a person's word (refinement per [ADR-133](ADR-133-held-builds-freed.md) points 2 and 3). The call may end what is left of a run, and that must not rest on a file a sandboxed command can replace.
- **Where they can be read.** While ADR-107's refusal stands, a build on the agent's call is refused, so a build is one a person starts at their own terminal. A command run at such a terminal reads its processes, where the backbone can write names on that machine.
- **Where they cannot,** as inside the sandbox, or where the backbone writes no name, they are not learned to have ended, and each part reads them as processes that live. [ADR-133](ADR-133-held-builds-freed.md) decides the way out.
- **Before an agent may start a build,** the record that lets it (project-kit#3550) decides how a later command learns that each process such a build names has ended. Either it starts builds where later commands can read their processes, or it has a lock tell of them in a folder no sandboxed command writes, which on Linux rests on where a run's folders lie ([project-kit#3427](https://github.com/aleskalfas/project-kit/issues/3427)).

### 5. What stays open

- **A run killed with reviewers left.** Where its processes cannot be read, its entry keeps all the slots it last wrote until the last run command ends. That slows the clone and starts nothing past the pace.
- **A reviewer's harness that outlives its run command** is counted by no entry, as before (ADR-100 point 6).
- **A reviewer started and not yet named.** Where a run is killed between the two, and its other processes read as ended, its entry is removed and that reviewer is counted by none until it ends, as before.
- **After a restart,** what the restart cut short stays a hold on Linux, and on macOS for a command inside the sandbox, until a person frees it. On a Mac that does not run virtual, a command outside the sandbox frees what was entered outside it.
- **A clone shared between systems of different boots,** such as a Mac and a container on it. Each sees the other's entries as holds. ADR-100's own locks, a build's and the register's among them, name no boot, so there a live build's lock may read as free and the build be recovered, and two counts may both pass the pace. This record does not mend that, and ADR-100 point 10 gains it (Implications).
- **One boot, and a lock still not seen.** A folder that each of two containers mounts in its own way, from a file system that keeps locks to one mount, or a virtual machine copied while it ran, whose copy keeps its boot's identity, could show a held lock as free. Neither was measured. The clone would then run past its pace.
- **A sandboxed command that means to deceive** can free a slot by replacing a lock, as it already can by removing the entry, or keep one by holding a lock, which a refusal for no free slot still names (ADR-100 point 1). The pace bounds cost, and is no protection of the sandbox (ADR-100 point 9, "A guard, not a boundary").

## Rationale

**Why a lock.** The question is whether something ended, and the operating system answers it for a lock without anyone seeing the process. It answers however the holder ended, needs no clock, and works where no name can be written at all. The clone already rests on such locks for its builds and its register.

**Why the processes come first.** They tell each reviewer apart, and a lock only the run as a whole. And a lock can be replaced, so it may not overrule a process that is seen to run.

**Why the register tries the lock, and not the backbone.** The register already tests each build's lock in the same count, under the same rules for its files. A taken lock says that some holder lives, not which, so it is no answer about a process, which is what the backbone gives.

**Why one lock for the run and not one for each reviewer.** One for each would give a finer count after a run was killed, for the minutes until its last reviewer ends, at the price of a file for each.

**Why a helper's entry is shown though its helper may be at work.** Nothing there tells a session that died from one still at work. The harness names a session by a process id, which another session may be given later, so a command that took "the same id" for "my own" would hide a dead session's entry from everyone. Showing it costs a line the agent passes on once.

**Why a build's processes get no lock now.** The harness and the checks run programs of the Task's, and a program that inherits a lock can let it go. To hold one for them safely takes a holder that outlives them outside the sandbox, which is the very thing project-kit#3550 decides.

### Alternatives considered

- **A launcher outside the sandbox,** which starts the runs and can see them all. Not taken for the count: a person would have to start it and keep it running before any review, and it would need a way in from the sandbox, which is itself a hole to guard. It stays among what project-kit#3550 weighs for builds, which must outlive the call.
- **The harness's own background tasks.** The adapter declares no way for a command to ask the harness of its tasks, so a second session in the clone, and every command that counts, would know nothing of them. As a holder of a lock, a background shell call that lives as long as its session could tell of a helper's entry. No probe has shown that one does, so it is not taken here. project-kit#3550 weighs such a call for builds, and what it finds may refine point 3.
- **The agent's own count.** Rejected: each session would count its own, so two sessions in a clone could each run the pace, and a count kept in a conversation is lost with it. It is what the pace falls back to where no command can count, the gap DEC-082 point 7 names.
- **Count nothing there.** Rejected: the pace would rest on the agent's own count, with its faults, where most is unseen.
- **Start nothing where a command cannot read its own session's process,** which ADR-106 left to this record. Rejected: it would stop every review and helper on the agent's call inside a sandbox.
- **Mend the backbone's reading inside the macOS sandbox,** by naming the boot there by the first process's start time in every name. Not taken here: it would tell of a helper's session on macOS, but it changes the names on the tracker, and lets a seat's loop replace a recorded session there without asking the person. That is a decision of its own, and the lock needs none of it.
- **Free an entry after a time, or once it stops being refreshed.** Rejected as ADR-106 rejected a time limit: a machine that sleeps stops refreshing too, and a run may outlast any bound.
- **Trust a free lock only where the whole process space reads the same.** Rejected: on Linux each command has a space of its own, and the machine's identity may read nowhere, so nothing would be told. It would close the case of the copied machine (point 5), which needs two copies to share one folder.

## Implications

**Edits to accepted records,** made once this record is accepted ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5), and covered by the person's acceptance:

- **ADR-100's Summary,** in "One register, each run entered once": the words "lives or cannot be told ended," read "lives, or can be told ended by no reading and no run's lock,", and its pointer names this record beside ADR-106.
- **ADR-100 point 5:**
  - In "Regular files, and no link", the words "the register's entries and its lock," read "the register's entries, the lock of each review's or drift run's entry, the register's own lock,".
  - "Locks, made and never replaced" gains at its end: "A run's lock is made only by the run that writes its entry. A count that finds it missing makes none, and cannot tell (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) points 1 and 2)."
  - "What an entry says" gains, after "(point 6),", the words "for a review or a drift run the boot it was written in, for a helper when it was entered and what its lead called it,", with the pointer "(refinement per [ADR-125](ADR-125-runs-told-by-lock.md) points 2 and 3)" at its end.
  - The bullet "A run of the review command or the drift command" gains at its end:

    > It holds the lock of its entry from before it writes the entry until it ends, and passes it to the run command of each reviewer or fixer it starts, and that command to nothing it starts. The lock's file is removed with its entry, the entry first, under the register's lock, and so is one a count finds free with no entry (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 1).

  - In "A helper's entry", the words "the end of its session ends it at the latest (point 6)." read "the end of its session ends it at the latest where the session's process can be read (point 6) (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 3)."

- **ADR-100 point 6:**
  - In "Its processes", the words "for a helper, the session's process (point 9)." read "for a helper, the session's process (point 9), where the command that enters the helper descends from it, shown by more than its id, and otherwise none (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 3)."
  - The bullet "A process the backbone cannot tell has ended" reads at its start "**A process the backbone cannot tell has ended,** or could write no name for, or that a helper's entry could not name, counts as one that lives, unless its entry's lock tells otherwise,". Its words "none of its processes read as running," gain "and no lock telling that its run goes on,". Its last sentence, "It comes free once a later count reads its processes as ended, or once a person", reads "It comes free once a later count reads its processes as ended or finds its lock free in the entry's own boot, once its lead ends a helper's entry, or once a person". Its pointer names this record beside ADR-106.
  - After it come two bullets:

    > **A lock tells where a process cannot be read.** For the processes of a review's or a drift run's entry that the backbone cannot tell of, or could write no name for, the count tries the entry's lock: taken, they count as going on, and the entry keeps the slots it last wrote where its command's own process is among them; free, in the boot the entry was written in, they have ended. Otherwise it cannot tell (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) points 1 and 2).

    > **A helper's entry whose session cannot be read** is a hold until its lead ends it as the helper returns, or a person frees it. The count lists it with when it was entered and what its lead called the helper, and says that the helper may still be at work (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 3).

- **ADR-100 point 7,** in "One order for the locks", gains at its end:

  > A run holds its entry's lock while it waits for the register's, and no command waits for a run's lock (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 1).

- **ADR-100 point 9,** the words "so that entry ends with its session." read "so that entry ends with its session where the process can be read (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 3)."
- **ADR-100 point 10:**
  - The item "A helper the lead does not end": "Its entry holds its share until its session ends." reads "Its entry holds its share until its session ends or, where the session's process cannot be read, until a person frees it (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 3)."
  - The item "When a reading cannot tell": after the sentence that begins "Until it is accepted, each reads *cannot tell* as a process that lives" comes "A process the backbone could write no name for is read the same." The sentence "There every reading by one command of a process another started cannot tell, and each such slot and Task stays held until a person acts." reads "There every reading by one command of a process another started cannot tell, and each such Task and its build's slot stay held until a person acts, while a review's or a drift run's slot is told by its entry's lock and a helper's is ended by its lead (point 6)." The last sentence, on how the register counts there, reads "Inside the macOS sandbox too, no command can tell of a process another named." The item's pointer names this record too.
  - It gains an item:

    > **A clone shared between two running systems,** such as a Mac and a container on it. A lock held in one read as free in the other, both ways, where it was measured ([project-kit#3545](https://github.com/aleskalfas/project-kit/issues/3545)). So a build's lock may read as free while its writer lives, and the build be recovered, and two counts, or two hand-backs, may each believe they hold one lock. No record mends it (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 5).

- **ADR-100 point 11** gains an item:

  > An entry's lock held by a run in one command of a session's shell reads as taken from another command of that shell and from a person's terminal, and as free once the run is killed and the last run command it started has ended, and the boot the backbone gives reads the same from each (refinement per [ADR-125](ADR-125-runs-told-by-lock.md)).

- **ADR-066 point 2,** what the caller passes gains an item:

  > for a run the review or the drift command starts on the agent's call, the lock of its entry in the register, which the run command holds until it ends and passes to nothing it starts (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 1)

- **ADR-103 point 1,** in "One reading", gains at its end: "One that keeps a lock a run holds for life learns that run's end from the lock, which is no reading of a process (ADR-100 point 2) (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 2)." It gains a bullet:

  > **The boot by itself.** The backbone also gives the boot the reader runs in, by a source that reads the same inside the harness's sandbox and outside it, for a record that stays in the clone. It is no part of a name, and goes on no tracker (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 2).

- **ADR-106:**
  - Its Summary's "What it leaves": the sentence on how runs are counted where one command cannot see the processes of another reads "How runs are counted where one command cannot see the processes of another, as inside a sandbox on Linux, [ADR-125](ADR-125-runs-told-by-lock.md) decides."
  - Its Summary's "It comes free in two ways": the words read "It comes free where a later check finds out, by the process or by a lock its run held, where the agent that started a helper ends its note, or where a person who has looked says it is over and removes the note that holds it. It never comes free by waiting, and the agent never frees it on its own judgement."
  - Its term "A hold": "at least one reads as *cannot tell*" gains "or has no name, and no lock tells that its run goes on".
  - Point 1's "It keeps its slot": the last sentence gains at its end ", unless the entry's lock tells that they ended (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 2)".
  - Its Decision's bold statement: "Only a later reading that tells, or a person who has confirmed that the process ended, frees it." reads "Only a later reading that tells, a run's lock found free, the lead of a helper that returned, or a person who has confirmed that the process ended, frees it."
  - "What it does not decide": the words from "is left to the record that" to the paragraph's end read "[ADR-125](ADR-125-runs-told-by-lock.md) decides."
  - Point 1's "Passed on by the agent" gains at its end: "It passes on no entry whose helper it still waits on, and while such a helper holds a slot, holds are no stop of its clone, since that slot comes free as the helper returns. It ends the entry of a helper it no longer waits on where it saw that helper end. Any other hold it passes on once in a session, and again where holds leave no slot free. An agent that itself works as a helper tells its lead of a hold instead, and reports no stop (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 3)."
  - Point 2 gains the bullet "**By a helper's lead.** It waited on the helper, so it ends the helper's entry as the helper returns, and that is no judgement on a hold (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 3)."
  - Point 3's title reads "A later reading, a run's lock, a helper's lead or a person frees a hold, and nothing else", and it gains the bullet "**A run's lock.** Where the entry's processes cannot be read, its lock found free in the entry's own boot tells that they ended (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 2)."

- **ADR-107,** facts corrected, with no pointer:
  - In its Context and in point 2, the words "and each such slot and Task stays held until a person acts." read "and each such Task and its build's slot stay held until a person acts.", and in point 2 the words from "is left to the record the Task on counting" to that sentence's end read "[ADR-125](ADR-125-runs-told-by-lock.md) decides."
  - In its Implications, the sentence "How the register counts a clone's runs on Linux, where every reading by one command of a process another started cannot tell, is the record the Task on counting a clone's runs asks for" with its link reads "How the register counts a clone's runs there, [ADR-125](ADR-125-runs-told-by-lock.md) decides."

**The builds:**

- **The register's** ([project-kit#3462](https://github.com/aleskalfas/project-kit/issues/3462)) builds points 1 to 3, with the boot the backbone gives and a test of each: a run going on told by its lock, a killed run's entry removed, a run whose reviewer outlives it, a process seen running beside a free lock, an entry with no names, a missing lock and another boot each a hold, a missing lock left unmade by a count, a lock file with no entry removed, a session's id that is another process's, or that of a process a sandboxed command descends from, giving no name, a review run within a helper's entry that has no name, and a helper's entry listed for what it may be. The item ADR-100 point 11 gains is probed before the build rests on it. Where the boot reads differently inside the harness's sandbox or once the clock is set, the entry is of another boot, so it is a hold, and nothing is freed wrongly. The project-manager agent's procedure takes point 3's last item.
- **The record on a build from a seat's session** (project-kit#3550) takes up point 4's last item, and the refinement project-kit#4068 asks for the item before it. Each issue says so once this record is accepted.
- **A seat's record of its session** ([project-management:DEC-084-seat-session-address]) names the session's process by the same id, so inside the sandbox on Linux it may name another process too. The backbone's check there (ADR-103 point 5) is a Task of its own, filed with this record, and this record changes nothing of it.

**No new harness requirement.** The lock rests on the operating system's locks in the clone's folder, as ADR-100's do, and ADR-100 point 11's probe confirms them from where the methodology's command runs.

**No changeset and no migration.** The record changes nothing an adopter runs until its build, which declares its own changes (PRJ-002).
