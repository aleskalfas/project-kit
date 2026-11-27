---
id: ADR-106
title: Where the backbone cannot tell whether a process lives, what it holds stays held until a reading tells or a person frees it
status: proposed
date: 2026-11-27
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** the backbone's reading of a recorded process answers *running*, *ended* or *cannot tell* ([ADR-103](ADR-103-process-liveness-reading.md)). Three parts of [ADR-100](ADR-100-runs-in-seat-clone.md) ask it. The register counts a run's slots while a process it names lives. The run command's call that starts no agent ends what is left of a build's runs only once their caller has ended. The build command refuses a build of a Task whose earlier state names a process that lives. This record says what each does where the answer is *cannot tell*:

- **It holds.** The entry keeps its slots, the call ends nothing, and the Task's next build is refused, each as for a process that lives. Each says so apart from a process that runs, with the backbone's reason.
- **A recovery leaves the build to its caller.** Where the call cannot tell whether a run's caller has ended, a recovery or a hand-back marks nothing, as for a caller that lives, and says that the build is held. `--wait` stops waiting on a held build, and the first command to hear a reading that tells recovers it.
- **An end once learned is kept.** Whoever makes a build's state final records there each process it names whose end it learned. Such a state then holds no slot and no Task without a reading, so a state its detached process made final asks none.
- **It comes free** once a later reading tells, or the machine restarts where that reads as ended, or a person who has confirmed that the process ended removes the file that holds it. A build that waits on its hand-back waits on the Task's record, which no removed file reaches, so there the person's word goes to `--hand-back`. No time limit frees a hold, and the agent frees none on its own reading.
- **What a restart leaves.** Where the machine's identity may repeat, on Linux and on macOS where it runs virtual, no reading tells of a process from before a restart. So each run live at the restart holds until a person frees it.
- **No entry that no reading could free.** A command whose own process space the backbone cannot read whole starts nothing on the agent's call.
- **Only where one command reads another's processes.** Where a sandbox gives each command a process space of its own, every entry would hold its slots for good. So a command holds the agent's calls only on a platform where the probe found that one command reads what another names. Linux is not measured, so until it is, the agent counts its own runs there.

**Why an ADR.** ADR-103 point 6 leaves what *cannot tell* means to each part's own record, and ADR-100 point 10 asks for this one before the register is built ([project-kit#3462](https://github.com/aleskalfas/project-kit/issues/3462)). The parts span the backbone's run command, the adapter's declaration and the capability's commands, so how they hold is what the project builds ([COR-025](../../../.pkit/decisions/core/COR-025-adr-decision-space.md), "Distinct from PRJ").

## Context

**What stands.**

- **The reading.** The backbone alone names a recorded process and reads it. It says *ended* only where the reader could have seen the process, or the process belonged to an earlier boot of the reader's machine where that machine's identity names one machine (ADR-103 point 3). Each part says what *cannot tell* means for it, within one floor: none acts on it as on *ended* where that would end, replace or free what a live process holds (ADR-103 point 6). A part that started a process and holds it learns its end by waiting on it (ADR-103 point 1).
- **The parts that ask.** An entry of the register counts while a process it names lives (ADR-100 point 6). The call that starts no agent ends nothing of a run whose caller lives, and a recovery or a hand-back that hears so marks nothing and leaves the build to its caller (ADR-100 point 2, "A live caller"). A build of a Task whose earlier state names a process that lives is refused (ADR-100 point 1).
- **Until this record,** ADR-100 point 10 has each read *cannot tell* as a process that lives, and a build of the Task refused, naming the process it cannot read.
- **The build's lock.** A recovery acts only once it holds the build's lock, which the operating system releases when its holder ends, so it knows that no writer of the build lives, among the methodology's own commands (ADR-100 point 2, "The lock tells the writers gone"). The call's check of the run's caller is the backstop for a lock a sandboxed command removed while it was held (ADR-100 point 10, "A lock removed while held").
- **A wait on the Task.** A build that waits on its hand-back keeps its Task's claim, which does not lapse while it waits, and only the hand-back's event, or a hand-back event marked given up, closes the wait (ADR-073 point 8).
- **What a person frees.** A person removes an entry that cannot be read, and removes the state of a Task held by a process that never ends (ADR-100 point 10).

**What was measured,** on Claude Code 2.1.331, recorded on [project-kit#3461](https://github.com/aleskalfas/project-kit/issues/3461):

- **On macOS, outside the sandbox,** where the methodology's command runs there ([ADR-014](ADR-014-macos-sandbox-platform-stance.md) point 2): the process space reads whole, a process's start time reads alike across reads and readers, and an ended process reads as none.
- **On macOS, inside the sandbox:** the boot does not read, so the space does not read whole, and every reading there answers *cannot tell*.
- **Linux is not measured.** There the methodology's command runs inside the sandbox, which may give each command a process space of its own (ADR-103's Context).

**Where no restart frees a hold.** ADR-103 point 2 lets the earlier-boot rule apply only where the source of the machine's identity never repeats across machines. As the backbone's reading is built, it applies only on macOS where macOS reports that it does not run virtual. A virtual machine's identity can be copied with it, and on Linux the machine's id is copied with a disk image, so there every name recorded before a restart reads *cannot tell* for good.

**Where cannot tell comes from** on a platform where readings tell: a read that fails; a name in a form the reader's release does not know; a name whose process space its command could not read whole; a reader in another process space, such as a container that shares the clone's folder; a name with no start time whose id another process has taken; and, where the machine's identity may repeat, every name recorded before the latest restart.

**Terms.** *Running*, *ended*, *cannot tell*, *a recorded process*, *the reader* and *a process space* are ADR-103's. *The agent*, *a slot* and *the pace* are [project-management:DEC-082-pace-of-subagents]'s. *The register*, *an entry*, *the clone* and *a session's process* are ADR-100's.

- **The call that starts no agent** is the backbone's run command's call by which a command of a build finds and ends what is left of that build's runs (ADR-100 point 2, [ADR-066](ADR-066-unattended-agent-runner.md) point 1). **A run's caller** is the process its record names as its caller, the build's detached process.
- **A reading that tells** answers *running* or *ended*.
- **A hold on cannot tell** is a slot, a Task or a run that a part keeps held where no process it names reads as *running* and at least one reads as *cannot tell*.
- **A held build** is one whose state is not final, whose lock is free, and whose recovery heard from the call that the backbone cannot tell whether its run's caller has ended (point 3).

## Decision

**Where the backbone cannot tell whether a process lives, each part of ADR-100 that asks holds what that process would hold, as for a process that lives, and says so apart from a process that runs. A recovery or a hand-back that cannot tell whether a run's caller has ended marks nothing. A final state records the ends its writer learned, which then hold nothing. A hold comes free only once a later reading tells, the machine restarts where that reads as ended, or a person who has confirmed that the process ended frees it. A command holds the agent's calls only on a platform where the probe found that one command reads what another names.**

### 1. Cannot tell holds what a live process holds, and is told apart

- **It holds.** Where the backbone cannot tell whether a process that a part of ADR-100 names has ended, that part acts as for a process that lives, in every act ADR-103 point 6's floor names. It ends no process and frees no slot. It writes over no state that names the process, neither a build's first state nor a recovery's mark, and posts on the Task no event its caller may still post. Nor does it move a branch or remove a clone that a run of it may still hold. Points 2 to 4 say how each part holds.
- **Told apart.** Each refusal or report that names what holds names apart each hold on cannot tell, with its processes and the backbone's reason for each (ADR-103 point 1). So a person reading it tells a hold from a run.
- **How it comes free,** in one of three ways and no other:
  - a later reading that tells, such as by a reader in the recorded process space, by a read that failed before, or by a release that knows the name's form;
  - the machine's restart, where ADR-103 point 3 reads a process of an earlier boot as ended, which it does not where the machine's identity may repeat (the Context);
  - a person who has confirmed that the process ended, by the means points 2 to 4 give.
- **Never by time, never on the agent's own reading.** No time limit frees a hold, as none ends an entry (ADR-100 point 6). The agent frees a hold only on a person's word for that hold.

### 2. The register's entry keeps its slots until a reading tells or a person removes it

- **It keeps its slots.** An entry lives while a process it names runs or cannot be told ended, and holds its slots as ADR-100 point 5 says, among them one for each of a review's reviewers that so lives. The count removes no entry while one of its processes reads *cannot tell*. A build's state file, which is its entry while it holds a slot, holds so too, by no process its state records as ended (point 4), and its lock counts as ADR-100 point 6 says.
- **Named apart.** Wherever a command names the entries that hold the slots, as its refusal for no slot free does (ADR-100 points 1 and 7), it names apart each entry held on cannot tell, with its processes, the backbone's reason and the way out.
- **The way out.** Each count reads again, so a hold comes free at the first count whose reading tells, or after the machine restarts where that reads as ended. Where the machine's identity may repeat, no restart frees it, so each entry live at a restart holds until a person removes it. Otherwise a person who has confirmed that its processes ended removes the entry, as they remove an entry that cannot be read (ADR-100 point 10), or has the agent remove it on their word for that entry. A build's state file comes free as points 3 and 4 say.
- **No entry that no reading could free.** Where the backbone cannot read whole the process space of the command that would enter a run, every name it gives there reads as *cannot tell* wherever it is read, even after a restart, and so does every reading it makes (ADR-103 point 3). So that command starts nothing on the agent's call and says why, as a register that cannot be read lets nothing start (ADR-100 point 7). The build command and `--answer` refuse so with exit 1, and an `--answer` leaves its question unspent.

### 3. The call that starts no agent ends nothing it cannot tell of, and a recovery leaves the build to its caller

- **The call.** It ends nothing of a run whose caller the backbone cannot tell has ended, and nothing for the clone and the Task while it cannot tell so of the latest record's caller, as for a caller that lives (ADR-100 point 2, "A live caller"). It says that it cannot tell, and why, apart from a caller that lives, and returns what the latest record names.
- **A recovery or a hand-back that hears it** marks nothing, moves nothing and removes nothing, and leaves the build to its caller, as one that hears its caller lives does. It writes nothing in the state, posts nothing on the Task and clears no built commit, whatever the state names, even a hand-back whose commits the Task's branch already holds. It says that the build is held, with the backbone's reason, apart from a build whose caller lives. A `--hand-back` that hears it exits 1, but on a person's word (below).
- **Tried again.** A held build's state stays as it was, so each command that reads it recovers it again, as ADR-100 point 2 has a command that finds a state not final with its lock free do. The first to hear a reading that tells recovers the build as ADR-100 says, with no person. Meanwhile its slot and its Task stay held while any process its state names cannot be told ended (points 2 and 4).
- **No wait on it.** `--wait` waits on no held build. A `--wait` that names its Task says that the build is held, and why, and exits 1 at once. A `--wait` that names no Task lists it as held among the clone's builds, and waits on the others that run (ADR-100 point 3). So no wait ends at its bound, again and again, on a build no command will end.
- **The person's word, for a hand-back.** Where `--hand-back` cannot tell whether the run's caller has ended, a person who has confirmed that it ended gives `--hand-back` the override convention's flag for a firm stop, `--force` ([project-management:DEC-046-override-flag-convention] point 2), or has the agent give it on their word for that build (point 1).
  - **It goes on** past that caller as past one that ended, and so does the recovery of a hand-back under way that it makes first.
  - **It is audited.** Before it moves anything, it posts on the Task that it acts on a person's word that the run's caller ended.
  - **Every other check stands:** the clone checked again, the pin to the backbone's record and the signing (ADR-073 point 8, ADR-100 point 4), and the given-up hand-back where the clone no longer holds the claim.
  - **Only this stop.** It never goes on past a caller the call reads as running. It takes the word for a hand-back alone, so a recovery of any other build that it makes marks nothing, as without it.
- **The way out of any other held build.** It comes free at a later reading that tells, or once a person who has confirmed that the run's caller ended removes the build's state (point 4). Where the build ran, only its detached process renewed its claim (ADR-073 point 5, "The claim"), so once that process has ended, the claim lapses as a dead build's does. The Task's record then shows no ending for the build's latest run, and the backbone's records and the kept clone stay as ADR-100 point 1 keeps them.

### 4. A build of the Task is refused, and only a person clears the refusal

- **An end once learned is kept.** Whoever of the build's writers makes its state final records there each process the state names whose end it learned:
  - one of its run or of its checks whose end the runner that started it reported, having waited on it (ADR-103 point 1);
  - one whose end a reading by the backbone told, as a recovery's call reads the run's caller.

  The detached process, `--hand-back`, a recovery and the command that makes a build's first state final itself (ADR-100 point 2) record so alike, and a later writer keeps what an earlier one recorded. The writer that made the state final writes it no more, so its own name holds nothing once it has let the build's lock go.
- **What it holds.** Once the build's lock is free, a process the final state records as ended counts as ended without a reading, for the refusal below and for the slot (point 2). So a state its detached process made final, having waited on its run and its checks, holds no Task and no slot, and asks no reading. What is read is a state left not final, and each process a final state does not record as ended, such as one a recovery could not confirm.
- **Why the record holds.** An ended process stays ended, so the record never goes stale. A state forged to record a live process as ended gains a sandboxed command nothing it could not get by removing the file, which frees the same Task and slot. ADR-100 point 1 already trusts the state so where it lets `--answer` write over a state that records its run's checks as ended.
- **Refused.** A build of a Task whose earlier state names a process the backbone cannot tell has ended, and that the state does not record as ended, is refused (exit 1), a first build, a fix round and a merge alike. Its first state would write over the only state that counts that process, as for a process that lives (ADR-100 point 1). `--answer` and `--hand-back`, which go on with the build rather than start one, are not refused so.
- **What it names.** Each process it cannot tell of, as the backbone reports it, with the backbone's reason, apart from any that runs. It says that they may lie outside the build, as ADR-100 point 10 says of the processes a state names, and it names the way out.
- **Who clears it.** A later build of the Task is not refused once its reading tells, or after a restart that reads as ended. Otherwise only a person clears it. Having confirmed that the processes ended, they remove the Task's state file, as ADR-100 point 10 has them do for a process that never ends, or they have the agent remove it on their word for that file. The agent removes no state, and starts no build over one, on its own reading.
- **What the removal frees.** The Task, and the slot its state held as its entry (point 2). The backbone's records of the earlier build and its kept clone stay beside the next build's, as ADR-100 point 1 keeps them.

### 5. A command holds the agent's calls only where one command reads what another names

- **Why it matters.** Where a sandbox gives each command a process space of its own, every reading by one command of a process another named answers *cannot tell*. Then every entry holds its slots until a person removes it, since on Linux no restart frees it (the Context). The clone would start none of the agent's runs once its pace's worth had run. A helper's entry could not even name the session's process, which lies outside the command's space.
- **The probe measures it.** [ADR-100](ADR-100-runs-in-seat-clone.md) point 11's probe gains an item. From where the methodology's command runs, a name that one command gives reads as *running* while its process runs, and as *ended* once it has ended, from another command of the same session and from one of another session in the clone.
- **Only where the probe passed.** The adapter's declaration of a session names the platforms where the probe passed, as it names those where a process may be read by its id alone (ADR-100 point 9). A command that finds a session runs on the agent's call only on such a platform. On any other, it holds none of the agent's calls and enters no run, as where no session is found (ADR-100 point 9). The check once in each session says so. So the agent holds itself to the pace by its own count, the gap DEC-082 point 7 names, and says so in its pace line (DEC-082 point 10).
- **The agent's call alone.** The list gates only whether a command holds the agent's calls. DEC-084's reading of a session's process and of its messaging address does not read it ([project-management:DEC-084-seat-session-address]).
- **So on Linux,** until the probe has passed there, which project-kit#3462 runs first, no command holds the agent's calls there. Where it finds a process space for each command, the probe fails there, and the agent counts its own runs there until a record decides how the register counts them.
- **The build's parts there.** The call and the refusal read on every platform. Where the probe finds a process space for each command, every reading by an agent's command of an earlier build's processes would be *cannot tell*. A state its detached process made final would hold nothing (point 4), but every build that process did not close would be held, and its Task refused its next build, a fix round among them, until a person acted. An agent's build is refused on Linux in any case, until a record decides where a run's record lies there (ADR-100 point 10, "The run's folders on Linux"). That record, which [project-kit#3427](https://github.com/aleskalfas/project-kit/issues/3427) asks for, decides too how a build's processes are read there. A build a person starts at their own terminal runs outside the sandbox there, where the probe does not measure, and holds as points 3 and 4 say wherever its reading cannot tell.

## Rationale

**Why cannot tell holds.** On *ended*, each of the three parts would do what ADR-103 point 6's floor forbids. The count would free a slot. The call would end a run's processes, and a recovery would mark a build whose caller may still run, and that caller would then post its own ending after the recovery's (ADR-073 point 5). A new build would write over the only state that names a process, which would then run on, counted nowhere. Holding costs less. A slot held longer slows the clone, and a Task refused waits, but neither starts anything past the pace or ends what runs.

**Why told apart.** To a person who reads a refusal, a hold on cannot tell looks like a run that goes on. Only a person takes its way out, and they can take it only where they can tell the two apart. So every report names the hold, its processes and the backbone's reason.

**Why a person, and neither the agent nor a time limit.** The agent knows only what the backbone reads, so acting on that would act on *cannot tell* as on *ended*. A person can look past the reading: at the process list from another place, at the session, or at the machine. A time limit would act on *cannot tell* as on *ended* once the time ran out, and a run may outlast any bound (ADR-100's Rationale, "Why an entry lives with its processes, and lapses at no time").

**Why a recovery marks nothing where it cannot tell of the caller.** The build's lock tells a recovery that the build's writers are gone only among the methodology's own commands. The call's check of the caller is what backs it against a lock a sandboxed command removed while it was held (ADR-100 point 10). A caller the backbone cannot tell of may be that live caller, and a reading that fails and a lock that fails can have one cause: across a container that shares the clone's folder, the caller may not read, and the operating system's lock may not hold either. So the lock's word alone does not show that no live process holds the build's state, and marking the build would act on *cannot tell* as on *ended*. It would write over the state a live caller still writes, and that caller would post a second ending. So a recovery leaves the build to its caller, as ADR-100 has it do for one that lives.

The cost is small. ADR-100 marks a build whose left processes it cannot confirm, since a state left not final would be tried again by every command, would hold every `--wait` on it to its bound, and would have its Task refused (ADR-100's Rationale, "Why a recovery ends only what it confirms, and marks the build all the same"). Here the Task is refused either way (point 4), and `--wait` stops waiting on a held build at once. What is left is the retries, one call of the run command each, and the first that hears a reading that tells recovers the build with no person.

**Why an end once learned is kept.** Without it, every state a Task's last build left would be read at its next build, final or not, and after a restart where the machine's identity may repeat, every one would read *cannot tell*. Every Task ever built in the clone would then wait on a person. A writer that waited on a process, or heard a reading that told, knows its end, and an ended process stays ended, so keeping what it learned acts on *ended*, never on *cannot tell*. The state lies where a sandboxed command writes, but a forged end frees only what removing the file frees, so it widens nothing ADR-100 point 5's rule lets the folder steer.

**Why a hand-back takes a person's word.** A build that waits on its hand-back waits on the Task's record, and its claim does not lapse while it waits (ADR-073 point 8). A file removed in the clone posts nothing there, so that wait would close only once a reading told, or at a release of the whole seat. Giving the hand-back up would close it, but on *cannot tell* as on *ended*: a caller that lives would post its own hand-back after the given-up event, and the work would come back only by hand, outside the hand-back's check, pin and signing. On a person's word that the caller ended, the hand-back acts on *ended* as the person found it, and brings the work back by its checked path. The override convention gives the word its form for a firm stop, audited on the Task, so a reader of the Task sees whose word moved the branch. Only this hold takes a word, since only its wait lies where no removed file reaches.

**Why by removing the file, for every other hold.** The file is the hold: an entry, or the Task's state. ADR-100 already has a person remove an entry that cannot be read, and the state of a Task held by a process that never ends. One act for every hold but a hand-back's gives the person one act to learn, and the agent one to name. Where readings tell, a hold is rare. After a restart where the machine's identity may repeat, what was live at the restart holds: the entries of the runs then running, which the pace bounds, and the builds then running, each one file. A command that took the person's word for each would add a surface for what removing the files already does, and a later record may add one where such restarts prove common. A held build's state removed leaves its latest run with no ending on the Task's record, which a word given to a recovery would close. That is the gap this choice leaves, which ADR-100 point 10 names (Implications).

**Why no entry that no reading could free.** A command whose own process space the backbone cannot read whole gives names that read as *cannot tell* everywhere, even after a restart. Each entry it wrote would hold its slots until a person removed it, and it could free none itself. Refusing at the start tells the person once, rather than through a clone that fills and stops, as a register that cannot be read lets nothing start.

**Why a command holds the agent's calls only where one command reads another's.** Where no reading across commands tells, holding the agent's calls would keep the pace only by stopping the work, until a person removed every entry by hand. The agent's own count is the gap DEC-082 point 7 already accepts where the commands cannot tell the agent's call, and the check once in each session tells the person.

The platforms are named from a measurement, as those where the id alone is read are. ADR-103 rejected declaring by platform and sandbox state where a reading may be trusted, since a command cannot tell whether it runs sandboxed. This list trusts no reading: every reading says *ended* only where it could see. So a harness that later gave each command a space of its own on a named platform would slow the clone, each hold told apart with its reason, and would end nothing and free nothing.

**Why measured from where the methodology's command runs.** The commands that count, refuse and call run there, as ADR-100 point 11 tests its other items there, so a reading must tell there.

### Alternatives considered

- **Hold everywhere, as ADR-100 point 10 reads until this record.** Rejected for a platform where no reading across commands tells, as "Why a command holds the agent's calls only where one command reads another's" says.
- **Free a hold after a time.** Rejected, as "Why a person, and neither the agent nor a time limit" says.
- **Free a hold once the build's lock is free.** Rejected: the lock tells only that a build's writers are gone, not its run's or its checks' processes, nor a reviewer's, a fixer's or a session's. For the build's writers, the call's check of the caller is what stands in for a removed lock.
- **A recovery that marks the build where it cannot tell of the caller, on the lock's word,** lost or as before its event. Rejected, as "Why a recovery marks nothing where it cannot tell of the caller" says.
- **Give a hand-back up where it cannot tell of the caller.** Rejected, as "Why a hand-back takes a person's word" says.
- **Read every process a state names, final or not, as ADR-100 reads until this record.** Rejected, as "Why an end once learned is kept" says.
- **A command, or a consent flag on the build command, that takes a person's word for any hold.** Not taken, as "Why by removing the file, for every other hold" says. It takes the word for a hand-back alone. A later record may widen it where holds prove common.
- **A test at each command of whether its session's process runs in its own process space, holding no call where it does not.** Not taken: ADR-103 keeps the agent's call off a check of the session's process, since such a check would pass the agent's calls as a person's wherever it failed (ADR-103's Rationale, "Why the session's values are checked only where a reading rests on them"). The probe's measurement names a platform once, in data a person reads.
- **Count the runs by locks on such a platform,** each entry's lock held by its processes, which the operating system releases whatever space a process runs in. Not taken: it would give a run's processes a descriptor of the runtime folder, which ADR-100 point 2 keeps from them. It would also redesign how an entry lives, for a platform not yet measured. A later record may decide it.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5). Each refinement below is quoted with its pointer, `(refinement per [ADR-106](ADR-106-cannot-tell-holds.md))`.
  - **ADR-100, refined in place:**
    - **Point 1, "One for each Task":** its words "So is a build of a Task whose earlier state still names a process that lives," read "So is a build of a Task whose earlier state still names a process that lives, or one that the backbone cannot tell has ended and the state does not record as ended (point 2),". After its sentence "Each refusal names that state, as the refusal for no slot free names the entries that hold the slots.", it gains:

      > It names apart each process the backbone cannot tell has ended, with the backbone's reason, and says that a person who has confirmed they ended removes the state, which the agent does only on their word (refinement per [ADR-106](ADR-106-cannot-tell-holds.md)).

    - **Point 2,** after the bullet "Named before it runs," a bullet of its own:

      > **An end once learned is kept.** Whoever makes the build's state final, the detached process, `--hand-back`, a recovery or the command that makes a first state final itself, records there each process the state names whose end it learned: one of the run or of a check whose end the runner that started it reported, having waited on it, and one whose end a reading by the backbone told. A later writer keeps what an earlier one recorded. Once the build's lock is free, a process so recorded counts as ended without a reading, and the writer that made the state final, which writes it no more, holds nothing by its own name (refinement per [ADR-106](ADR-106-cannot-tell-holds.md)).

    - **Point 2,** after the bullet "A live caller," a bullet of its own:

      > **A caller it cannot tell of.** The call ends nothing of a run whose caller the backbone cannot tell has ended, nor anything for the clone and the Task while it cannot tell so of the latest record's caller, and says that it cannot tell, and why, apart from a caller that lives. It returns what the latest record names. A recovery or a hand-back that hears this marks nothing, moves nothing and removes nothing, and leaves the build to its caller, as for a caller that lives, saying that the build is held. Each later command that reads the state recovers it again, so the first to hear a reading that tells recovers it as this point says. A `--hand-back` that hears it exits 1, unless a person who has confirmed that the caller ended gives it `--force`, or has the agent give it on their word. Then it goes on as past a caller that ended, and so does the recovery of a hand-back under way that it makes first, posting on the Task, before it moves anything, that it acts on a person's word, with every other check of the hand-back standing. `--force` never goes on past a caller the call reads as running, and a recovery of any other build marks nothing with it (refinement per [ADR-106](ADR-106-cannot-tell-holds.md)).

    - **Point 3,** after the bullet "With no Task," a bullet of its own:

      > **A held build,** whose recovery heard that the backbone cannot tell whether its run's caller has ended (point 2), is none a wait waits on. A `--wait` that names its Task says that the build is held, and why, and exits 1 at once, and one that names no Task lists it as held and waits on the clone's other builds that run (refinement per [ADR-106](ADR-106-cannot-tell-holds.md)).

    - **Point 6,** after the bullet "An entry lives while any process it names lives," a bullet of its own:

      > **A process the backbone cannot tell has ended** counts as one that lives, so its entry keeps its slots, and the count removes no entry while one of its processes reads so. A process a build's final state records as ended counts for nothing once the build's lock is free (point 2). A command that names the entries holding the slots names apart each that holds them only so, with its processes and why. Such an entry comes free once a later count reads its processes as ended, or once a person who has confirmed that they ended removes it, which the agent does only on their word (refinement per [ADR-106](ADR-106-cannot-tell-holds.md)).

    - **Point 7,** after the bullet "A register that cannot be read," a bullet of its own:

      > **A run whose entry no reading could free.** Where the backbone cannot read whole the process space of the command that would enter a run, every name the backbone gives there reads as one it cannot tell of, wherever and whenever it is read. So that command starts nothing on the agent's call, as where the register cannot be read, and says why (refinement per [ADR-106](ADR-106-cannot-tell-holds.md)).

    - **Point 9, the bullet "The agent's call":** its first sentence reads "A command that finds a session runs on the agent's call, on a platform the declaration names as one where the probe passed (point 11) (refinement per [ADR-106](ADR-106-cannot-tell-holds.md)).".
    - **Point 9, the bullet "No session found, no hold":** after its sentence "Where a declared adapter's harness stops finding the session, the same follows.", it gains:

      > So too on a platform the declaration does not name as one where the probe passed (point 11), which it names as it names those where a process may be read by its id alone: a command there that finds a session holds none of the agent's calls, as one that finds none. DEC-084's reading of the session does not read that list (refinement per [ADR-106](ADR-106-cannot-tell-holds.md)).

    - **Point 9, the bullet "Checked once in each session":** its words "Where the adapter declares it and the command found none," read "Where the adapter declares it and the command found none, or found one on a platform the declaration does not name (refinement per [ADR-106](ADR-106-cannot-tell-holds.md)),".
    - **Point 10, the item "When a reading cannot tell,"** reads:

      > **When a reading cannot tell.** Where the backbone cannot tell whether a process lives, the register's entry keeps its slots, the call that starts no agent ends nothing, a recovery or a hand-back that hears so marks nothing, and a build of the Task is refused, each saying so apart from a process that runs (points 1, 2 and 6). A state made final records the ends its writer learned, which then hold nothing (point 2). Each hold comes free once a later reading tells, after a restart where the backbone reads a process of an earlier boot as ended, or once a person who has confirmed that the process ended removes the file that holds it, or, for a build that waits on its hand-back, gives `--hand-back` their word (point 2). Where the machine's identity may repeat, on Linux and on macOS where it runs virtual, no restart frees a hold, so each run live at a restart holds until a person acts. Where a sandbox gives each command a process space of its own, every reading by one command of a process another named answers that the backbone cannot tell, so the commands hold the agent's calls only on a platform where the probe found that one command reads what another names (point 9) (refinement per [ADR-106](ADR-106-cannot-tell-holds.md)).

    - **Point 10,** after the item "When a reading cannot tell," an item of its own:

      > **A held build's state removed.** Where a person removes the state of a build held because the backbone cannot tell whether its run's caller has ended (point 2), the Task's record shows no ending for that build's latest run, and where the build ran, its claim lapses as a dead build's does. Only a hand-back takes the person's word, through `--hand-back` (point 2). A word given to a recovery would close the record, and no record decides one (refinement per [ADR-106](ADR-106-cannot-tell-holds.md)).

    - **Point 10, the item "A lock removed while held":** at its end, it gains:

      > So too where the backbone cannot tell whether that caller lives: a recovery or a hand-back that hears so marks nothing (point 2) (refinement per [ADR-106](ADR-106-cannot-tell-holds.md)).

    - **Point 10, the item "The run's folders on Linux":** at its end, it gains:

      > Where the probe finds there a process space for each command, every reading by an agent's command of an earlier build's processes would answer that the backbone cannot tell, so every build its detached process did not close would be held, and its Task refused its next build until a person acted. So the record project-kit#3427 asks for decides too how a build's processes are read there (refinement per [ADR-106](ADR-106-cannot-tell-holds.md)).

    - **Point 11,** after its second item, an item of its own:

      > From where the methodology's command runs, a name that one command gives reads as running while its process runs, and as ended once it has ended, from another command of the same session and from one of another session in the clone. The declaration names a platform for the agent's call only where this holds (point 9) (refinement per [ADR-106](ADR-106-cannot-tell-holds.md)).

  - **ADR-066, refined in place:** point 1, in what the backbone's run command does, the line on the call that starts no agent: its words "ends nothing of a run whose caller lives, nor anything for them while the latest record's caller lives," read "ends nothing of a run whose caller lives or cannot be told ended, nor anything for them while the latest record's caller lives or cannot be told ended,", and its pointer reads "(refinement per [ADR-100](ADR-100-runs-in-seat-clone.md) and [ADR-106](ADR-106-cannot-tell-holds.md))".
  - **ADR-073, refined in place:**
    - **Point 6, the exit 1 row:**
      - its words "a build of a Task whose earlier state still names a process that lives, or whose state file cannot be read" read "a build of a Task whose earlier state still names a process that lives, or one that the backbone cannot tell has ended and the state does not record as ended, or whose state file cannot be read; on the agent's call, a build whose command's process space the backbone cannot read whole";
      - its words "an `--answer` on the agent's call that finds no slot free" read "an `--answer` on the agent's call that finds no slot free, or whose command's process space the backbone cannot read whole";
      - its words "and a `--hand-back` that hears that the run's caller lives" read "and a `--hand-back` that hears that the run's caller lives, or, without a person's word (`--force`), that the backbone cannot tell whether it does";
      - its words "At a `--wait` that names no Task: no build that runs when it starts" read "At a `--wait` that names no Task: no build that runs when it starts, a held build being none. At a `--wait` that names a Task: a build held because the backbone cannot tell whether its run's caller has ended";
      - its pointer reads "(refinement per [ADR-100](ADR-100-runs-in-seat-clone.md) and [ADR-106](ADR-106-cannot-tell-holds.md))".
    - **Point 8, the bullet "The claim while a build waits on its hand-back":** after its sentence "A release of the seat still frees it.", it gains:

      > Where `--hand-back` cannot tell whether the run's caller has ended, it makes the hand-back on the word of a person who has confirmed that the caller ended, given as `--force` and posted on the Task before it moves anything ([ADR-100](ADR-100-runs-in-seat-clone.md) point 2, "A caller it cannot tell of") (refinement per [ADR-106](ADR-106-cannot-tell-holds.md)).

  - **An edit that changes no decision:** none.
- **The build.**
  - **project-kit#3462** builds the register's part: the count and its reports (point 2), the refusal at entry (point 2), the declaration's list of platforms and the check once in each session (point 5), and the probe's new item, run on each platform the adapter supports before the declaration names it. Its body cites this record where the register rests on it, once a person accepts it.
  - **The build command's slices,** under [project-kit#2287](https://github.com/aleskalfas/project-kit/issues/2287), build points 3 and 4 with the build command, the backbone's record of each working run and the call that starts no agent, as #3462's first settled item has them: the held build and its wait, `--hand-back`'s `--force`, and the ends a final state records, with the runner's report of each end it waited on.
  - **The agent's procedures,** which #3462 brings to the work loop, have the agent stop waiting on a held build and tell the person of each hold once, since only a person takes its way out.
- **No new harness requirement.** The probe's new item measures the harness's sandbox, and the list of platforms is the adapter's answer, as its list for the id alone is.
- **Acceptance.** This record refines ADR-066, ADR-073 and ADR-100 in place, so accepting it needs the person's sign-off, which covers those refinements.
- **No changeset and no migration.** Nothing it changes is built yet, and each build declares its own changes (PRJ-002).
