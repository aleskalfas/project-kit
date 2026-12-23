---
id: ADR-065
title: pkit upgrade runs the version transition, and pkit sync stays at the project's version
status: accepted
date: 2026-10-13
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** a project records which release of the methodology it holds. Today `pkit sync` under a newer pkit copies that release's files and records its version, but runs none of its backbone migrations. The next `pkit upgrade` then finds the project at its target and runs none either, so those migrations are lost.

Under this record `pkit sync` keeps a project at the release it records, and stops when the running pkit is another release. `pkit upgrade` is the one command that moves a project to a new release, and every migration runs inside it. It records where it is going before it writes anything, and records that it arrived only after its last migration. So the next upgrade finishes an interrupted one.

This record realises [COR-059](../../../.pkit/decisions/core/COR-059-version-transition.md) in project-kit's code, and #1458 to #1465 and #1572 build it. Its points say where each version is recorded, the order an upgrade runs in, which `pkit` its migrations reach, and the remedy each stop names. They also stop a transition and sync on a clash of area names, and hold new core areas and adapters until #1600.

## Context

COR-059 decides that a project stays at the versions it records until a version transition moves it. Every migration runs inside a transition, and reconciliation, the sync operation, moves no version. COR-059's last Implication lists what the realising decision records:

- the commands (point 1)
- how a component with no manifest is read (point 2)
- where the completion is recorded (point 3)
- the remedies each stop names (point 8)
- how each version of the CLI is tied to one content, and how a release that moves only a component reaches a project (point 12)

The code today:

- **`pkit sync`** (`sync.run_sync`) copies the running pkit's content and records its version as `backbone_version`. It runs each shipped capability's migrations before that capability's copy, and no backbone or adapter migration.
- **`pkit upgrade`** (`upgrade.run_upgrade`) returns early when `backbone_version` equals the running version. Otherwise it runs `run_sync`, which records the target, and then the backbone migrations and the adapters'.
- **So backbone migrations strand** after a sync under a newer pkit, and after an upgrade interrupted during its migrations. Either way the next upgrade finds the project at its target and runs none. #1452's refusal (`sync.refuse_stranding_backbone_migrations`) stops the first case for now.
- **No adopter has ever run an adapter migration.** `install._install_adapter` copies no `migrations/`, and no code writes an adapter's manifest.
- **The migration runner** (`migrations.execute_migration_scripts`) gives a script `ROOT` and the environment it inherits. So a `pkit` the script runs is the first one on the `PATH`. That one routes by the project's pin, unless a variable the script inherits stops the router.
- **A capability's manifest** sits at the capability's root. There each refresh deletes or overwrites it, before `capabilities.refresh_capability` writes it again. Its skips are written where `capabilities.read_prior_skipped_artifacts` never reads them.

#1429's design sets the shape, and the maintainer decided its questions on 11 October. This record also settles five questions the design left open:

- where seed creation falls in a transition (point 4)
- how the target stays readable before the manifest-schema migrations run (point 3)
- who writes each project-owned path, and who owns each piece of derivable state (point 11)
- how a transition reports the replay (point 5)
- how a transition meets a clash of area names among published releases (point 13)

It also settles a question the design did not raise: which `pkit` a migration reaches when it runs one (point 14).

[ADR-049](ADR-049-per-project-version-pin.md), [ADR-063](ADR-063-upgrade-updates-the-tool.md) and [ADR-064](ADR-064-upgrade-pins-by-default.md) say how upgrade and the pin work today. #1457 refines them in place where this record changes what they say.

## Decision

**`pkit upgrade` is project-kit's version transition of the backbone, and `pkit capabilities upgrade <name>` is its transition of one capability. Both call the propagation step that `pkit sync` runs. In an adopting project, only they move a recorded version. Sync's guard stops each command that propagates content at the project's recorded version, when the running pkit is another version. An upgrade records its target first, as `backbone_version`, and its completion last, as `completed_version`.**

The points that follow:

- **Points 1 to 3** say what each command does, where each version is recorded, and where the completion is recorded.
- **Points 4 and 5** set a transition's order, and the replay that a missing completion runs.
- **Point 14** says which `pkit` a migration reaches when it runs one, what it may ask it, and which commands refuse inside it.
- **Point 6** says how a transition settles a new collision and the dependency gates before it writes.
- **Points 7 to 9** say which commands stop, the remedy each stop names, and how a pinned project's upgrade moves.
- **Points 10 to 12** retire `sync --force`, name the writers of project-owned paths, and tie a version to a tagged install.
- **Point 13** stops a transition and sync's copy on a clash of area names, and holds new core areas and adapters until #1600.

### 1. Sync's propagation step has two callers

The code behind `pkit sync` splits in two: a propagation step, and the sync command that runs it. A transition calls the step, never the command, so the sync command's stop never fires inside an upgrade.

- **What the step does:** it copies from the bundle, the content the running pkit ships (ADR-033). It copies the methodology's trees, adapters included, and the shipped capabilities its caller names, with their skips. It checks no version, runs no migration, writes no manifest and creates no seed path. Before it writes the methodology's trees, it stops on a clash of area names (point 13).
- **What the sync command does around it:**
  - first, the guard (point 7), which lets the methodology's source pass
  - in the methodology's source, the self-host branch, and nothing else
  - elsewhere:
    - the step, naming each shipped capability that the bundle ships at its recorded version
    - then merge delivery in its auto-add tier, deploy, the `.pkit/.gitignore` render, the agent workspace and provisioning
    - no write to the manifest, no seed path and no migration
- **What a transition does around it:** everything point 4 orders, from compatibility to the pin.
- **The self-host branch** is all that either command runs in the methodology's source (ADR-059 point 2). It runs the deploy and merge primitives, the render, the workspace and provisioning, and copies nothing. Upgrade runs it before any of its checks.
- **Inside a sync that proceeds,** each installed capability is handled by the version it records, read as point 2 reads it:
  - bundled at its recorded version: copied, with no migration and no stamp
  - bundled newer, or its manifest still at the capability's root: skipped, and reported as pending `pkit upgrade`
  - bundled older: skipped and reported. The capability downgrade check (#524) takes no override.
  - no recorded version, from neither a manifest nor its `package.yaml`: skipped and reported
  - not in the bundle: COR-017's no-longer-shipped warning
  - incubated: skipped (COR-031)
  - externally-sourced: never read as shipped. Sync brings its copy to the commit its pin records ([ADR-040](ADR-040-external-source-write-path.md) points 1 and 3, COR-041).
- **The commands, each anchored to one operation** on COR-004's list, which COR-059 point 3 extends:
  - `pkit sync` is reconciliation (COR-059 point 2).
  - `pkit upgrade` is a transition of the backbone. `pkit pin <newer>` reaches the same transition by running the target's `upgrade` through the router's bypass.
  - `pkit capabilities upgrade <name>` is a transition of one shipped capability, to the version the project's recorded release ships. It finishes an interrupted transition of that capability, or a capability an untagged install left behind.
  - No command on this list moves an externally-sourced capability's pin, and `pkit capabilities upgrade` refuses a capability of that origin. A transition moves such a pin only where the person running it names the move (ADR-040 point 8). Which commands take that move is a record's of its own, refining this point and point 9 (#3229).
  - `pkit init` is first install. It records the two states in a transition's order (point 4).
  - `pkit capabilities install` propagates one capability at the recorded backbone, under the guard (point 7).
  - `pkit upgrade` and `pkit capabilities install`, `register` and `upgrade` each run, after their one operation, the questions the data points declare ([COR-061](../../../.pkit/decisions/core/COR-061-point-questions.md) point 2). A question is its definer's command, and no second operation (COR-059 point 5).

### 2. Each component records its own version, and only a transition moves it

| Component | Recorded in | Moved by |
|---|---|---|
| the backbone, its target | `backbone_version` in `.pkit/manifest.yaml` | a transition, before it writes anything else |
| the backbone, its completion | `completed_version` in the same file (point 3) | a transition, last |
| each registered adapter | `.pkit/adapters/<name>/project/manifest.yaml` | a transition, when the adapter's migrations finish |
| each shipped capability | `.pkit/capabilities/<name>/project/manifest.yaml` | a transition, when the capability's migrations finish. Its install writes it first. |
| an incubated capability | its own `package.yaml` | the project (COR-031) |
| an externally-sourced capability | its pin, the commit its ref named included, in `.pkit/capabilities/<name>/project/manifest.yaml` (COR-041, ADR-040 points 1 and 3) | a transition that moves the pin, where the person running it names the move (ADR-040 point 8) |

- **A capability's manifest moves under its `project/`.** Every ownership predicate already treats that folder as the project's, so no copy deletes the manifest there.
  - **Who moves it:** a transition, before its copy. The transition of the backbone moves every root manifest in step 2, right after the target is recorded, and rewrites each registry path. A transition of one capability moves its own after its refusals (point 4).
  - **Who never moves it:** sync, which writes a project-owned path only through merge delivery (COR-059 point 2). A sync that meets a root manifest skips that capability (point 1). The guard stops sync anyway until the project's first transition under this release.
  - **The shipped tree:** project-kit's own source holds no capability manifest, since nothing there stamps one (ADR-059). Each capability there is read from its `package.yaml`, which the release step writes. So the bundle ships no capability manifest.
  - **So no copy writes or removes a recorded version** (COR-059 point 1), and the move needs no migration script.
- **Both places at once:** the root manifest wins, and the move replaces the one under `project/` with it. A root manifest sits beside one under `project/` only after one of these:
  - an interrupted move, which leaves two equal copies
  - a write that does not know the move, such as an older pkit's restamp, or a rollback of `.pkit/` to a commit before the move. Such a write leaves the root manifest naming the content the project holds.
- **Who writes and reads it:**
  - A capability's install and a transition write it under `project/`, and the capability's registry entry names that path.
  - Every reader of a capability's recorded version reads the root manifest where one exists, then the one under `project/`, then the installed `package.yaml`. Among those readers are the capability downgrade check, the dependency gates and upgrade's early return.
  - The skips are read from the same manifest's `backend_state.skipped`, where they are written.
- **A restamp changes the version, the timestamp and the range, and replaces `backend_state.skipped` with the skips in force.** It keeps every other key of `backend_state`.
- **Every manifest is read before propagation,** since the copy replaces a capability's installed `package.yaml`.
- **A component with no manifest is read as follows:**
  - **A registered adapter with no manifest** reads as at the backbone for sync. The first transition records it at its bundled version and runs no migration.
  - **An adapter a release adds** is registered and recorded at its bundled version by the transition that brings it, in step 3. First install registers every adapter it copies the same way.
  - **A shipped capability with no manifest** falls back to its installed `package.yaml`. With neither readable, the transition copies it, records its bundled version, runs none of its migrations and reports it.
  - **No backbone manifest, or a `backbone_version` that is no version:** sync stops. `pkit upgrade` writes the manifest at its target, as first install does, and replays (point 5).
- **When a project is current:**
  - **for sync:** the running pkit's version equals `backbone_version`, and `completed_version` equals it too.
  - **for upgrade's early return:** both keys equal the target, and every registered adapter and shipped capability records its bundled version.
- **Adapters move with the backbone.** Sync copies every adapter the bundle ships as part of the `adapters` area, and a tagged install fixes their versions (point 12). An adapter's manifest only keys the window of its migrations.

### 3. The completion is recorded as `completed_version`

- **The name:** `completed_version`, which #1429's design gave the key provisionally. It sits beside `backbone_version` in a manifest that is the backbone's alone, so it needs no prefix.
- **Who writes it:** a transition of the backbone, last (point 4), and first install, last. In project-kit's own manifest the release step writes it beside `backbone_version` (PRJ-007). The release step's in-place edit and its list of what a release may write cover both lines.
- **What reads it:**
  - sync's guard, which stops while it differs from `backbone_version` (point 7), and upgrade's older-direction check
  - the backbone's migration window, which takes it as its lower bound in place of `backbone_version`. A missing key leaves the window no lower bound, so it holds every script up to the target.
  - status, which shows an incomplete transition (point 8)
- **The key is optional, with no schema bump.** The backbone manifest's writer has kept keys it does not know since `be3de58b`, the first published commit, in v1.134.0. So every released pkit leaves the key in place, and a test holds the writer to that.
- **A `completed_version` newer than `backbone_version`** reads as incomplete. A release without #1212 reaches that state by syncing over a finished transition. The next upgrade propagates again, and runs backbone migrations from `completed_version`.
- **What is read before the manifest-schema migrations:** COR-010 runs those first among a transition's migrations, which is still after the target is recorded. Steps 1 to 3 read the backbone manifest's two keys and its registry, and each component's manifest. So:
  - the code that reads them reads every format a release has shipped
  - both keys stay top-level scalars in every `schema_version`, and no manifest-schema migration renames or moves them. An older pkit, which reads only `backbone_version`, still finds the target.
  - the target and the completion are each written by an in-place edit of their own line, as the release step edits `backbone_version`. Neither write re-serialises the manifest.
- **The methodology's source is exempt.** Its sync runs the self-host branch (ADR-059 point 2), so neither the guard nor status's incomplete line applies there.

### 4. A transition runs in COR-010's order, with seed paths after the migrations

A transition of the backbone runs after upgrade's own checks, which depend on the code that runs the upgrade:

- **a pinned project's upgrade under its pin's code:** the refusal to move a project on a candidate to any release but that candidate (refinement per [ADR-092](ADR-092-final-release-from-head.md) point 7), then the hand-over to a newer release, then the older-direction check (point 9), then, in a candidate's own upgrade, the refusal of a window that starts above its cut's base (refinement per ADR-092 point 9)
- **any other upgrade:** the refusal to move a project on a candidate to any release but that candidate (refinement per ADR-092 point 7), then the fallback refusal (point 9), then ADR-063's tool step where it runs, then the hand-over of `pkit upgrade --pre` to a newer release candidate and the refusal of a candidate nobody asked for (refinement per [ADR-089](ADR-089-release-candidates.md) points 7 and 8), then the older-direction check (point 7), then, in a candidate's own upgrade, the refusal of a window that starts above its cut's base (refinement per ADR-092 point 9)

A project already current returns after these checks, before step 1, and only writes or raises its pin (ADR-064 point 1). Otherwise these steps run in this order:

1. **Compatibility and collisions.** Each may refuse, and none writes the project:
   - the refusal of a component its bundle ships older (point 7)
   - the refusal of each externally-sourced capability whose pin the transition does not move, where its manifest records no pin the transition can read, or no version or no backbone range beside it, or where its copy does not declare the version and the backbone range recorded beside that pin ([ADR-040](ADR-040-external-source-write-path.md) points 3 and 4)
   - the refusal of a clash of area names (point 13), and beside it the refusal of a file at the capabilities' rules index's path that lacks its marker (refinement per [ADR-076](ADR-076-capability-rules-index.md) point 2)
   - the fetch of the content at each externally-sourced pin the transition moves, to a place outside the project, which every check below reads, and which refuses the transition where it fails or finds no capability of that name (ADR-040 points 4 and 7)
   - compatibility resolution (COR-010)
   - the dependency gates and the collision flow (point 6)
2. **The target is recorded:** `backbone_version` becomes the target. `completed_version` keeps its value, or stays missing. Then each capability manifest still at its root moves under `project/` (point 2). Each skip chosen in step 1 is recorded in its capability's manifest, and each override of another capability's agent as the project's choice for that agent's name, in the backbone manifest beside the registry (point 6).
3. **Propagation at the target,** through the propagation step: the backbone's trees, every adapter, and every shipped capability with its skips. An adapter the target adds is registered here. Beside the propagation step, the content step 1 fetched for each externally-sourced pin the transition moves lands, with that capability's skips and its package metadata last. Once it has landed, the capability's manifest is restamped, as point 2 says, and records the new pin (ADR-040 points 3 and 4). Then `.pkit/.gitignore` is rendered, so a migration reads the target's render.
4. **Backbone migrations,** from `completed_version`, or every one when it is missing (point 5). The lower bound is read in PEP 440 order. Steps 5 and 6 read each component's lower bound the same way (refinement per ADR-089 point 5 and ADR-092).
5. **Adapter migrations,** each from the version its manifest records. Their scripts are read from the bundle, as a capability's are, so the adapter copy carries no `migrations/`. Each adapter is recorded at its bundled version when its migrations finish.
6. **Capability migrations,** dependencies first by their `requires_capabilities` (COR-030). Each capability is restamped when its migrations finish.
7. **Seed paths are created where missing** (point 11), never over one that exists.
8. **Derivable state:** merge delivery, deploy, `.pkit/.gitignore` rendered again, the agent workspace and provisioning. The capabilities' rules index is rendered among them, before merge delivery keeps the line that reaches it (refinement per [ADR-076](ADR-076-capability-rules-index.md) point 2).
9. **The completion is recorded:** `completed_version` becomes the target.
10. **The pin,** the last of the upgrade's writes, as ADR-049 point 1 and ADR-064 point 1 set.

**After the pin, the questions.** Once the pin is written, `pkit upgrade` runs every question a data point declares where a person can answer, and otherwise prints the command to run each later (COR-061 points 2 and 3). They are no step of the transition (COR-059 point 5). Every write of the upgrade is made before the first question starts, so a question that fails, is stopped or is killed leaves nothing of the upgrade to finish. Following the pin, a `pkit` that a question runs never routes to the release the project left. A project already current returns before step 1, and runs no question.

- **Why the render runs twice:** `1.150.0/002-untrack-runtime-ignored-files` reads the render of the target's declarations, so the first render follows propagation. The second is part of derivable state, which COR-010's order regenerates after every migration.
- **Why seed paths follow the migrations:** a migration that moves a project's file to a seed path would otherwise find a fresh seed there. COR-010 left this place open.
- **Why seed paths precede derivable state:** deploy reads `.pkit/agents/project/overlay.yaml`, and merge reads the adapter's `settings/project/settings.json`. Both are seed paths.
- **A capability's files are copied before its migrations,** as COR-010's order sets. Project-management's `0.15.0/001` and `0.24.0/001` are fixed for this order.
- **The adapter copy carries every file the core layer reads from the project's copy of an adapter.** One is the adapter's declaration of which permission dimensions its harness enforces.
- **Merge delivery runs its auto-add tier.** A tier that prompts runs only where a person can answer, and none is built (COR-002, COR-059 point 2).
- **Where a person can answer:** standard input and standard output are both terminals, as ADR-063 point 3 tests. The collision flow and the questions use the same test.
- **A migration that exits non-zero stops the transition.** The completion is not recorded, and the next upgrade runs the migration again.
- **First install records the same two states.** It writes the target before it copies anything, registers the adapters after the copy, and writes `completed_version` last. The next `pkit upgrade` finishes an interrupted install, or, after an `init` run by a release candidate, the candidate's upgrade through the bypass does (refinement per ADR-089 point 7). That upgrade also pins the project by ADR-064's default, while a finished init writes no pin unless a release candidate ran it (ADR-064 point 3).
- **A transition of one capability** (`pkit capabilities upgrade <name>`, or, for an externally-sourced capability, the transition that moves its pin) runs in the same order for that capability alone (COR-010). It writes neither of the backbone's two keys. Its steps:
  1. the guard (point 7), then step 1 for that capability, with the refusal of each externally-sourced capability whose pin it does not move, since its dependency gates read the ranges every installed capability declares (ADR-040 point 4). Each may refuse, and none writes the project.
  2. its manifest moves under `project/` where it is still at the root, each skip chosen in step 1 is recorded, and each override of another capability's agent is recorded as the project's choice for that agent's name (point 6)
  3. steps 3, 6 and 8, for that capability

  After them, outside the transition, it runs the questions of the points that capability defines and of those its contributions reach (COR-061 point 2), as `pkit capabilities install` and `register` do after their deploy.
- **What the report and the dry run show:**
  - the target, and each component's move
  - the replay, where `completed_version` is missing (point 5)
  - each component's migrations, and any collision the transition would ask about
  - each question the upgrade would run after the transition. The dry run names them and runs none (COR-061 point 2).
  - in the report, each widening the settings merge brings: an added allow entry, or an added top-level key such as `hooks`. An `ask` rule in the project's additions brings the question back (#1454).

### 5. A missing completion runs every backbone migration once

- **When:** an upgrade finds no `completed_version`. The project's backbone migration history is then unknown (COR-059 point 6).
- **What runs:** every backbone migration up to the target, once. Each component's migrations still run from the version its manifest records.
- **The contract it needs** is COR-010's. A backbone migration acts only on a positive sign that its change is needed, and never deletes by a path's name or position alone. Three scripts break it, and are rewritten before the replay ships:
  - `1.31.0/001` deletes `.claude/agents/product-manager.md` and `orchestrator.md` by name, a project's own agent included.
  - `1.0.0/001` deletes every `schemas/bindings.yaml` four levels below `.pkit/capabilities/`. That reaches a capability's `project/` and an incubated capability's tree.
  - `1.32.0/001` deletes every folder under `.pkit/workflow/project/` by position, and `.pkit/manifests/components/github-issues.yaml` by name. Rewritten, it acts only on a positive sign that the content is the retired bundle's.
- **Fixtures hold each failure a replay risks,** beside a fresh install:
  - an overlay category deleted after `1.54.0/001` ran
  - the `process` block removed while old journals stay on disk
  - a declared file forced back into git
  - a hand-written `.claude/agents/orchestrator.md`, which survives
  - a `bindings.yaml` under a capability's `project/`, and one in an incubated capability's tree, which both survive
  - a project's own file under `.pkit/workflow/project/`, which survives
- **What a replay may restore:** `1.54.0/001`, `1.150.0/001-keep-process-journal-logging` and `1.150.0/002-untrack-runtime-ignored-files` can re-add what a project removed after they ran. The changelog says so, as COR-010 requires.
- **The report names the replay.** It says that no completion is recorded, so every backbone migration runs once, and lists them. The dry run says the same before anything runs.

### 14. A migration that runs `pkit` reaches the running pkit

The running pkit is the one that runs the transition. While the migrations run, its version is the `backbone_version` the manifest records. This holds in a transition of the backbone and in a transition of one capability. A migration reads the backbone's answers through the running pkit's reading commands (ADR-057 point 1), and asks them about content alone.

- **How it gets there:** the migration runner puts a `pkit` of its own first on each script's `PATH`. The runner's `pkit` runs the running pkit's code under the same interpreter, and never enters the router. So a bare `pkit` reaches the running pkit, in the script and in every process that inherits the script's `PATH`.
- **Where the runner's `pkit` lies:** in a fresh folder of its own inside `.pkit/.migration-runner/`. The runner makes one for each set of scripts it runs, the backbone's, an adapter's or a capability's. The backbone declares `.pkit/.migration-runner/` among its runtime-ignore patterns, so `.pkit/.gitignore` ignores it before the first script (point 4, step 3). Each folder is removed on every exit, and `.pkit/.migration-runner/` too once it is empty. No run reuses a folder that a killed run left behind, and such a folder is safe to delete.
- **When that `pkit` cannot run:** before the first script, the runner asks its `pkit` for its version. The folder in the project fails when it cannot be made or written, or when its `pkit` answers with another version, or not at all. The runner then makes its folder in the system's temporary folder, and asks again. When that fails too, the transition stops before the set's first script, as a failing migration does (point 4). The message names both folders, and `TMPDIR`, which chooses where the temporary folder lies. Without this check, a folder that forbids running files would send a bare `pkit` back to the operator's `PATH`.
- **Not the pin's code:** the pin is written last (point 4, step 10). While the migrations run, it may still name the release the project is leaving, or none. That release's code would read the target's content, which it does not ship (ADR-033).
- **Not the first `pkit` on the operator's `PATH`:** a transition may be run by a pkit the `PATH` does not find first. Examples are `python -m project_kit` and a second install. The first one may be another release, and it routes by the same pin.
- **One release:** a transition runs no migration of an incubated capability, which no operation of the core layer moves (COR-059 point 1, COR-031). Nor does it run an externally-sourced capability's, which COR-059 point 3 leaves unplaced. So every script it runs comes from the running pkit's bundle (point 4), and needs no test for the runner's `pkit`. A record that places externally-sourced migrations says which `pkit` they reach.
- **Content, not records:** a migration asks the running pkit about content only, the release's and the project's own. It never asks about a recorded version or the completion. While the migrations run, `backbone_version` already names the target, `completed_version` does not yet, and a component's manifest names its old version until its own migrations end (point 4). An answer built on them mixes two releases. Which components are installed does not move while the migrations run. So a check that one is installed stays sound, as `pkit capabilities project-rule-set` makes before it answers.
- **No variable that stops the router:** a script sets neither `PKIT_NO_ROUTE` nor `PKIT_ROUTED`. Commands read them too, not only the router, so one would change what a command does.
- **Nothing from where `pkit` lives:** a script derives nothing from that path. The runner's `pkit` lies in a folder of its own beside no install, and is gone after the run. `1.93.0/001` derives a folder from `command -v pkit`, but no transition reaches that line, the replay included. Point 4's step 3 copies `.pkit/rules/core.md`, and the script exits on finding it.
- **What it does not run:** a command that propagates, seeds or merges, moves a recorded version, writes the pin, or changes which components are installed. COR-004 makes a transition one operation, with propagation, migrations, seeding and merge as its parts. A migration that ran such a command would add another operation, or repeat a part, inside it (COR-059 point 3). A migration that the record owning some content specifies may still write it, as COR-048 point 5 allows for the configuration file.
- **The runner enforces that limit with a marker.** It sets `PKIT_MIGRATION=1` in each script's environment, never in the transition's own process, and every process the script starts inherits it. A script never sets or unsets it.
  - **What refuses:** `init`, `sync`, `upgrade`, `pin`, `unpin`, `merge`, `agents adopt`, `agents reconcile --write`, and `capabilities install`, `upgrade`, `register` and `uninstall`. Each checks the marker first, before it reads or writes anything, and under `--dry-run` too. Any value but an empty one refuses the command, with no override, and the message names this point. `upgrade` refuses before it looks for a project, so it updates no tool either (ADR-063).
  - **What runs:** every other command. Among them are the reading commands, and `config set`, which a migration runs only within the limit above. The release step's commands need no check: they write versions only in the methodology's source, where no migration runs (ADR-059 point 2).
  - **No routing variable:** the router never reads the marker. A routing variable is ruled out above because a command would act on it unasked. A command reads the marker only to refuse, and refusing is its whole purpose.
- **Only migrations get the runner's `pkit` and the marker.** The primitives of point 4's step 8 get neither, so none of them runs `pkit`, save the agents deploy in the one case below. Without a `pkit` of the backbone's own, a bare `pkit` in a primitive would reach the pin's code, or the first `pkit` on the operator's `PATH`. The case is a definition the agents deploy reads that names an agent category. Wherever the backbone starts the deploy then, in step 8 or outside a transition, the backbone puts a `pkit` of the same shape first on its path, made by the same helper with the same check, in `.pkit/.agents-pkit/`, else in the temporary folder, and never in `.pkit/.migration-runner/`, and gives it neither `ROOT` nor the marker. The deploy's resolver runs one reading command through it, `pkit agents candidates`, whose answer rests on content alone. Where the helper cannot make it, or the backbone cannot tell whether a definition names an agent category because the agents area's module or the adapter's declaration cannot be read, the backbone makes none, warns, sets `PKIT_NO_CANDIDATES=1` on the deploy's environment and deploys anyway, and the deploy's check cannot tell; nothing stops. Where it makes its `pkit`, it removes an inherited `PKIT_NO_CANDIDATES`. So the deploy's contract with the backbone is two things: a `pkit` first on `PATH` that answers as the backbone, or `PKIT_NO_CANDIDATES=1`, under which the deploy asks no `pkit` (refinement per [ADR-124](ADR-124-agent-point-candidates.md)).

### 6. A transition settles its collisions and its dependency gates before it writes

- **A new collision** is a skill or agent name that a shipped capability's target version ships, or that the content at the new pin of an externally-sourced capability the transition moves holds, and that an installed artefact uses. Two artefacts of one name that the transition brings are a new collision too where an externally-sourced capability's moved pin brings either, and the flow asks about each one such a pin brings. A name the capability's installed copy holds, or its manifest records as skipped, is not new.
- **The flow is COR-017's install-time flow.** In step 1 a person chooses, for each new collision, override, skip or inspect:
  - **skip:** the copy leaves the capability's artefact out. The capability's manifest records it in `backend_state.skipped` in step 2, before the copy, so an interrupted transition does not ask again.
  - **override:** the capability's artefact replaces the project's colliding one, which git can recover (COR-017). Nothing is recorded, except for an override of another capability's agent: that removes nothing, and step 2 records the capability being moved as the project's choice for that agent's name, in the backbone manifest beside the registry, in place of any earlier choice (COR-017, "Collision prevention").
  - **inspect:** shows the diff and asks again
- **Two consent shapes:** a transition of the backbone asks where a person can answer (point 4). `pkit capabilities upgrade` asks only under `--interactive`, and without it refuses and names the flag.
- **With nobody to answer,** a transition of the backbone refuses before it writes the project. It names two ways on: run it again where a person can answer, or rename the project's artefact. For a collision in the content at an externally-sourced capability's moved pin, it names a third: run it again without moving that pin.
- **No capability is held back,** so the project stays at one release (COR-059 point 7).
- **What the flow covers:** COR-059 point 7's "shipped artefact" is read as a component's artefact, whose skips the component's manifest records, an externally-sourced capability's included. So the flow leaves out:
  - **a core skill or agent a release adds.** A project artefact of the same name suspends it, by deploy's name precedence (COR-001 and the agents README).
  - **a clash between two artefacts one release ships,** which is the release's to prevent
  - **a collision with the content of an externally-sourced capability whose pin the transition does not move,** which surfaces, as COR-041 sets
  - **a core area whose name a project's own area takes.** Every project has every area, so none can be skipped (COR-011). Point 13 says how the transition meets it.
  - **a core adapter whose name an adapter of the project's own takes,** which point 13's hold keeps a release from adding until #1600
- **A capability the target no longer ships** stays installed, with COR-017's no-longer-shipped warning.
- **The gates run as `pkit capabilities upgrade` runs them,** over the set the transition would leave. That set holds every shipped capability at its bundled version, each externally-sourced capability whose pin the transition moves at the version and the ranges that the content step 1 fetched declares (ADR-040 point 4), and every other at its installed version. The shipped capabilities of one release agree, so a conflict involves a capability outside the release: an incubated, externally-sourced or no-longer-shipped one. Each pair out of range is judged by COR-030's split, keyed to which side moves and whether the operator can resolve the pair by choosing a version. Where both sides of a pair move, the exception below rests on a test this record adds, which COR-030 does not make: whether the operator chose the dependent's version apart from the target. The operator chooses the version of a pin it moves, and never that of a capability the release ships.
  - **A moving dependent whose range at its new version excludes its dependency** refuses, since the operator controls the dependent's version (COR-030): by the target it chooses, the pin it moves, or the one capability it upgrades. The refusal's hint names the versions that settle the pair. It names a version of the dependency, as COR-030's hint does, unless the dependency is a capability the release ships and the transition moves it with the target. In a transition of one capability, a dependency the release ships stays where it is, so the hint names its version. Where the dependent is a pin the transition moves, it also names two more: another target for that pin, or that pin left where it is. The one exception is a capability the release ships whose new range admits the dependency's installed version: its own move leaves that pair in range, so the dependency's move breaks it.
  - **Any other pair a moving dependency takes out of range** warns, naming each such dependent: the dependent does not move, or it is that exception. So does a moving dependency that leaves a dependent's mandatory connection unmet (COR-053 point 6). The transition proceeds only under `pkit upgrade --force`, so neither is a hard block.
  - **A pair out of range where neither side moves,** such as one an earlier `--force` left, neither refuses nor warns. Validation reports it (COR-030).
- **`--force` on `pkit upgrade` overrides those two warnings and nothing else.** It overrides no guard, no compatibility refusal, no collision, no clash of area names and no refusal under the router's fallback. Point 9 says how it reaches a pinned project's transition.
- **`pkit capabilities upgrade <name>`** keeps its `--interactive` and `--force` flags, and its gates.

### 7. Sync's guard stops a command that would propagate under another version

- **One guard:** #1212's refusal of a pkit older than the project, widened to the newer direction and to an incomplete transition. Every command that copies methodology content into a project calls it. It replaces #1452's refusal.
- **When it stops,** in any of three states:
  - the running pkit's version is not `backbone_version`
  - `completed_version` differs from `backbone_version`, or is missing
  - the pin is newer than the running pkit, as #1212's refusal has it
- **The pin otherwise only chooses the message** (point 8).
- **How it stops:** it exits non-zero, writes nothing, stops under `--dry-run` too, and takes no override, `pkit upgrade --force` included.
- **Who calls it in both directions:**
  - the sync command, at its entry, never the propagation step
  - `pkit capabilities install` and `pkit capabilities upgrade`, before they write anything
- **A conversion command's use of it** is for #1433's ADR to say.
- **Who calls it in the older direction only:** `pkit upgrade`, which moves the project to the running version. It compares the running pkit with the largest of `backbone_version`, `completed_version` and the pin. It runs before the transition writes anything, where point 4 places it.
- **A component its bundle ships older:** a transition refuses in step 1 when its bundle ships an adapter or a capability older than that component's manifest records. This holds for a transition of the backbone and of one capability. The refusal takes no override. Its message names the component, both versions, and a pkit whose bundle ships that version or newer.
- **So a transition never moves down the backbone's recorded states, or the recorded version of a component its bundle ships:** the backbone moves forward only (COR-059 point 9), and a component's migrations run forward only (COR-010). An externally-sourced capability's pin that a transition moves may name an older version, since no migration of such a capability runs (ADR-040 point 8).
- **Not called:** `pkit capabilities register`, which copies nothing. Commands that write a project's own files in the running release's format are not guarded. Examples are `pkit new`, `pkit config set` and `pkit agents reconcile --write`. Status and validation report the mismatch (#1436), and whether those commands stop is an open question.
- **Exempt:** the methodology's source repository (ADR-059 point 2). The guard runs at the command's entry, before the self-host branch, so it applies sync's self-host test itself.
- **A sound comparison needs one content per version,** which only a tagged install gives (point 12).

### 8. Each stop names the remedy for the state it finds

The guard's message, and upgrade's under the router's fallback, name the remedy for the state found. The first row that matches wins, in the table's order. The table gives each remedy, and the CLI reference gives the wording.

| State | The message names |
|---|---|
| Pinned, and the router fell back to another installed pkit | Reconnect and run again, since the router runs the pin whenever it can fetch it, or run the pin through `uvx`. To move on purpose, `pkit unpin` and then `pkit upgrade`. Not a bare `pkit upgrade`, which refuses here (point 9). |
| No manifest, or a recorded version that is no version | `pkit upgrade`, which writes the manifest at its target and replays (point 5) |
| The recorded target is a candidate above the running pkit | `pkit upgrade --pre`, which hands over to that candidate, whose upgrade finishes the move. No other release finishes it (point 9, refinement per ADR-089 point 8 and ADR-092). |
| The running pkit older than the content or the pin | the remedies #1212 gives. Content ahead of its pin also names `pkit upgrade`, which finishes the interrupted raise. |
| The transition incomplete | `pkit upgrade`. For a migration that fails every time, fix its cause and run again, or roll the project back by reverting the upgrade's commit. The revert restores every file the upgrade changed, in `.pkit/` and outside it (ADR-049 point 3). |
| Pinned, the content behind the pin, the pin's code running | `pkit upgrade`, whose routed child finishes the pin (point 9) |
| Unpinned, the running pkit newer than the content | **Move:** `pkit upgrade`, which pins by default (`--no-pin` keeps it unpinned) and may first update the tool (`--no-self-update` declines). **Stay:** `pkit pin`, which pins at the content's version, so the router runs that version. **A pipeline:** commit a pin, or install the project's version. |

- **The candidate's row binds code from the first candidate on.** A first move onto a candidate, cut short, meets the message of the release the project left. Each candidate's notes name the way on (refinement per ADR-089 point 8).
- **How sync knows the router fell back:** by the test point 9 sets, the router's fallback mark without `PKIT_NO_ROUTE`. The fallback only chooses the message. Sync stops under it only where its guard finds a mismatch.
- **An unpinned project whose installed pkit moves to each new release** meets the stop at every release, until it pins. The changelog says so.
- **Messages that sent an operator to sync to seed or repair the manifest name upgrade instead.**
- **Messages that name `pkit sync` as a routine fix stay.** Where sync can run they are right, and where it stops its own message names the remedy.
- **Status** shows an incomplete transition, and each component a transition would move, beside its backbone line. #1436 and #1440 extend status too.

### 9. A pinned project's upgrade runs under the code of its pin or of a newer release

- **The routed child,** the upgrade the router runs under the pin's code, first refuses to move a project on a candidate to any release but that candidate (refinement per [ADR-092](ADR-092-final-release-from-head.md) point 7). It then checks three cases, in this order:
  1. **A newer latest release that resolves:** it hands over to the latest through the bypass. Under `pkit upgrade --pre`, the candidate the manifest records takes the latest release's place where the manifest records a candidate (refinement per ADR-092 point 7); otherwise, the newest release, candidates included, does (refinement per ADR-089 point 8).
  2. **A recorded state ahead of the pin,** in `backbone_version` or `completed_version`: upgrade's older-direction check refuses (point 7). Offline, its message names reconnecting, since the latest's upgrade finishes the interrupted raise. Online, no release is newer than the pin, and the message names #1212's remedies. Where the recorded target is a candidate, the message names `pkit upgrade --pre` instead, online or offline, since no other release finishes that move (refinement per ADR-089 point 8 and ADR-092).
  3. **Otherwise,** at the latest, ahead of it or offline, the child runs the transition to its pin in its own process. In a candidate's own upgrade, it first refuses a window that starts above its cut's base, the last of its checks in point 4's order (refinement per ADR-092 point 9). It already runs the pin's code. A project already current at its pin returns before step 1 (point 4).
- **Handing over first still finishes the pin first.** The latest's upgrade runs from the recorded states, so it finishes the pin's interrupted transition on the way.
- **The older-direction check comes after the hand-over and before the child's own transition writes anything.** The hand-over is how a project whose content is ahead of its pin moves on.
- **Flags through the bypass:** a raise through the bypass passes `--dry-run` and `--force` to the target's upgrade. So a pinned dry run lists what the target's upgrade would do. `--no-pin` needs no passing, since a raise pins the project either way (ADR-064 point 2).
- **`pkit pin <newer>` takes `--force`,** with point 6's scope, and passes it on the same way. Its refusal of an older version still takes no override (ADR-049).
- **A pinned project whose installed pkit equals its pin** runs `pkit upgrade` in process, with no mark of a routed child. Its upgrade checks and advances as the routed child's does, and runs no tool step, as ADR-063 point 5 sets.
- **Its rollout:** this order lives in the routed child's code. A project pinned below the release that ships it gets the order on its next raise past that release.
- **Upgrade refuses under the router's fallback.** When the router cannot fetch the pin, it runs the installed pkit instead. It sets its fallback mark in that pkit's environment.
  - **The test:** the router's fallback mark is set, and `PKIT_NO_ROUTE` is not. `PKIT_NO_ROUTE` marks a deliberate bypass, by a raise or by an operator who asked for the running code.
  - **Where:** after the routed child's checks, so a routed child that inherited the mark never meets it. Before ADR-063's tool step, since a pinned project's upgrade never runs that step (ADR-063 point 5). Before anything is written.
  - **What it keeps:** the pin moves only to a release the upgrade resolved (ADR-049 point 3), except under a deliberate bypass.
  - **Its message** names the fallback's remedies (point 8).
- **The router does not change** (ADR-039 D2). It still degrades to the installed pkit. Upgrade refuses under it, and sync stops under it only where its guard finds a mismatch.

### 10. `sync --force` is ignored for one release, then removed

- **The flag's one effect, copying an older capability over a newer one, moves a version down.** So sync stops doing it (point 1).
- **For one release,** sync accepts `--force`, ignores it and says so. A flag whose meaning changes is one of COR-010's triggers, so that change ships a guidance migration, as `1.140.0/001` did for the router shim.
- **A later release removes the flag** (#1464), with a migration under the same trigger.
- **Note:** `pkit upgrade --force` (point 6) is another flag on another command, with its own scope.

### 11. Each writer of a project-owned path is named, and each owner of derivable state

The core layer writes a project-owned path only through a writer a record names (COR-001). Sync's one such writer is merge delivery (COR-059 point 2). This point names the lifecycle's writers, which COR-059 frames, and what regenerates each piece of derivable state.

| Project-owned path | Writer | Consent |
|---|---|---|
| `.pkit/manifest.yaml` | first install, a transition, capability install, register and uninstall, and the release step in project-kit's own source | the command's own |
| a component's manifest under its `project/` | first install, for each adapter it registers. Capability install, and uninstall, which removes it. A transition, which moves a capability's manifest there, records its skips and records each component's version (point 2). | the command's own |
| `.pkit/version-pin` | `pkit pin`, `pkit unpin` and `pkit upgrade` (ADR-049, ADR-064) | the command's own |
| `.claude/settings.json` and `CLAUDE.md` | merge delivery, run by init, sync, a transition and `pkit merge` (COR-002) | none asked, in the auto-add tier |
| `.claude/settings.json.pre-pkit` | first install, backing up a settings file that predates it | the command's own |
| a project artefact a capability's artefact collides with | the collision flow's override, in a capability's install or a transition (COR-017) | the person's answer |
| the seed paths below | first install, a capability's install for its own `project/` folder, and a transition of the backbone where one is missing (COR-059 point 8) | choosing the target (COR-059 point 4), or the command's own |
| `.pkit/agents/project/overlay.yaml` | also `pkit agents reconcile --write`, where the overlay is missing (COR-013), and a capability's install and register, and the install in the methodology's source, writing the defaults the capability declares (refinement per ADR-088) | its own `--write`; for a default, the run, or over a path that holds content, a person's answer at a terminal |
| the project rule set a capability declares, in `rule-sets/` under the internal documentation root | the capability's install, once for each install, where no rule set of the project's own inherits the capability's method set, directly or not (COR-017). A migration of that capability, inside a transition and on the same condition, for a project that installed the capability before it declared the set. | the command's own, or choosing the target for the migration (COR-059 point 4) |
| any file a migration writes | a migration, inside a transition, within what the owning record allows, such as COR-048 point 5 for the configuration file | choosing the target |
| the answers to a data point's question, where its definer records them | the definer's question command, which `pkit upgrade` and a capability's install, register and upgrade start once their operation is complete (COR-061) | the person's answer, given where a person can answer |

- **The seed paths** are what one seeding step creates, in first install and in a transition of the backbone alike. Sync creates none. Their kinds:
  - each area's `project/` folder, and the scratchpad's state folders
  - the agents' overlay, `.pkit/agents/project/overlay.yaml`
  - each adapter's `settings/project/` folder and its `settings.json`
  - each shipped capability's `project/` folder
- **The project rule set a capability declares is no seed path.** No transition creates it where it is missing, so a set the project removed stays removed (COR-017).
- **A deleted overlay is repaired by the command that needs it.** `pkit agents reconcile --write` creates a missing overlay from the same seed. It is the one writer outside the lifecycle that the table names, since it creates a seed path. Whether it stops under a version mismatch is the open question of point 7.
- **Other writers outside the lifecycle,** such as `pkit new` or `pkit config set`, are not listed here. A full inventory of every command's writes is outside COR-059's frame.
- **A write with no named writer, until #1600:** a transition's copy over a project's own area that point 13's test cannot tell apart.

| Derivable state | Regenerated by |
|---|---|
| the deployed skills and agents | each adapter's deploy primitives |
| the merged entries in `.claude/settings.json`, and `CLAUDE.md`'s include | each adapter's merge primitives |
| `.pkit/.gitignore` | the core layer's render of the runtime-ignore declarations of the backbone and each installed component (ADR-009 rule 7) |
| `.agent-workspace/` and its line in the local exclude file | the core layer's workspace step |
| the query commands' environments | the core layer's provisioning of each registered query command |
| `.pkit/rules/capabilities.md` | the core layer's render from `pkit rule-sets loaded` and the adapters' `loaded_rules:` (refinement per [ADR-076](ADR-076-capability-rules-index.md) point 2) |

- **First install, sync and a transition each regenerate every piece of derivable state.** None of it is recorded in a manifest (COR-010).
- **The local exclude file** (`.git/info/exclude`) belongs to the clone, not to the project's tree. Two writers keep apart in it: the workspace step adds one line, and `pkit visibility` keeps its own region (ADR-009).

### 12. A version identifies content only for a tagged install

- **A tagged install ties each pkit version to one content** (ADR-033). So sync's guard, which compares versions, is sound there and only there.
- **A release candidate's tag is a tagged install too.** A candidate's version names one content where its cut's branch kept the release workflow and the `pkit` it runs as the default branch has them, as PRJ-004 and PRJ-002 D5 keep it (refinement per ADR-089 point 2 and ADR-092 point 10).
- **An untagged install, from main, is vouched for by no version.** Its `VERSION` names the last release, while its files may be newer. The guard compares its version like any other, so the comparison vouches for nothing.
- **A release that moves only a component** cuts no tag (the release README). Under a tagged install it reaches a project with the next backbone release, through that release's transition.

### 13. A transition and sync stop on a clash of area names, and no core area but `rule-sets` is added until #1600

A project may create its own area at `.pkit/<name>/` (COR-011). A later release may ship a core area of the same name, and its copy would write over the project's area. Among published releases one such clash can happen, in `lifecycle`, and a test of the area's content stops the copy on that clash before writing. A hold keeps a release from adding another area or an adapter until #1600 builds the full check. One area passes the hold: `rule-sets`, the folder where the backbone keeps its method rule sets. The release that first ships it adds the third case the test cannot tell apart (below), which #1600 removes.

- **The clash that can happen:** a project's own area at `.pkit/lifecycle/`, made at a release before v1.149.0, which first shipped the core `lifecycle` area. Every other area a release propagates, but `rule-sets`, is in `install.PROPAGATED_AREAS` at the v1.134.0 tag, the first published release.
- **How the test tells the two apart:** the core `lifecycle` area holds `ownership.py`. A project's own area holds it only by chance, the first case below. The file came with the area's first propagation, in commit `3440f2a8`, and the core area has held it since.
- **A clash of area names:** the running pkit ships the core area, and something other than a folder holding the file `ownership.py` sits at `.pkit/lifecycle`. A link at that path is a clash too. An empty folder is no clash.
- **Every copy keeps the test true:** first install's copy and the propagation step write `ownership.py` first in that area. So an interrupted copy leaves the folder empty, or holding the file.
- **Where the test runs:**
  - a transition, in step 1, before anything is written
  - the propagation step, before it writes the methodology's trees. So sync meets the test too, on an untagged install as well (point 12).
- **A clash of area names stops the command.** It stops whether or not a person can answer, and under `--dry-run` too. It takes no override.
- **The message** names the path, and the running release, which ships the core area. It names the ways on:
  - **To move on:** move the project's area to another name, with what refers to it. Then run the command again.
  - **To stay,** after a transition's stop: an unpinned project pins its recorded release with `pkit pin`, point 8's Stay remedy. A project pinned at that release needs nothing, since the transition did not move its pin. The message names no way to stay for any other project, or after sync's stop, since sync already runs the recorded release.
  - **Where the folder is the methodology's own area and has lost `ownership.py`:** restore that file from git. Where git holds no copy of it, remove the folder, which holds none of the project's content. Then run the command again.
- **What the test cannot tell apart, until #1600:** a transition's copy writes over a project's own area in three cases:
  - a project's own `lifecycle` area that holds a file named `ownership.py`
  - a project's own area under a name core shipped before v1.134.0, in a project still at a release before core shipped that name
  - a project's own area at `.pkit/rule-sets/`, made at a release before the one that first ships the core `rule-sets` area

  This is a limit of this point, which #1600 removes. Sync meets the first two cases nowhere: its guard keeps it at the release the project records, and a project at a release that carries the test holds every core area that release ships. It meets the third on an untagged install from main (point 12), whose copy brings `rule-sets` into a project at a release before it.
- **The hold:** no release adds a core area or a core adapter until #1600 builds the full check, with the one exception below. A test holds it, and its message names #1600. It fails on any change, a removal included, to these:
  - the areas a release propagates, which are those #1572 left and `rule-sets`
  - the core adapters it ships
  - `ownership.py` in the core `lifecycle` area
- **The exception, `rule-sets`:** the backbone's method rule sets live at `.pkit/rule-sets/`, by the location rule of rule-set files (the schemas README, "Rule-set files"), and the area propagates them. The rule reads every Markdown file there, but its `README.md`, as a rule set the backbone ships. So in every release that ships the area, a project's own content there is read as the backbone's, and a project has no use for an area of that name. Before it, a project's own area of that name is the third case above, which #1600 removes.
  - **What the test holds:** `rule-sets` among the areas a release propagates, as it holds the others, so removing it fails as any other change does.
  - **What it is not:** a precedent. The exception names one area, and every other new area, and every new adapter, waits for #1600.
- **Why the hold covers adapters:** a project's own adapter, made by `pkit new adapter`, meets the same overwrite under a core adapter of its name.
- **What the hold leaves to #1600:** other names core writes under `.pkit/`, such as `capabilities`, which a capability's install creates.
- **Commands that meet no clash of area names:** `pkit capabilities install` and `pkit capabilities upgrade` copy one capability and no area. An install may create `capabilities`, as above. First install refuses a project that already holds `.pkit/`.
- **Its rollout:** the test binds only code that carries it. A transition run by a release without it copies without it, whatever path reaches that release.

## Rationale

**Why a transition calls the step, not the command.** The sync command's stop would otherwise fire inside an upgrade, where the running pkit is newer than the project by design. With the stop on the command alone, no caller has to tell the guard who it is.

**Why the target is `backbone_version`, and the completion is a new key.** An older pkit reads only `backbone_version`. Written first, the target shows that pkit a newer version, and #1212's refusal stops it (COR-059). A key that older code ignores carries the completion without a schema bump.

**Why neither key ever moves.** A target written first protects a project only while every older pkit finds `backbone_version` where it always was. A manifest-schema migration runs after the target is written. Had it moved the key, an older pkit could no longer read the target, and would not stop.

**Why seed paths fall between the migrations and derivable state.** Before the migrations, a migration that moves a project's file to a seed path would meet a fresh seed there. After derivable state, deploy and merge would read a missing overlay or a missing settings file. Between the two, neither happens.

**Why a migration reaches the running pkit.** By the time the migrations run, point 4's step 3 has copied the target's content. Only the running pkit ships that content (ADR-033). Any other release's code would answer about content it does not ship. A writing command such as `pkit config set` would write in that release's format. A routed run may also fetch over the network.

**Why the runner puts it there, rather than leaving it to the `PATH`.** Without the runner's `pkit`, a bare `pkit` reaches the running pkit on the common paths, but only by accident. Under a routed run or a raise, uv puts its environment first on the `PATH`, and an inherited variable stops the router. In an unpinned project, the running pkit is usually the first `pkit` on the `PATH`. Three cases fail:
- a transition run by a pkit the `PATH` does not find first
- a newer pkit run directly in a pinned project, where a bare `pkit` in its migrations routes to the pin
- a uv release that stops putting its environment first on the `PATH`

**Why a `pkit` on the `PATH`, and not a variable.** The runner's `pkit` serves every script as written: a bare `pkit`, a `command -v pkit` check, and every process that inherits the script's `PATH`. A variable a script must read serves only the scripts that remember it.

**Why the router is unchanged.** ADR-049 point 4 keeps the router routing every command uniformly, with no carve-out by command kind. The runner's `pkit` adds no case to the router. It runs the running pkit outside the router, as a raise runs its target's upgrade through the bypass. ADR-049 counts that bypass as no router change (point 5, and "Why the escape is the operator gesture, not a router carve-out"). The loop guard `PKIT_ROUTED` likewise switches routing off for a process the router started (ADR-063, "Why a guard of its own"). The module entry point, `python -m project_kit`, never enters the router. The marker adds no case either, since the router never reads it.

**Why a migration asks about content alone.** Step 3 copies the whole target before the first migration, so an answer about content describes one release. The recorded states move one at a time: the target first, each component as its migrations end, the completion last (point 4). Between those moves, an answer that reads them describes no release. Which components are installed settles in step 3, before the first migration.

**Why the runner's `pkit` lies inside the project.** Many Linux hosts and CI images mount the temporary folder so that no file there can run. There the check would stop every transition that runs a migration, even one whose scripts never run `pkit`. The transition writes inside the project anyway. Ignored there, the folder never shows in git's status, so a migration that checks for a clean tree, or stages every change, never meets it. A fresh folder for each set keeps two runs apart, and never reuses a `pkit` a killed run left, which may run another release's code. The temporary folder stays as the fallback, for a project whose own folder cannot run a file.

**Why the limit is enforced, not left to review.** Review reads the script, and misses a command that a helper or a tool starts from it. A refusal fails the migration at once, in its author's own test, before any project runs it. Sync's guard does not cover the limit. Inside a transition it stops only some such commands, for its own reason, and only while the completion is not recorded (point 7). So inside a transition of one capability it stops none.

**Why an adapter with no manifest runs no migration.** No adopter has run an adapter migration, and the one that exists repeats what merge does. So recording the bundled version loses nothing.

**Why `1.32.0/001` is rewritten too.** #1429's audit judged it safe, since its path is retired. Accepted COR-010's rule has no such exception.

**Why a transition refuses a component its bundle ships older.** Copying it would move its recorded version down, under migrations that run forward only (COR-010). Skipping it would leave the project at two releases, which COR-059 point 7 rules out. A refusal keeps both rules.

**Why a new skip is recorded before the copy.** Recorded at the restamp, a skip is lost when a migration stops the transition. The next upgrade would then ask again, and with nobody to answer it would refuse its own recovery.

**Why a clash of area names stops the copy, with no choice offered.** Of COR-017's choices, inspect only asks again, and a skip does not fit an area, since every project has every area (COR-011). An override would make the copy the writer of a whole tree it knows is the project's, and that content would still have to move. So the copy stops before writing, the outcome COR-059 point 7 gives a collision nobody answers.

**Why `lifecycle` alone, told by `ownership.py`.** Every other area a release propagates, but `rule-sets`, has shipped since v1.134.0, so a project at a published release already holds it as core. `lifecycle` first shipped in v1.149.0, and `ownership.py` came with it. A file tells it apart, not a version, since an install from main held the area before v1.149.0 was tagged (point 12).

**Why three cases wait for #1600.** Telling them apart needs two things no release records: which areas each earlier release shipped, and what core wrote in them. Releases before v1.134.0 had adopters, and their history is not published. A stop on the names core shipped then would stop such a project on core content, with no override. A project's own `rule-sets` area waits with them, since no file marks the core area apart from it.

**Why a hold, and not the full check now.** The full check tells every core area apart under every release, and #1600 settles COR-011 and COR-001 with it. Among published releases one clash can happen, in `lifecycle`, so the stop covers it. The release that first ships `rule-sets` adds the third case point 13 names, which #1600 removes, and the hold keeps every other area and adapter from adding more. Its test fails on any change to the areas, the core adapters or the file, so whoever makes one meets the hold first.

**Why `rule-sets` passes the hold.** The backbone's method rule sets need a home that sync propagates, and the location rule names `.pkit/rule-sets/` as that home. A project's own content there would be read as rule sets the backbone ships, so the folder is no place for a project's own area, and the widening the hold guards against is one a project cannot use. Waiting for #1600 would keep the backbone from shipping any rule set, its loaded set of operational rules among them ([COR-068](../../../.pkit/decisions/core/COR-068-loaded-rule-sets.md)).

**Why the hold's test fails on a removal, and on the file.** A release that moved `ownership.py` would stop every project on its own core area. A removed name could come back over content a retiring migration left there.

**Why `--force` names the gates' override.** COR-030 names the override `--force`, and `pkit capabilities upgrade --force` already overrides the same two gates. One name for one override across both transitions is learned once. Scoped to those gates, the flag loosens no stop that takes no override.

**Why a moving dependent is refused, and one the release ships only where its own move breaks the pair.** COR-030 keys its two dispositions to which side moves and whether the operator can resolve the pair by choosing a version. A dependent's move is refused, since the operator controls the dependent's version. A dependency's move only warns, since a refusal would hold the dependency until a dependent with a wider range exists. A transition of the backbone can move both sides of a pair: each capability the release ships moves with the target, and an externally-sourced capability's pin moves where the operator moves it. That pin is the operator's own choice of version, as the capability a transition of one capability moves is. So where its new range excludes the dependency where the transition leaves it, the transition refuses, and the operator resolves the pair by another pin, or by leaving that one where it is. A capability the release ships is not chosen apart from the target. Where its new range excludes the dependency's installed version, its own move breaks the pair, and the transition refuses, as COR-030 refuses a dependent's move. Where that range admits it, the dependency's move breaks the pair, and the transition warns, as COR-030 warns of a dependency's move. Moving the pin alone and then the backbone reaches the same pair with a warning, as COR-030's own order does where a dependent moves before its dependency. A pair neither side of which moves is no move's to judge, and validation reports it, as COR-030 reports the desync `--force` leaves.

**Why the fallback refusal keys on the router's mark.** Under the fallback the versions can look fine: the installed pkit may be newer than both the content and the pin. Only the router's mark says that the run is not the pin's code. `PKIT_NO_ROUTE` marks a deliberate bypass, by a raise or by an operator who asked for the running code, so that run proceeds.

**Why the routed child finishes its own pin.** It already runs the pin's code, so finishing a transition to the pin needs no fetch. Handing over to a newer latest release still comes first, since the latest's upgrade finishes everything from the recorded states. A recorded state ahead of the pin is refused before the child's own transition, which would take it down to the pin.

**Why a capability's manifest moves under `project/`, and before the copy.** Every ownership predicate already treats that folder as the project's, and COR-010 puts a component's manifest in its project-side directory. A file-level exception at the capability's root would fork the predicates, as #813 and #823 did. Moved after the copy, the manifest would already be gone, since the copy prunes its root position.

**Why a tagged install.** A version names one content only where the install is tied to a tag. A development version stamped on every untagged build would stop every untagged install in every project.

### Alternatives considered

- **A transition calls the sync command, which exempts its caller.** Rejected: the guard would depend on knowing its caller, and a missed case would stop the remedy itself.
- **The completion as a marker in a file of its own.** Rejected: an older pkit cannot read a marker it does not know (COR-059).
- **A version bump of the manifest schema for the new key.** Not taken: the key is optional, and every released writer keeps it.
- **Seed paths before the migrations, or at the end.** Rejected, for the reasons above.
- **A variable that names the running pkit, for a script to call.** Rejected: a script that runs a bare `pkit`, or starts a process that does, still reaches the router.
- **`PKIT_NO_ROUTE` in each script's environment.** Rejected: a bare `pkit` would still be the first on the operator's `PATH`, which may be another release. Point 14 says why a script sets no such variable.
- **The running interpreter's folder of scripts first on the `PATH`, with `PKIT_NO_ROUTE`.** Not taken: every other program in that folder would shadow the operator's, `python3` among them. An install run as `python -m project_kit` may hold no `pkit` there.
- **The runner's `pkit` in the temporary folder alone.** Rejected: where that folder forbids running files, every transition that runs a migration would stop.
- **Review holds the limit on what a migration runs, and no code enforces it.** Rejected: review misses a command that a helper starts, and nothing fails the migration in its author's test.
- **Each command refuses while the manifest shows a transition under way.** Rejected: an interrupted transition shows the same state, and there `pkit upgrade` is the remedy (point 8). A transition of one capability moves neither of the backbone's keys, so it shows none.
- **A name of its own for the gates' override on `pkit upgrade`, such as `--allow-desync`.** Not taken: one override would have two names, against COR-030's `--force`.
- **Refuse every pair out of range whose dependent moves.** Rejected: every shipped capability moves in a transition of the backbone, so a moved pin outside a shipped dependent's unchanged range would be refused there, and only warned of in a transition of that pin alone, against COR-030's split.
- **Judge a pin the operator moves by whether its range admits the dependency's installed version, as a capability the release ships is judged.** Not taken: the operator chooses the pin's version, and COR-030 refuses a dependent's move because the operator controls that version. Judged so, a pin moved beside the backbone into a range that excludes where the release takes its dependency would only warn, though leaving the pin where it is avoids the pair.
- **Upgrade under the fallback raises the pin to the installed pkit.** Rejected: ADR-049 point 3 raises a pin to the latest release, not to whatever is installed.
- **A capability with no readable version runs every migration it ships.** Rejected: the replay is the backbone's alone (COR-059 point 6). It would also run project-management's `0.54.0/001`, which grandfathers a bootstrap that may never have happened.
- **A migration script that moves a capability's manifest.** Not taken: the transition already moves it before its copy, so a script would repeat that code.
- **Sync moves a root manifest before its copy.** Rejected: sync writes a project-owned path only through merge delivery (COR-059 point 2). It skips that capability instead, and the guard stops sync anyway until the project's first transition.
- **The manifest under `project/` wins over a root one.** Rejected: a root manifest beside it comes from an interrupted move, or from a write that does not know the move. Either way the root one names the content the project holds.
- **A transition skips a component its bundle ships older, as sync does.** Rejected: the project would hold two releases (COR-059 point 7).
- **A new skip recorded at the restamp.** Rejected: an interrupted transition would ask again, and with nobody to answer would refuse its own recovery.
- **COR-017's flow for a clash of area names.** Rejected: every project has every area (COR-011). An override would make the copy a writer over a whole tree it knows is the project's (COR-001).
- **The transition renames the project's area.** Rejected: a rewrite of the project's own words needs a person to review its diff (COR-059 point 10).
- **The full check now:** each release lists its areas in its own content, with a table for the releases before the list. Not taken, as the maintainer decided for #1572 on 15 October. Among published releases one clash can happen, in `lifecycle`. The release that first ships `rule-sets` adds the third case point 13 names, which #1600 removes, and #1600 builds the check before a release adds any other core area.
- **`lifecycle` told by the version the project records.** Rejected: an install from main held the core area while it recorded v1.148.x (point 12).
- **The test in a transition alone.** Rejected: sync's copy on an untagged install meets the same case (point 12). Every copy passes the propagation step, so a test there meets each caller.
- **The transition's copy named the writer of what the test cannot tell apart (point 11).** Not taken: its consent would rest on what the copy reads, not on a person (COR-059 point 4). #1600 removes the three cases instead.
- **A development version stamped on untagged builds.** Rejected, as the maintainer decided for #1429 on 11 October.

## Implications

- **Records refined in place** (#1457): ADR-049, ADR-063 and ADR-064, where they say any of these:
  - that a re-run recovers an interrupted upgrade
  - that sync writes `backbone_version`
  - how upgrade acts under the router's fallback
  - that a pinned upgrade at the latest release changes nothing (ADR-049 point 5, ADR-064's Implications)
  - that upgrade runs sync (ADR-063 point 3, ADR-064 point 1)
  - that upgrade stops on a `.pkit/` with no manifest (ADR-063 point 5). It writes the manifest at its target instead (point 2).
  - that `pkit pin` refuses with the seed-the-manifest posture `upgrade` uses (ADR-049 point 3). Pin still refuses there, and names `pkit upgrade`.
- **PRJ-007 is refined in place** (#1459): the release step writes both keys. Its sentence that install and upgrade write `backbone_version` when an adopter syncs names the transition instead.
- **PRJ-004 is refined in place** (#1465): its canonical install names a tag the release-tag workflow keeps on the highest release's commit (point 12). `pkit init` ends by printing that install.
- **Where COR-011 and COR-001 do not hold, until #1600 settles them:**
  - COR-011 says an adopter cannot create an area under a name core already ships, so no project's area collides with a core one. COR-001 says an extension's names do not collide with core's. `lifecycle` collided when a later release shipped it. Point 13 stops on that clash, and its hold keeps a release from adding any other area but `rule-sets`.
  - COR-011 says sync never touches a project's own area, and a transition copies through sync's propagation step (point 1). COR-001 lets the core layer write a project-owned path only through a writer a record names. In the three cases point 13's test cannot tell apart, a transition's copy writes over a project's own area. No record names that copy as their writer.
- **This record supersedes nothing.**
- **Conversions stay out of the transition** (COR-059 point 10). #1433 realises them.
- **Docs:** each issue updates the lifecycle README, the CLI reference and the migration-authoring skill where it changes what they say.
- **Migrations:** ignoring `sync --force` and removing it each ship one (point 10). The new key and the manifest's move need none.
- **Where the code differs** from this record, beyond what the Context lists, at the time of writing:
  - `run_upgrade`'s early return compares `backbone_version` alone.
  - `install._install_adapter` leaves out `permission-enforcement.yaml`.
  - `capabilities` reads and writes a capability's manifest at its root, and `manifest.write_component_manifest` replaces `backend_state` whole.
  - Where the code differs from what points 1, 4 and 6 decide of an externally-sourced capability, ADR-040's Implications list it, with the work that brings it in line.
  - `pkit upgrade` skips a capability its bundle ships older, through sync's capability downgrade check, where point 7 refuses.
  - `upgrade._check_capability_dep_conflicts_for_upgrade` reads the installed versions.
  - `upgrade._auto_advance_pinned` compares only the latest release with the pin, and returns when they are equal.
  - Under the router's fallback, upgrade raises the pin to the installed version.
  - `pkit agents reconcile --write` stops on a missing overlay, and names `pkit init`.
  - The install code's override copies the capability's artefact and leaves the project's in place, unlike point 6's. How the install code comes into line is an open question for a follow-up.
- **Stands on these records, all accepted:**
  - COR-001, COR-002, COR-004, COR-010, COR-011, COR-013, COR-017, COR-030, COR-031, COR-041, COR-048, COR-053, COR-059 and COR-061
  - ADR-009, ADR-033, ADR-039, ADR-040, ADR-049, ADR-057, ADR-059, ADR-063, ADR-064, PRJ-004 and PRJ-007
