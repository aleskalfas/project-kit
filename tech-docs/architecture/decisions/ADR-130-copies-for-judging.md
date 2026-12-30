---
id: ADR-130
title: Clones that judge a change lie in the project, where agents are kept from writing
status: accepted
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** where changes merge without a person, clones of the project as it stood before the change judge it. The landing command runs in one, and each reviewer in one of its own. pkit keeps them in `.pkit-local/guarded/`. Agents' file tools are kept from writing there, and their shell too where the sandbox is on. With the sandbox off, a shell command can write there: the run says so, and still merges. With the hook off as well, it merges only on the person's word, unless they allow it. If a test shows that this cannot be held on a platform, the clones lie in the person's own folder there, and pkit says so. This holds in every project that uses project-kit.

Say an agent lands Task 412. pkit makes a clone in `.pkit-local/guarded/`, judges the change there, and removes it. An agent whose file tool edits a check there is refused.

## Context

[COR-084](../../../.pkit/decisions/core/COR-084-one-place-and-cleanup.md) wants one place, and [ADR-126](ADR-126-delegation-setting.md) point 4 a clean checkout for each landing. Reviewers' clones lie in the home today ([ADR-102](ADR-102-reviews-in-own-clone.md)). [ADR-095](ADR-095-hook-out-of-reach.md) point 1 runs no such code outside the sandbox from where a sandboxed command can write, as it can in the project's folder.

**Terms.** A *landing run* is a merging component's run where the setting hands merges on, started in its *start folder*. The *tip* is the default branch's commit at the host. The *root* is the main checkout's.

## Decision

**The clones that judge lie in `.pkit-local/guarded/`. A deny rule and the permission hook keep agents out. This is built once a probe confirms it.**

### 1. What lies there

- **The landing run's clone, each reviewer's clone,** a seat's too, their settings, and what a component judges by.
- **The run command** makes and removes the clones and their settings, and what a killed run left (ADR-102 point 2). What a component judges by is the component's, and neither the run command nor the cleanup removes it. Inside a sandbox on Linux it refuses.
- **The cleanup** lists the folder apart, and leaves it out of the size limit.
- **Working and confined runs** keep their place until the change building those forms.

### 2. What keeps agents out

The adapter ships one deny, `Edit(/.pkit-local/guarded/**)`. Claude Code holds file tools and sandboxed commands to it, anchored at the folder a session starts in:

| The session starts | File tools | Sandboxed commands |
|---|---|---|
| at the root | the deny | the deny |
| in a tree | the hook alone | the sandbox, as the folder lies outside the tree |
| at a root from before the rule | nothing | nothing |

- **The third case is refused:** the run command makes no clone where the root's settings lack the rule.
- **The hook's guard** (ADR-095 point 4), not built yet, comes first. It covers this folder from any checkout, save a run's own clone.

### 3. Where the hook or the sandbox is off

- **Without the sandbox** a shell command can write there. **Without the hook** a file tool in a tree meets at most the harness's own prompt, and none where the project allows the tool by its bare name. The home fares no better.
- **Two cases hold less.** A session started above the project reads none of its settings, and its sandboxed commands write there. One started in a subfolder of the project runs no hook, and its file tools write there.
- **A clone around a bare repository** has no root. It gets no clone here, so its merges wait for the person.
- **Who says so:** the run command, before it starts, and the permission overview. The run command also compares each clone with its commit before use, which finds accidents, not attacks.
- **With the sandbox off and the hook on,** a landing run merges, and says that a shell command could write there.
- **With both off,** it merges only on the person's word, unless their setting's declaration says `unguarded: true`. Absent means `false`. A change to it waits for the person (ADR-126 point 6).

### 4. The landing run's clone

It is made as a reviewer's is (ADR-102 point 2), at the tip. The component's command runs there, on the backbone ADR-126 point 4 names, in a call that starts no agent.

### 5. A reviewer's clone

- **For a landing run,** wherever started, each reviewer gets a clone, copied from the run's by git's transport, sharing no object, its remote the host's.
- **Its rules** to allow, ask and deny are then the tip's. The runner writes their paths whole, from the reviewer's clone, since the harness anchors a short one at the file it is passed in. So the deny on `guarded/` does not reach the clone itself.
- **Its bound** is the root's snapshot, which the hook finds by itself, since the clone lies below the root. The runner names none.
- **Any other folder a review is given** is named in the run's record by the command that starts the reviewer, which removes it when the review ends. The next cleanup removes what a killed review left, once its process reads as ended ([ADR-103](ADR-103-process-liveness-reading.md)).
- **The person's local settings** come from the main checkout, never from a tree. Where git tracks them there, the run is refused.

### 6. Instructions found above

Claude Code also loads the instructions of each folder above, and the main checkout's may be a change's own.

- **Up to the root** they are left out. For each folder above the clone, the runner passes `claudeMdExcludes`, as absolute patterns: `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`, `.claude/rules/`, `AGENTS.md` and `.claude/AGENTS.md`.
- **Above the root** they are the person's own, meant to load.
- **A harness without such means** gets no clone here.

### 7. The probe, and what follows if it fails

On each platform it confirms:

- in a session at the root, no sandboxed command writes, replaces or moves `guarded/` or a folder above it, on Linux also before `guarded/` exists;
- nor in one started in a tree, where the hook stops a file tool;
- `claudeMdExcludes` counts when passed by `--settings`;
- no `.mcp.json`, skill or agent above the clone loads, or a setting leaves it out.

Where it fails, these clones, and what a component judges by, lie in the person's own folder, as ADR-102 has a reviewer's (COR-084 point 1).

## Rationale

**Why the deny can hold.** Claude Code adds `Edit` denies to `denyWrite`, which covers "paths inside a directory that is otherwise writable".

**Why the tip's rules,** which ADR-102 rejected. They merged under the person's stops.

**What this cannot hold.** The start folder's code asks for the clone, and a tool searching upwards may find the main checkout's packages.

## Implications

Edits follow acceptance. Overturned words follow *"**Partially superseded by [ADR-130](ADR-130-copies-for-judging.md).** Overturned:"*, and refinements end *"(refinement per ADR-130)"*.

- **[ADR-066](ADR-066-unattended-agent-runner.md),** overturned for a landing run: point 9's "That folder is the person's checkout for a review", point 10's "work in the person's checkout" and point 11's "A reviewer runs in the person's checkout, and may write there". For the clones here: point 11's "lies outside every realized folder" and "out of the default reach" and the Rationale's "Why a clone that shares nothing, outside every working tree". Refined: the local settings come from the main checkout, not "the checkout the command runs in", for the clones here; point 1, *"It makes and removes a landing run's clone, and runs the component's command there"*; point 2, *"for a landing run's reviewer, the run's clone, whose settings file gives its rules"*.
- **ADR-095,** overturned for `guarded/`: point 2's "so the hook's guard on itself (point 4) reaches no clone", what points 2 and 3 say of a reviewer's runner, and point 4's "and not its clone" and "named at their default places under the person's home". Refined: point 1, *"`.pkit-local/guarded/`, and no other folder of a checkout, counts as out of a sandboxed command's reach where ADR-130 point 2 holds."*; point 2, it is a guarded folder; point 3, *"The snapshot of the main checkout binds a clone in its `guarded/`."*
- **ADR-102,** overturned: point 2's "outside every working tree" and "So it lies outside the default reach"; point 3's "The runner copies that snapshot into the run's settings folder", "names that snapshot as its bound" and "with no bound". For a landing run: point 1's "Not in a linked worktree of a seat's clone" and "Elsewhere", point 2's "What the run command fetches from the code host", point 3's "the allow, ask and deny rules of the seat's clone's settings file", and, as to the rules, the rejected "The bound and the rules read at the clone's commit".
- **ADR-126,** refined: point 1's declaration gains `unguarded`; point 4, *"The backbone makes that checkout."*; point 7's words say `unguarded`.
- **Not here:** project-management's DEC-109 refines ADR-061 point 8, on the merge commit's lines.
- **No migration.**
