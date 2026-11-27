---
id: ADR-105
title: A confined or working run sets the harness's credential scrub, or its sandbox's credential setting, only where the probe confirms it changes nothing else the run rests on
status: proposed
date: 2026-11-27
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** a harness may have a *credential scrub*, a switch that keeps credentials out of every command it starts (`CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` in Claude Code). Among them are its *sign-in variables*, the variables of the environment it signs in to its model through. [ADR-066](ADR-066-unattended-agent-runner.md) point 4 has the runner turn the scrub on for a confined run, and a working run keeps that environment ([ADR-073](ADR-073-builder-runs.md) point 4).

A probe found that in Claude Code the switch also changes the run itself:
- It forces the run's permission mode to `default`, whatever mode the command line passes, on Linux and on macOS.
- On Linux, it replaces the sandbox's write rules with an isolation of its own, which leaves most of the machine writable and writes files into the run's clone.

Its documentation names more that it changes, such as which commands run in the sandbox and, on Linux, the process namespace they run in.

Both forms rest on the mode that refuses what no rule allows, and on the sandbox. So under this record, the runner sets the scrub for a confined or a working run only on a harness release where the probe confirms that it changes nothing else the run rests on. No Claude Code release probed so far passes, so there the runner leaves it off.

Where it leaves the scrub off, the runner hides the sign-in variables from the run's sandboxed commands by the sandbox's own *credential setting* (`sandbox.credentials` in Claude Code), again only on a release where the probe confirms it. No probe has run that setting yet.

Where the runner sets neither and the harness signs in through a variable, such as an API key or a CI token, that variable reaches every command the run starts. A command can then publish it, in a commit the seat pushes or in what the build command posts on the Task. The run goes ahead, and the records state what that leaves open. Where the harness signs in some other way, such as through the system's keychain, the environment holds no sign-in to hide.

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
- **What the harness documents,** in Claude Code's documentation on 27 November 2026, which no probe has confirmed:
  - **The scrub,** since 2.1.251, a release older than both probed, removes a credential by its variable's name or by its value's shape, such as `NPM_TOKEN`, `DB_PASSWORD` or a `DATABASE_URL` that holds a password. It cuts the password out of `PIP_INDEX_URL`, and removes `CLAUDE_CONFIG_DIR`. Set, it runs every command in the sandbox, and ignores the setting that turns the sandbox's file rules off. On Linux, it also runs each shell command in a process namespace of its own, from which `ps`, `pgrep` and `kill` cannot see or signal the host's processes.
  - **In a run's environment** the scrub has little to remove. That environment holds only what ADR-066 point 4 keeps: the runner's list of the person's variables, the sign-in variables and the locale's. So there it removes the sign-in variables, and any kept variable whose value has a credential's shape, as a proxy's address that carries a password may. Its other effects reach the run whatever the environment holds.
  - **The sandbox's credential setting,** `sandbox.credentials`, hides or masks credential variables and files inside the sandbox. In its `deny` mode, a listed variable is unset before each sandboxed command runs. In its `mask` mode, the command and anything it logs never hold the real credential, but its requests still authenticate. It reaches the sandbox's shell commands only. Its parts are dated 2.1.221 and 2.1.224, so it is likely present on 2.1.303. No probe has confirmed that, or what else it changes.
- **The record this takes.** [project-management:DEC-069-when-fixers-start]'s Implications say that settling these findings by anything but the harness's scrub overturns part of ADR-066 point 4, and takes a new architecture record. This is that record.

## Decision

**The runner hides the harness's sign-in variables from a confined or a working run's commands only by a means the probe confirms changes nothing else the run rests on: first the harness's credential scrub, and where the runner leaves that off, the sandbox's credential setting. Where it sets neither and the harness signs in through a variable, the run goes ahead, and that variable reaches every command the run starts, which the records state as open.**

### 1. The runner sets the scrub only where the probe confirms it changes nothing else the run rests on

- **ADR-066 point 4's two rules.** Point 4 keeps from a run's environment every variable that changes the harness's permissions or its sandbox, and has the harness's scrub keep the sign-in variables from every process the run starts. Where the scrub changes nothing else the run rests on, both rules hold, and the runner sets it. Where it changes any of it, the two cannot both hold, and the rule on the mode and the sandbox wins: the runner leaves the scrub off (Rationale).
- **What the run rests on,** for this test:
  - the mode the runner passes;
  - the sandbox's write, read and network rules, and which commands it runs: a confined run on macOS runs some outside it (ADR-066 point 6), and the scrub, set, runs every command inside (Context);
  - the process namespace the run's commands run in, which the probe's facts on ending a run's processes rest on (ADR-066 point 12, ADR-073 point 11);
  - the run's clone, which the check after the run holds unchanged outside what the run may write (ADR-066 point 7, ADR-073 point 1);
  - the variables the run's commands need, which the runner keeps (ADR-066 point 4).
- **A fact of the probe, on each release.** The probe of a confined run (ADR-066 point 12) and of a working run (ADR-073 point 11) confirms, on each release and each platform, whether the scrub, set, changes any of these. The adapter declares the releases, inside its tested range, on which it changes none, and the runner sets the scrub only on those. Only the adapter's author widens that list, after the probe passes, as the tested range is widened (ADR-066 point 2).
- **On Claude Code's releases probed so far,** 2.1.303 and 2.1.310, the scrub forces the mode, and on Linux replaces the sandbox's writes (Context). Its documentation says it also changes which commands run in the sandbox and, on Linux, their process namespace. So the Claude Code adapter declares no release, and its runner leaves the scrub off. A later release whose scrub changes none of these, or another harness whose scrub changes none, has it set once its probe confirms so, with no new record.
- **A scrub the runner does not set.** The runner leaves the scrub's variable out of the environment it starts the harness from (ADR-066 point 4). A harness may still turn the scrub on by other means, such as a default of a later release, or the `env` key of an organisation's managed settings, which reach every run (ADR-066 point 11).
  - A later release lies outside the tested range until the probe passes on it (ADR-066 point 2), and the probe then finds the scrub's default.
  - On the releases the probe ran, the scrub forced the mode wherever the probe set it (Context). So where managed settings turn it on there, the start report, which ends a run whose mode is not the one passed (ADR-066 point 9), ends the run before it does anything.
  - What is left: on a release whose scrub changes the sandbox and leaves the mode, a scrub that managed settings turn on is not caught at start. Managed settings may set a run's rules aside in any case, and the organisation closes this (ADR-066 point 11).
- **Not decided here:** an unconfined run's environment. It takes the environment of the command that starts it, as it takes the person's settings (ADR-066 point 10), and this record changes nothing of it.

### 2. Where the scrub is off, the sandbox's credential setting hides the sign-in variables, where the probe confirms it

- **The closest enforcement left** ([COR-028](../../../.pkit/decisions/core/COR-028-permission-model-realization.md) point 3). A harness's sandbox may hide a variable from the commands it runs, as Claude Code's `sandbox.credentials` does (Context). Where the runner leaves the scrub off, it writes that setting into the run's own settings, naming the sign-in variables the adapter names, in the mode that unsets each before a sandboxed command runs (`deny` in Claude Code).
- **Unset, not masked.** No command of a run needs the harness's sign-in. A masked variable still signs in the requests a command sends, so a program could act as the harness's account wherever the run's network reaches the model's host. An unset one leaves it nothing to use or to publish.
- **What it reaches.** The commands the sandbox runs, and nothing the harness runs outside it:
  - In a working run, every command the builder runs is sandboxed, since no command is excluded (ADR-073 point 3). The hook runs outside the sandbox and keeps the variable, but its code is read from the default branch, never from the clone (ADR-073 point 2).
  - In a confined run on macOS, the commands whose work starts `uv` run outside the sandbox, under the platform's required exclusion, and keep the variable (ADR-066 point 6). They run the backbone's code from the clone, with their root pinned, but a steered agent chooses their arguments (ADR-066 point 11).
- **A fact of the probe, on each release,** as the scrub's is (point 1). The probe confirms, on each release and each platform, that the setting is there, that it hides the sign-in variables from a sandboxed command, and that it changes nothing else the run rests on. The adapter declares the releases inside its tested range on which it does, and the runner writes the setting only on those. Only the adapter's author widens that list, after the probe passes.
- **On Claude Code's releases probed so far,** no probe has run the setting, so the adapter declares no release, and its runner writes no such setting until a probe passes.

### 3. Where neither is set, a sign-in variable reaches every command a run starts, and the records state it

- **Passed, and inherited.** Where the harness signs in through a variable, the runner passes it, since the harness needs it to sign in (ADR-066 point 4). Where the runner sets neither the scrub nor the sandbox's credential setting, every command the run starts inherits it, and so does every program those commands run.
- **Not refused.** The run goes ahead (Rationale).
- **What holds, and what is left** (COR-028 point 3):
  - **Where the environment sets no sign-in variable,** as where the harness signs in through the system's keychain, the environment gives no command of the run a credential. Which sign-in the harness uses is the person's choice, or the platform's.
  - **In a confined run,** the shell reaches no host (ADR-066 point 6). The run's files are untrusted data, which whoever decides a proposal reads word for word before accepting it ([project-management:DEC-056-drift-fixers] points 5 and 6). What is left: the harness's own connection to its model carries what the run reads (ADR-066 point 11), and a proposal can carry the variable's value to whoever reads it.
  - **In a working run,** the network reaches only the hosts the project lets a build reach, and never where the credentials of the project's remote or its work tracker reach (ADR-073 point 3). What is left: a program the builder runs can read the variable and send it to a listed host, and where the list names a host the variable signs in to, act there as its account.
  - **Published before a person reads it.** In a working run, the value can also leave in what the seat's own work publishes:
    - Written into the clone, it comes back in a commit. The clone's check does not read what a commit holds (ADR-073 point 1), so the commit comes back as the Task's branch, which the seat pushes before it opens the pull request (ADR-073 point 8, [project-management:DEC-063-task-builder] point 7). From then on, whoever reads the remote can read it, anyone where the remote is public.
    - Written into the builder's question, or into a call the run refused, it reaches the work tracker: the build command posts the question (ADR-073 point 7) and each ending (point 9) on the Task, and every ending shows the calls the run refused (point 6). The seat also works from the builder's result, whose follow-ups it files (DEC-063 point 7).
    - What is published signs in to the harness's model, never to the remote or the tracker, whose credentials no run reaches (ADR-073 point 3). A person who finds it revokes it.
  - **A sign-in kept in a file** is readable to a command of the run wherever the run's sandbox reads that file, as any file is. A working run's sandbox reads most of the machine (ADR-073 point 10, "Reads"). This record changes nothing of that.

## Rationale

**Why the mode and the sandbox win over the scrub.** Each form rests on the mode that refuses what no rule allows. A run nobody watches cannot answer a prompt, and the start report ends a run in any other mode (ADR-066 point 9), so a run whose scrub forces the mode would never run. On Linux, the scrub's isolation also lets a program the builder runs write outside its clone, which is what the sandbox was chosen to stop (ADR-073's Rationale, "Why the sandbox, not the clone alone"). Without the scrub, the sign-in variable is what is left, and points 2 and 3 take it up.

**Why set it where the probe confirms, not never.** COR-028 point 3 has a realizer keep a rule's intent, give the closest enforcement the harness allows, and report what is left. The scrub serves ADR-066 point 4's intent, that no command of a run holds the harness's sign-in. Leaving it off for good would drop that intent on every harness and release, one whose scrub changes nothing else among them, and no fact of the probe would notice when a release's scrub became safe to set. A list of the releases the probe confirmed follows the tested range's own pattern (ADR-066 point 2): the runner relies on a release only for what the probe showed of it.

**Why the sandbox's credential setting next.** Where the scrub cannot be set, the setting is the closest enforcement left that COR-028 point 3 asks for. In a working run it reaches every command the builder runs, and so every program that could read the variable and publish it (point 3). It is a setting of the run's own, which the runner writes for that run as it writes the rest (ADR-066 point 4, ADR-073 point 2). And it is a setting of the sandbox each form rests on, so it waits on the probe as the scrub does: a setting that changed the sandbox's rules would trade the variable for the writes the sandbox holds.

**Why a sign-in variable is stated, not refused.**
- **Only where neither holds.** The variable reaches a run's commands only on a release where the probe confirms neither the scrub nor the sandbox's credential setting (points 1 and 2). Each probe that confirms one of them closes the item on that release.
- **A refusal would stop whole platforms.** A platform that signs in only through a variable, such as a continuous-integration runner or a host behind a model gateway, could run no confined and no working run on such a release. The one platform the working run has been probed on signs in that way (#2289).
- **The records already state credentials of this kind.** A credential a platform gives every process is stated as open in a working run, where a program the builder runs can use it or send it to a listed host (ADR-073 point 10, DEC-063 point 4). The records refuse a build only where such a credential would let a run write the seat's own work, at the project's remote or its work tracker (ADR-073 point 3). A harness's sign-in grants no write at either.
- **What publication costs.** The value can still be published, in a commit the seat pushes or in a post on the Task, before a person reads it (point 3), and on a public remote or tracker, to anyone. A confined run's proposal is read word for word before it is accepted, and a working run's commits and posts are published before anyone reads them. What a published sign-in exposes is the harness's account with its model, which its owner can revoke, and nothing of the seat's work. The record weighs that against stopping every run, confined or working, on a platform that signs in only through a variable, and states it rather than refuse. A person who will not bear it closes it outside the run, with a sign-in the environment does not carry, or narrows it with a token that expires soon.
- **A refusal moves the exposure without closing it** where the sign-in it pushes a platform to lies in a file the sandbox reads (point 3).

### Alternatives considered

- **Set the scrub, and accept the mode and the sandbox it gives.** Rejected: the start report ends every such run, and on Linux a program the run starts could write outside its clone.
- **Never set the scrub.** Rejected: it drops ADR-066 point 4's intent on every harness and release, one whose scrub changes nothing else among them, and only a record that supersedes this one would set it again (Rationale).
- **Mask the sign-in variables, rather than unset them.** Rejected: a masked variable still signs in the requests a command sends, so a program could act as the harness's account where the run's network reaches the model's host, and no command of a run needs the sign-in (point 2).
- **Refuse a run whose harness signs in through a variable,** where the runner sets neither the scrub nor the sandbox's setting, before the harness starts, with the reason (exit 7 for a build). Not taken, for the reasons above. It keeps the scrub's part of ADR-066 point 4 whole, and closes the publication, at the cost of every platform that signs in only that way.
- **Refuse only a working run,** since it reaches the network and its commits and posts are published, and state it open for a confined run. Not taken: the working run is the form those platforms need.
- **The runner drops the sign-in variables,** so the harness signs in only through a store of its own. Rejected: on a platform that signs in through a variable, the harness then fails to sign in, a refusal with no reason given before the run.
- **Search each commit and each post for the variable's value before it leaves.** Not taken here: it catches the value written as it is, and misses one a program encodes, so it stops an accident and not a steered builder. A record that weighs it may add it.
- **Hide the variable by a means of the harness's other than these two.** Not taken: no other is known. A probe that shows one would bring a record that takes it up.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5):
  - **Overturned in part.** ADR-066 gains this line at the top of its body, after ADR-102's line, and its words stay as they stood under it:

    > **Partially superseded by [ADR-105](ADR-105-credential-scrub-where-confirmed.md).** The runner sets the harness's credential scrub for a confined run only on a release where the probe confirms that it changes nothing else the run rests on. Where it leaves the scrub off, it writes the sandbox's credential setting, which unsets the sign-in variables before each sandboxed command, only on a release where the probe confirms that setting. A sign-in variable that reaches a run's commands where neither is set is stated as open. Overturned: point 4's "The harness's own scrub keeps credential variables from every process it starts.", and the Context's "The confined form needs both the scrub, which keeps credentials from the run's shell (point 4), and `dontAsk`, which refuses what no rule allows." Refined in place: points 11 and 12. The rest stands.

  - **Refined in place,** each edit ending "(refinement per [ADR-105](ADR-105-credential-scrub-where-confirmed.md))":
    - **ADR-066 point 11** gains, after its bullet on network egress: "**A sign-in variable.** Where the runner sets neither the harness's credential scrub nor the sandbox's credential setting, and the harness signs in through a variable, it reaches every command a run starts. Where it writes only the sandbox's credential setting, it reaches the commands a run starts outside the sandbox, such as those the macOS exclusion runs (point 6). What holds and what is left is ADR-105 points 2 and 3's."
    - **ADR-066 point 12:** its bullet on the marker reads "The marker reaches the run's shell. On a release where the runner sets the harness's credential scrub, the credential variables do not, and where it writes the sandbox's credential setting instead, the sign-in variables reach no sandboxed command." It gains, after that bullet:
      - "Whether the harness's credential scrub, set, changes anything else the run rests on: the mode, the sandbox's rules and which commands it runs, the process namespace of the run's commands, the run's clone, and the variables its commands need. The runner sets it only on a release where it changes none (ADR-105 point 1)."
      - "Whether the sandbox has a credential setting that unsets the sign-in variables before each sandboxed command, and whether, written, it does so and changes nothing else the run rests on. The runner writes it only on a release where it does (ADR-105 point 2)."
    - **ADR-073 point 4,** the row for ADR-066 point 4, gains after "The tools are the builder's definition's, which point 3's check holds to the methodology's shape": ". The environment sets the credential scrub, and the run's settings the sandbox's credential setting, only where ADR-105 points 1 and 2 let them".
    - **ADR-073 point 10** gains, after its bullet on network egress: "**A sign-in variable.** Where the runner sets neither the harness's credential scrub nor the sandbox's credential setting, and the harness signs in through a variable, a program the builder runs can read it and send it to a listed host. It can also publish it before a person reads it, in a commit that comes back as the Task's branch, which the seat pushes, or in the question or the ending the build command posts on the Task. What holds and what is left is ADR-105 point 3's."
    - **ADR-073 point 11** gains, after its bullet on the harness's memory, the two bullets ADR-066 point 12 gains, word for word.
- **Acceptance.** A person accepts this record in this change, and the change lands only once it is accepted.
- **The Claude Code adapter,** in this change once this record is accepted:
  - its runner sets the scrub only on a release its declaration lists for the scrub, and writes the sandbox's credential setting, in its `deny` mode for the sign-in variables, only on a release it lists for that setting. Both lists are empty, so it leaves the scrub out of a confined run's environment and writes no such setting. Its tests hold the scrub out where the environment the runner starts from sets it, set it on a release its list names, and write the setting only on a release its list names;
  - its probe of a confined run checks whether the scrub, set, changes anything point 1 names, and whether the credential setting is there and holds as point 2 says;
  - its README says which runs set the scrub or the setting, in the run's environment and in what rests on the documentation, and states what point 3 leaves open, in "What stays open" and "The probe of a working run";
  - its support declaration's costs for an unattended confined run and an unattended working run say the same.

  The runner's change declares a changeset for the adapter (PRJ-002), though no confined run starts on a released harness until the probe widens the runner's tested range.
- **The working form** ([project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)) sets a working run's scrub only where point 1 lets it, and writes its sandbox's credential setting only where point 2 does.
- **No migration.** Nothing an installed project holds changes.
- **Stands on:** ADR-066 and ADR-073; DEC-056, DEC-063 and DEC-069 of project-management; COR-028, COR-047 and COR-066.
