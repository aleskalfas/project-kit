---
id: ADR-105
title: A confined or working run sets the harness's credential scrub only where the probe confirms it changes nothing else the run rests on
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

This record decides only the scrub. With the scrub off, the sign-in key can reach a builder's commands:
- Where the harness signs in through a variable, such as a model's API key, a gateway's token or a cloud's credentials, that variable reaches every command the run starts.
- Where it signs in through a file, a command can read the file, since a working run's sandbox reads most of the machine.
- The working form runs only on Linux, where the harness signs in one of these two ways (Context).

A command can then publish the key, in a commit the seat pushes or in what the build command posts on the Task, and nothing looks for it there. A published key reaches what its kind reaches: the account with the model, or whatever a gateway or a cloud grants it.

How else to hide the key is a Task of its own ([project-kit#3548](https://github.com/aleskalfas/project-kit/issues/3548)), which decides it with its own tests. It lands before the working form's walking skeleton ([project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)) merges. Until then the working form is only on #2290's branch, and neither the default branch nor any release holds it. So no builder runs anywhere while its commands can read the sign-in.

## Context

- **What the records rest on.**
  - A run's environment holds only what the harness and the run's commands need, and no variable that changes the harness's permissions, its sandbox or the folder it reads its configuration from. The harness's own scrub keeps its sign-in variables from every process it starts (ADR-066 point 4). ADR-066's Context says the confined form needs both the scrub and the mode that refuses what no rule allows.
  - A working run keeps that environment (ADR-073 point 4). It always passes the mode that refuses what no rule allows (point 2), its sandbox writes only the clone (point 3), and the check after the run refuses a changed git configuration and an ignored file outside the run's folder (point 1).
  - The start report of either form ends a run whose mode is not the one passed (ADR-066 point 9).
  - A confined run is refused on a harness release outside the range the adapter's author tested the confined form on, and only that author widens the range, after the probe passes on the release (ADR-066 point 2, [COR-047](../../../.pkit/decisions/core/COR-047-harness-requirement-declaration.md) point 2). The probe confirms its facts on a release before a confined run starts on it (ADR-066 point 12), and a working run's on the tested range before the working form is built (ADR-073 point 11).
- **What the probe found.** The probe of ADR-073 point 11 ran Claude Code 2.1.303 on Linux, with bubblewrap ([project-kit#2289](https://github.com/aleskalfas/project-kit/issues/2289)), and the maintainer ran the scrub on macOS:
  - With the scrub set, the harness forced the mode to `default`, whatever `--permission-mode` passed, on both platforms. The probe of the confined form had found the same on 2.1.310 ([project-kit#2225](https://github.com/aleskalfas/project-kit/issues/2225)).
  - On Linux, the scrub also replaced the sandbox's write rules with an isolation of its own, which left most of the machine writable. A program the builder ran wrote outside the clone, into a decoy repository's hooks folder among them. The harness wrote empty stub files into the clone, and added them to the clone's `.git/info/exclude`.
  - Without the scrub, the mode was the one passed, and writes went to the clone only. On Linux, the harness signed in through a variable, which then reached every command the builder ran. On the maintainer's Mac, the harness signed in through the system's keychain, and the environment held no sign-in variable.
- **So the records cannot all hold on those releases.** With the scrub set, a run's start report ends it for its mode, a working run's sandbox does not hold its writes, and the check after a working run finds a breach in its clone. Without it, the scrub's part of ADR-066 point 4 does not hold.
- **What the harness documents,** in Claude Code's documentation on 27 November 2026, which no probe has confirmed:
  - **The scrub,** since 2.1.251, a release older than both probed, removes a credential by its variable's name or by its value's shape, such as `NPM_TOKEN`, `DB_PASSWORD` or a `DATABASE_URL` that holds a password. It cuts the password out of `PIP_INDEX_URL`, and removes `CLAUDE_CONFIG_DIR`. It leaves `HTTP_PROXY` and `HTTPS_PROXY` in place, a username and password in a proxy's address among them. Set, it runs every command in the sandbox, and ignores the setting that turns the sandbox's file rules off. On Linux, it also runs each shell command in a process namespace of its own, from which `ps`, `pgrep` and `kill` cannot see or signal the host's processes.
  - **In a run's environment** the scrub has little to remove. That environment holds only what ADR-066 point 4 keeps: the runner's list of the person's variables, the sign-in variables and the locale's. Among the person's variables it passes are the proxy variables the harness reaches its model through (the Claude Code adapter's README, "The environment"). So there the scrub removes the sign-in variables, and leaves the proxy variables as they are, with any password a proxy's address carries. Its other effects reach the run whatever the environment holds.
  - **The sandbox's proxy.** The sandbox points a sandboxed command's proxy variables at a proxy of its own, which runs outside the sandbox and passes each allowed connection on to the proxy the run's environment names.
- **Where a working run runs.** Only on Linux, with bubblewrap.
  - A working run on macOS is not probed, so the working form refuses it until a probe there widens that (the Claude Code adapter's README, "The probe of a working run"). A macOS build that needs uv is refused as well (ADR-073 point 3).
  - On Linux, the harness signs in through a variable, or through a file of its own. A working run's sandbox reads that file, as it reads most of the machine (ADR-073 point 10, "Reads").
- **Where each form is.**
  - The working form is built by its walking skeleton ([project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)), and neither the default branch nor any release holds it until #2290 merges. What merges into the default branch ships with its next release, and a change that may not ship yet stays on its own branch ([PRJ-016](../../../.pkit/decisions/project/PRJ-016-candidates-hold-no-release.md) point 2).
  - The confined form is on the default branch. Its runner refuses every confined run, since the probe has passed on no release yet (ADR-066 point 2; the Claude Code adapter's support declaration).
- **The order the maintainer chose,** on 28 November 2026: [project-kit#3548](https://github.com/aleskalfas/project-kit/issues/3548), which decides how else to hide the key, lands before #2290 merges. The bodies of both issues record it.
- **The record this takes.** [project-management:DEC-069-when-fixers-start]'s Implications say that settling these findings by anything but the harness's scrub overturns part of ADR-066 point 4, and takes a new architecture record. This is that record.

## Decision

**The runner sets the harness's credential scrub for a confined or a working run only on a release where the probe confirms that it changes nothing else the run rests on. On any other release it leaves the scrub off, and where the harness then signs in through a variable, the run goes ahead, and that variable reaches every command the run starts, which the records state as open. How else to hide it is [project-kit#3548](https://github.com/aleskalfas/project-kit/issues/3548)'s, which lands before the working form's walking skeleton merges, so no builder runs anywhere while its commands can read the sign-in.**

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

### 2. Where the scrub is off, a sign-in variable reaches every command a run starts, and the records state it

- **Passed, and inherited.** Where the harness signs in through a variable, the runner passes it, since the harness needs it to sign in (ADR-066 point 4). With the scrub off, every command the run starts inherits it, and so does every program those commands run. So in a working run, the sign-in key can reach every command the builder runs.
- **Not refused.** The run goes ahead (Rationale).
- **How else to hide it is not decided here.** [project-kit#3548](https://github.com/aleskalfas/project-kit/issues/3548), a Task of its own, decides it, with its own tests. Among the means it weighs are the sandbox's credential setting (`sandbox.credentials` in Claude Code), a helper that hands the harness its key, taking the keys out of the environment the tests run in, and blocking the files a sign-in is kept in. It lands before any builder runs (point 3).
- **What holds, and what is left** ([COR-028](../../../.pkit/decisions/core/COR-028-permission-model-realization.md) point 3):
  - **Where the environment sets no sign-in variable,** as where the harness signs in through the system's keychain, the environment gives no command of the run the harness's sign-in. Whether a command can read the keychain through the system's own tool, no probe has asked (#3548). Which sign-in the harness uses is the person's choice, or the platform's. On Linux, the one platform a working run runs on, it is a variable or a file (Context).
  - **In a confined run,** the shell reaches no host (ADR-066 point 6). The run's files are untrusted data, which whoever decides a proposal reads word for word before accepting it ([project-management:DEC-056-drift-fixers] points 5 and 6). What is left: the harness's own connection to its model carries what the run reads (ADR-066 point 11), and a proposal can carry the variable's value to whoever reads it.
  - **In a working run,** the network reaches only the hosts the project lets a build reach, and never where the credentials of the project's remote or its work tracker reach (ADR-073 point 3). What is left: a program the builder runs can read the variable and send it to a listed host, and where the list names a host the variable signs in to, act there as its account.
  - **Published before a person reads it.** In a working run, the value can also leave in what the seat's own work publishes:
    - Written into the clone, it comes back in a commit. The clone's check does not read what a commit holds (ADR-073 point 1), so the commit comes back as the Task's branch, which the seat pushes before it opens the pull request (ADR-073 point 8, [project-management:DEC-063-task-builder] point 7). From then on, whoever reads the remote can read it, anyone where the remote is public.
    - Written into the builder's question, or into a call the run refused, it reaches the work tracker: the build command posts the question (ADR-073 point 7) and each ending (point 9) on the Task, and every ending shows the calls the run refused (point 6). The seat also works from the builder's result, whose follow-ups it files (DEC-063 point 7).
    - **Nothing looks for it.** No step of the run, of the build command or of the seat searches what leaves for the value. So on a public remote or tracker, others can find and use it before any person sees it.
  - **What a published sign-in reaches** is its kind's, among those the runner passes (the Claude Code adapter's README, "The environment"):
    - **A model's own key or token,** such as `ANTHROPIC_API_KEY` or `CLAUDE_CODE_OAUTH_TOKEN`, acts as the account with the model, its spending among it.
    - **A gateway's token,** `ANTHROPIC_AUTH_TOKEN`, reaches whatever the gateway grants it. It may be an organisation's single-sign-on token, which reaches what that sign-on reaches.
    - **A cloud's credentials,** for Bedrock, Vertex AI or Foundry, such as `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `AWS_BEARER_TOKEN_BEDROCK`, `ANTHROPIC_FOUNDRY_API_KEY` or the file `GOOGLE_APPLICATION_CREDENTIALS` names, reach whatever the cloud grants them. That may go well beyond the model, and take in the project's remote where the cloud hosts it. A working run's network list keeps a program from the remote's and the tracker's hosts (ADR-073 point 3), but a published value is used from outside the run, where no list holds it.
  - **A proxy's password.** The runner passes the proxy variables the harness reaches its model through, and the scrub, set or not, leaves them as they are, with any username and password a proxy's address carries (Context). So such a password reaches every command the run starts outside the sandbox, such as those a confined run on macOS runs outside it (ADR-066 point 6). Inside it, the harness's documentation has the sandbox replace the proxy variables with its own proxy's, which no probe has confirmed, so a sandboxed command may read the password too. What is left: a command that reads the password can publish it as it can a sign-in variable, and act as the proxy's account wherever it reaches the proxy.
  - **A sign-in kept in a file** is readable to a command of the run wherever the run's sandbox reads that file, as any file is. A working run's sandbox reads most of the machine (ADR-073 point 10, "Reads"). This record changes nothing of that.

### 3. No builder runs before #3548 lands

- **The order.** [project-kit#3548](https://github.com/aleskalfas/project-kit/issues/3548) lands before the working form's walking skeleton ([project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)) merges.
- **Held by the branch.** The working form stays on #2290's branch until then, as PRJ-016 point 2 keeps a change that may not ship yet. So neither the default branch nor any release holds it, and no project runs a builder, this one included. #2290's body names #3548 among its dependencies, and says it merges no earlier than #3548. No code refuses a build meanwhile (Rationale).
- **On the branch too.** #2290's own build of a probe Task, which its acceptance criteria ask, runs only once #3548 has landed and the branch has taken it in. So no builder runs anywhere while its commands can read the sign-in.
- **#3548's probes** run by hand, as #2289's did, without the skeleton.
- **Not decided here:** how a working run keeps the sign-in from its commands once #3548 lands, and whether it is refused where no confirmed means hides the sign-in. Both are among what #3548 weighs.

## Rationale

**Why the mode and the sandbox win over the scrub.** Each form rests on the mode that refuses what no rule allows. A run nobody watches cannot answer a prompt, and the start report ends a run in any other mode (ADR-066 point 9), so a run whose scrub forces the mode would never run. On Linux, the scrub's isolation also lets a program the builder runs write outside its clone, which is what the sandbox was chosen to stop (ADR-073's Rationale, "Why the sandbox, not the clone alone"). Without the scrub, the sign-in variable is what is left, and point 2 states it.

**Why set it where the probe confirms, not never.** COR-028 point 3 has a realizer keep a rule's intent, give the closest enforcement the harness allows, and report what is left. The scrub serves ADR-066 point 4's intent, that no command of a run holds the harness's sign-in. Leaving it off for good would drop that intent on every harness and release, one whose scrub changes nothing else among them, and no fact of the probe would notice when a release's scrub became safe to set. A list of the releases the probe confirmed follows the tested range's own pattern (ADR-066 point 2): the runner relies on a release only for what the probe showed of it.

**Why this record decides only the scrub.** The probe ran the scrub, and no other means of hiding the key. The scrub changed the mode and the sandbox the run rests on, so a run rests on no other means until tests of its own show what it changes. Those tests, and the choice among the means, are #3548's. This record states what is left until then.

**Why no builder runs before #3548 lands.**
- **What a builder could publish.** A working run's commits and posts are published before anyone reads them, to anyone where the remote or the tracker is public, and nothing looks for the sign-in in them (point 2). A published key reaches what its kind reaches: for a model's own key, the account with the model; for a gateway's token or a cloud's credentials, whatever the gateway or the cloud grants, which may be far more than the model (point 2). On Linux, the one platform the working form runs on, the harness signs in through a variable or a file a builder's commands can read (Context). So any builder run before #3548 lands could publish the sign-in.
- **Why the branch holds the order.** What merges into the default branch ships with its next release (PRJ-016 point 2). Merged first, the working form would reach every project at the next release, whatever had landed by then. Kept on #2290's branch until #3548 lands, it reaches none, this project included, and the branch's own build of a probe Task waits for #3548 too (point 3). So the order holds by what the default branch and the releases hold, and needs no refusal in the runner.
- **It costs little delay.** #2290 already waits for [project-kit#2352](https://github.com/aleskalfas/project-kit/issues/2352), which carries every layer's operational rules into an unattended run, and #3548 can be worked at the same time. #3548's probes run by hand, as #2289's did, without the skeleton.

**Why a sign-in variable is stated, not refused.**
- **A working run waits for #3548.** No builder runs before #3548 lands (point 3), and whether to refuse a working run where no confirmed means hides its sign-in is among what #3548 weighs. A refusal here would guard a window in which no working form is on the default branch or in a release.
- **A confined run publishes nothing before it is read.** Its shell reaches no host (ADR-066 point 6), and its proposals wait as files, which whoever decides reads word for word before anything of them is written ([project-management:DEC-056-drift-fixers] points 5 and 6). What is left is the value reaching that reader, and the harness's own connection to its model (point 2). Its runner refuses every confined run until the probe passes on a release (Context).
- **A refusal would stop whole platforms.** A platform that signs in only through a variable, such as a continuous-integration runner or a host behind a model gateway, could run no confined run while the scrub is off.
- **A refusal moves the exposure without closing it** where the sign-in it pushes a platform to lies in a file the sandbox reads (point 2).

### Alternatives considered

- **Set the scrub, and accept the mode and the sandbox it gives.** Rejected: the start report ends every such run, and on Linux a program the run starts could write outside its clone.
- **Never set the scrub.** Rejected: it drops ADR-066 point 4's intent on every harness and release, one whose scrub changes nothing else among them, and only a record that supersedes this one would set it again (Rationale).
- **Hide the key here by another means,** such as the sandbox's credential setting. Not taken: no probe has run one, and #3548 decides among them, with its own tests (Rationale).
- **Refuse a run whose harness signs in through a variable,** where the scrub is off, before the harness starts, with the reason (exit 7 for a build). Not taken, for the reasons above. It keeps the scrub's part of ADR-066 point 4 whole, and closes the publication, at the cost of every platform that signs in only that way.
- **Refuse a working run whose harness signs in through a variable until #3548 lands, and let #3548 lift the refusal.** Not taken: #2290's branch holds the same order, since no working form is on the default branch or in a release before #3548 lands (point 3). Whether to refuse a working run where no confirmed means hides its sign-in is among what #3548 weighs.
- **Let the walking skeleton merge before #3548, and run builders only where the sign-in is out of a command's reach.** Rejected: a working run on macOS is refused, and on Linux the harness signs in through a variable or a file a builder's commands can read (Context), so no platform the working form runs on keeps it out of reach. Merged, the working form would also reach every project at the next release (PRJ-016 point 2).
- **The runner drops the sign-in variables,** so the harness signs in only through a store of its own. Rejected: on a platform that signs in through a variable, the harness then fails to sign in, a refusal with no reason given before the run.
- **Search each commit and each post for the variable's value before it leaves.** Not taken here: it catches the value written as it is, and misses one a program encodes, so it stops an accident and not a steered builder. #3548 weighs it among its means.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5):
  - **Overturned in part.** ADR-066 gains this line at the top of its body, after ADR-102's line, and its words stay as they stood under it:

    > **Partially superseded by [ADR-105](ADR-105-credential-scrub-where-confirmed.md).** The runner sets the harness's credential scrub for a confined run only on a release where the probe confirms that it changes nothing else the run rests on, and a sign-in variable that reaches a run's commands where the scrub is off is stated as open. Overturned: point 4's "The harness's own scrub keeps credential variables from every process it starts.", and the Context's "The confined form needs both the scrub, which keeps credentials from the run's shell (point 4), and `dontAsk`, which refuses what no rule allows." Refined in place: points 11 and 12. The rest stands.

  - **Refined in place,** each edit ending "(refinement per [ADR-105](ADR-105-credential-scrub-where-confirmed.md))":
    - **ADR-066 point 11** gains, after its bullet on network egress: "**A sign-in variable.** Where the runner leaves the harness's credential scrub off and the harness signs in through a variable, it reaches every command a run starts. What holds and what is left is ADR-105 point 2's."
    - **ADR-066 point 12:** its bullet on the marker reads "The marker reaches the run's shell, and, on a release where the runner sets the harness's credential scrub, the credential variables do not." It gains, after that bullet: "Whether the harness's credential scrub, set, changes anything else the run rests on: the mode, the sandbox's rules and which commands it runs, the process namespace of the run's commands, the run's clone, and the variables its commands need. The runner sets it only on a release where it changes none (ADR-105 point 1)."
    - **ADR-073 point 4,** the row for ADR-066 point 4, gains after "The tools are the builder's definition's, which point 3's check holds to the methodology's shape": ". The environment sets the credential scrub only where ADR-105 point 1 lets it".
    - **ADR-073 point 10** gains, after its bullet on network egress: "**A sign-in variable.** Where the runner leaves the harness's credential scrub off and the harness signs in through a variable, a program the builder runs can read it and send it to a listed host. It can also publish it before a person reads it, in a commit that comes back as the Task's branch, which the seat pushes, or in the question or the ending the build command posts on the Task. What holds and what is left is ADR-105 point 2's."
    - **ADR-073 point 11** gains, after its bullet on the harness's memory, the bullet ADR-066 point 12 gains, word for word.
- **Acceptance.** A person accepts this record in this change, and the change lands only once it is accepted.
- **The Claude Code adapter,** in this change once this record is accepted:
  - its runner sets the scrub only on a release its declaration lists, and the list is empty, so it leaves the scrub out of a confined run's environment. Its tests hold the scrub out where the environment the runner starts from sets it, and set it on a release the list names;
  - its probe of a confined run checks whether the scrub, set, changes anything point 1 names;
  - its README says which runs set the scrub, in the run's environment and in what rests on the documentation, and states what point 2 leaves open, a proxy's password and what a published sign-in reaches by its kind among it, in "What stays open" and "The probe of a working run";
  - its support declaration's costs for an unattended confined run and an unattended working run say the same.

  The runner's change declares a changeset for the adapter (PRJ-002), though no confined run starts on a released harness until the probe widens the runner's tested range.
- **How else to hide the key** ([project-kit#3548](https://github.com/aleskalfas/project-kit/issues/3548)): a Task of its own decides it, with its own tests, and lands before the working form's walking skeleton merges (point 3). The working form's epic ([project-kit#2287](https://github.com/aleskalfas/project-kit/issues/2287)) closes no earlier than it.
- **The working form's walking skeleton** ([project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)) stays on its branch until #3548 lands, and its build of a probe Task waits for #3548 too (point 3). Its body records the order. It sets a working run's scrub only where point 1 lets it.
- **No migration.** Nothing an installed project holds changes.
- **Stands on:** ADR-066 and ADR-073; DEC-056, DEC-063 and DEC-069 of project-management; COR-028, COR-047 and COR-066; PRJ-016.
