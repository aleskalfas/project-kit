---
id: ADR-107
title: A detached build outlives the seat's shell call only from a shell outside the sandbox
status: proposed
date: 2026-11-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** the build command starts each build in a process of its own and returns at once, since a build outlasts the seat's shell call that started it ([ADR-073](ADR-073-builder-runs.md) point 5). ADR-073's probe found that this holds only from a shell outside the sandbox ([project-kit#2289](https://github.com/aleskalfas/project-kit/issues/2289)). On Linux, a process started from inside the sandbox of the seat's shell ends with the call. No probe has started one from inside the sandbox on another platform.

This record states that finding in ADR-073: in point 5, which says the process outlives the call, and in point 11, whose probe confirms it. It decides nothing of what a build does where the finding bites, and ADR-073 point 10 states that as open:
- On Linux the methodology's command runs inside the sandbox, so no build a seat's agent starts there runs to its end: its process ends with the call.
- A working run on macOS is not probed, and the working form refuses it there.
- So no seat's agent's build runs to its end on any platform. On Linux, a build a person starts at their own terminal runs outside the sandbox, and outlives the call.

How a seat's agent starts a build whose process outlives the call, or how the build command refuses one where it cannot, is a Task of its own ([project-kit#3550](https://github.com/aleskalfas/project-kit/issues/3550)), which decides it with its own tests. This record adds no refusal.

## Context

- **What ADR-073 rests on.** The build command starts a process of its own that asks the backbone for the run, and returns at once with the state `running`, since a build outlasts the seat's shell call (ADR-073 point 5, "Detached"). Its probe confirms, before the working form is built, that "a detached run outlives the shell call that started it, and the limits still end it", and "a fact the probe disproves refines or supersedes this record" (ADR-073 point 11).
- **What the probe found.** The probe of ADR-073 point 11 ran Claude Code 2.1.303 by hand on Linux, with bubblewrap ([project-kit#2289](https://github.com/aleskalfas/project-kit/issues/2289); the Claude Code adapter's README, "The probe of a working run"):
  - A detached run started from a shell outside the sandbox outlived the call and the session that started it, and the idle limit ended it.
  - One started from a sandboxed shell died with the shell call. Each sandboxed command there runs in a process namespace of its own, and a daemon such a command started died with it.
  - No probe has run a working run on macOS, so the working form refuses one there (the same README section).
- **What becomes of a build whose process ends.** The first command that reads the state, finding the process gone while the state is not final, recovers the build. Such a build is lost: not borne out (exit 5), its clone kept (ADR-073 point 5, "Recovery").
- **Where the build command runs.** A seat calls its commands through its harness's shell (ADR-073's Rationale, "Why detached, with a state file"). On Linux the methodology's command runs inside the sandbox (ADR-014 point 2 and its Implications). There an agent's build is also refused, since the run command cannot write the run's folders, until [project-kit#3427](https://github.com/aleskalfas/project-kit/issues/3427) decides them ([ADR-100](ADR-100-runs-in-seat-clone.md) point 10).
- **What the build command does before it starts the build's process.** It takes the build's lock, writes the build's first state, which on the agent's call is its entry in the clone's register, and posts the build's start event (ADR-100 point 2). `--answer`'s resume does the same, with a resume event.
- **Where the working form is.** Not built: its walking skeleton ([project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)) builds it.

## Decision

**ADR-073 states that a detached build outlives the seat's shell call only where it starts from a shell outside the sandbox, as the probe found, and that on Linux one started from inside the sandbox ends with the call. Its probe confirms the narrower fact. What that leaves for a seat's agent's build stays open in ADR-073 point 10, until [project-kit#3550](https://github.com/aleskalfas/project-kit/issues/3550)'s record decides how a seat's agent starts a build whose process outlives the call, or how the build command refuses one where it cannot. This record adds no refusal.**

### 1. A detached build outlives the call only from a shell outside the sandbox

- **Outside the sandbox,** the build's process outlives the seat's shell call, as the probe confirmed on Linux (Context).
- **Inside it, on Linux,** the process ends with the call, since it runs in the process namespace the sandbox gives that call, which ends with it.
- **Inside it, on another platform,** no probe has said.

ADR-073 point 5's "Detached" states these, and point 11's probe confirms the first, on each platform the adapter supports (Implications).

### 2. What it leaves stays open, and this record adds no refusal

- **A seat's agent's build on Linux.** The methodology's command runs inside the sandbox there (Context), so no build a seat's agent starts there runs to its end, whatever project-kit#3427 decides for the run's folders: its process ends with the call. Where its state is not final then, the next command that reads it recovers the build as lost: not borne out (exit 5), its clone kept (ADR-073 point 5, "Recovery"). That reads a failure of where the build started as the build's own.
- **On macOS** a working run is not probed, and the working form refuses it (Context).
- **So no seat's agent's build runs to its end on any platform.** On Linux, a build a person starts at their own terminal runs outside the sandbox, and outlives the call.
- **No refusal here.** A build command that runs inside the sandbox starts the build as ADR-073 point 5 has it. Whether it refuses such a build, how it tells that it runs inside the sandbox, and how a seat's agent starts a build whose process outlives the call instead, are project-kit#3550's, which decides them with its own tests (Rationale).
- **ADR-073 point 10** states this as an open item, pointing to project-kit#3550 (Implications).

## Rationale

**Why state the finding in ADR-073.** ADR-073 point 11 has a fact the probe disproves refine the record. Point 5's "Detached" and point 11's bullet on a detached run say the process outlives the call, wherever it starts. The probe found that it does so only from outside the sandbox. Left as they stand, they would have the working form built on a fact the probe disproved.

**Why no refusal here.** A refusal that does what it is for rests on choices that later work builds on, and that no probe has confirmed:
- **How the build command tells** that it runs inside the sandbox, which part declares the fact it tells by, and what it does where it cannot tell. A command cannot reliably tell from its settings whether it runs sandboxed ([ADR-103](ADR-103-process-liveness-reading.md)'s Rationale), nor from the session it runs in, since a call a person lets leave the sandbox runs in the same session.
- **Where it refuses.** A refusal after the command takes the build's lock, writes its first state or posts its start event leaves something behind (Context), a start event that is owed an ending among it (ADR-073 point 9). It covers `--answer`'s resume as well as the first start.
- **The command's own logic.** Whether the build command tells is a fact of the command, which its tests hold, not a fact of the harness that a probe confirms before the command exists.

Each is a choice that starts with a record of its own ([COR-065](../../../.pkit/decisions/core/COR-065-records-and-projection.md) point 3). project-kit#3550 decides them with their tests, and weighs beside them the means by which a seat's agent could start its build outside the sandbox instead.

### Alternatives considered

- **Leave ADR-073 as it stands until project-kit#3550's record lands.** Rejected: its point 5 and point 11 would state as fact what the probe disproved (Rationale).
- **Refuse here a build whose command runs inside the seat's sandbox.** Left to project-kit#3550 (Rationale, "Why no refusal here").
- **Decide here how a seat's agent starts its build outside the sandbox,** such as by a call that leaves the sandbox, a broker a person starts outside it, or an exclusion of the build command from it. Left to project-kit#3550, which weighs them with its own tests.
- **Hold every seat's agent's build until project-kit#3550's record is built.** Not taken: a build lost to the call runs nothing outside its sandbox, and brings nothing back. The next command recovers it as not borne out (exit 5), its clone kept (ADR-073 point 5, "Recovery"). What it costs is a build that fails without saying why, which ADR-073 point 10 states.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5), each ending "(refinement per [ADR-107](ADR-107-build-outside-seat-sandbox.md))":
  - **ADR-073 point 5's "Detached"** gains, after "returns at once with the state `running`.": "Started from a shell outside the sandbox, that process outlives the call (point 11). Started from inside the sandbox on Linux, it ends with the call, since it runs in the process namespace the sandbox gives that call, which ends with it ([project-kit#2289](https://github.com/aleskalfas/project-kit/issues/2289)). On another platform, no probe has started it from inside the sandbox. What that leaves is point 10's."
  - **ADR-073 point 10** gains, after its bullet on a process the run leaves behind: "**A build started from inside the seat's sandbox.** On Linux the methodology's command runs inside the sandbox (ADR-014 point 2 and its Implications), so no build a seat's agent starts there runs to its end, whatever [project-kit#3427](https://github.com/aleskalfas/project-kit/issues/3427) decides for the run's folders (ADR-100 point 10): its process ends with the call (point 5). Where its state is not final then, the next command that reads it recovers the build as lost, not borne out (exit 5), its clone kept (point 5, "Recovery"), which reads a failure of where it started as the build's. A working run on macOS is not probed, and the working form refuses it there (the Claude Code adapter's README, "The probe of a working run"). So no seat's agent's build runs to its end on any platform. On Linux, a build a person starts at their own terminal runs outside the sandbox, and outlives the call. A record decides how a seat's agent starts a build whose process outlives the call, or how the build command refuses one where it cannot ([project-kit#3550](https://github.com/aleskalfas/project-kit/issues/3550))."
  - **ADR-073 point 11's** bullet on a detached run reads: "A detached run started from a shell outside the sandbox outlives the shell call that started it, and the limits still end it."
- **Acceptance.** A person accepts this record in this change, and the change lands only once it is accepted. The edits above follow the acceptance, and whoever authorises the merge reads them beside the list of what the change makes accepted (COR-066 point 5).
- **The Claude Code adapter's README,** "The probe of a working run", in this change once this record is accepted: its row on a detached run names the shell outside the sandbox it was started from, as ADR-073 point 11's fact reads, and its line on a sandboxed shell points to what ADR-073 point 10 leaves open there, and to project-kit#3550.
- **project-kit#3550** decides, with its own tests, how a seat's agent starts a build whose process outlives the call, or how the build command refuses one where it cannot. Its record points ADR-073 point 10's open item to itself.
- **The working form's walking skeleton** ([project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)) builds the build command as ADR-073 point 5 has it. Its build of a probe Task outlives the call where a person starts it at their own terminal, outside the sandbox (point 1).
- **No migration.** Nothing an installed project holds changes.
- **Stands on:** ADR-073, ADR-014, ADR-100 and ADR-103; COR-065 and COR-066.
