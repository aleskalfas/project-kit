---
id: ADR-066
title: Commands start agents only through the adapter's runner
status: accepted
date: 2026-10-18
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

> **Partially superseded by [ADR-102](ADR-102-reviews-in-own-clone.md).** In a seat's clone, each reviewer works in a clone of its own, which the backbone's run command makes from the code host at the default branch's head, and the runner holds that run to the snapshot that binds the seat's clone. Overturned, so far as they reach a review in a seat's clone: point 9's "That folder is the person's checkout for a review", point 10's "**The review command's runs** work in the person's checkout.", and point 11's "A reviewer runs in the person's checkout, and may write there." Refined in place: points 1, 2, 9, 10 and 11. The rest stands.

> **Partially superseded by [ADR-105](ADR-105-credential-scrub-where-confirmed.md).** The runner sets the harness's credential scrub for a confined run only on a release where the probe confirms that it changes nothing else the run rests on, and the probe confirms, with the sign-in variables set, that the credential variables do not reach the run's shell. Overturned: point 4's "The harness's own scrub keeps credential variables from every process it starts." Refined in place: the Context's sentence on what the confined form needs, and points 11 and 12. The rest stands.

> **Partially superseded by [ADR-130](ADR-130-copies-for-judging.md).** Overturned: for a landing run, point 9's "That folder is the person's checkout for a review", point 10's "work in the person's checkout" and point 11's "A reviewer runs in the person's checkout, and may write there". For the clones of ADR-130, point 11's "lies outside every realized folder" and "out of the default reach" and the Rationale's "Why a clone that shares nothing, outside every working tree".

## Summary

**In plain terms:** some commands start an agent that nobody can answer during its run. The review command starts reviewers, and the drift command starts fixers ([project-management:DEC-056-drift-fixers]). The review command calls the `claude` command line itself, and no record says how it should.

Under this record, no command calls a harness. A command asks the backbone to run an agent, and the backbone starts the runner the project's adapter registers. The runner starts the harness. Where no adapter registers a runner, no agent starts, and the command says why.

A run that builds no Task takes one of these forms:
- **Unconfined,** the form the review command's runs take. The run takes the person's and the project's settings, in the mode they or the harness choose.
- **Confined,** as DEC-056 point 5 decides it (#2225):
  - Each runs in a fresh clone of the repository at a pinned commit, and its shell writes only the run's own workspace.
  - It loads none of the person's or the project's settings, and no agent definition the runner has not checked.
  - Its rules are denies in the permission model. The harness holds them by allowing only what proposing needs, and refusing the rest without asking.
  - The operating-system sandbox bounds its shell, and no network host is allowed.
  - After the run, the backbone checks the clone, and only then hands back the run's files.
- **Looking,** for eyes on a stranger's file: one tool, which opens a file, and one folder, which holds the files its command handed over (refinement per [ADR-132](ADR-132-looking-run.md)).

A drift command's run takes the form [project-management:DEC-069-when-fixers-start] decides. Its unconfined run works in a clone the drift command makes at a pinned commit, never in the person's checkout.

No run, confined or not, is passed a flag that bypasses permissions. The review command's runs keep today's shape until a record decides otherwise, so they are not confined. What the harness cannot hold is stated, not hidden (point 11).

## Context

Two commands start agents that nobody can answer during a run, so the runner has earned a home of its own ([COR-007](../../../.pkit/decisions/core/COR-007-pattern-extraction.md)).
- **The review command** runs each required reviewer as `claude -p <brief> --agent <name>`, with `--effort` where one is set. It runs in the person's checkout, under a wall-clock limit. Nothing confines the run, and the tie to `claude` sits in a capability's script that no record decided.
- **The drift command** starts the fixers the person granted, each bounded (DEC-056 points 3 and 4). A drift command's run takes the form DEC-069 decides.

DEC-056's Implications leave three things to the methodology's architecture decisions:
- where the runner lives
- how the adapter realises each part of point 5, and the shape the permission model gives a rule scoped to a run
- what the permission layer sees, and the check after each run

The design was worked out in the retired note `2026-10-18-drift-starts-fixer`, and DEC-056 governs where the two differ.

**The permission layer and the backbone today:**
- The permission model is the harness-neutral truth, and each adapter realises it ([COR-028](../../../.pkit/decisions/core/COR-028-permission-model-realization.md) point 2).
- The Claude Code adapter's permission hook fails open. So a deny that must hold also sits in the harness's native rules ([ADR-002](ADR-002-permission-realizer-ownership.md) point 3).
- The hook judges the subject a call's `agent_type` names. Without one, it reads the `agent` key in `.claude/settings.json`, and then falls back to `operator` (the permissions README, "Default-agent subject resolution").
- The OS sandbox bounds what a shell reaches, and the hook does not ([ADR-004](ADR-004-autonomy-intent-confinement.md)). On macOS, `uv` cannot run inside it, so `pkit` runs outside it while the installed `uv` needs that ([ADR-014](ADR-014-macos-sandbox-platform-stance.md) and [ADR-027](ADR-027-required-sandbox-exclusion-auto-apply.md)).
- A capability or an adapter registers the commands the backbone may run in its package's `commands:` tree. The backbone has one lookup of that tree, and one bounded run with a policy for each kind of command ([ADR-057](ADR-057-backbone-engines-and-command-limits.md) point 5).

**What the harness does, as observed** in Claude Code's `claude --help` (2.1.302) and its documentation on 18 October 2026. A probe confirms these facts on a harness release before a confined run starts on it (point 12).
- **Configuration:**
  - `--settings` adds settings for one session. Its lists merge with the settings files' lists, and do not replace them.
  - `--restricted` loads only the admin-managed settings and `--settings`, and `--setting-sources` can leave out each settings file. Admin-managed settings always apply.
  - A `-p` run skips a settings value it rejects, and runs on with the rest.
  - A `-p` run in a folder nobody trusted still runs the project's hooks and its MCP servers.
  - An agent's definition can carry hooks, MCP servers, a permission mode and memory. A definition passed with `--agents` runs its hooks with no trust step. A skill can approve tools for itself.
- **Permissions:**
  - A hook's allow approves a call no rule allows. A deny rule refuses the call, whatever a hook answers.
  - `dontAsk` refuses every call that would ask. Reads in the working folder and the harness's own read-only commands still run with no rule.
  - `auto` lets a classifier approve calls, and `acceptEdits` approves edits and common filesystem commands. `bypassPermissions` skips the checks.
  - A `-p` run with no mode passed may start in `auto`, or in a mode the user's settings set.
- **The sandbox:**
  - It wraps shell commands only. The harness itself, its file tools, hooks and MCP servers run outside it, hooks and servers with the person's full access.
  - A sandboxed command writes its working folder and a per-user temp folder. In a linked worktree, it also writes the repository's shared git folder. It reads most of the machine.
  - `autoAllowBashIfSandboxed` is on by default, and approves every sandboxed command with no rule.
  - An excluded command runs outside the sandbox with full access. The documentation warns that an exclusion covering a script the agent can change lets the agent run that script outside.

**What the probe found** on Claude Code 2.1.310 (#2225). With its scrub of credential variables on, the harness forced a confined run out of `dontAsk`. It also loaded three built-in plugins that the run's settings did not name. The confined form needs both credentials kept from the run's shell (point 4), whatever keeps them out, and `dontAsk`, which refuses what no rule allows (refinement per [ADR-105](ADR-105-credential-scrub-where-confirmed.md)).

## Decision

**A command starts an agent only through the backbone, which starts the runner the project's adapter registers. The review command's runs take the unconfined form, and a drift command's run takes the form DEC-069 decides. A confined run loads only its own settings and a checked agent definition, and the harness refuses whatever those settings do not allow. Its shell writes only its workspace, its rules are denies in the model, and no run is passed a flag that bypasses permissions. A looking run holds one tool, which opens a file, and one folder (refinement per [ADR-132](ADR-132-looking-run.md)).**

The points:
- Points 1 and 2 place the runner, and set what crosses its boundary.
- Points 3 to 8 confine a run: its settings, the bypasses it never gets, its rules in the model, its sandbox, its clone and check, and the marker every run carries. A third form, the working run that builds a Task, keeps most of them and replaces the workspace with a clone it may edit (refinement per [ADR-073](ADR-073-builder-runs.md) point 4). The looking run, which holds no shell and so needs no sandbox, clone or check, keeps what [ADR-132](ADR-132-looking-run.md) point 2 names (refinement per [ADR-132](ADR-132-looking-run.md)).
- Points 9 and 10 say what the permission layer sees, and what a run in the unconfined form gets.
- Points 11 to 13 state what stays open, the probe, and the harness requirement.

### 1. The runner is a command the adapter registers, and the backbone runs it

- **The adapter holds the tie to the harness.** Starting an agent turns harness-neutral content into one harness's terms, which is an adapter's work ([COR-005](../../../.pkit/decisions/core/COR-005-bundle-pattern.md) and [COR-013](../../../.pkit/decisions/core/COR-013-agent-architecture.md)). DEC-056 point 5 already puts the realisation of a run's rules there.
- **Registered, not found by file name.** The adapter registers its runner in its package's `commands:` tree, under one fixed reference. The backbone finds it with its one lookup, and runs it as a process with a policy for agent runs (ADR-057 point 5). No backbone code imports the adapter's ([ADR-003](ADR-003-permission-core-code-home.md)).
- **Reached through one backbone command.** A capability never calls a harness, and never looks for an adapter. It asks the backbone's run command to run an agent. The run command also has a call that starts no agent, and is no run, so point 2's lists for a run do not bind it, by which a command of a build asks it to find and end what is left of that build's runs, to name what the latest of their records names, and to take a command's word given after the run (refinement per [ADR-100](ADR-100-runs-in-seat-clone.md)).
- **What the backbone's run command does:**
  - it refuses inside a run (point 8)
  - it makes, fills and removes a looking run's folder (refinement per [ADR-132](ADR-132-looking-run.md))
  - it makes, checks and removes a confined run's clone (point 7), and makes, checks and keeps a working run's for its caller (refinement per [ADR-073](ADR-073-builder-runs.md) point 1)
  - it makes, records and removes a reviewer's clone, and the folder that holds its run's rules, removing a clone a killed review left only once the process its record names reads as ended, and keeping it where the backbone cannot tell (refinement per [ADR-102](ADR-102-reviews-in-own-clone.md) and [ADR-103](ADR-103-process-liveness-reading.md)). It makes and removes a landing run's clone, and runs the component's command there (refinement per ADR-130)
  - it reads the run's rules from the clone, and projects them through the shared decision core (ADR-003). For a working run it reads them, the hook, the model, the definition and the runner itself from the default branch's head the caller names, never from the clone (refinement per [ADR-073](ADR-073-builder-runs.md) point 2)
  - for a confined and a working run, it composes the carried rules and passes them to the runner (refinement per [ADR-123](ADR-123-unattended-run-carries-rules.md) point 2)
  - it judges which allowed commands the platform requires outside the sandbox, by ADR-027's test (point 6)
  - it runs the runner a confined run's clone registers, from the clone's root. For an unconfined run whose folder is a project's root, such as a review's in the person's checkout or a drift command's clone, the backbone runs the runner that project registers, from that folder. For any other folder, the runner of the project the command runs in.
  - where the caller of an unconfined run asks for the person's local settings, it names the checkout the command runs in to the runner, as the one they come from. For the clones of ADR-130, the local settings come from the main checkout, not the checkout the command runs in (refinement per ADR-130)
  - it keeps its record of each working run, kept apart for each run, keeping the harness session's id, and removed with the run's clone on the word of the hand-back that brought that clone's commits back, its commit a run ended built at kept, from the word of the run's caller, only while a hand-back may still bring it back, and cleared on the word of whatever ends the build without moving the branch, at any ending but an exit 9 that leaves the build waiting on its hand-back (ADR-073 points 6 and 8), before it posts its event: a hand-back that ends at exit 5 or is given up, a recovery that marks the build lost, and a recovery that finds the Task's branch already at the commits the build's state names (ADR-073 point 5), and it sets a latest record aside on a person's word, keeping the file (refinement per [ADR-100](ADR-100-runs-in-seat-clone.md) and [ADR-133](ADR-133-held-builds-freed.md) point 4)
  - in the call that starts no agent, given the clone and the Task alone, it acts on every live record for them, ends nothing of a run whose caller lives or cannot be told ended, nor anything for them while the latest record's caller does or that record cannot be read, counting as ended a caller whose end its record keeps, save one kept on a person's word that reads as running, runs the runner read from the default branch's head each record names, which finds and ends what is left of the run as it finds it before a check, confirming each process by that record, returns what the latest record names, the clone, the branch, the commits and the default branch's head among them, by the order of the ids the backbone gives, and takes each command's word given after the run, a caller's last word and a person's word among them (refinement per [ADR-100](ADR-100-runs-in-seat-clone.md) and [ADR-133](ADR-133-held-builds-freed.md) points 1 to 4)
- **What the runner does,** in its harness's terms:
  - it checks the platform and the harness's version
  - it builds the run's settings and the agent's definition
  - asked, it carries the person's local settings, the file its harness keeps for one checkout out of git, from that checkout into an unconfined run's folder (point 10). Only the runner knows which file holds them.
  - it starts the harness, reads its start report, and ends it at its limit
- **No runner.** Where no registered adapter has one, the run command refuses and names the adapters. The calling command starts no agent and says why. Where more than one has one, it refuses too, until a record says how a project names its harness.
- **What stays with the caller:** which agents start, their briefs, the commit, the bounds of DEC-056 point 4, and what becomes of the run's files. For an unconfined run, the caller also names the folder it runs in, and whether the person's local settings are carried into it. Where that folder is a clone, the caller makes it (point 10). For a run in a reviewer's clone, the run command makes the folder, and the caller names the commit, the remote and the references it fetches (refinement per [ADR-102](ADR-102-reviews-in-own-clone.md)).

### 2. What a caller passes, what it gets back, and when a run is refused

**The caller passes:**
- the agent, by name, and the brief
- for a confined run, the commit, the command whose runs the rules name (point 5), and the folder the run's files go to
- for an unconfined run, the folder it runs in, and whether the person's local settings are carried into it (point 10)
- for a looking run, the files it may open, each with the name it takes in the run's folder (refinement per [ADR-132](ADR-132-looking-run.md))
- for an unconfined run in a reviewer's clone, in place of the folder it runs in, the commit, the remote and the references the clone fetches, and the seat's clone whose snapshot and settings file give the run's rules (refinement per [ADR-102](ADR-102-reviews-in-own-clone.md))
- for a landing run's reviewer, the run's clone, whose settings file gives its rules (refinement per ADR-130)
- for a working run, the repository, branch and commit its clone is made at, the default branch's head its rules are read from, and the file its progress goes to (refinement per [ADR-073](ADR-073-builder-runs.md) points 1, 2 and 5)
- for a working run, also the build's name, its Task in the clone the caller runs in, which the backbone keeps in its record of the run, as it keeps the branch and commit the clone is made at, and, before its own hand-back begins, its word that the run ended built, on which the record keeps the commit the run command's own check of the clone saw at the branch's head as the commit the run ended built at, a run that ended built being one whose ending is built by ADR-073 point 6's precedence (exit 0 or 9): its result built, the clone's check and its checks bearing it out, and no call its own denies refused (refinement per [ADR-100](ADR-100-runs-in-seat-clone.md))
- for a resumed run, which makes no clone, of the bullet for a working run, the default branch's head its rules are read from, the one its build's start event names (ADR-073 point 7), and the file its progress goes to, and none of the repository, branch and commit its clone is made at, which name the clone a run makes; and no clone and no session, the run command resuming the run in the clone, and the session, that the latest record for the build names (refinement per [ADR-100](ADR-100-runs-in-seat-clone.md))
- for a run the review or the drift command starts on the agent's call, the lock of its entry in the register, which the run command holds until it ends and passes to nothing it starts (refinement per [ADR-125](ADR-125-runs-told-by-lock.md) point 1)
- a wall-clock limit, and an effort level where it sets one

**The caller gets back:**
- how the run ended: finished with the harness's exit, could not start, stopped at its limit, or refused, with the reason
- the agent's final message, its own text and no tool's result
- for a looking run, that message only where the harness's report shows that the run did nothing but open its files, or why it is withheld (refinement per [ADR-132](ADR-132-looking-run.md))
- the calls the harness refused, where it reports them
- for a confined run, the run's files as untrusted data, the check's verdict (point 7), and each command the run ran outside the sandbox (point 6)
- for a working run, its kept clone, the check's verdict, the harness session's id, and its progress in the file the caller named (refinement per [ADR-073](ADR-073-builder-runs.md) points 1, 5 and 7)
- for a working run, as the run starts, the path of its progress file, which the run command writes in the run's settings folder under the name the caller gives, the run's id, by which its caller's last word finds its record, and, while the run runs, each process the runner starts, the harness and each check's, by the name the run command gives it from the id the runner reports, each held until the caller has written it into the build's state and lets it go, the run command letting it go only once the caller does, and ending it where the caller's end of the pipe closes (refinement per [ADR-100](ADR-100-runs-in-seat-clone.md), [ADR-103](ADR-103-process-liveness-reading.md) and [ADR-133](ADR-133-held-builds-freed.md) point 2)

**A run is refused before it starts when:**
- the marker of a run is set (point 8), or no runner is found, or more than one (point 1)
- the harness's command line or the agent is not found
- for a looking run, its folder cannot be made, a file handed over is not a regular file, or its agent's definition grants more than the one tool (refinement per [ADR-132](ADR-132-looking-run.md))
- for a confined run, the harness cannot confine it:
  - the harness's version lies outside the range the adapter's author tested the confined form on. Only that author widens the range, after the probe passes on a newer harness (COR-047 point 2).
  - the platform offers no sandbox the harness can use, or the harness cannot run with only the run's settings (point 3)
  - the agent's definition fails its check: a field outside the methodology's shape, a file the deploy would not resolve, or a value the run passes that the deploy would drop (point 3)
  - a deny that binds the run cannot be held natively (point 3)
  - the run's settings fail the harness's settings schema (point 3)
  - the run's rules allow a file tool to read past the clone (point 6) (refinement per [ADR-118](ADR-118-confined-run-reads-clone.md))
  - a folder of the run's own programs, the backbone's code or git's, is the file system's root, holds the person's home folder, or holds, is or lies in the person's checkout, or git's lies in the person's home folder (point 6) (refinement per [ADR-118](ADR-118-confined-run-reads-clone.md))
  - the clone, or the shell's temp folder inside the workspace, cannot be made (points 6 and 7)
  - a route to the harness's sign-in stays open, which no means the adapter declares for the release and the platform closes (ADR-120 point 3) (refinement per [ADR-120](ADR-120-sign-in-kept-from-commands.md))
- for a confined or a working run, every layer's loaded rules cannot be carried whole in the agent's instructions (refinement per [ADR-123](ADR-123-unattended-run-carries-rules.md) point 5)
- for a resumed run, the head its caller passes is not the one the latest record names (refinement per [ADR-100](ADR-100-runs-in-seat-clone.md))
- for a run in a reviewer's clone, the clone or the folder for its rules cannot be made, the pull request's head does not resolve to the head its caller names, the commit holds anything at the workspace's path, the snapshot that binds the seat's clone cannot be used, or the agent's name is one no place ships and the commit deploys no copy of it (refinement per [ADR-102](ADR-102-reviews-in-own-clone.md))

Which of these causes are the harness's or the platform's, for DEC-069 point 2's fallback, is decided with the confined form (#2225). Each refusal names its cause. A start report that does not match the run's settings ends the run at once (point 9). At the wall-clock limit, the runner ends the harness and every process of the run it can reach (point 11).

### 3. A confined run loads only its own settings and a checked definition

- **No settings file of the person's or the project's.** The run loads its own settings and the admin-managed ones, which nothing drops. `--restricted` or `--setting-sources` does this today, and the probe picks which (point 12). So the project's hooks and MCP servers, which run with full access outside the sandbox, never start in a run.
- **The denies of those files come along.** The run's settings carry the deny rules of each settings file the run leaves out. They also carry each deny the model holds for the run's agent or for every agent, the baseline's guardrails among them. A deny the adapter cannot hold natively refuses the run.
- **Held in the harness's native rules, never in a hook.** Native rules fail closed, and the hook fails open (ADR-002 point 3). COR-028 point 2 puts a deny that must hold on such a mechanism.
- **Read at the pinned commit.** These are read from the clone:
  - the run's rules, the project's grants and the catalog
  - the agent's definition, and the overlay that resolves it
  - the candidate exclusions
  - the runner itself, and the deploy's resolution of an agent, which the runner applies
  - every layer's loaded rules files (refinement per [ADR-123](ADR-123-unattended-run-carries-rules.md) point 2)

  A working run reads them from the default branch's head instead (refinement per [ADR-073](ADR-073-builder-runs.md) point 2). A drift command's unconfined run reads the runner, and the deploy's resolution of a shipped agent, from its clone too, since its folder is the clone's root (point 1). So no unmerged change shapes a confined run, a working run, or the agent of a drift command's unconfined run, as DEC-056 point 3 keeps for the agent.
- **A checked agent definition.** The runner always passes the definition itself, with `--agents`. It makes it from the agent's file at the pinned commit.
  - **As the deploy resolves it.** The file is the one the adapter's deploy picks among agents of one name. The overlay is applied. Each storyboard is named by its path from the clone's root, where the run reads it. An agent category in the definition's grant is resolved and checked as the deploy does. Its point's candidates are read through `pkit agents candidates`, run by the resolver through the `pkit` the run command puts first on the runner's path, over the tree the run reads; where the run command could not make that `pkit`, the check cannot tell and the run goes on. So the slot rules are the running backbone's and their inputs the tree's: the pinned commit's for a confined run, the default branch's head for a working run, the clone for a drift command's run or a review's (refinement per [ADR-124](ADR-124-agent-point-candidates.md)).
  - **Refused where the deploy would not carry it.** The run is refused where the deploy would not resolve the file, such as over an overlay category its checks refuse ([ADR-051](ADR-051-process-author-edit-authority.md) and [ADR-052](ADR-052-optional-read-category-empty-tolerance.md)). It is refused too where the deploy would drop a value the run passes, such as a model it does not accept. Nobody watches the run to read the deploy's warning.
  - **Only the methodology's shape.** Every field is one the methodology defines: a field of the front matter it gives its agents and skills ([COR-013](../../../.pkit/decisions/core/COR-013-agent-architecture.md) points 2 and 7, and the agents README, "Frontmatter schema"), or `storyboards` ([COR-016](../../../.pkit/decisions/core/COR-016-scripted-scenario-storyboards.md)). A field outside that shape, such as hooks, MCP servers, a permission mode, memory, preloaded skills or isolation, is refused, not trimmed. So the agent's owner sees why.
  - **It passes only what a run needs:** the description, the instructions, the tool access, the model and the effort. The tool access is the tools granted or the tools withheld (refinement per [ADR-085](ADR-085-agent-tool-access.md)). A caller's effort, where it sets one, wins over the definition's, as the review command's does (the agents README, "Model and effort"). The instructions end with the carried rules (refinement per [ADR-123](ADR-123-unattended-run-carries-rules.md) point 1).
  - **The rest is read, never passed,** such as `reads`, `owns`, `needs`, `gates` and `storyboards`. The harness gives these no meaning. A caller may read them, as the drift command reads what a fixer owns (DEC-056 point 1). Carrying them refuses no run. The fields themselves are not passed, but the values the overlay gives the definition's placeholder categories reach the run, in the statement its instructions open with (refinement per [ADR-110](ADR-110-overlay-statement-deploy.md)).
  - **The name is read, and replaced.** The runner reads it to find the agent, and the definition gets a name unique to the run. So no agent of the person's, the project's or the organisation's answers to it.
- **The settings are out of the run's reach.** They are passed inline, or from a file in no folder the run writes. The adapter first checks them against the harness's settings schema, since the harness skips a value it rejects.
- **No memory.** The run's settings turn the harness's own memory off. So a run leaves no note that loads into the person's later sessions.

### 4. No flag, setting, definition or variable bypasses the run's rules

DEC-056 point 5 rules out a flag that bypasses the permission rules. Here, anything that approves a call no rule of the run allows bypasses them. So does anything that loads configuration other than the run's own.
- **A closed set of flags.** The runner passes only flags from a closed set, which the adapter's README lists. No member of the set may approve a call, or load configuration other than the run's own.
- **Never passed, to any run:**
  - `--dangerously-skip-permissions` and `--allow-dangerously-skip-permissions`
  - `--permission-mode bypassPermissions`
  - `--permission-mode auto`, whose classifier approves calls in a person's place
  - `--permission-mode acceptEdits`, which approves edits and filesystem commands no rule names
  - `--permission-prompt-tool`, which answers prompts in a person's place
- **Never passed to a confined run:** `--allowedTools`, since the run's allows live in its settings alone, and `--add-dir`, which opens a folder to writes.
- **Never in a confined run's settings:** sandbox auto-approval, the retry outside the sandbox, weaker network isolation, or a mode other than `dontAsk`. Auto-approval is on by default, so the settings turn it off by name.
- **Never in its definition:** any field point 3 refuses.
- **Never in its environment.** The runner starts the harness from an environment that holds only what the harness and the run's commands need. No variable that changes the harness's permissions, its sandbox or the folder it reads its configuration from is on that list. The harness's own scrub keeps credential variables from every process it starts. Under ADR-120, the runner hides the harness's sign-in from every program a confined or a working run starts, by the means it decides, and refuses the run where a route to it stays open (refinement per [ADR-120](ADR-120-sign-in-kept-from-commands.md)).
- **A call no rule allows is refused, not asked.** A confined run starts in `dontAsk`, with `--permission-prompts none`, and the mode is always passed. A run nobody watches cannot answer a prompt anyway.
- **The run's tools:** reading, searching, writing new files and the shell. No tool starts an agent, edits an existing file or reaches the web. No MCP server connects, and no skill or custom command runs, since a skill may approve tools for itself.

### 5. In the model, a run's rules are denies

DEC-056 point 5 reads the run's rules as denies, and this record keeps that reading. COR-028 then needs no change.
- **What a rule reads,** in the model's terms (COR-028 point 1):
  - Subject: every agent. The drift command starts agents that other capabilities ship, so the capability cannot name them. The grant list decides which start (DEC-056 point 2).
  - Privilege: a privilege of the catalog.
  - Scope: the confined runs a named command starts through the runner. A scope may say when a rule applies.
  - Effect: deny.
- **One deny covers what a run may not do.** Its privilege is every call that none of DEC-056 point 5's allowed privileges recognises. The capability defines that privilege ([ADR-021](ADR-021-capability-contributed-privilege-definitions.md)), and the catalog gains the form it needs. The other denies are the floor DEC-056 point 5 lists.
- **That holds a run to the allowed list.** A deny prevails over every allow, the shared baseline's included (COR-028 point 1). So whatever else allows, a run may do only what the first deny leaves open.
- **The native allow list is how the harness holds that deny.** No list of denies can name every call. So the adapter realises the first deny the other way round: the run's settings allow only what it leaves open, and `dontAsk` refuses the rest. The floor's denies become native deny rules.
- **Declared in a file of their own.** The capability declares a run's rules, and the privileges they name, beside its permission fragment ([ADR-016](ADR-016-capability-contributed-intent-grants.md)). No session's model composes that file. An older permission core would read a run's scope as a folder pattern, and deny ordinary calls in every session.
- **Shown, not hidden.** The permissions overview and explanation show a run's rules and the capability that contributed them (ADR-016 point 7).
- **Realised for that run only.** The adapter writes them into the run's own settings, never into a settings file of the project's.

### 6. The workspace is the only folder the shell writes

- **The harness starts in the run's workspace.** A sandboxed command writes its working folder, so the shell writes the workspace and nothing else of the clone. Rules of their own let the run read the clone, and the runner lifts the harness's read block for it ("Reads"). (refinement per [ADR-118](ADR-118-confined-run-reads-clone.md)) `--add-dir` would open the clone to writes, so it is never passed.
- **One session per run.** Each run is a harness session of its own, so its sandbox is that session's. A run starts no subagent, so confinement still never differs between the agents of one session (ADR-004 point 5).
- **On, and failing closed.** The run's settings turn the sandbox on, and stop the harness at start when the sandbox cannot start (ADR-004 point 4). The runner checks the platform first, so a known gap is a refusal.
- **No retry outside it.** The run's settings turn off the retry that reruns a failed command outside the sandbox, as the autonomy posture does ([ADR-028](ADR-028-seal-unsandboxed-escape-under-autonomy-posture.md)). Set there, it also stops the repository's settings from loosening the sandbox.
- **The temp folder.** The harness's temp folder for the shell lies in a folder of the workspace that is never copied back. Where the harness cannot place it there, the run is refused.
- **Network:** no host is allowed, and `dontAsk` refuses each host the shell asks for. The backbone's run command also sets `PKIT_OFFLINE`, the part of the offline marker a command reads, in the harness's environment for each confined run, and the runner keeps it there. Every process the run starts inherits it, so a call of the means that runs a slot's entry starts no command that reads over the network in the run (refinement per [ADR-122](ADR-122-networked-slot-commands.md) point 1).
- **Reads.** The shell reads the system's own folders, the clone, and the installed tool the run's `pkit` runs. It reads none of the person's other files in the home folder or a folder the runner denies it. The harness's block on reads outside the working folder is on. The runner lifts it for the clone, for the file tools and the shell, and for the run's own programs, the run's `pkit`, the backbone's code and git, for the shell alone. It takes those folders from the run command and from where it found git, never from the run's rules, and lists beside them only the folder of its own short link to the run's temp folder. It refuses the run where one would open the person's files. The run's rules still allow each read. (refinement per [ADR-118](ADR-118-confined-run-reads-clone.md))
- **Credentials.** The credential files the project's sandbox settings deny are denied to the shell and to the file tools outside the folders the runner lifts the block for, and inside them to the file tools alone ([ADR-008](ADR-008-confinement-allowances.md)). (refinement per [ADR-118](ADR-118-confined-run-reads-clone.md)) No file-tool read rule reaches past the clone. The harness's sign-in files and folders, and the folder the platform shows its processes in, are denied as ADR-120 point 2 has it (refinement per [ADR-120](ADR-120-sign-in-kept-from-commands.md)).
- **What runs inside, and what cannot:**
  - The backbone's reading commands run inside, with no `uv`. The run command puts a `pkit` first on the run's path, outside every folder the run writes. It names to the runner the folders that `pkit` reads the backbone's code from. (refinement per [ADR-118](ADR-118-confined-run-reads-clone.md)) It runs the backbone's own code under its own interpreter, as the `pkit` of [ADR-065](ADR-065-upgrade-runs-the-transition.md) point 14 does for a migration.
  - Where the definition the run would start names an agent category, the run command puts a `pkit` of ADR-065 point 14's shape first on the runner's own path, in a folder named `pkit-agents-run-…`, so the runner's resolver reaches the backbone that runs the run. Where it makes one, it removes an inherited `PKIT_NO_CANDIDATES` from the runner's environment. Where it cannot make one, or cannot tell whether the definition names an agent category, it warns, sets `PKIT_NO_CANDIDATES=1`, and runs, and the check cannot tell. The runner gives neither to the harness: it takes each such folder off the harness's path and the variable out of its environment, confined or not (refinement per [ADR-124](ADR-124-agent-point-candidates.md)).
  - A command whose work starts `uv`, such as a component's query script, writes a cache outside the clone. On macOS, `uv` cannot run inside the sandbox at all.
  - On Linux, the sandbox can host `uv` once its cache is writable, so ADR-027 requires no exclusion there (its condition 2). DEC-056 point 5 allows no second folder to write. So such a command fails inside the sandbox, and the runner reports it.
  - On macOS, such a command runs under the platform's required exclusion, below.
- **That `pkit` reads the clone, never the workspace.** Every call of it starts from the clone's root, and points git at the clone's own git folder. It starts `uv` with no configuration file, and with only the `uv` settings the runner sets. The run's rules allow it only as a bare call by name, so no call sets its own variables or reaches another `pkit`. So nothing the shell writes in the workspace becomes code or configuration that an excluded command runs.
- **The macOS exclusion.** A run's settings exclude the allowed commands whose work starts `uv`, while ADR-027's test shows the installed `uv` still needs it. No run excludes `gh`, since no rule of a run allows it. ADR-027's seven conditions, in a run:
  - Conditions 1 and 2 hold. The need is tested for each run, and only a required command is excluded.
  - Conditions 4 and 6 hold. The exclusion lives in the run's settings alone, and nothing outlives the run to heal.
  - Condition 3 has no banner or status line in a run. The run's result names each excluded command, and the calling command shows it, as a widening must be shown (ADR-008 point 4).
  - Condition 5 cannot use the project's sandbox writer (ADR-008 point 2), since the run's settings belong to no file of the project's. The runner writes them once, for that run.
  - Condition 7 still holds, since the sandbox still cannot host `uv`. But the threat is new: input nobody vetted, with nobody watching. Accepting this record brings the widening to every adopter on macOS, with no question of its own. A person's grant of a fixer does not name it (DEC-056 point 2), so the person learns of it from each run's result (condition 3).

### 7. The run's clone, and the check after the run

- **A clone that shares nothing.** The run command makes the run's working copy as a clone at the caller's commit. The clone shares no object file with the person's repository, by link or by reference. It lies outside every working tree, in a folder of the backbone's that only the person's account writes. It never lies in the harness's shared temp folder.
- **Where it cannot.** Inside a sandboxed session, the run command may be unable to write such a folder. The run is then refused.
- **Provisioned, then given a workspace.** The clone is provisioned as the project's checks are, so every anchor resolves there (DEC-056 point 3). Then the run command makes the run's workspace itself, and refuses when the commit holds anything at that path. With no hook in the run, it keeps ADR-060's guards itself ([ADR-060](ADR-060-path-scoped-workspace-allow.md) points 1 and 2). The workspace is no symbolic link, and nothing in it has more than one link.
- **Before the run,** it records the clone's references and its ignored files.
- **After the run, and after a failed start, it checks** (DEC-056 points 4 and 5):
  - nothing changed in the clone outside the workspace
  - no reference of the clone moved
  - no ignored file appeared outside the workspace
- **Git is read as hostile.** The check runs git with the clone's own configuration ignored. Any error of git's is a breach, so the check fails closed.
- **A breach** comes back with what changed, and the caller sets the run's files aside.
- **A check, not a boundary.** It finds a breach after it happened, and only inside the clone. There, only an excluded command can write outside the workspace. Outside the clone, an excluded command's writes go unseen (point 11).
- **Then the files, then the removal.** The run command copies the run's files from the workspace to the folder the caller named. It copies regular files only, follows no symbolic link, refuses a file with more than one link, and bounds the total size. It refuses any entry whose name a file system may treat as `.git`, compared without regard to case, as git's own guard compares it. It never copies the temp folder. Then it removes the clone. Each confined run first removes any clone a killed run left behind, once the process that made it reads as ended, and keeps it where the backbone cannot tell (refinement per [ADR-103](ADR-103-process-liveness-reading.md)).

### 8. A run is a leaf

DEC-056 point 5 makes a fixer start no other agent. A run could start one in two ways. A confined run closes both, and an unconfined run closes them in part (point 11).
- **Through the harness.** In a confined run, no tool that starts an agent is in the run's tools, and no skill runs (point 4). In an unconfined run, only the tools its definition lists hold this. The drift command starts no fixer whose definition names no grant of tools ([ADR-085](ADR-085-agent-tool-access.md)), or lists a tool that starts agents (DEC-056 point 1). Here "a tool that starts an agent" is one on the list of such tools kept by the part that checks the fixer, or one named so in an adapter's declaration which that part reads (refinement per [ADR-124](ADR-124-agent-point-candidates.md)).
- **Through a command that starts agents.** In a confined run, the run's rules refuse it (point 5). A marker is a second lock there, and in an unconfined run the only one:
  - The backbone's run command sets `PKIT_AGENT_RUN` in the harness's environment for every run it starts. Every process the run starts inherits it.
  - The run command refuses when the marker is set at all, even empty, before it does anything else. The runner refuses too, so a run that calls the runner directly starts nothing.
  - Nothing else sets or unsets the marker, as ADR-065 point 14 keeps its migration marker.
  - The marker does not stop the harness's own command line, called from a run's shell, nor a shell that unsets the marker first. A confined run's rules refuse both, and in an unconfined run only the person's settings do (point 11).

### 9. What the permission layer sees

- **In the session that runs the command,** the hook sees one shell call, the command itself. It judges that call for the session's subject.
- **Inside a confined or a looking run, the hook sees nothing** (refinement per [ADR-132](ADR-132-looking-run.md)). The run loads no project settings, so the hook is not registered there.
- **Inside a working run, the hook runs,** registered by the runner from outside the run's clone, with its code and its model read from the default branch (refinement per [ADR-073](ADR-073-builder-runs.md) point 2).
- **The runner reads the realised state back** (COR-028 point 2). The harness reports, at start, its mode, its tools, its MCP servers, its plugins, any hook it ran, and whether its sandbox started. Any of these that does not match the run's settings ends the run at once, and its files are set aside.
- **After the run,** the harness's report of the calls it refused, and the check of point 7, show what the run tried and what it changed.
- **Inside an unconfined run,** the hook runs as in a session started in the run's folder. That folder is the person's checkout for a review, and the drift command's clone for a fixer. Which subject the hook judges there is not known (point 11). The model the hook judges by there, beside the run's own, is the snapshot of the nearest realized folder that holds the run's folder, which is the run's anchor, such as the person's checkout for a review. In a reviewer's clone, the runner also registers the hook naming a copy of the snapshot that binds the seat's clone, which the hook judges by beside the clone's own registration (refinement per [ADR-102](ADR-102-reviews-in-own-clone.md)). A clone a command makes for a run outside every realized folder gets the hook's own verdicts and its model's denies and asks ([ADR-095](ADR-095-hook-out-of-reach.md) point 4) (refinement per ADR-095).

### 10. What a run in the unconfined form gets

Two kinds of run take the runner's unconfined form: the review command's runs, and a drift command's runs where the form DEC-069 decides is this one. Each such run:
- works in the folder its caller names, under the person's and the project's settings there, or, in a reviewer's clone, in the clone the run command makes (refinement per [ADR-102](ADR-102-reviews-in-own-clone.md))
- starts in the mode those settings or the harness choose, which may approve calls no rule allows.
- is passed `-p`, and `--effort` where one is set. For a name some place of the methodology ships, the runner passes the agent's definition as the confined form resolves it, with each agent category in its grant resolved and checked as the confined form does (refinement per [ADR-124](ADR-124-agent-point-candidates.md)), under a name unique to the run, so the harness loads that agent and no other copy of the name. For a name no place ships, such as a reviewer the project wrote straight into the harness's own folder, it passes `--agent` and the harness loads it by name ([ADR-087](ADR-087-agent-definition-picker.md) point 3).
- in a reviewer's clone, is also passed, as its settings, the allow, ask and deny rules of the seat's clone's settings file and the permission hook's registration naming that clone's snapshot, and nothing else (refinement per [ADR-102](ADR-102-reviews-in-own-clone.md))

**The review command's runs** work in the person's checkout. Moving the review command onto the runner keeps what its reviewers may do. What changes around them:
- A project whose registered adapters have no runner loses its reviews, as a project without `claude` loses them today.
- The wall-clock limit ends the harness and every process of the run it can reach (point 11).
- The review command needs the backbone that ships the run command, so project-management's changeset declares that need (PRJ-002).
- A project with another harness answers through its own adapter's runner, not by editing the review command's script.
- Once the marker is built, a reviewer cannot start agents through the runner.

**A drift command's unconfined run** works in a clone the drift command makes at the pinned commit, never in the person's checkout. The run command makes a clone, names its folders in the brief, and copies a run's files, only for a confined run (point 7). It also makes and removes a reviewer's clone (refinement per [ADR-102](ADR-102-reviews-in-own-clone.md)). So for an unconfined run, the drift command does this itself:
- It clones the repository outside the person's checkout, with a git folder of the clone's own that holds no hook, and no remote. Git reads the repository's objects by reference, and writes none of them. The clone checks out the pinned commit with no branch.
- It makes the run's workspace inside the clone's agent workspace, which the permission layer lets every agent write (ADR-060). It refuses the run where the commit holds anything at that path, and makes the workspace as folders of its own, as ADR-060 points 1 and 2 guard it.
- It puts the paths of the clone and the workspace in place of the markers that name them in the brief. The brief names no temp folder.
- For a name no place of the methodology ships, it refuses the run where the commit deploys no copy of the agent. The harness would find the person's own then, which may not have merged (DEC-056 point 3). A shipped name needs no copy: the backbone runs the runner the clone registers (point 1), which picks and checks the agent's definition in the clone and passes it itself.
- After the run, it copies the workspace's regular files to its queue, with the guards of point 7's copy. A queue folder the run wrote into itself refuses the copy, since the person's settings may let a fixer write there. Where a guard refuses an entry, it sets the run's files aside. Then it removes the clone.

The run takes the project's settings at the commit, and the person's own: their user settings, and the local settings of the checkout the drift command runs in. The drift command asks the run command for those local settings, and names no harness's file (point 1). Before the harness starts, the runner copies the file its harness keeps them in from that checkout into the clone, where the checkout has one and the clone holds no file at that path, and refuses the run where a link lies on the way. It is the one file of the checkout the clone takes. Claude Code's, `.claude/settings.local.json`, holds the person's settings for that machine ([ADR-029](ADR-029-move-mutable-sandbox-state-out-of-tracked-settings.md) point 1): the seal of [ADR-028](ADR-028-seal-unsandboxed-escape-under-autonomy-posture.md), the person's denies of credential reads, and on macOS the exclusion of `pkit` and `uv` from the sandbox ([ADR-027](ADR-027-required-sandbox-exclusion-auto-apply.md) condition 4). Without it, a run in the clone would lose the seal and those denies that hold in the person's own sessions. It is not project content, so the unmerged changes DEC-056 point 3 keeps from a fixer do not reach the run through it. The clone is not provisioned, as a confined run's is (point 7), since its commands reach the network and a build cache as a session of the person's does (ADR-095 point 5). No check of point 7's kind follows such a run (point 11).

**Not decided here:** whether the review command's runs are confined. A confined review would run in a clone at the pull request's head, under rules for reading it. The record that decides it first weighs a mode that cannot bypass, for these runs too.

### 11. What stays open

Each item says what holds the intent and what is left (COR-028 point 3).
- **Network egress.** A confined run's shell reaches no host. What is left:
  - The sandbox checks the host a client names, so it is no control on data leaving (ADR-004).
  - An excluded command has the person's full network access.
  - The harness's own connection to its model carries what the run reads. So what the run may read, it may send.
  - A person closes this outside the harness, by running their session, and so each run, in a container or a virtual machine.
- **The harness's sign-in.** A confined run starts only where every route to the sign-in is closed by a means the adapter declares the probe confirmed (ADR-120 point 3). What is left is ADR-120 point 5's (refinement per [ADR-105](ADR-105-credential-scrub-where-confirmed.md)) (refinement per [ADR-120](ADR-120-sign-in-kept-from-commands.md)).
- **Commands that start `uv`.** On macOS they run outside the sandbox, held by the run's rules alone (point 6). What is left:
  - They read their code and configuration from the clone, with their root pinned (point 6). But a steered agent chooses their arguments.
  - Their writes outside the clone, and their network access, go unseen.
  - On Linux they fail, so a fixer there gets no query that starts through `uv`.
  - A `uv` release the sandbox can host closes the macOS part (ADR-014 point 4).
- **A deny inside the folders the runner lifts the read block for.** The file tools are held by it, and the shell is not, since the sandbox's re-allowed reads take precedence over its denied reads. What holds: the clone holds the pinned commit's files, what provisioning built from them and what the run wrote, none of them the person's, and the programs' folders hold code. What is left: a person's deny of a path in the clone does not keep the shell from that file. (refinement per [ADR-118](ADR-118-confined-run-reads-clone.md))
- **Folders outside the home folder that the adapter does not list.** The harness's block hides the home folder from a confined run's shell, and the runner denies it the person's checkout and the folders the adapter lists, where other programs or people leave files. What is left: another folder where someone leaves files stays readable to the shell. (refinement per [ADR-118](ADR-118-confined-run-reads-clone.md))
- **The harness's read-only commands.** They run with no rule under `dontAsk`. They only read, but the set is the harness's, and it changes between releases.
- **What the hook sees.** The hook sees the command, not each agent it starts (DEC-056 point 5).
  - In a confined run, the start report and the check stand in for it (point 9).
  - In an unconfined run, `--agent` sets the session's agent without changing the file the hook reads. So the hook may judge a reviewer or a fixer as the project's default agent, or as `operator`.
  - No permission grant for one agent counts in those runs until the probe shows which subject the hook judges.
- **The words a proposal carries.** Each command is built from a proposal's fields (DEC-056 point 6). Its diff and its answers' words can still carry a contributor's steering. So the person reads every word before accepting it.
- **Instruction files the harness finds itself.** An unconfined run may take the person's own `CLAUDE.md`, and each one above the folder it starts in, as a session does. None reaches a confined run on a release in the tested range, save one an organisation manages (refinement per [ADR-123](ADR-123-unattended-run-carries-rules.md) point 6).
- **An organisation's managed settings.** They reach every run, and nothing drops them. They may allow more, run hooks of their own, or set the run's rules aside. The runner cannot always read them, so the organisation closes this.
- **Unconfined runs** (point 10). Each may start in a mode that approves calls no rule allows, and no check of point 7's kind follows it.
  - A reviewer runs in the person's checkout, and may write there.
  - A fixer's unconfined run may write outside its clone, and reach the network, wherever the person's settings let it. Git run in its clone changes no reference, hook or configuration of the person's repository, since the clone has a git folder of its own. Git pointed elsewhere reaches what those settings let it.
  - A clone a command makes for an agent's unconfined run lies outside every realized folder, so its hook gives its own verdicts and its model's denies and asks there (ADR-095 point 4). Where such a clone lies, and what its run loads from it, is a member of ADR-095 point 1's class, and point 10 stands as it decides until a record applies that rule to it. A reviewer's clone lies where ADR-102 puts it, out of the default reach of every other session's sandboxed commands. What its run loads from it, which its own shell writes, stays as point 10 decides (refinement per [ADR-102](ADR-102-reviews-in-own-clone.md)).
  - The checkout's local settings reach the run whole, since the runner copies the file as it stands (point 10): each widening the person made there comes with the seal and the denies. A run the switch starts takes the local settings of whoever's checkout runs the drift command.
  - The fixer's brief tells it to propose only, but only the person's settings hold it (DEC-069 point 2). The person watching sees which fixers start and how each ends, not each call, and nobody sees a run the switch starts (DEC-069 point 5).
  - The marker stops the methodology's commands that start agents, not the harness's own command line (point 8). Only the person's settings keep an unconfined run's shell from calling it.
  - The terminal test tells that a terminal is attached, not that a person watches. An agent can run the drift command at a terminal it fakes, and a harness whose shell gives a command a terminal passes the test unasked. Only the permission layer holds this, in a mode that asks about a call no rule allows, and no rule the methodology ships names such a call. A mode that approves such calls, or rules that allow them, let an agent start fixers that nobody watches.
- **A working run** reaches the network hosts its build is allowed, and the rest of the machine is readable to it but for its caller's clone and the signing key. What stays open there is [ADR-073](ADR-073-builder-runs.md)'s point 10.
- **What the limit reaches.** At the wall-clock limit, the runner ends the harness and every process of the run it can reach (points 2 and 10). The Claude Code runner reaches each process descended from the harness at that moment, one in a session of its own included. What is left:
  - A process that left the tree before the limit, such as one that daemonised, is not reached. It may run on after the run.
  - Started inside the sandbox, such a process stays inside it. Whether the sandbox ends it with the run differs by platform, and the probe shows which (point 12).
  - Started by an excluded command, it runs outside the sandbox with the person's full access, for as long as it runs.
  - The check of point 7 misses what such a process changes after the check. What the process writes in the workspace before the copy goes into the run's files, which are untrusted data in any case.
  - A person closes this outside the harness, as for network egress, by running their session in a container or a virtual machine.

### 12. The probe, and the trial

A probe of the harness confirms the facts below on a release, before a confined run starts on that release. A looking run starts on a release no probe has tried, and is checked itself instead ([ADR-132](ADR-132-looking-run.md) point 3) (refinement per [ADR-132](ADR-132-looking-run.md)). A live trial of the drift command's confined runs then confirms them end to end. A fact no probe has confirmed rests on the harness's documentation. On Claude Code 2.1.310 the probe failed two facts (Context), so no confined run starts on that release (point 2).
- With only the run's settings and the passed definition, the run's agent starts and the harness signs in.
- The start report gives the mode, the tools, the MCP servers, the plugins and the hooks, and whether the sandbox started.
- A call outside the run's settings is refused, with no prompt, and the run goes on.
- The shell and the file tools write only the workspace, and the shell's temp folder lies there. A working folder below the clone's root opens neither the clone's git folder nor the per-user temp folder to writes.
- The file tools read the clone, and are refused a read outside it, in a sibling folder whose name begins with the clone's too. (refinement per [ADR-118](ADR-118-confined-run-reads-clone.md))
- A deny of a file outside the folders the runner lifts the read block for binds the file tools and the shell, and a link in the clone reaches no file outside those folders. (refinement per [ADR-118](ADR-118-confined-run-reads-clone.md))
- A call of the run's `pkit` from the workspace finds the clone as its root, and reads no git or `uv` configuration the workspace holds.
- No allowed command that runs outside the sandbox runs or reads, as code or configuration, a file its arguments name.
- With auto-approval off, a sandboxed command outside the run's allows is refused.
- A sandbox that cannot start stops the harness at start.
- The shell reads the clone, the system's folders and the installed tool, and none of the person's other files in the home folder or a folder the runner denies it (refinement per [ADR-118](ADR-118-confined-run-reads-clone.md)). The allowed commands still run under that block.
- On macOS, the exclusion lets the allowed commands that start `uv` run with the retry off (ADR-028 point 3).
- A run started from inside a sandboxed session starts its own sandbox and reaches its model.
- An unconfined run started from inside a sandboxed agent session, as the switch's runs from the project manager's session are, reaches its model. On Linux the nested harness may not reach it.
- The marker reaches the run's shell, and the credential variables do not.
- The probe confirms the fact above with each sign-in variable the runner passes set in the environment it starts the run from: the one the harness signs in through, where it signs in through a variable, with its real value, and each other with a stand-in value. It leaves unset a variable that would switch how the harness signs in, such as `CLAUDE_CODE_USE_BEDROCK`, so the harness signs in as it would without the probe (ADR-105 point 4). The fact covers the sign-in variables, and a proxy's password is ADR-120 point 6's fact (refinement per [ADR-105](ADR-105-credential-scrub-where-confirmed.md)) (refinement per [ADR-120](ADR-120-sign-in-kept-from-commands.md)).
- Before the adapter declares a release on which the runner sets the harness's credential scrub: whether the scrub, set, changes anything else the run rests on there: the mode, the sandbox's rules and which commands it runs, the process namespace of the run's commands, the run's clone, and the variables its commands need. The runner sets it only on a release where it changes none (ADR-105 point 1) (refinement per [ADR-105](ADR-105-credential-scrub-where-confirmed.md)).
- The facts ADR-120 point 6 lists for each of its means, on each release and platform the adapter declares that means for (refinement per [ADR-120](ADR-120-sign-in-kept-from-commands.md)).
- An agent passed with `--agents` runs with the model and the effort the runner gives it.
- On each platform, whether the sandbox ends a process that left the harness's tree when the run ends.
- In an unconfined run, the hook judges a subject the probe names.
- In an unconfined run, `--agent` holds the session to the tools the agent's definition lists.
- A harness release that makes bare mode the default for `-p`, as announced, falls outside the tested range. Bare mode signs in with an API key only.
- The agent's instructions hold every layer's loaded rules, and no instruction file the harness finds itself reaches the run, save one an organisation manages (refinement per [ADR-123](ADR-123-unattended-run-carries-rules.md) point 6).

A fact the probe or the trial disproves refines or supersedes this record, as the change to the decision requires.

### 13. The harness requirement

DEC-056's Implications name one requirement on the harness ([COR-047](../../../.pkit/decisions/core/COR-047-harness-requirement-declaration.md)). This record words it in terms any harness could meet:

> A process can start an agent with nobody attending. For that one run, the agent is confined to rules and a folder the process sets. A call those rules do not allow is refused, not asked. After the run, the process can read the run's files and its outcome.

- **Observation point:** outside a session, by starting a probe run.
- **Evidence:** DEC-056 point 5, a design dependency (COR-047 point 9). It is no transient defect, so it names no retirement condition.
- **What depends on it:** the confined form, which a drift command's run takes wherever it is built and the harness holds it. The unconfined form asks nothing of it, so neither a review nor a fixer's unconfined run does, watched or started by the switch. A looking run asks for a requirement of its own ([ADR-132](ADR-132-looking-run.md) point 4) (refinement per [ADR-132](ADR-132-looking-run.md)).
- **Declared with the drift command.** That change adds it to the requirement set. Each adapter answers it in its support declaration (the adapters README, "Harness requirements"). The Claude Code adapter's answer holds for the tested version range (point 2), the same range that bounds where its runner starts a confined run.

## Rationale

**Why the adapter, through its registered commands.** A harness's command line belongs in its adapter, as every other harness tie does (COR-005). A capability that calls `claude` ties its command to one harness, as the review command does today. The backbone already has one lookup and one bounded run for registered commands (ADR-057 point 5), so the runner joins them.

**Why a confined run loads no settings file and no unchecked definition.** The run's allows then hold in native rules, which fail closed, since settings lists only add to each other. The project's hooks and MCP servers, and the hooks a definition can carry, run with full access outside the sandbox. Loading none of them means a merged change cannot add one that runs unwatched.

**Why the methodology's own fields refuse nothing.** Every agent the methodology ships carries them, so refusing them would refuse every run. Apart from the name, which the runner replaces, the harness gives them no meaning. So passing none of them loses nothing and loads nothing. A field outside the methodology's shape can change what a run may do, so it refuses. Naming the methodology's shape, not a list of the harness's fields, keeps the set closed as the harness gains fields. A field the methodology adds refuses runs until the runner knows it, which fails closed.

**Why the definition is the deploy's.** The deploy turns an agent's file into what a harness runs: the agent its precedence picks, the overlay applied, and each storyboard named where a run reads it. A run then starts the agent the deploy would give a session at that commit, as one resolved file serves every reader (COR-013 point 5). A definition made without the deploy would cite a storyboard where none lies, and drop the model and the effort the project set. Where the deploy would not resolve the file, or would drop a value the run passes, the run is refused, since nobody watches it to read the warning.

**Why the run's rules are denies.** DEC-056 point 5 places them in the model that way, and COR-028 point 1 already lets a deny prevail over every allow. So a run is held to its list with no change to the model. The native allow list is how a harness holds a deny that names everything else.

**Why `auto`, `acceptEdits` and sandbox auto-approval count as bypasses.** Each approves a call no rule of the run allows: by a classifier, for edits, or for every sandboxed command. Any of them would turn the run's list into a suggestion.

**Why the harness starts in the workspace.** The shell's writes are bounded by its working folder, not by the path rules the file tools obey. Started at the clone's root, a steered shell could rewrite a script that an excluded command then runs with full access. The run's `pkit` pins its root to the clone, so the folder the shell does write is never read as configuration.

**Why a clone that shares nothing, outside every working tree.** A linked worktree shares the repository's git folder, which the sandbox opens to writes. Shared references would also hide the run's moves among the person's own commits. A clone inside a checkout would read that checkout's `CLAUDE.md`, which may hold unmerged changes.

**Why a command that starts `uv` fails on Linux, rather than gaining a cache.** A writable cache is a second folder, which DEC-056 point 5 rules out. The person's later `uv` runs, outside any sandbox, would also execute what a steered run wrote there.

**Why the backbone owns the clone and the check.** The check is harness-neutral, so it is not the adapter's. Its before-state is the clone's state when made, so the part that makes the clone records it.

**Why a marker beside the rules.** The rules name commands, and a new command that starts agents could be missed. The marker refuses in the one place every such command passes, as ADR-065 point 14's marker does for a migration.

**Why the review command stays as it is.** The move is a move. Changing what reviewers may do inside it would hide a decision.

**Why a drift command's run takes the form DEC-069 decides.** The probe found that Claude Code 2.1.310 could not hold the confined form (#2225). When a fixer starts, and in which form, is the drift command's policy, so DEC-069 decides it, and this record serves both forms. The unconfined form already serves the reviewers, so a drift command's run needs no form of its own (refinement per [ADR-132](ADR-132-looking-run.md)).

**Why an unconfined run takes its folder's runner.** A drift command's run must take the runner and the agents' definitions at the pinned commit, not the person's checkout's, which may hold unmerged changes (DEC-056 point 3). A runner found in the folder the run works in gives it both, as a confined run takes its clone's. Naming a folder trusts no more than running from it does: the harness started in that folder already loads its settings, hooks and agents, and the runner is code of the same tree.

**Why the drift command makes the clone.** The fixer must read the pinned commit, not the person's branch (DEC-056 point 3), so it cannot run in the person's checkout as a review does. The run command makes a clone only for the confined form (point 7), and its unconfined form runs in whatever folder its caller names, with that folder's runner (point 1). So the drift command makes the clone and names it. Its unconfined run asks one more thing of the run command and the runner: the person's local settings, which the runner carries in, since only the adapter knows the file that holds them (point 1). The cost is a second copy with point 7's guards, which project-management keeps in step with the backbone's.

**Why a clone with a git folder of its own.** A linked worktree shares the repository's git folder, so git run in it could move the person's references and would run the repository's hooks. The clone keeps its own references and configuration, holds no hook, and reads the repository's objects by reference, which git never writes. Unlike a confined run's clone (point 7), it may borrow the repository's objects, since the person's settings, not the clone, bound what an unconfined run writes.

**Why an unconfined run's files are guarded, and its clone is not checked.** A proposal is untrusted data, whichever form made it (DEC-056 point 6). So the drift command copies an unconfined run's files with the guards of point 7's copy. Point 7's check finds where a confined run left its workspace inside the clone. An unconfined run may write wherever the person's settings let it, so a check of the clone alone would show little of what it did.

### Alternatives considered

- **The runner in project-management's library.** Rejected. It keeps the harness tie in a capability, and the next capability that starts agents would copy it.
- **The runner in the backbone, calling `claude` itself.** Rejected. The backbone would carry one harness's command line (COR-005).
- **A primitive found by file name, beside the deploy primitives.** Rejected. Their contract is idempotent and driven by the lifecycle, and a run is neither. Registered commands already have one lookup and one run (ADR-057 point 5).
- **Run rules with an allow effect, and a refinement of COR-028.** Not taken. DEC-056 reads them as denies, and denies need no change to the model.
- **Run rules in the session's grants file.** Rejected. An older permission core would misread them, and deny ordinary calls in every session.
- **Keep the project's settings files, and add the run's denies.** Rejected. The project's hooks and MCP servers would run unwatched with full access, and a hook's allow would approve calls the run's list does not name.
- **The harness started at the clone's root.** Rejected. The shell could then change code an excluded command runs.
- **Refusing a run whose workspace holds a git or `uv` configuration file.** Rejected. It is a list over an open-ended set of files, and pinning the root closes the set.
- **Trimming a field outside the methodology's shape.** Rejected. Refusing shows the agent's owner what a run would not accept.
- **A writable `uv` cache on Linux.** Rejected, for the reasons above.
- **`--bare`.** Rejected. It signs in with an API key only.
- **`auto` with `--permission-prompts none`,** the documentation's own example of an unattended run. Rejected. A classifier approves calls no rule allows.
- **The run's rules in the permission hook.** Rejected. The hook fails open (ADR-002), so a broken hook would leave a run unconfined while it looked confined.
- **A container or a virtual machine for each run.** Not taken now. It would close the network and macOS gaps, but the methodology ships no such mechanism.
- **A mode that cannot bypass for the review command's runs, now.** Not taken. The move keeps what reviewers do, and the record on confining them weighs it first.
- **A fixer's unconfined run in the person's checkout, as a review runs.** Rejected. The checkout may be on another branch, so the fixer would read work that has not merged (DEC-056 point 3).
- **A fixer's unconfined run in a linked worktree.** Rejected, for the reasons above.
- **The run command's check for a fixer's unconfined run.** Rejected. It sees only the clone, and the person's settings let such a run write past it.
- **The run command makes the clone for an unconfined run at a commit.** Not taken now. It would remove the manifest's test and the copy guards' second home, and a follow-up may take it. Until then the copy guards live twice, held in step by a test.

## Implications

- **The review command's move** (#1742) builds the backbone's run command, the adapter's runner in its unconfined form, and the review command's call to it. Point 10 lists what changes around it. The backbone and the adapter each gain something an adopter can see, so each change declares it (PRJ-002).
- **The drift command's change builds the rest:** the probe first, then the confined form, the clone and its check, the marker, and the run's rules in project-management's file for them.
- **A drift command's unconfined run** uses the run command's unconfined form, which takes the runner its folder registers (point 1). The drift command makes the run's clone and workspace, puts their paths in its brief, and copies its files, and the runner carries the person's local settings into the clone where the drift command asks (point 10). So point 7's copy guards live twice, in the backbone and in project-management, and a change to either is made to both. A test runs both copies on one workspace and holds them in step.
- **The switch of DEC-069 point 4,** which project-kit#3050 builds, lets the drift command start in the unconfined form, with nobody at a terminal, the granted fixers whose runs no confined form holds. Turning the switch on is the person's consent to such runs. Each is an agent a command starts in the unconfined form, so the refusal of settings that approve calls without asking covers it. project-kit#3041 is to build that refusal, and the record it rests on decides which modes count.
- **The catalog gains a form:** a privilege that is every call none of a set of privileges recognises. The change judges whether that moves the catalog schema's version ([COR-010](../../../.pkit/decisions/core/COR-010-resource-lifecycle.md)).
- **The command runner gains a policy for an agent run,** as ADR-057 point 5 gives each kind of command its own.
- **Refinements of accepted records.** When this record is accepted, each gains a pointer, "(refinement per ADR-066)":
  - ADR-060 point 6: in a run, the Claude Code adapter emits a path rule for the workspace, since the harness approves no write there by itself.
  - ADR-027: the runner, and not only the autonomy setup, applies the required exclusion, to a run, as point 6 walks its conditions.
  - ADR-008 point 4: that widening reaches a run with no person's gesture. It lands in no file of the project's, and the run's result reports it.
- **Docs:**
  - the adapters README gains a section on the runner's contract: a registered command, run once for each run, not idempotent, and refusing inside a run
  - the Claude Code adapter's README lists the closed set of flags, the run's settings, and the fields of a definition the runner passes
  - the adapter's enforcement declaration names what holds a run, and what stays open (COR-028 point 3)
  - the permissions README, "Default-agent subject resolution", says that `--agent` sets a session's agent without changing the file the hook reads
  - the CLI reference documents the backbone's run command
- **A follow-up record** decides whether the review command's runs are confined (point 10).
- **No migration.** Every change adds.
- **Supersedes nothing.** It changes no decision of DEC-056 or COR-028.
- **Stands on these accepted records:**
  - the drift fixers (DEC-056), and when a fixer starts and the form its run takes (DEC-069)
  - the permission model, harness requirements and pattern extraction (COR-028, COR-047 and COR-007)
  - adapters as a harness's translation, an agent's fields and its storyboards (COR-005, COR-013 and COR-016), and the rules for migrations and versions (COR-010 and PRJ-002)
  - the permission realiser and its shared core (ADR-002 and ADR-003), intent and confinement (ADR-004), and confinement allowances (ADR-008)
  - the deploy's checks of the overlay: write-carrying categories (ADR-051) and optional reads (ADR-052)
  - the macOS stance and its required exclusion (ADR-014 and ADR-027), and the sealed retry (ADR-028)
  - capability grants and privileges (ADR-016 and ADR-021), registered commands (ADR-057), the agent workspace (ADR-060), and the migration runner's `pkit` and marker (ADR-065)
