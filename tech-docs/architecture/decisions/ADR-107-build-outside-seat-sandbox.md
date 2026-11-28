---
id: ADR-107
title: A build starts only where its process outlives the seat's shell call
status: proposed
date: 2026-11-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** the build command starts each build in a process of its own and returns at once, since a build outlasts the seat's shell call that started it ([ADR-073](ADR-073-builder-runs.md) point 5). ADR-073's probe found that this holds only from a shell outside the sandbox ([project-kit#2289](https://github.com/aleskalfas/project-kit/issues/2289)). On Linux, a process started from inside the sandbox of the seat's shell ends with the call. No probe has started one from inside the sandbox on another platform.

So under this record, the build command refuses to start a build where it runs inside the sandbox of the seat's shell, and says why (exit 7). It refuses on every platform where no probe has confirmed that such a process outlives the call: on Linux, where the probe found it does not, and on each platform not probed. ADR-073's probe gains the facts the refusal rests on.

**What it leaves.** On Linux the methodology's command runs inside the sandbox, so every build a seat's agent starts there is refused. A working run on macOS is not probed, and the working form refuses it there. So no seat's agent starts a build on any platform, and each seat's loop ends at its first build, with the reason ([project-management:DEC-063-task-builder] point 1). On Linux, only a build a person starts at their own terminal runs. The probe's finding is what costs this: without the refusal, each such build would start and be lost. ADR-073 point 10 states it as open.

## Context

- **What ADR-073 rests on.** The build command starts a process of its own that asks the backbone for the run, and returns at once with the state `running`, since a build outlasts the seat's shell call (ADR-073 point 5, "Detached"). Its probe confirms, before the working form is built, that "a detached run outlives the shell call that started it, and the limits still end it", and "a fact the probe disproves refines or supersedes this record" (ADR-073 point 11).
- **What the probe found.** The probe of ADR-073 point 11 ran Claude Code 2.1.303 by hand on Linux, with bubblewrap ([project-kit#2289](https://github.com/aleskalfas/project-kit/issues/2289); the Claude Code adapter's README, "The probe of a working run"):
  - A detached run started from a shell outside the sandbox outlived the call and the session that started it, and the idle limit ended it.
  - One started from a sandboxed shell died with the shell call. Each sandboxed command there runs in a process namespace of its own, and a daemon such a command started died with it.
  - No probe has run a working run on macOS, so the working form refuses one there (the same README section).
- **What becomes of a build whose process ends.** The first command that reads the state, finding the process gone while the state is not final, recovers the build. Such a build is lost: not borne out (exit 5), its clone kept (ADR-073 point 5, "Recovery").
- **Where the build command runs.** A seat calls its commands through its harness's shell (ADR-073's Rationale, "Why detached, with a state file"). On Linux the methodology's command runs inside the sandbox (ADR-014 point 2 and its Implications). There an agent's build is also refused, since the run command cannot write the run's folders, until [project-kit#3427](https://github.com/aleskalfas/project-kit/issues/3427) decides them ([ADR-100](ADR-100-runs-in-seat-clone.md) point 10).
- **Where the working form is.** Not built: its walking skeleton ([project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)) builds it.

## Decision

**The build command starts no build from inside the sandbox of the seat's shell on a platform where no probe has confirmed that a process started from there outlives the call. It refuses before it starts the build's process, and says why (exit 7). ADR-073's probe confirms, on each platform, whether such a process outlives the call, and that the build command tells when it runs inside that sandbox.**

### 1. A detached build outlives the call only from a shell outside the sandbox

- **Outside the sandbox,** the build's process outlives the seat's shell call, as the probe confirmed on Linux (Context).
- **Inside it, on Linux,** the process ends with the call, since it runs in the process namespace the sandbox gives that call, which ends with it.
- **Inside it, on another platform,** no probe has said.

### 2. The build command refuses a build it would start from inside the seat's sandbox

- **The refusal.** Where the build command runs inside the sandbox of the seat's shell, it refuses before it starts the build's process, and says why (exit 7, ADR-073 point 6). So no build starts whose process would end with the call, to be recovered as lost.
- **Where.** On every platform where no probe has confirmed that a process started from inside the sandbox outlives the call: on Linux, where the probe found it does not, and on each platform not probed. A probe that confirms it on a platform lifts the refusal there, with no new record.
- **The test is where the command runs,** whoever starts it. A build a person starts at their own terminal runs outside the sandbox, and is not refused.
- **The seat's loop** ends with the reason, as where no builder can start (DEC-063 point 1).

### 3. The probe confirms where a detached build outlives the call

ADR-073's probe (point 11) confirms, on each platform the adapter supports:

- that a detached run started from a shell outside the sandbox outlives the shell call that started it, and that the limits still end it;
- whether one started from inside the sandbox outlives the call too;
- that the build command tells when it runs inside the sandbox of the seat's shell, so the refusal fires where it should and nowhere else.

### 4. What it leaves: no agent's build, on any platform

- **On Linux** the methodology's command runs inside the sandbox (Context), so point 2 refuses every build a seat's agent starts there. It holds whatever project-kit#3427 decides for the run's folders.
- **On macOS** a working run is not probed, and the working form refuses it (Context).
- **So no seat's agent starts a build on any platform.** Each seat's loop ends at its first build, with the reason, and a person may direct one Task built in the seat's session (DEC-063 point 1). On Linux, only a build a person starts at their own terminal runs.
- **What would widen it,** neither decided here: on a platform, a probe that confirms a working run there and, where the methodology's command runs inside the seat's sandbox, that a process started from there outlives the call; or a record that decides how a seat starts its build outside its sandbox.

## Rationale

**Why refuse, not start the build and let it be lost.** A build whose process ends with the call never runs to an ending of its own. The next command recovers it as lost, not borne out (exit 5), which reads a failure of where it started as the build's. Its clone, where it made one, is kept until a person removes it (ADR-073 point 5, "Recovery"), and the next seat that takes the Task loses it the same way. A refusal before the process starts says the real cause, at the start, and leaves nothing behind.

**Why the cost lies with the finding, not the refusal.** On Linux, a build a seat's agent starts from inside the sandbox ends with the call, refused or not. So the refusal takes from a seat's agent no build that could have run. What it changes is how the loss shows: as a refusal that names its cause, not as a lost build. The narrowing of DEC-063 point 1, that no seat's agent builds on any platform, follows from the probe's finding and from macOS being unprobed. Point 4 states it, so the records do not promise a builder that cannot run.

**Why on every platform not confirmed, not on Linux alone.** The evidence that a process ends with the call is Linux's alone, and no probe has shown that it outlives the call elsewhere. ADR-073 rests a working run only on facts its probe confirmed (point 11). A platform whose sandbox ends such a process too would otherwise lose builds before anyone saw why.

**Why the test is where the command runs.** Whether the process outlives the call turns on the shell it starts from, not on who started it. A person's terminal starts it outside the sandbox, where the probe found it outlives the call.

### Alternatives considered

- **Start the build from inside the sandbox all the same, and recover it as lost once its process ends.** Rejected: a lost build is not borne out (exit 5), which reads a failure of where it started as the build's, and the next seat that takes the Task loses it the same way (Rationale).
- **Refuse on Linux only, where the probe found it.** Rejected: no probe has shown that the process outlives the call on another platform (Rationale).
- **The seat's call leaves the sandbox to start the build.** Rejected: the hook asks before such a call in every mode ([ADR-095](ADR-095-hook-out-of-reach.md) point 4), so each build would wait on a person's answer, which a seat nobody watches never gets, and where the harness seals that escape (ADR-028) the call runs inside the sandbox in any case.
- **Exclude the build command from the seat's sandbox,** so it starts its process outside. Not taken here: an exclusion widens the sandbox, under ADR-008's discipline, and no record weighs it for the build command. A record that decides it widens point 4.
- **A synchronous build within the seat's call.** Rejected, as ADR-073 rejects it: the seat's shell call ends first.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5), each ending "(refinement per [ADR-107](ADR-107-build-outside-seat-sandbox.md))":
  - **ADR-073 point 5's "Detached"** gains, after "returns at once with the state `running`.": "Started from a shell outside the sandbox, that process outlives the call (point 11). Started from inside the sandbox on Linux, it ends with the call, since it runs in the process namespace the sandbox gives that call, which ends with it ([project-kit#2289](https://github.com/aleskalfas/project-kit/issues/2289)). On another platform, no probe has started it from inside the sandbox."
  - **ADR-073 point 5** gains, after "Detached", a bullet: "**Not started from inside the sandbox.** Where the build command runs inside the sandbox of the seat's shell, it refuses before it starts that process, and says why (exit 7), on every platform where no probe has confirmed that the process outlives the call (point 11): on Linux, where the probe found it does not, and on each platform not probed. So no build starts whose process would end with the call, to be recovered as lost (Recovery, below), and the seat's loop ends with the reason (DEC-063 point 1). A build a person starts at their own terminal runs outside the sandbox, and is not refused. What this leaves is point 10's."
  - **ADR-073 point 6,** the row for exit 7, gains, after "a required exclusion,": " a build command inside the sandbox of the seat's shell (point 5),".
  - **ADR-073 point 10** gains, after its bullet on a process the run leaves behind: "**No agent's build, on any platform.** On Linux the methodology's command runs inside the sandbox (ADR-014 point 2 and its Implications), so point 5 refuses there every build a seat's agent starts, whatever [project-kit#3427](https://github.com/aleskalfas/project-kit/issues/3427) decides for the run's folders (ADR-100 point 10). A working run on macOS is not probed, and the working form refuses it there (the Claude Code adapter's README, "The probe of a working run"). So no seat's agent starts a build on any platform: each seat's loop ends at its first build, with the reason, and a person may direct one Task built in the seat's session (DEC-063 point 1). On Linux, only a build a person starts at their own terminal runs. It stays so until, on a platform, a probe confirms a working run there and, where the methodology's command runs inside the seat's sandbox, that a process started from there outlives the call, or until a record decides how a seat starts its build outside its sandbox."
  - **ADR-073 point 11's** bullet on a detached run reads: "A detached run started from a shell outside the sandbox outlives the shell call that started it, and the limits still end it. On each platform, whether one started from inside the sandbox outlives the call too: where no probe confirms it, point 5 refuses such a build." It gains, after that bullet: "The build command tells, on each platform, when it runs inside the sandbox of the seat's shell."
- **Acceptance.** A person accepts this record in this change, and the change lands only once it is accepted. The edits above follow the acceptance, and whoever authorises the merge reads them beside the list of what the change makes accepted (COR-066 point 5).
- **The Claude Code adapter's README,** "The probe of a working run", in this change once this record is accepted: its row on a detached run names the shell outside the sandbox it was started from, as ADR-073 point 11's fact reads, and its line on a sandboxed shell says that the build command refuses a build there (ADR-073 point 5).
- **The build command** ([project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)) refuses as point 2 says. Its tests hold the refusal where it runs inside the sandbox of the seat's shell, and no refusal where it runs outside. #2290's own build of a probe Task runs from a person's terminal on Linux.
- **No migration.** Nothing an installed project holds changes.
- **Stands on:** ADR-073, ADR-014, ADR-095 and ADR-100; DEC-063 of project-management; COR-066.
