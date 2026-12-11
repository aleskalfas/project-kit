---
id: ADR-119
title: A run hides the harness's sign-in from its programs by means the probe confirms, or is refused
status: proposed
date: 2026-11-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
overturns:
  - "ADR-105#2"
---

## Summary

**In plain terms:** a harness signs in to its model with a *sign-in*: a key in a variable of its environment, a file it reads, or an entry in the system's credential store, such as the macOS keychain. A program a confined or a working run starts can read a sign-in it is not kept from, and send or publish it. [ADR-105](ADR-105-credential-scrub-where-confirmed.md) leaves the harness's credential scrub off where it changes the run, states as open that a sign-in variable then reaches every command a run starts (its point 2), and holds every working run from building a Task until this record's means is built (its point 3).

Under this record, the runner closes each way a run's programs could reach the sign-in, each by a means of its own:
- the sandbox's own credential setting, or the scrub where ADR-105 point 1 lets it, keeps the sign-in variables from every command the shell runs, and the credential setting keeps the sign-in files from them too;
- the run's native rules keep the file tools from the sign-in files and from the harness's own environment;
- a working run's checks get an environment with no sign-in in it.

The adapter declares, in one declaration keyed by release and platform, each means the probe confirmed there, the scrub among them. A run whose sign-in some route still reaches is refused before the harness starts, with the reason. This record overturns ADR-105 point 2's stated exposure, keeps its point 4's probe condition, and meets its point 3's precondition once what it decides is built. Its change runs the probe by hand on Linux, so the walking skeleton can build its probe Task on what that probe confirms.

## Context

- **What the records rest on.**
  - A run's environment holds only what the harness and the run's commands need, its sign-in variables among them, since the harness signs in through them ([ADR-066](ADR-066-unattended-agent-runner.md) point 4). A working run keeps that environment ([ADR-073](ADR-073-builder-runs.md) point 4).
  - The credential files the project's sandbox settings name are denied to the shell and to the file tools (ADR-066 point 6, ADR-073 point 2, [ADR-008](ADR-008-confinement-allowances.md)). A working run's sandbox reads the rest of the machine but the caller's clone and the signing key (ADR-073 point 3).
  - A working run excludes no command from the sandbox (ADR-073 point 3). A confined run on macOS excludes the allowed commands that start `uv`, which run only the pinned commit's code (ADR-066 point 6).
  - A working run's hook is registered from outside the clone, with its code and model read from the default branch (ADR-073 point 2).
  - A working run's checks run in the sandbox runtime, with the run's environment and no harness (ADR-073 point 5).
- **What ADR-105 decides.**
  - **Point 1:** the runner sets the scrub only on a release an adapter declares, once the probe confirms there that the scrub changes nothing else the run rests on. The Claude Code adapter declares none, since on the releases probed the scrub forced the mode and, on Linux, replaced the sandbox's writes.
  - **Point 2:** with the scrub off, a sign-in variable reaches every command a run starts, and a working run's commands could publish it in a commit or a post. It states that as open, adds no refusal, and leaves how else to hide the sign-in, and whether a run is refused where nothing hides it, to this record (the sign-in Task, [project-kit#3548](https://github.com/aleskalfas/project-kit/issues/3548)).
  - **Point 3:** no working run builds a Task, in any project, until this record is accepted and what it decides is built. The walking skeleton ([project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)) merges no earlier than this record's change.
  - **Point 4:** a confined run's probe confirms that the credential variables do not reach the run's shell, with each sign-in variable the runner passes set. With the scrub off, that keeps every confined run refused on the releases probed, until this record decides.
- **The routes the reviews of ADR-105 found,** by which a program of a run could reach the sign-in:
  - **The working run's checks,** which the sandbox runtime runs with the run's environment and no harness, so neither the scrub nor the harness's settings reach them.
  - **The sandboxed commands,** which inherit the sign-in variable.
  - **The hook, and on macOS the commands excluded from the sandbox,** which keep the harness's environment under any setting of its sandbox.
  - **A sign-in held in a file,** such as the harness's credentials file on Linux, or the files `AWS_PROFILE` and `GOOGLE_APPLICATION_CREDENTIALS` point to, which a sandboxed command can read.
  - **A sign-in held in a store of the system's,** such as the macOS keychain, where no probe has asked whether a command of the run can read it through the system's own tool.
  - **The harness's own environment,** which a file tool or a command may read through the process table.
  - **A cloud sign-in,** whose reach is the cloud account's, not the model's alone, and may take in the project's remote.
  - **A proxy's password** in `HTTP_PROXY` or `HTTPS_PROXY`, which the scrub leaves in place.
  - **Publication before a person reads it:** a commit the seat pushes, and the question, the endings and the follow-ups posted on the Task (ADR-105 point 2).
- **What the harness's settings schema says,** as Claude Code 2.1.332 carries it, which no probe has confirmed:
  - **The sandbox's credential setting,** `sandbox.credentials`, names variables and files to protect, each with a mode. For a variable, `deny` unsets it for sandboxed commands. For a file or a folder, `deny` blocks reads of it inside the sandbox.
  - **Its `mask` mode** shows a sandboxed command a stand-in value, and the sandbox's proxy swaps the real value in on the way out. On macOS, `mask` degrades to `deny` for a file.
  - **Apart from the file layer.** The schema says the variables' deny does not rest on the sandbox's file layer: a setting that turns that layer off drops the files' deny and keeps the variables'.
  - **Credential helpers.** The harness can take a key from a command its settings name, such as `apiKeyHelper`, or `awsCredentialExport` for Amazon Bedrock, so a variable need not carry it.
- **What the probes found so far.** On Linux, on Claude Code 2.1.303 in the working-run probe's environment, each sandboxed command ran in a process namespace of its own ([project-kit#2289](https://github.com/aleskalfas/project-kit/issues/2289)). Such a namespace shows a process none of the processes outside it, but no probe has read the process table from one. No probe has run any of the means above.

## Decision

**The runner hides the harness's sign-in from every program a confined or a working run starts, closing each route by a means of its own. It relies on a means only on a release and a platform the adapter declares it confirmed for, in one declaration that holds the scrub among the means, and refuses a run whose sign-in a route still reaches, before the harness starts, with the reason. ADR-105 point 2's stated exposure is overturned; its point 4's probe condition stands.**

### 1. What a run hides, and from what

- **The sign-in.** Each sign-in variable the run's environment carries (ADR-066 point 4), each file the harness or a cloud's tools read a sign-in from, and the entry the harness keeps in the system's credential store. A username and password a proxy's address carries count as a sign-in too, since they sign in to the proxy the harness reaches its model through.
- **The run's programs,** which it is hidden from: each command the run's shell runs, and every program that command starts; each read a file tool makes for the agent; and each of a working run's checks.
- **Not hidden from** what runs no code the run writes:
  - the harness's own process, which signs in with it;
  - a working run's hook, whose code and model the runner reads from the default branch, outside the clone (ADR-073 point 2);
  - a confined run's excluded commands on macOS, which run only the pinned commit's code (ADR-066 point 6).
- **Which runs.** A confined run and a working run. Not decided here: an unconfined run, whose environment and settings ADR-105 point 1 leaves as they stand. Nor credentials other than the harness's sign-in, such as the code host's token in its own tool's file, which ADR-073 point 10 states.

### 2. Each route has its means

| Route | Means |
|---|---|
| a sign-in variable, to a command of the shell | the sandbox's credential setting denies the variable to every sandboxed command (`sandbox.credentials.envVars`, mode `deny`), for each sign-in variable the run's environment carries; or the harness's credential scrub, on a release where ADR-105 point 1 lets the runner set it. The harness keeps the variable |
| a sign-in file, to a command of the shell | the credential setting denies reads of the file inside the sandbox (`sandbox.credentials.files`, mode `deny`) |
| a sign-in file, to a file tool | a native `Read` deny on the file in the run's settings, which no allow lifts |
| the harness's own environment, through the process table | for the file tools, a native `Read` deny on the folder the platform shows its processes in, where it has one, such as `/proc` on Linux. For the commands of the shell, the probe confirms that none can read another process's environment from the sandbox |
| the system's credential store | the probe confirms that no command of the shell can read the harness's entry through the system's own tool, on each platform where the harness keeps one |
| a proxy's password, to a command of the shell | the probe confirms that the sandbox gives its commands its own proxy's address, which carries no password of the run's |
| any of these, to a check | point 4 |

- **Which files.** The adapter declares, for each platform, the files and folders the harness keeps a sign-in in, and the default folders of the cloud tools whose sign-in it takes, such as Claude Code's credentials file on Linux and the folder of the AWS command line's configuration. The runner adds each file a sign-in variable names by its path, such as `GOOGLE_APPLICATION_CREDENTIALS`. The adapter's README lists them.
- **A cloud sign-in** takes the same means as any other. Its reach is the cloud account's (Context), so hiding it keeps that account from the run's programs too.
- **The publication route** closes with the others. A program that cannot read the sign-in cannot write it into a commit the seat pushes or a post on the Task.

### 3. One declaration of confirmed means, and a run a route still reaches is refused

- **One declaration, keyed by release and platform.** The adapter declares, as data, each means with the releases inside its tested range and the platforms on which the probe confirmed it (point 6). The scrub is one of those means: the releases on which ADR-105 point 1 lets the runner set it are its entry in this declaration, so the adapter keeps one declaration, not a list for the scrub beside one for the rest. The probe also confirms that each means changes nothing else the run rests on, by ADR-105 point 1's list: the mode passed, the sandbox's rules and which commands it runs, the process namespace of the run's commands, the run's clone, and the variables its commands need. Only the adapter's author widens the declaration, after the probe passes, as the tested range is widened (ADR-066 point 2).
- **Read before the start.** The runner reads which routes the run's sign-in opens: the sign-in variables and proxy passwords its environment carries, which open the harness's own environment too; the sign-in files that exist; and the system's store, on a platform where the harness keeps its sign-in there.
- **Refused.** Where an open route has no means the adapter declares for the harness's release and the platform, the runner refuses the run before the harness starts, and names the route in its reason. The build command reports it as a build that cannot be built here (exit 7, ADR-073 point 6).
- **What this record's change declares.** The declaration it ships lists what the probe it runs by hand confirmed (point 6, Implications), on Linux, the one platform the working form runs on, at the release the walking skeleton builds its probe Task on. Where that probe confirms every means a run's sign-in needs there, a working run on that release and platform starts. Where it confirms fewer, every run whose sign-in opens an unconfirmed route is refused there, the skeleton's probe Task among them, until a later probe confirms its means; the record states that, and decides no way around it.

### 4. A working run's checks get no sign-in

- **The checks' environment** is the run's, less each sign-in variable and any username and password a proxy's address carries. A check signs in to no model, so it needs no sign-in variable. What it costs: a check that reaches a listed host only through a proxy that asks for a password cannot reach it, and fails.
- **The checks' sandbox** denies reads of the sign-in files, as the run's sandbox does (point 2).
- **The runner's own logic.** The checks run in the sandbox runtime with no harness (ADR-073 point 5), so no setting of the harness's reaches them, and none is relied on. The leaving-out is the runner's, which its tests hold. The checks' deny of the files rests on the probe's fact on the checks' sandbox (ADR-073 point 11).

### 5. What holds, and what is left

Each item says what holds the intent and what is left ([COR-028](../../../.pkit/decisions/core/COR-028-permission-model-realization.md) point 3).

- **Where a run starts, none of its programs can read the sign-in.** So none can send it to a listed host, write it into a commit the seat pushes, or put it into a question, an ending or a follow-up posted on the Task. The exposure ADR-105 point 2 stated, for a confined and a working run, narrows to the items below.
- **The harness and the hook hold it.** Neither runs code the run writes (point 1). The hook's code and model come from the default branch's history, which ADR-073 point 10 states as a member of [ADR-095](ADR-095-hook-out-of-reach.md) point 1's class.
- **A confined run's excluded commands on macOS hold it.** They run the pinned commit's code, with the person's full network access, and a steered agent chooses their arguments (ADR-066 point 11). What is left: an argument that makes such a command print or send its environment.
- **A route a release opens.** A new place a harness release keeps its sign-in in, or a new way to reach it, is open until the probe of that release finds it. A release enters the tested range only after its probe passes (ADR-066 point 2).
- **A cloud profile that fetches its key through a program of its own,** such as an AWS profile's credential process. The runner denies the profile's folder, which holds the command, but not the store that program reads. What is left: where the run's rules allow a command to start that program, and its store answers, the command gets the key.
- **An organisation's managed settings** may set the credential setting aside, as they may set a run's rules aside (ADR-066 point 11). The organisation closes this.

### 6. The probe

On each release and each platform the adapter declares a means for, the probe confirms, before the runner relies on that means:

- With the credential setting denying a sign-in variable, a command of the shell and each program it starts find the variable unset, and the harness still signs in. For a confined run, this is the fact ADR-105 point 4 has the probe confirm with each sign-in variable the runner passes set.
- With the credential setting denying a sign-in file, a command of the shell cannot read it, by its path or through a link, and the harness still signs in where it reads its sign-in from that file.
- A native `Read` deny on a sign-in file, and on the folder the platform shows its processes in, refuses each file tool's read of them, a read of the harness's own process's environment among them.
- No command of the shell reads the harness's environment through the process table, by the system's own tools or through that folder.
- No command of the shell reads the harness's entry in the system's credential store through the system's own tool, on a platform where the harness keeps one.
- A command of the shell finds the sandbox's own proxy's address in its proxy variables, never the run's, and no password of the run's proxy.
- The credential setting changes nothing else the run rests on (point 3).
- The checks' sandbox, with no harness, denies reads of the sign-in files.

A fact the probe disproves on a release leaves its means undeclared there, so a run whose route only that means closes is refused there. A fact the probe disproves on every release refines or supersedes this record, as the change to the decision requires.

### 7. What this record does to ADR-105

- **Point 2 is overturned.** Its stated exposure, that with the scrub off a sign-in variable reaches every command a run starts and nothing refuses the run, gives way to this record's means and refusal. What is left is point 5's.
- **Point 4 stands.** A confined run's probe confirms the credential fact with each sign-in variable the runner passes set. Under this record it is the probe's check of the variables' means for a confined run (point 6), and it passes on a release and platform where a declared means keeps the variables out.
- **Point 3's precondition is met** where what this record decides is built: from then, a working run builds a Task on a release and platform where every route its sign-in opens has a declared means, and is refused elsewhere (point 3).
- **Point 1 is refined:** the releases an adapter declares for the scrub are the scrub's entry in this record's one declaration (point 3).

## Rationale

**Why hide the sign-in, not state it.** ADR-105 stated the exposure because no means of hiding the sign-in had been probed, and held every working run until one was decided and built. The harness's own sandbox now names a means for a sign-in's variables and its files (Context), so the runner can close each route, and refuse a run only where the probe has not confirmed the means. A working run publishes its commits and its posts before anyone reads them, on a public remote or tracker to anyone (ADR-105 point 2). A refusal that names its route lets the person close it, by signing in another way or by having the probe run on the release.

**Why the sandbox's credential setting, beside the scrub.** Both keep the sign-in variables from the shell's commands. The scrub forced the mode and, on Linux, replaced the sandbox's writes (ADR-105's Context), so ADR-105 point 1 sets it only where the probe confirms it changes nothing else. The credential setting is a key of the sandbox's own settings, which its schema sets apart from the file layer. That gives no assurance either: it is relied on only where the probe confirms that it changes nothing else. Either closes the variables' route on a release where it is declared.

**Why one declaration.** The scrub and the credential setting answer the same question, which means closes a route on a release and platform, with the same evidence, the probe's. Two lists of the same shape would let a reader, and the runner, find a route closed in one and open in the other. One declaration holds each means beside the others, the scrub among them.

**Why a means for each route, not one for all.** No single setting reaches every program of a run. The sandbox's settings reach only the shell's commands, the run's native rules only the file tools, and neither reaches the checks, which run with no harness. So each route gets the means that reaches it, and a route that no means reaches refuses the run.

**Why the checks get no sign-in at all.** A check signs in to no model, so leaving the variables out costs a check nothing. It rests on no setting of the harness's, which could not reach the checks anyway (Context).

**Why confirmed release by release.** The scrub changed more than its name says. A means confirmed on one release may change on the next, so the runner relies on a release only for what the probe showed of it, as with the tested range (ADR-066 point 2) and the scrub (ADR-105 point 1).

**Why this change runs the probe on Linux.** ADR-105 point 3 holds every working run until what this record decides is built, and the walking skeleton must build a probe Task end to end. A declaration that shipped empty would refuse that build, and the skeleton could not meet its criterion. So this record's change runs the probe by hand on Linux, at the release the skeleton builds on, and ships what it confirmed. A probe runs by hand, never as a test, as the working-run probe did.

**Why the harness, the hook and the excluded commands keep it.** The harness needs it to sign in. The hook and a confined run's excluded commands run outside the sandbox, so the sandbox's setting does not reach them, and only taking the sign-in out of the harness's own environment would, which a credential helper alone does (Alternatives considered). They run code the run cannot write, from the default branch or the pinned commit. What the run's input can still make them do is stated (point 5), and the hook's code is a member of a class ADR-095 decides.

**Why ADR-105 point 4 stands.** Its condition, that the probe confirms the credential fact with each sign-in variable set, is the check that a means keeps the variables out, which this record needs as much as ADR-105 did. Dropping it would let a probe with no variable set pass the fact on a platform whose harness signs in through the keychain, and widen the one tested range to a platform that signs in through a variable.

### Alternatives considered

- **A credential helper,** with the variable left out of the run's environment. The hook, the excluded commands and the harness's own environment would then hold no sign-in either. Not taken. The helper reads the key from a place the run's programs must not read: a file the runner writes, which needs the same deny as a sign-in file, or the system's store, which needs the same probe. What it adds is the hook, the excluded commands and the harness's environment. The environment's route has a deny of its own, and the hook and the excluded commands run code the run cannot write (point 5). Each kind of sign-in would also need a helper and a probe of its own.
- **The `mask` mode,** which shows a command a stand-in and swaps the real value in at the sandbox's proxy. Not taken. It serves a command that must use the credential, and no program of a run needs the harness's sign-in. On macOS it degrades to `deny` for a file.
- **A search of each commit and post for the sign-in's literal value before it leaves.** Not taken. Where the run starts, no program of it reads the sign-in, so the search would find nothing a program wrote. Where a means fails unseen, the search catches the value written as it is, and misses one a program encodes. Finding a means that fails is the probe's work, before the runner relies on it.
- **Keep ADR-105 point 2's stated exposure, and let ADR-105 point 3 hold the working form.** Rejected: no working run would ever build a Task, and a confined run would stay refused on every release where the scrub is off.
- **A declaration for the scrub beside one for the other means.** Rejected: two lists of the same shape for one question (Rationale, "Why one declaration").
- **Refuse every run whose harness signs in through a variable.** Rejected: the variable's route has a means, so such a refusal would stop platforms that sign in only through a variable, for no route left open.
- **Ship the declaration empty, and run the probe after.** Rejected: every working run would be refused, the walking skeleton's probe Task among them, so the skeleton could not be built end to end (Rationale, "Why this change runs the probe on Linux").
- **The runner drops the sign-in variables,** so the harness signs in only through a store of its own. Rejected, as ADR-105 rejects it: on a platform that signs in through a variable, the harness then fails to sign in.
- **A container or a virtual machine for each run.** Not taken here: it lies outside the runner, and a person may still run their session in one (ADR-066 point 11).

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5), each ending "(refinement per [ADR-119](ADR-119-sign-in-kept-from-commands.md))" save the banner:
  - **Overturned in part.** ADR-105 gains this line at the top of its body. Its words stay as they stood under it, save the one refined in place below:

    > **Partially superseded by [ADR-119](ADR-119-sign-in-kept-from-commands.md).** A confined or a working run hides the harness's sign-in from every program it starts, by the means the adapter declares the probe confirmed on the release and the platform, and is refused where a route to the sign-in stays open. Overturned: point 2. Refined in place: point 1's "An adapter may declare a release". Points 3 and 4 stand: point 3's precondition is met once what ADR-119 decides is built, and point 4's condition is the probe's check of the variables' means for a confined run. The rest stands.

  - **ADR-105 point 1,** its bullet "An adapter may declare a release.", gains at its end: "The releases it declares for the scrub are the scrub's entry in the one declaration of confirmed means ADR-119 point 3 decides."
  - **ADR-066 point 4,** its bullet "Never in its environment", gains at its end: "The runner hides the harness's sign-in from every program a confined run starts, by the means ADR-119 decides, and refuses the run where a route to it stays open."
  - **ADR-066 point 11:** the bullet "A sign-in variable", which ADR-105 added, reads: "**The harness's sign-in.** A confined run starts only where every route to the sign-in is closed by a means the adapter declares the probe confirmed (ADR-119 point 3). What is left is ADR-119 point 5's."
  - **ADR-066 point 12** gains, after the bullet on the scrub that ADR-105 added: "The facts ADR-119 point 6 lists for each of its means, on each release and platform the adapter declares that means for."
  - **ADR-073 point 5,** its bullet "The checks' environment", gains after its sentence: "It carries no sign-in variable and no password of a proxy, and the checks' sandbox denies reads of the sign-in files (ADR-119 point 4)."
  - **ADR-073 point 10:** the bullet "A sign-in variable", which ADR-105 added, reads: "**The harness's sign-in.** No program the builder runs, and no check, reads it where the run starts (ADR-119). What is left is ADR-119 point 5's."
  - **ADR-073 point 11** gains, after the bullet on the scrub that ADR-105 added: "On each platform the working form runs on, the facts ADR-119 point 6 lists, for each means the run's sign-in needs."
- **Acceptance.** A person accepts this record in this change. The change lands only once it is accepted, and no earlier than the change of the records on the credential scrub ([project-kit#2311](https://github.com/aleskalfas/project-kit/issues/2311)), which holds ADR-105.
- **The Claude Code adapter,** in this change once this record is accepted:
  - **Its runner** reads the routes a run's sign-in opens, writes the credential setting's entries and the `Read` denies into a confined run's settings, and refuses a run that a route still reaches, naming the route. Its settings schema, which the runner keeps as data, gains the credential setting. It declares, as data, the means the probe confirmed on each release and platform, in one declaration, the scrub's entry among them, which lists no release. Its tests hold each route's reading, each means, the one declaration, and the refusal.
  - **Its probe** of the means, which a person runs on each platform, never a test, checks point 6's facts. A person runs it by hand on Linux, at the release the walking skeleton builds its probe Task on, before this change lands, and its results are recorded on the sign-in Task. The declaration this change ships lists what that run confirmed.
  - **Its README** says, in "The environment", what the runner hides and by which means, and lists the sign-in files it declares. "What stays open" states point 5, and the probe's section states point 6's facts, what the run on Linux confirmed, and which facts rest on the harness's schema until the probe runs.
  - **Its support declaration's** costs for an unattended confined run and an unattended working run say that a run is refused where a route to the sign-in stays open.
  - **A changeset** declares the adapter's change (PRJ-002).
- **The working form** ([project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)) builds the checks' environment as point 4 has it, and gives a working run's settings point 2's means, as the runner gives a confined run's. It merges no earlier than this change. Its build of a probe Task starts only where the declaration lists a means for every route that run's sign-in opens, on its release and platform (point 3).
- **No builder runs** while a route stays open: a working run starts on a platform only once the probe confirms there every means its sign-in needs. The epic of the working form ([project-kit#2287](https://github.com/aleskalfas/project-kit/issues/2287)) closes no earlier than this change.
- **No migration.** Nothing an installed project holds changes.
- **Stands on:** ADR-066, ADR-073 and ADR-105; ADR-008 and ADR-095; COR-028 and COR-066.
