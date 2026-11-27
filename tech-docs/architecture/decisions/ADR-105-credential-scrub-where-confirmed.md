---
id: ADR-105
title: A confined or working run sets the harness's credential scrub only where the probe confirms it leaves the mode and the sandbox as passed
status: proposed
date: 2026-11-27
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** a harness may have a *credential scrub*, a switch that keeps its *sign-in variables*, the variables of the environment it signs in to its model through, out of every command it starts (`CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` in Claude Code). [ADR-066](ADR-066-unattended-agent-runner.md) point 4 has the runner turn it on for a confined run, and a working run keeps that environment ([ADR-073](ADR-073-builder-runs.md) point 4).

A probe found that in Claude Code the switch also changes the run itself:
- It forces the run's permission mode to `default`, whatever mode the command line passes, on Linux and on macOS.
- On Linux, it replaces the sandbox's write rules with an isolation of its own, which leaves most of the machine writable and writes files into the run's clone.

Both forms rest on the mode that refuses what no rule allows, and on the sandbox. So under this record, the runner sets the scrub for a confined or a working run only on a harness release where the probe confirms that it leaves the mode and the sandbox as the runner passes them. No Claude Code release probed so far does, so there the runner leaves it off.

The scrub hides only the sign-in variables. Where the harness signs in some other way, such as through the system's keychain, it had nothing to hide. Where it signs in through a variable, such as an API key or a CI token, and the scrub is off, that variable reaches every command the run starts. The run goes ahead, and the records state what that leaves open.

## Context

- **What the records rest on.**
  - A run's environment holds only what the harness and the run's commands need, and no variable that changes the harness's permissions, its sandbox or the folder it reads its configuration from. The harness's own scrub keeps its sign-in variables from every process it starts (ADR-066 point 4). ADR-066's Context says the confined form needs both the scrub and the mode that refuses what no rule allows.
  - A working run keeps that environment (ADR-073 point 4). It always passes the mode that refuses what no rule allows (point 2), its sandbox writes only the clone (point 3), and the check after the run refuses a changed git configuration and an ignored file outside the run's folder (point 1).
  - The start report of either form ends a run whose mode is not the one passed (ADR-066 point 9).
  - A confined run is refused on a harness release outside the range the adapter's author tested the confined form on, and only that author widens the range, after the probe passes on the release (ADR-066 point 2, [COR-047](../../../.pkit/decisions/core/COR-047-harness-requirement-declaration.md) point 2). The probe confirms its facts on a release before a confined run starts on it (ADR-066 point 12), and a working run's on the tested range before the working form is built (ADR-073 point 11).
- **What the probe found.** The probe of ADR-073 point 11 ran Claude Code 2.1.303 on Linux, with bubblewrap ([project-kit#2289](https://github.com/aleskalfas/project-kit/issues/2289)), and the maintainer ran the scrub on macOS:
  - With the scrub set, the harness forced the mode to `default`, whatever `--permission-mode` passed, on both platforms. The probe of the confined form had found the same on 2.1.310 ([project-kit#2225](https://github.com/aleskalfas/project-kit/issues/2225)).
  - On Linux, the scrub also replaced the sandbox's write rules with an isolation of its own, which left most of the machine writable. A program the builder ran wrote outside the clone, into a decoy repository's hooks folder among them. The harness wrote empty stub files into the clone, and added them to the clone's `.git/info/exclude`.
  - Without the scrub, the mode was the one passed, and writes went to the clone only. The sign-in variable then reached every command the builder ran.
- **So the records cannot all hold on those releases.** With the scrub set, a run's start report ends it for its mode, a working run's sandbox does not hold its writes, and the check after a working run finds a breach in its clone. Without it, the scrub's part of ADR-066 point 4 does not hold.
- **What the scrub hides.** Only the sign-in variables, which the adapter names. A sign-in the harness keeps elsewhere, such as in the system's keychain, gives it nothing to hide.
- **The record this takes.** [project-management:DEC-069-when-fixers-start]'s Implications say that settling these findings by anything but the harness's scrub overturns part of ADR-066 point 4, and takes a new architecture record. This is that record.

## Decision

**The runner sets the harness's credential scrub for a confined or a working run only on a release where the probe confirms that it leaves the run's mode and its sandbox as the runner passes them. On any other release it leaves the scrub off, and where the harness then signs in through a variable, the run goes ahead, and that variable reaches every command the run starts, which the records state as open.**

### 1. The runner sets the scrub only where the probe confirms it changes nothing else

- **ADR-066 point 4's two rules.** Point 4 keeps from a run's environment every variable that changes the harness's permissions or its sandbox, and has the harness's scrub keep the sign-in variables from every process the run starts. Where the scrub changes neither the mode nor the sandbox, both rules hold, and the runner sets it. Where it changes either, the two cannot both hold, and the rule on the mode and the sandbox wins: the runner leaves the scrub off (Rationale).
- **A fact of the probe, on each release.** The probe of a confined run (ADR-066 point 12) and of a working run (ADR-073 point 11) confirms, on each release and each platform, whether the scrub, set, leaves the mode and the sandbox as the runner passes them. The adapter declares the releases, inside its tested range, on which it does, and the runner sets the scrub only on those. Only the adapter's author widens that list, after the probe passes, as the tested range is widened (ADR-066 point 2).
- **On Claude Code's releases probed so far,** 2.1.303 and 2.1.310, the scrub forces the mode, and on Linux replaces the sandbox's writes (Context). So the Claude Code adapter declares no release, and its runner leaves the scrub off. A later release whose scrub leaves both as passed, or another harness whose scrub does, has it set once its probe confirms so, with no new record.
- **A scrub the runner does not set.** The runner leaves the scrub's variable out of the environment it starts the harness from (ADR-066 point 4). A harness may still turn the scrub on by other means, such as a default of a later release, or the `env` key of an organisation's managed settings, which reach every run (ADR-066 point 11).
  - A later release lies outside the tested range until the probe passes on it (ADR-066 point 2), and the probe then finds the scrub's default.
  - On the releases the probe ran, the scrub forced the mode wherever the probe set it (Context). So where managed settings turn it on there, the start report, which ends a run whose mode is not the one passed (ADR-066 point 9), ends the run before it does anything.
  - What is left: on a release whose scrub changes the sandbox and leaves the mode, a scrub that managed settings turn on is not caught at start. Managed settings may set a run's rules aside in any case, and the organisation closes this (ADR-066 point 11).
- **Not decided here:** an unconfined run's environment. It takes the environment of the command that starts it, as it takes the person's settings (ADR-066 point 10), and this record changes nothing of it.

### 2. Where the scrub is off, a sign-in variable reaches every command a run starts, and the records state it

- **Passed, and inherited.** Where the harness signs in through a variable, the runner passes it, since the harness needs it to sign in (ADR-066 point 4). With no scrub, every command the run starts inherits it, and so does every program those commands run.
- **Not refused.** The run goes ahead (Rationale).
- **What holds, and what is left** ([COR-028](../../../.pkit/decisions/core/COR-028-permission-model-realization.md) point 3):
  - **Where the environment sets no sign-in variable,** as where the harness signs in through the system's keychain, the environment gives no command of the run a credential. Which sign-in the harness uses is the person's choice, or the platform's.
  - **In a confined run,** the shell reaches no host (ADR-066 point 6). The run's files are untrusted data, which whoever decides a proposal reads word for word before accepting it ([project-management:DEC-056-drift-fixers] points 5 and 6). What is left: the harness's own connection to its model carries what the run reads (ADR-066 point 11), and a proposal can carry the variable's value to whoever reads it.
  - **In a working run,** the network reaches only the hosts the project lets a build reach, and never where the credentials of the project's remote or its work tracker reach (ADR-073 point 3). What is left: a program the builder runs can read the variable and send it to a listed host, and where the list names a host the variable signs in to, act there as its account. It can also write the variable into the clone. The clone's check does not read what a commit holds (ADR-073 point 1), so a commit that carries it comes back as the Task's branch, which the seat pushes (ADR-073 point 8).
  - **A sign-in kept in a file** is readable to a command of the run wherever the run's sandbox reads that file, as any file is. A working run's sandbox reads most of the machine (ADR-073 point 10, "Reads"). This record changes nothing of that.

## Rationale

**Why the mode and the sandbox win over the scrub.** Each form rests on the mode that refuses what no rule allows. A run nobody watches cannot answer a prompt, and the start report ends a run in any other mode (ADR-066 point 9), so a run whose scrub forces the mode would never run. On Linux, the scrub's isolation also lets a program the builder runs write outside its clone, which is what the sandbox was chosen to stop (ADR-073's Rationale, "Why the sandbox, not the clone alone"). Without the scrub, the sign-in variable is what is left, and point 2 states it.

**Why set it where the probe confirms, not never.** COR-028 point 3 has a realizer keep a rule's intent, give the closest enforcement the harness allows, and report what is left. The scrub serves ADR-066 point 4's intent, that no command of a run holds the harness's sign-in. Leaving it off for good would drop that intent on every harness and release, one whose scrub changes nothing else among them, and no fact of the probe would notice when a release's scrub became safe to set. A list of the releases the probe confirmed follows the tested range's own pattern (ADR-066 point 2): the runner relies on a release only for what the probe showed of it.

**Why a sign-in variable is stated, not refused.**
- **A refusal would stop whole platforms.** A platform that signs in only through a variable, such as a continuous-integration runner or a host behind a model gateway, could run no confined and no working run on a release whose scrub the runner leaves off. The one platform the working run has been probed on signs in that way (#2289).
- **The records already state credentials of this kind.** A credential a platform gives every process is stated as open in a working run, where a program the builder runs can use it or send it to a listed host (ADR-073 point 10, [project-management:DEC-063-task-builder] point 4). The records refuse a build only where such a credential reaches the seat's own work, the project's remote and its work tracker (ADR-073 point 3). A harness's sign-in reaches neither.
- **A refusal moves the exposure without closing it** where the sign-in it pushes a platform to lies in a file the sandbox reads (point 2).

### Alternatives considered

- **Set the scrub, and accept the mode and the sandbox it gives.** Rejected: the start report ends every such run, and on Linux a program the run starts could write outside its clone.
- **Never set the scrub.** Rejected: it drops ADR-066 point 4's intent on every harness and release, one whose scrub changes nothing else among them, and only a record that supersedes this one would set it again (Rationale).
- **Refuse a run whose harness signs in through a variable,** before the harness starts, with the reason (exit 7 for a build). Not taken, for the reasons above. It keeps the scrub's part of ADR-066 point 4 whole, at the cost of every platform that signs in only that way.
- **Refuse only a working run,** since it reaches the network and its commits are pushed, and state it open for a confined run. Not taken: the working run is the form those platforms need.
- **The runner drops the sign-in variables,** so the harness signs in only through a store of its own. Rejected: on a platform that signs in through a variable, the harness then fails to sign in, a refusal with no reason given before the run.
- **Hide the variable from the run's commands by some means of the harness's other than the scrub.** Not taken: none is known to hold beside the mode and the sandbox. A probe that shows one would bring a record that takes it up.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5):
  - **Overturned in part.** ADR-066 gains this line at the top of its body, after ADR-102's line, and its words stay as they stood under it:

    > **Partially superseded by [ADR-105](ADR-105-credential-scrub-where-confirmed.md).** The runner sets the harness's credential scrub for a confined run only on a release where the probe confirms that it leaves the run's mode and its sandbox as passed, and a sign-in variable that reaches a run's commands where the scrub is off is stated as open. Overturned: point 4's "The harness's own scrub keeps credential variables from every process it starts.", and the Context's "The confined form needs both the scrub, which keeps credentials from the run's shell (point 4), and `dontAsk`, which refuses what no rule allows." Refined in place: points 11 and 12. The rest stands.

  - **Refined in place,** each edit ending "(refinement per [ADR-105](ADR-105-credential-scrub-where-confirmed.md))":
    - **ADR-066 point 11** gains, after its bullet on network egress: "**A sign-in variable.** Where the runner leaves the harness's credential scrub off and the harness signs in through a variable, it reaches every command a run starts. What holds and what is left is ADR-105 point 2's."
    - **ADR-066 point 12:** its bullet on the marker reads "The marker reaches the run's shell, and, on a release where the runner sets the harness's credential scrub, the credential variables do not." It gains, after that bullet: "Whether the harness's credential scrub, set, leaves the run's mode and its sandbox as the runner passes them. The runner sets it only on a release where it does (ADR-105 point 1)."
    - **ADR-073 point 4,** the row for ADR-066 point 4, gains after "The tools are the builder's definition's, which point 3's check holds to the methodology's shape": ". The environment sets the credential scrub only where ADR-105 point 1 lets it".
    - **ADR-073 point 10** gains, after its bullet on network egress: "**A sign-in variable.** Where the runner leaves the harness's credential scrub off and the harness signs in through a variable, a program the builder runs can read it, send it to a listed host, or write it into a commit that comes back as the Task's branch. What holds and what is left is ADR-105 point 2's."
    - **ADR-073 point 11** gains, after its bullet on the harness's memory: "Whether the harness's credential scrub, set, leaves the run's mode and its sandbox as the runner passes them. The runner sets it only on a release where it does (ADR-105 point 1)."
- **Acceptance.** A person accepts this record in this change, and the change lands only once it is accepted.
- **The Claude Code adapter,** in this change once this record is accepted:
  - its runner sets the scrub only on a release its declaration lists, and the list is empty, so it leaves the scrub out of a confined run's environment. Its tests hold the scrub out where the environment the runner starts from sets it, and set it on a release the list names;
  - its probe of a confined run checks whether the scrub, set, leaves the mode and the sandbox as passed;
  - its README says which runs set the scrub, in the run's environment and in what rests on the documentation, and states what point 2 leaves open, in "What stays open" and "The probe of a working run";
  - its support declaration's costs for an unattended confined run and an unattended working run say the same.

  The runner's change declares a changeset for the adapter (PRJ-002), though no confined run starts on a released harness until the probe widens the runner's tested range.
- **The working form** ([project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)) sets a working run's scrub only where point 1 lets it.
- **No migration.** Nothing an installed project holds changes.
- **Stands on:** ADR-066 and ADR-073; DEC-056, DEC-063 and DEC-069 of project-management; COR-028, COR-047 and COR-066.
