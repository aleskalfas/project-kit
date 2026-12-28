---
id: ADR-127
title: pkit makes trees in one folder of the project, and they leave it by age and by size
status: accepted
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** each Task is built in a working tree, a second copy of the project's files, and such trees fill the disk. pkit now makes them in `.pkit-local/trees/`, inside the project and ignored by git. A tree goes when its change merges, after a week untouched, or sooner when space is short. Committed work stays on its branch. Uncommitted changes, and an unfinished tree's scratch files, are kept for 90 days. Not saved are a throwaway repository, and a finished tree's scratch files. This holds in every project that uses project-kit.

Say Task 412 is built in `.pkit-local/trees/412`, and its agent leaves a throwaway test repository there. The change merges, and the tree goes. Until now that repository held it.

## Context

[COR-084](../../../.pkit/decisions/core/COR-084-one-place-and-cleanup.md) turns the cleanup on. On 28 December 2026 one clone held 13.6 GB against a limit of 5. Of its 22 trees 16 had merged, 10.3 GB, each held by an empty folder or a nested repository.

**Terms.** A *tree*, *finished*, a *keep*, *parked* and *the workspace* are [ADR-121](ADR-121-workspace-usage-and-cleanup.md)'s. The *tip* is the default branch's commit at the host.

## Decision

**A finished tree goes with its landing, any other after 7 days untouched, or sooner past the size limit. pkit makes trees in one folder, and cleans up first.**

### 1. When

- **Both tree kinds** are on where absent (COR-084 point 2).
- **A finished tree** goes with its landing or, where it is in use, at the first run after. ADR-121's two hours hold it only where a file of its workspace changed after the merge, or no merge is recorded.
- **Any other tree** goes after 7 days untouched. Its workspace is parked with it, nested repositories and rebuilt folders left out, and counts towards the 100 MB, past which the tree stays.
- **A workspace entry** goes after 14 days, where `old-workspace-entries` says `true`.

### 2. What no longer holds a tree

- **A capability's folder** that holds no file.
- **A nested repository in the workspace,** which goes with the tree, save where:
  - git cannot read it, or its `.git` leads to another repository outside the tree;
  - it shares history with the project, and has a commit (a stash among them) or an uncommitted change whose content the clone lacks;
  - it has a remote outside the tree, and a commit (a stash among them) none of its remote-tracking references reaches, or an uncommitted change.

  An empty `.git` file is no repository. Git ignores each one's own configuration, and fetches nothing.
- **A detached linked tree** in a finished tree's workspace. It is parked and goes too, where no keep holds it and another reference reaches its commit.

### 3. Past the size limit

A run removes by size only once each tree the kind covers was measured within the last hour, by it or by the run before, since its 60 seconds may end first. The kind is `untouched-worktrees`, and the order:

1. **Rebuilt folders** go from each such tree untouched for a day, save one locked or in use. That resets no clock.
2. **Unfinished trees** untouched for a day go, parked, the longest untouched first, until the clone is under the limit. Where all of them would not bring it there, none goes, and the run warns.

The size compared leaves out a held tree, save its rebuilt folders unless it is locked, trees elsewhere that no `true` covers, and the main checkout's workspace.

### 4. `pkit workspace add <name>`

- **What it does:** runs the unattended cleanup, whose failure is a warning, fetches the tip, and makes the tree detached there.
- **Inside a Linux sandbox** it refuses, and names the person's terminal.
- **`.pkit-local/`** is made by install and sync, and ignored by a `.gitignore` of its own, the fresh decision [ADR-009](ADR-009-git-footprint-visibility.md) point 7 asks. It is refused where it is a link, git tracks any of it, or another account can write it.
- **Around a bare repository** `add` asks for `--path`, and trees go only where the entry says `true`.
- **Trees Claude Code makes** stay in `.claude/worktrees/`, and the cleanup covers them.

## Rationale

**Why 7 days.** The work is kept, so a wrong guess costs one command.

**Why rebuilt folders go first.** Their files may share space with a cache, so they count too high. Going first, that costs only a rebuild.

## Implications

Edits follow acceptance. This is built first, on no probe. ADR-126 rests on COR-084 for its mark.

- **ADR-121, overturned in part:** *"**Partially superseded by [ADR-127](ADR-127-cleanup-and-trees.md).** Overturned:*
  - *of a tree, each "14 days", the Rationale's "Why 14 days, counted on the calendar", and point 8's "What each covers", which size widens;*
  - *of a finished tree, the Summary's "nothing in it changed for two hours" and "so it stays until the 14:00 landing", point 3's "Anything in it changed within the last two hours" and the Rationale's "Why a two-hour activity window";*
  - *of an unfinished tree's workspace, the Summary's "Its workspace and caches", point 3's "deleted, whatever their age" and "entries as old as point 4 deletes", point 8's "a removed worktree's workspace", point 10's "Its workspace's entries are as old as point 4 deletes", point 11's "No other ignored file is parked" and the Rationale's "Its workspace's scratch is as old as the third kind deletes";*
  - *of what ADR-127 point 2 lets go, point 3's "It holds another checkout", point 4's "A name decides it, whatever the entry holds", point 5's "A refusal of any other keeps the worktree" and the Rationale's "A nested checkout" among what "each keep it too" and "Why another checkout keeps a worktree";*
  - *point 1's "covers them all", for an unattended removal outside the project's folder;*
  - *point 8's "`false` where absent", save for `old-workspace-entries`;*
  - *point 9's "then worktrees, then workspace entries", which removals by size follow;*
  - *for a removal, point 12's "Since it removes nothing, the limit is read from the working tree's configuration", "a fault reads as the default" and "It counts the clone's linked worktrees whole, and the main checkout's agent workspace", the Rationale's "so the warning comes early, never late", and the rejected "Read the limit only at the default branch"."*
- **Refined in place,** each *(refinement per ADR-127)*:
  - **[ADR-060](ADR-060-path-scoped-workspace-allow.md):** point 10's "A nested checkout" gains *"The clone's cleanup lets one go with a tree where ADR-127 point 2 says."* So do the three passages that say "through the same tests".
  - **[project-management:DEC-104-cleanup-after-landing]:** "worktrees untouched for 14 days" reads *"worktrees untouched for 7 days, or sooner past the size limit"*, and "The removals wait for the person's word" reads *"What it lists waits for the person's word"*.
- **project-management's skill** (`transition-state.md`, "Start several Tasks at once", step 1) makes each worktree by `pkit workspace add <name>`.
- **Go stale, and change with it:** the CLI reference, the permissions README's "The agent workspace", `backbone-files.md` and the configuration schema's descriptions.
- **No migration.**
