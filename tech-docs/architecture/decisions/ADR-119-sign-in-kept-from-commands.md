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

**In plain terms:** a harness signs in to its model with a *sign-in*: a key in a variable of its environment, a file it reads, or an entry in the system's credential store, such as the macOS keychain. The runner starts the harness unattended in two kinds of run: a *confined run*, which reads its clone and writes only its own workspace ([ADR-066](ADR-066-unattended-agent-runner.md)), and a *working run*, which builds a Task in a clone of its own and hands back its commits ([ADR-073](ADR-073-builder-runs.md)). A program either run starts can read a sign-in it is not kept from, and send or publish it. [ADR-105](ADR-105-credential-scrub-where-confirmed.md) leaves the harness's credential scrub off, states that a sign-in variable then reaches those programs, and holds every working run from building a Task until something keeps it out.

Under this record, the runner closes each way a run's programs could reach the sign-in, each by a means of its own:
- the sandbox's own credential setting keeps the sign-in variables and files from every command the shell runs;
- the run's native rules keep the file tools from the sign-in files and from the harness's own environment;
- in a working run, the same means keep the commands and the file tools from the usual places a person keeps a copy of a key: the shells' startup and history files, and the harness's own session transcripts;
- a working run's checks get an environment with no sign-in in it;
- the rest, the system's store, the process table and a proxy's password, stay out of reach only where the probe confirmed it.

The adapter declares, keyed by release and platform, each means the probe confirmed there. A run whose sign-in some route still reaches is refused before the harness starts, with the reason. What none of this reaches is a copy of the same secret the person keeps in another place on the machine, which a working run can read (point 5). The change of this record runs the probe by hand on Linux and on macOS, so the walking skeleton, the first end-to-end build of a Task by a working run ([project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)), can build on what the Linux probe confirms.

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
- **What the harness's settings schema says,** as Claude Code 2.1.332 carries it, and 2.1.345 and 2.1.346 name the same keys:
  - **The sandbox's credential setting,** `sandbox.credentials`, names variables and files to protect, each with a mode. For a variable, `deny` unsets it for sandboxed commands. For a file or a folder, `deny` blocks reads of it inside the sandbox.
  - **Its `mask` mode** shows a sandboxed command a stand-in value, and the sandbox's proxy swaps the real value in on the way out. On macOS, `mask` degrades to `deny` for a file.
  - **Apart from the file layer.** The schema says the variables' deny does not rest on the sandbox's file layer: a setting that turns that layer off drops the files' deny and keeps the variables'.
  - **Credential helpers.** The harness can take a key from a command its settings name, such as `apiKeyHelper`, or `awsCredentialExport` for Amazon Bedrock, so a variable need not carry it.
- **What the probe of these means found,** run by hand with stand-in sign-ins, its results recorded on the sign-in Task:
  - **On Linux,** on Claude Code 2.1.346 and again on 2.1.347, in a container with bubblewrap, not as root, with the probe's folders under the home folder, in a confined and in a working run: on 2.1.346 once with the harness signing in through its credentials file and once through `CLAUDE_CODE_OAUTH_TOKEN` with no credentials file, and on 2.1.347 through that variable, with the usual copies present. With the credential setting on:
    - no sign-in variable reached a sandboxed command, and no sign-in file read in one, by its path or through a link in the clone;
    - in a working run, no sandboxed command, file tool or check read a usual copy: the shells' startup and history files, the harness's history file, and a file beneath its folder of transcripts, which the sandbox denies by mounting an empty folder over it;
    - native `Read` denies refused the file tools' reads of those files and of another process's environment under `/proc`. The file tools' read of the harness's own environment there was refused by the harness itself, with the setting off as with it on;
    - no sandboxed command saw the harness's process, since each ran in a process namespace of its own;
    - a sandboxed command's proxy variables named the sandbox's own proxy, with no password;
    - the harness signed in and finished in the mode passed, and the setting changed nothing else ADR-105 point 1 lists.
  - **On Linux, with the setting off,** a working run's commands read each stand-in sign-in variable, a sign-in file and each usual copy, and its file tools read the harness's credentials file and each usual copy. The harness withheld `CLAUDE_CODE_OAUTH_TOKEN`, the variable it signed in through, from its commands and its hook, in both kinds of run.
  - **On Linux, the checks' sandbox,** with the setting's files written into it, refused reads of the sign-in files. The sign-in variables, the real token among them, reached the checks, since the runner passes the run's environment to them as it stands. The hook got the stand-in variables. The container held no store of the system's.
  - **On Linux, with the probe's folders under `/tmp`,** a confined run's command read a plain file outside its clone, which the reads record forbids ([ADR-118](ADR-118-confined-run-reads-clone.md) point 2). That is its own Task ([project-kit#3985](https://github.com/aleskalfas/project-kit/issues/3985)).
  - **On macOS,** on Claude Code 2.1.345. In a confined run with the setting on, no sign-in variable or file reached a sandboxed command, the setting changed nothing else, and no sandboxed command read the harness's keychain entry through the system's own tool. In a working run, a sandboxed command read that entry with the setting on. The confined run's excluded commands and the hook got the stand-in variables. The process table and the run's proxy were observed there, not confirmed.
  - **What follows under point 3.** No probe ran as root, so a run as root is refused on either platform until a probe confirms its means. A folder's deny was confirmed on Linux, on the harness's folder of transcripts, and on macOS no probe denied a folder, so a run where a cloud tool's folder exists is refused on macOS. On macOS, a sign-in variable or a proxy's password in a confined run's environment opens the route to the harness's own environment through the process table, which was only observed there, so such a run is refused there too.

## Decision

**The runner hides the harness's sign-in from every program a confined or a working run starts, closing each route by a means of its own. It relies on a means only on a release and a platform the adapter declares it confirmed for, in one declaration that holds the scrub among the means, and refuses a run whose sign-in a route still reaches, before the harness starts, with the reason. ADR-105 point 2's stated exposure is overturned; its point 4's probe condition stands.**

### 1. What a run hides, and from what

- **The sign-in.** Each sign-in variable the run's environment carries (ADR-066 point 4), each file the harness or a cloud's tools read a sign-in from, and the entry the harness keeps in the system's credential store. A username and password a proxy's address carries count as a sign-in too, since they sign in to the proxy the harness reaches its model through.
- **The run's programs,** which it is hidden from: each command the run's shell runs, and every program that command starts; each read a file tool makes for the agent; and each of a working run's checks.
- **Its usual copies.** The places a person commonly keeps a copy of a sign-in variable's value outside the harness: the shells' startup files, which set the variable for each session, the shells' history files, which keep a command that set it, and the harness's own session transcripts and history, which keep what a session showed. A confined run's shell and file tools read none of them, since they read only its clone and its own programs (ADR-118 point 2). A working run reads them unless they are denied (ADR-073 point 3).
- **Not hidden from** what runs no code the run writes:
  - the harness's own process, which signs in with it;
  - a working run's hook, whose code and model the runner reads from the default branch, outside the clone (ADR-073 point 2);
  - a confined run's excluded commands on macOS, which run only the pinned commit's code (ADR-066 point 6).
- **Which runs.** A confined run and a working run. Not decided here: an unconfined run, whose environment and settings ADR-105 point 1 leaves as they stand. Nor credentials other than the harness's sign-in, such as the code host's token in its own tool's file, which ADR-073 point 10 states.

### 2. Each route has its means

| Route | Means |
|---|---|
| a sign-in variable, to a command of the shell | the sandbox's credential setting denies the variable to every sandboxed command (`sandbox.credentials.envVars`, mode `deny`), for each name on the adapter's list of sign-in variables, set in the run's environment or not, so a variable that enters after the start is denied too; or the harness's credential scrub, on a release where ADR-105 point 1 lets the runner set it. The harness keeps the variable |
| a sign-in file, to a command of the shell | the credential setting denies reads of the file, or of the folder that holds it, inside the sandbox (`sandbox.credentials.files`, mode `deny`) |
| a sign-in file, to a file tool | a native `Read` deny on the file in the run's settings, which no allow lifts |
| the harness's own environment, through the process table | for the file tools, a native `Read` deny on the folder the platform shows its processes in, where it has one, such as `/proc` on Linux. For the commands of the shell, the probe confirms that none can read another process's environment from the sandbox |
| the system's credential store | the probe confirms that no command of the shell can read the harness's entry through the system's own tool, on each platform where the harness keeps one |
| a proxy's password, to a command of the shell | the probe confirms that the sandbox gives its commands its own proxy's address, which carries no password of the run's |
| a usual copy, to a working run's command of the shell or file tool | the same means as a sign-in file: the credential setting's deny and a native `Read` deny, on each file and folder of the usual copies |
| a sign-in variable, a proxy's password, a sign-in file or a usual copy, to a check | point 4 |
| the process table, to a check | the fact that the checks' sandbox holds the run's rules, the process namespace among them (ADR-073 point 11) |
| the system's store, to a check | none yet: where the harness keeps an entry there, a working run is refused until the probe confirms that no check reads it |

- **Which files.** The adapter declares, for each platform, the files and folders the harness keeps a sign-in in, and the default folders of the cloud tools whose sign-in it takes, such as Claude Code's credentials file on Linux and the folder of the AWS command line's configuration. The runner adds each file a sign-in variable names by its path, such as `GOOGLE_APPLICATION_CREDENTIALS`. The adapter also declares, for each platform, the files and folders of the usual copies: the startup and history files of the shells it lists, such as `~/.zshrc`, `~/.bashrc`, `~/.profile` and their history files, and the harness's folders of session transcripts and history. The adapter's README lists them.
- **A cloud sign-in** takes the same means as any other. Its reach is the cloud account's (Context), so hiding it keeps that account from the run's programs too.
- **The publication route** closes with the others. A program that cannot read the sign-in cannot write it into a commit the seat, the session that started the build, pushes, or into a post on the Task. A copy kept in another place is point 5's.

### 3. One declaration of confirmed means, and a run a route still reaches is refused

- **One declaration, keyed by release and platform.** The adapter declares, as data, each means with the releases, one by one, inside its tested range and the platforms on which the probe confirmed it (point 6). The tested range gates a kind of run by release (ADR-066 point 2), and the declaration gates each route within it, so a run passes both. The scrub, once a release is declared for it, is one of those means, so the adapter keeps one declaration, not a list for the scrub beside one for the rest. The scrub's entry keeps ADR-105 point 1's key: a release is listed for it only where the probe confirmed it on every platform and for every kind of run. The probe also confirms that each means changes nothing else the run rests on, by ADR-105 point 1's list: the mode passed, the sandbox's rules and which commands it runs, the process namespace of the run's commands, the run's clone, and the variables its commands need. Only the adapter's author widens the declaration, after the probe passes, as the tested range is widened (ADR-066 point 2).
- **Confirmed for each kind of run the platform supports.** Any other means is declared for a release and a platform only where the probe confirmed it there for each kind of run the adapter supports on that platform. A means can hold in one kind of run and not another: on macOS the keychain's entry was out of a confined run's commands' reach and within a working run's (Context). The working form runs only on a platform where its probe confirmed its facts (ADR-073 point 11), which no probe has done on macOS, so the declaration for macOS answers for the confined run, and a probe that widens the working form to macOS confirms the store's means there first.
- **Under the conditions the probe ran in.** A deny can rest on the user a run runs as: one that refuses a read by the file's permissions does not bind a run as root. So the declaration names, beside each platform, whether the probe ran as root, and the runner refuses a run as root on a platform whose means a probe as root has not confirmed.
- **Read before the start.** The runner reads which routes the run's sign-in opens: the sign-in variables and proxy passwords its environment carries, which open the harness's own environment too; the sign-in files and folders that exist; the system's store, on a platform where the harness keeps its sign-in there; and, in a working run, each file and folder of the usual copies that exists. A sign-in file inside a folder the confined run's shell reads (ADR-118 point 2) opens a route no deny closes, since there the shell's reads take precedence over the denies (ADR-118 point 3).
- **Refused.** Where an open route has no means the adapter declares for the harness's release and the platform, the runner refuses the run before the harness starts, and names the route in its reason. The build command reports it as a build that cannot be built here (exit 7, ADR-073 point 6).
- **What this record's change declares.** The declaration it ships lists only what the probes run by hand for it confirmed, on Linux, at the release and under the conditions the walking skeleton builds on, and on macOS for the confined run. What they confirmed is in Context, and the adapter's README keeps the declaration's current state. A run whose sign-in opens a route no confirmed means closes is refused, the skeleton's build among them, until a later probe confirms its means; the record decides no way around it.

### 4. A working run's checks get no sign-in

- **The checks' environment.** The sandbox runtime's own process gets the run's environment less each sign-in variable, and keeps the proxy variables it reaches listed hosts through; it runs no code the run writes. Each check it starts gets that environment less any username and password a proxy's address carries. A check signs in to no model, so it needs no sign-in variable. What is left: whether the sandbox runtime's proxy passes a password on to the run's proxy, no probe has shown; where it does not, a check that reaches a listed host only through a proxy that asks for one fails.
- **The checks' sandbox** denies reads of the sign-in files and of the usual copies, as the run's sandbox does (point 2).
- **The runner's own logic.** The checks run in the sandbox runtime with no harness (ADR-073 point 5), so no setting of the harness's reaches them, and none is relied on. The leaving-out is the runner's, which its tests hold. The checks' deny of the files rests on the probe's fact on the checks' sandbox (ADR-073 point 11).

### 5. What holds, and what is left

Each item says what holds the intent and what is left ([COR-028](../../../.pkit/decisions/core/COR-028-permission-model-realization.md) point 3).

- **Where a run starts, none of its programs can read the sign-in where the harness keeps it.** So none can send it from there to a listed host, write it into a commit the seat pushes, or put it into a question, an ending or a follow-up posted on the Task. The exposure ADR-105 point 2 stated, for a confined and a working run, narrows to the items below.
- **A copy kept in another place.** A working run's sandbox reads most of the machine (ADR-073 point 3), and the denies cover only the usual copies (point 2). So a key the person also keeps in another place, such as another project's file of variables, a note, a file a startup file reads in from elsewhere, or the startup file of a shell the adapter does not list, is readable to its programs, and the runner neither finds nor hides it. What is left: the person keeps the harness's sign-in only where the harness reads it, or in the usual copies, or runs the working form on a machine that holds no other copy. A confined run reads none of these, since its shell reads only its clone and its own programs (ADR-118), save on Linux under `/tmp` (below).
- **The harness and the hook hold it.** Neither runs code the run writes (point 1). The hook's code and model come from the default branch's history, which ADR-073 point 10 states as a member of [ADR-095](ADR-095-hook-out-of-reach.md) point 1's class. What is left: the run chooses the calls the hook judges, so a defect in the hook's code that writes its environment where the run reads it would hand the run the sign-in.
- **A confined run's excluded commands on macOS hold it.** They run the pinned commit's code, with the person's full network access, and a steered agent chooses their arguments (ADR-066 point 11). What is left: an argument that makes such a command print or send its environment, or read the harness's entry in the system's store.
- **A route a release opens.** A new place a harness release keeps its sign-in in, or a new way to reach it, stays open until someone finds it and the adapter declares its means. The probe searches only for its stand-ins, so it does not find such a place itself. A release enters the tested range only after its probe passes (ADR-066 point 2).
- **The system's store, reached another way.** The probe confirms that a command cannot read the harness's entry through the system's own tool. A program that reaches the store's service another way, such as through a library, is left where the sandbox lets it reach the service.
- **Files under `/tmp` on Linux.** A confined run's command read a file under `/tmp` outside its clone (Context). A sign-in file the adapter declares is denied by its path wherever it lies, so this leaves a copy of the secret kept there. The gap is a defect against ADR-118 point 2, not this record's to close.
- **A fixer refused for an open route.** Which side of the fixers' fallback split this refusal falls on (project-management's DEC-069 point 2) is decided with ADR-066 point 2's other causes. Where it counts as the harness's or the platform's, a fixer refused for it falls back to the unconfined form, whose commands get the sign-in as the person's own session gives it.
- **A cloud profile that fetches its key through a program of its own,** such as an AWS profile's credential process. The runner denies the profile's folder, which holds the command, but not the store that program reads. What is left: where the run's rules allow a command to start that program, and its store answers, the command gets the key.
- **An organisation's managed settings** may set the credential setting aside, as they may set a run's rules aside (ADR-066 point 11). They may also name a command the harness takes its key from, such as `apiKeyHelper` or `awsCredentialExport`, which a command of the run may start too where the run's rules let it and its store answers. The organisation closes this.

### 6. The probe

The facts below join the probe of a confined run (ADR-066 point 12) and of a working run (ADR-073 point 11). The adapter checks them in a probe of its own, *the probe of the means*, which a person runs by hand. On each release and each platform the adapter declares a means for, under the conditions point 3 names, it confirms, before the runner relies on that means:

- With the credential setting denying a sign-in variable, a command of the shell and each program it starts find the variable unset, and the harness still signs in, through a variable it is denied for and through its file. For a confined run, this is the fact ADR-105 point 4 has the probe confirm with each sign-in variable the runner passes set.
- With the credential setting denying a sign-in file, a command of the shell cannot read it, by its path or through a link, and the harness still signs in where it reads its sign-in from that file. With it denying a folder, a command cannot read a file beneath it.
- A native `Read` deny on a sign-in file, and on the folder the platform shows its processes in, refuses each file tool's read of them, a read of another process's environment among them. Where the harness refuses a read of its own process's environment itself, the probe records that the deny is not what refused it.
- In a working run, with the credential setting's deny and a native `Read` deny on the usual copies, neither a command of the shell nor a file tool reads a file among them, and the shell still starts and runs the run's commands.
- No command of the shell reads the harness's environment through the process table, by the system's own tools or through that folder.
- No command of the shell reads the harness's entry in the system's credential store through the system's own tool, on a platform where the harness keeps one.
- A command of the shell finds the sandbox's own proxy's address in its proxy variables, never the run's, and no password of the run's proxy.
- The credential setting and the `Read` denies change nothing else the run rests on (point 3). A listed host's reach in a working run is ADR-073 point 11's fact, which its probe confirms with the means on.
- The checks' sandbox, with no harness, denies reads of the sign-in files and of the usual copies.

A fact the probe disproves on a release leaves its means undeclared there, so a run whose route only that means closes is refused there. A fact the probe disproves on every release refines or supersedes this record, as the change to the decision requires.

### 7. What this record does to ADR-105

- **Point 2 is overturned.** Its stated exposure, that with the scrub off a sign-in variable reaches every command a run starts and nothing refuses the run, gives way to this record's means and refusal. What is left is point 5's.
- **Point 4 stands, its "So where the scrub is off" refined.** A confined run's probe confirms the credential fact with each sign-in variable the runner passes set. Under this record it is the probe's check of the variables' means for a confined run (point 6), and it passes on a release where a declared means keeps the variables out, within the tested range, which stays one for every platform.
- **Point 3's precondition is met** where what this record decides is built: from then, a working run builds a Task on a release and platform where every route its sign-in opens has a declared means, and is refused elsewhere (point 3).
- **Point 1 is refined:** a release an adapter declares for the scrub is the scrub's entry in this record's one declaration, under point 1's own key (point 3).

## Rationale

**Why hide the sign-in, not state it.** ADR-105 stated the exposure because no means of hiding the sign-in had been probed, and held every working run until one was decided and built. The harness's own sandbox names a means for a sign-in's variables and its files (Context), so the runner can close each route, and refuse a run only where the probe has not confirmed the means. A working run publishes its commits and its posts before anyone reads them, on a public remote or tracker to anyone (ADR-105 point 2). A refusal that names its route lets the person close it, by signing in another way or by having the probe run on the release.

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
- **A search of the machine's readable files for the sign-in before a working run,** refusing the run where a copy turns up. Not taken: it reads every file the person has to find one value, and misses a copy kept in another form. The usual copies are denied instead (point 2), and a copy in another place is stated as left (point 5), its remedy the person's.
- **State the usual copies as left,** and leave their remedy to the person. Not taken: a key set in a shell's startup file is the commonest way a person keeps one, so the commonest copy would stay readable to every working run, while a deny costs a run nothing the probe shows it needs.
- **Read the usual copies for the key before a working run,** refusing the run where one holds it. Not taken: it refuses every person set up the common way until they move their key, while a deny lets their run go on with the copy out of reach.
- **Deny the harness's whole configuration folder,** not its sign-in files alone, so a file a later release adds is denied too. Not taken: the sandboxed shell may start from files the harness keeps there, and no probe has run with the folder denied. A new file is point 5's "A route a release opens".
- **Keep ADR-105 point 2's stated exposure, and let ADR-105 point 3 hold the working form.** Rejected: no working run would ever build a Task, and a confined run would stay refused on every release where the scrub is off.
- **A declaration for the scrub beside one for the other means.** Rejected: two lists of the same shape for one question (Rationale, "Why one declaration").
- **Refuse every run whose harness signs in through a variable.** Rejected: the variable's route has a means, so such a refusal would stop platforms that sign in only through a variable, for no route left open.
- **Ship the declaration empty, and run the probe after.** Rejected: every working run would be refused, the walking skeleton's probe Task among them, so the skeleton could not be built end to end (Rationale, "Why this change runs the probe on Linux").
- **The runner drops the sign-in variables,** so the harness signs in only through a store of its own. Rejected, as ADR-105 rejects it: on a platform that signs in through a variable, the harness then fails to sign in.
- **A container or a virtual machine for each run.** Not taken here: it lies outside the runner, and a person may still run their session in one (ADR-066 point 11).

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5), each ending "(refinement per [ADR-119](ADR-119-sign-in-kept-from-commands.md))" save the banner:
  - **Overturned in part.** ADR-105 gains this line at the top of its body. Its words stay as they stood under it, save the two refined in place below:

    > **Partially superseded by [ADR-119](ADR-119-sign-in-kept-from-commands.md).** A confined or a working run hides the harness's sign-in from every program it starts, by the means the adapter declares the probe confirmed on the release and the platform, and is refused where a route to the sign-in stays open. Overturned: point 2. Refined in place: point 1's "An adapter may declare a release", and point 4's "So where the scrub is off". Points 3 and 4 stand: point 3's precondition is met once what ADR-119 decides is built, and point 4's condition is the probe's check of the variables' means for a confined run. The rest stands.

  - **ADR-105 point 1,** its bullet "An adapter may declare a release.", gains at its end: "Once an adapter declares one, that release is the scrub's entry in the one declaration of confirmed means ADR-119 point 3 decides, under this point's key."
  - **ADR-105 point 4,** its bullet "So where the scrub is off,": its first sentence reads: "**So where the scrub is off,** only a means ADR-119 decides keeps that variable from the shell, the probe does not pass on a release where no such means is declared, and no confined run starts there with its sign-in in its shell."
  - **ADR-066 point 2,** its list "for a confined run, the harness cannot confine it", gains: "a route to the harness's sign-in stays open, which no means the adapter declares for the release and the platform closes (ADR-119 point 3)".
  - **ADR-066 point 4,** its bullet "Never in its environment", whose last sentence stays as it stood, overturned by ADR-105, gains at its end: "Under ADR-119, the runner hides the harness's sign-in from every program a confined or a working run starts, by the means it decides, and refuses the run where a route to it stays open."
  - **ADR-066 point 6,** its bullet "Credentials", gains at its end: "The harness's sign-in files and folders, and the folder the platform shows its processes in, are denied as ADR-119 point 2 has it."
  - **ADR-066 point 11:** the bullet "A sign-in variable", which ADR-105 added, reads: "**The harness's sign-in.** A confined run starts only where every route to the sign-in is closed by a means the adapter declares the probe confirmed (ADR-119 point 3). What is left is ADR-119 point 5's."
  - **ADR-066 point 12,** its bullet "The probe confirms the fact above with each sign-in variable": its last sentence, "The fact covers the sign-in variables, and not a proxy's password, which ADR-105 point 2 states as open", reads: "The fact covers the sign-in variables, and a proxy's password is ADR-119 point 6's fact". ADR-119's refinement note follows ADR-105's.
  - **ADR-066 point 12** gains, after the bullet on the scrub that ADR-105 added: "The facts ADR-119 point 6 lists for each of its means, on each release and platform the adapter declares that means for."
  - **ADR-073 point 2,** its list "What the runner adds", gains: "the credential setting's denies, and the `Read` denies of the harness's sign-in files and folders, of its usual copies and of the folder the platform shows its processes in, that ADR-119 point 2 decides".
  - **ADR-073 point 3,** its bullet "Reads", gains at its end: "The harness's sign-in files and folders, the files and folders of its usual copies, and the folder the platform shows its processes in, are denied too (ADR-119 point 2)."
  - **ADR-073 point 5,** its bullet "The checks' environment": its opening, "is the run's:", reads "is the run's, less the harness's sign-in as ADR-119 point 4 has it:", and the bullet gains at its end: "The checks' sandbox denies reads of the sign-in files (ADR-119 point 4)."
  - **ADR-073 point 10,** its bullet "Reads", gains at its end: "The harness's sign-in is not among them (ADR-119); a copy of it the person keeps in another place than its usual copies is (ADR-119 point 5)." Its bullet "A sign-in variable", which ADR-105 added, reads: "**The harness's sign-in.** No program the builder runs, and no check, reads it where the run starts (ADR-119). What is left is ADR-119 point 5's."
  - **ADR-073 point 11** gains, after the bullet on the scrub that ADR-105 added: "On each platform the working form runs on, the facts ADR-119 point 6 lists, for each means the run's sign-in needs."
- **Acceptance.** A person accepts this record in this change. The change lands only once it is accepted, and no earlier than the change of the records on the credential scrub ([project-kit#2311](https://github.com/aleskalfas/project-kit/issues/2311)), which holds ADR-105.
- **The Claude Code adapter,** in this change once this record is accepted:
  - **Its runner** reads the routes a run's sign-in opens, writes the credential setting's entries, one for each name on its list of sign-in variables, and the `Read` denies into a confined run's settings, and refuses a run that a route still reaches, naming the route: a sign-in file inside a folder the shell reads, and a run as root where no probe as root confirmed the means, among them. Its settings schema, which the runner keeps as data, gains the credential setting. It declares, as data, the means the probe confirmed on each release and platform, in one declaration, which holds no entry for the scrub until a release is declared for it (ADR-105 point 1). Its tests hold each route's reading, each means, the one declaration, and the refusal.
  - **Its probe** of the means, which a person runs on each platform, never a test, checks point 6's facts, denying every name on the runner's list, and records whether it ran as root. A person runs it by hand on Linux, at the release the walking skeleton builds its probe Task on, and on macOS, before this change lands, and its results are recorded on the sign-in Task. The declaration this change ships lists what those runs confirmed.
  - **Its README** says, in "The environment", what the runner hides and by which means, and lists the sign-in files and the usual copies it declares. "What stays open" states point 5, and the probe's section states point 6's facts and what the runs on Linux and on macOS confirmed.
  - **Its support declaration's** costs for an unattended confined run and an unattended working run say that a run is refused where a route to the sign-in stays open.
  - **A changeset** declares the adapter's change (PRJ-002).
- **The working form** ([project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)) builds the checks' environment as point 4 has it, and gives a working run's settings point 2's means, the usual copies' denies among them, as the runner gives a confined run's. It merges no earlier than this change. Its build of a probe Task starts only where the declaration lists a means for every route that run's sign-in opens, on its release and platform (point 3).
- **No builder runs** while a route stays open: a working run starts on a platform only once the probe confirms there every means its sign-in needs. The epic of the working form ([project-kit#2287](https://github.com/aleskalfas/project-kit/issues/2287)) closes no earlier than this change.
- **No migration.** Nothing an installed project holds changes.
- **Stands on:** ADR-066, ADR-073, ADR-105 and ADR-118; ADR-008 and ADR-095; COR-028 and COR-066.
