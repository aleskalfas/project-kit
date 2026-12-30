---
reader: user
kind: guide
pkit:
  friction:
    anchors:
      path:
        - .pkit/adapters/claude-code/permission-hook.py
        - .pkit/capabilities/project-management/scripts/add-milestone-category.py
        - .pkit/capabilities/project-management/scripts/bootstrap.py
        - .pkit/capabilities/project-management/scripts/check-topology.py
        - .pkit/capabilities/project-management/scripts/create-milestone.py
        - .pkit/capabilities/project-management/scripts/create-seats.py
        - .pkit/capabilities/project-management/scripts/done-work.py
        - .pkit/capabilities/project-management/scripts/land-work.py
        - .pkit/capabilities/project-management/scripts/pre-check.py
        - .pkit/capabilities/project-management/scripts/promote-issue.py
        - .pkit/capabilities/project-management/scripts/release-seat.py
        - .pkit/capabilities/project-management/scripts/review-pr.py
        - .pkit/capabilities/project-management/scripts/seats.py
        - .pkit/capabilities/project-management/skills/pm/work-loop.md
      record:
        - COR-039
        - "project-management:DEC-016"
        - "project-management:DEC-035#6"
        - "project-management:DEC-058"
        - "project-management:DEC-059"
        - "project-management:DEC-090"
        - "project-management:DEC-093"
        - "project-management:DEC-095"
        - "software-engineering:DEC-020#1"
        - "software-engineering:DEC-015#4"
      artefact:
        - .pkit/capabilities/project-management/README.md#adopter-setup
        - .pkit/capabilities/project-management/README.md#2-author-the-project-side-config
        - .pkit/capabilities/project-management/README.md#3-bootstrap
        - .pkit/capabilities/project-management/README.md#4-verify-with-pre-check
        - .pkit/capabilities/project-management/README.md#topologies-of-seats--create-seats--check-topology--take-seat--release-seat--seats-per-project-managementdec-059-topology-of-seats
        - .pkit/capabilities/project-management/README.md#taking-the-next-ready-task--next-task-per-project-managementdec-059-topology-of-seats-point-7
        - .pkit/capabilities/project-management/README.md#a-seats-agent-and-its-loop--the-pm-skills-work-loop-per-project-managementdec-059-topology-of-seats-point-8
        - .pkit/capabilities/project-management/README.md#landing-a-pull-request-in-one-command--land-work-1203
        - .pkit/capabilities/project-management/README.md#closing-reopening-and-editing-an-issue--close-issue--reopen-issue--edit-issue
        - .pkit/capabilities/project-management/README.md#what-the-lifecycle-commands-write-for-an-instance-per-project-managementdec-035-instance-ownership-and-project-managementdec-043-ownership-substrate-selection
        - .pkit/cli/README.md#init
        - .pkit/cli/README.md#surface
        - .pkit/permissions/README.md#the-read-only-text-filters-and-uv-run
        - docs/permissions/README.md#turning-it-on
        - docs/010-nobody-at-the-terminal.md#a-question-nobody-is-there-to-answer
      source:
        - seats-recorded-run
        - claude-code-headless
        - claude-code-permissions
---

# Run a planner and two workers in their own clones

Several Claude Code sessions can work one project at once, each in a clone of its own. Each clone takes a *seat*, a named place in the project's list of agents. The planner's seat files the work, and two workers' seats take its Tasks from one shared pool. You approve the plan, and you authorise each merge.

This runbook takes one run from an empty repository to a drained backlog. It shows what each command printed in a run recorded on 4 December 2026, and what that run measured ([the run's record](https://github.com/aleskalfas/project-kit/issues/2144#issuecomment-7421536333)). What each command does, and how it fails, is in [project-management's reference, "Topologies of seats"](../../../.pkit/capabilities/project-management/README.md#topologies-of-seats--create-seats--check-topology--take-seat--release-seat--seats-per-project-managementdec-059-topology-of-seats).

## Contents

<!-- pkit:contents -->
- [Why it matters](#why-it-matters)
- [A first look](#a-first-look)
- [How a run works](#how-a-run-works)
- [Before you start](#before-you-start)
- [1. Create the repository and its clones](#1-create-the-repository-and-its-clones)
- [2. Install project-kit in the planner's clone](#2-install-project-kit-in-the-planners-clone)
- [3. Declare the seats](#3-declare-the-seats)
- [4. Prepare each clone for sessions nobody watches](#4-prepare-each-clone-for-sessions-nobody-watches)
- [5. Give the planner a milestone](#5-give-the-planner-a-milestone)
- [6. Start the planner, and approve its plan](#6-start-the-planner-and-approve-its-plan)
- [7. Start the workers](#7-start-the-workers)
- [8. Land each pull request](#8-land-each-pull-request)
- [9. Recover a dead worker's seat](#9-recover-a-dead-workers-seat)
- [10. End the run](#10-end-the-run)
- [What a run measures](#what-a-run-measures)
<!-- /pkit:contents -->

## Why it matters

One agent builds one Task at a time. Several agents can build several, but only where each knows what the others hold:

- **Two sessions in one checkout share its files.** One session's edits land on the branch the other is building.
- **Two agents may start the same Task.** Without a claim on it, the second never learns that the first began.
- **A session that dies leaves its work held.** Nothing tells another agent that it may take the work over.
- **An agent may merge what nobody approved.** With several agents at work, you see each change only if each merge waits for you.

## A first look

Once the seats are declared, `pkit pm seats` lists them in any clone, read from the default branch:

```sh
pkit pm seats
```

In the recorded run, a worker's clone listed three free seats:

```text
seats: the topology of origin/main at 2836c208..., 3 seat(s)
  1. planner (planner, agent project-manager, organizer), #1: free
  2. worker-1 (worker, agent project-manager, directed by no seat), #2: free
  3. worker-2 (worker, agent project-manager, directed by no seat), #3: free
```

Each seat names its *state issue*, the issue that records who holds the seat (project-management DEC-058). Two worker sessions were then started with nothing but "Take the seat worker-1 and run its loop", and the same for worker-2. Each took one of the two Tasks the plan said could start at once.

**Note:** the numbers in this page's output are the issues and pull requests of the run's own repository.

## How a run works

The work passes along in three steps:

1. Your intent reaches the planner.
2. The planner's Tasks reach the pool.
3. Each worker takes one, builds it, and hands you a pull request to land.

```mermaid
flowchart TD
  accTitle: How a run with seats works
  accDescr: You give the planner your intent, and it shows you a plan. Once you approve it, the planner files the plan's Tasks with no owner, so they enter the shared pool. Each worker takes the next ready Task from the pool, and its claim keeps the other worker off that Task. The worker builds the Task in its own clone and opens a pull request, which is reviewed. You authorise each merge into the default branch.
  you["You"] -->|"your intent"| planner["The planner's seat"]
  planner -->|"a plan to approve"| you
  planner -->|"files the approved Tasks, no owner"| pool[("The shared pool")]
  pool -->|"the next ready Task, claimed"| w1["worker-1's seat"]
  pool -->|"the next ready Task, claimed"| w2["worker-2's seat"]
  w1 -->|"a pull request"| review["Its review"]
  w2 -->|"a pull request"| review
  review -->|"you authorise the merge"| main["The default branch"]
```

- **The topology** is the list of seats, committed in `project/topology.yaml`. Every clone reads it from the default branch, so a change to it binds once it merges (project-management DEC-059 point 1).
- **A seat** is held by one clone at a time, by a claim on its state issue. The first claim on a free seat holds (DEC-059 point 4).
- **The pool** offers a worker the next ready Task: in Backlog, with no owner, and waiting on nothing still open (DEC-059 point 7). The worker's claim keeps every other agent off that Task (DEC-035 point 6).
- **A worker** builds its Task in its own clone, and asks for its pull request's review ([the reference, "A seat's agent and its loop"](../../../.pkit/capabilities/project-management/README.md#a-seats-agent-and-its-loop--the-pm-skills-work-loop-per-project-managementdec-059-topology-of-seats-point-8)). A review waits for each change ahead of it that it clashes with (project-management DEC-090 point 3).
- **No seat authorises a merge,** nor anything else a person authorises (DEC-059 point 8). You land each pull request.
- **A seat stays taken until it is released,** by its own clone or by force (DEC-059 point 5). A clone that goes silent keeps its seat.
- **A Task whose worker stops building it returns to the pool.** The worker's work renews its claim on the Task In Progress. Once no renewal came within the limit, a day by default, the claim lapses (DEC-059 point 9). The pool then offers the Task again, though the silent clone keeps its seat ([the reference, "What the lifecycle commands write for an instance"](../../../.pkit/capabilities/project-management/README.md#what-the-lifecycle-commands-write-for-an-instance-per-project-managementdec-035-instance-ownership-and-project-managementdec-043-ownership-substrate-selection)).

## Before you start

You need these on one machine, as the recorded run had:

- **Claude Code,** signed in. Each seat's agent runs in a Claude Code session.
- **`pkit`,** on your `PATH`.
- **`gh`,** signed in to GitHub with `gh auth login`. project-management keeps its work in a GitHub repository ([the reference, "Adopter setup"](../../../.pkit/capabilities/project-management/README.md#adopter-setup)).
- **The project's own tools,** such as `uv` for a Python project like the recorded run's.

The three clones sit side by side in one folder, under the names of their seats. The recorded run used one GitHub account for all three.

## 1. Create the repository and its clones

Create the repository yourself, on GitHub. An agent's session changes only its own repository, so no agent creates one for you (COR-039). Then clone it once for each seat:

```sh
git clone git@github.com:<owner>/<repository>.git planner
git clone git@github.com:<owner>/<repository>.git worker-1
git clone git@github.com:<owner>/<repository>.git worker-2
```

The recorded run's repository started empty. A small Python library went to `main` first: one function that converts lengths, and its test.

## 2. Install project-kit in the planner's clone

In the planner's clone, install project-kit and the four capabilities the run uses. Below, a fresh repository named `planner` stands in for the clone:

```console
$ cd "$TMPDIR" && git init -q planner && cd planner
$ pkit init --here --yes | grep -A4 "Add to your .gitignore" | tail -n 4
       .claude/settings.local.json
       .claude/worktrees/
       !.claude/skills/
       /.agent-workspace/
$ pkit capabilities install project-management | grep "not asked"
  1 question(s) the data points declare were not asked, and nothing was recorded: nobody can answer here, since standard input and standard output are not both terminals (COR-061). Run each at a terminal to answer it:
  not asked    pkit::work-tracking:fixers: pkit project-management ask-fixers
$ pkit capabilities install software-engineering >/dev/null 2>&1
$ pkit capabilities install software-engineering-python >/dev/null 2>&1
$ pkit capabilities install living-docs >/dev/null 2>&1
```

- **`pkit init` names lines for your `.gitignore`,** such as `.claude/settings.local.json` and `/.agent-workspace/`. Add them before you commit ([the CLI reference, `init`](../../../.pkit/cli/README.md#init)).
- **`capabilities install` takes no `--yes`** ([the CLI reference, "Surface"](../../../.pkit/cli/README.md#surface)). Run with no terminal, it asks nothing. It names each question it left, for you to run at a terminal ([Running pkit with nobody at the terminal](../../010-nobody-at-the-terminal.md#a-question-nobody-is-there-to-answer)).

Then write project-management's configuration by hand, since its bootstrap refuses without it ([the reference, "Author the project-side config"](../../../.pkit/capabilities/project-management/README.md#2-author-the-project-side-config)). The recorded run's file, `project/config.yaml` in project-management's folder, has its pull requests reviewed by agents:

```yaml
schema_version: 2
has_projects_v2_board: false
workstreams: []
review:
  mode: agent
  agents:
    effort: medium
    local_registered:
      - name: pm-reviewer
```

The workstreams go in `workstreams.yaml` beside it:

```yaml
schema_version: 1
workstreams:
  - library
  - docs
```

Bootstrap creates the labels on GitHub, and `pre-check` checks the setup ([the reference, "3. Bootstrap"](../../../.pkit/capabilities/project-management/README.md#3-bootstrap) and ["4. Verify with pre-check"](../../../.pkit/capabilities/project-management/README.md#4-verify-with-pre-check)). Then commit and push to `main`:

```sh
pkit pm bootstrap --yes --waits-checks
pkit pm pre-check
git add -A
git commit -m "chore: install project-kit"
git push origin main
```

The recorded run's bootstrap and pre-check ended with these lines:

```text
Bootstrap complete. Created 16; skipped 0 existing; 0 by mode; 0 failed.
The checks of waits: on, as --waits-checks answers.
0 fail(s), 5 skip, 16 ok — pre-check passed.
```

`--waits-checks` turns on the checks of a Task's waits ([the reference, "3. Bootstrap"](../../../.pkit/capabilities/project-management/README.md#3-bootstrap)). A worker then takes only a Task whose waits hold it back nowhere ([the reference, "Taking the next ready Task"](../../../.pkit/capabilities/project-management/README.md#taking-the-next-ready-task--next-task-per-project-managementdec-059-topology-of-seats-point-7)).

## 3. Declare the seats

On a branch of the planner's clone, write the topology in `project/topology.yaml`, beside the configuration:

```yaml
schema_version: 1
settings:
  release_mode: tolerant
seats:
  - name: planner
    role: planner
    organizer: true
  - name: worker-1
    role: worker
  - name: worker-2
    role: worker
```

- **The organizer seat** may release another seat by force, as "Recover a dead worker's seat" below does.
- **`tolerant`** is the one release mode built. A seat stays taken until it is released.

`create-seats` creates each seat's state issue, and writes its number into the file. `check-topology` checks the file against the default branch ([the reference, "Topologies of seats"](../../../.pkit/capabilities/project-management/README.md#topologies-of-seats--create-seats--check-topology--take-seat--release-seat--seats-per-project-managementdec-059-topology-of-seats)):

```sh
git checkout -b chore/seats
pkit pm create-seats --yes
pkit pm check-topology
```

In the recorded run, they printed these lines:

```text
  seat planner: created #1, and its number is written
  seat worker-1: created #2, and its number is written
  seat worker-2: created #3, and its number is written
[ok] every seat of project/topology.yaml names its state issue: commit the file.
check-topology: project/topology.yaml, 3 seat(s)
  base: origin/main at dcb054b...
[ok] no problem found.
```

`create-seats` now also prints a filter for GitHub's list of issues, `is:issue is:open is:unlocked`. Each state issue is locked as it is created, so the filter hides them. The filter also hides any issue of work whose conversation someone locked, by hand, as a moderator or by a bot ([the reference, "State issues"](../../../.pkit/capabilities/project-management/README.md#state-issues--shared-state-that-changes-while-agents-work-per-project-managementdec-058-state-issues)). The recorded run came before that line, so its lines above do not show it.

Commit the file, and merge the branch through a pull request. Then pull `main` in each worker's clone. `pkit pm seats` there lists the three seats free, as in "A first look" above.

## 4. Prepare each clone for sessions nobody watches

A seat's session runs with nobody to answer a prompt. So each clone needs Claude Code's trust, and a permission setup, before its first session.

### Trust each clone's folder

Open Claude Code once in each clone, and accept its trust dialog:

```sh
cd planner
claude
```

Until then, Claude Code ignores the project's allow rules ([Claude Code, "Project allow rules and workspace trust"](https://code.claude.com/docs/en/permissions#project-allow-rules-and-workspace-trust)). So every `pkit` call waits for an approval. The recorded run's first planner session, started before this step, stopped there after 88 seconds and took no seat. Claude Code printed this line:

```text
Ignoring 39 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["<path>/planner"].hasTrustDialogAccepted: true in <home>/.claude.json.
```

### Set up the permissions, and decide who runs the tests

At a terminal in each clone, set up the permission layer for agents that work with nobody watching each call:

```sh
pkit permissions setup autonomy
```

The setup activates a profile, registers the permission hook, and sets up the OS sandbox except on macOS ([the permissions guide, "Turning it on"](../../permissions/README.md#turning-it-on)). It stops where Claude Code must restart. Run it again after the restart, until it says the goal is reached.

The recorded run took no such step, and its workers could not run the project's tests. `uv run pytest`, `python` and `uv lock` each waited for an approval nobody was there to give. Each worker left its pull request's test box unticked, and said why. So the person ran the tests in the worker's clone, and ticked the box.

No shipped profile allows `uv run`, which confines nothing it runs ([the permissions reference, "The read-only text filters and `uv run`"](../../../.pkit/permissions/README.md#the-read-only-text-filters-and-uv-run)). Allowing it is your choice for the project. Below, the hook leaves a test run to Claude Code, which asks, until a grant allows `uv run` for every agent:

```console
$ echo '{"tool_name":"Bash","tool_input":{"command":"uv run pytest -q"}}' | .pkit/adapters/claude-code/permission-hook.py
$ pkit permissions grant all uv-run
granted: all allow uv-run
$ echo '{"tool_name":"Bash","tool_input":{"command":"uv run pytest -q"}}' | .pkit/adapters/claude-code/permission-hook.py
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow", "permissionDecisionReason": "allow grant for operator on ['uv-run']"}}
```

- **Granting it:** run the grant in the planner's clone, and merge the file it writes to `main`. The hook reads it in each clone that pulls `main`.
- **Not granting it:** run the tests yourself whenever a worker asks, as the recorded run did.

## 5. Give the planner a milestone

The planner files its Tasks into a milestone you name. A milestone needs a category first, which project-management's configuration declares (project-management DEC-016). Declare it on a branch, and merge it:

```sh
pkit pm add-milestone-category milestone --title-format 'Milestone {n}: {name}' --close-trigger content-based --yes
```

Then create the milestone:

```sh
pkit pm create-milestone milestone --name "More units" --description "The units library converts mass, temperature and time." --yes
```

The recorded run first tried the milestone with no category. `create-milestone` refused, and named the command that declares one:

```text
error: no milestone categories declared in .pkit/capabilities/project-management/project/config.yaml. Per [project-management:DEC-016-time-bound-containers], at least one milestone_categories: entry is required before any Milestone is filed. Declare a category first, then re-run:
  pkit pm add-milestone-category milestone --title-format '<a format with {n} and {name}>' --close-trigger <date-based|content-based|either>
```

## 6. Start the planner, and approve its plan

Start the planner's session in its clone, with the seat's agent and the seat's name. Give it your intent and the milestone, and ask for the plan before anything is filed:

```sh
PKIT_AGENT=project-manager PKIT_SESSION_NAME=planner claude -p --agent project-manager --output-format json "Take the seat planner and run its loop. Intent: the units library converts mass, temperature and time as well as length. Plan it as small Tasks (4 to 6) for milestone 1, More units, and show me the plan for approval before filing anything."
```

- **`PKIT_AGENT`** names the session's agent definition. A clone takes only a seat whose definition its session follows ([the reference, "Topologies of seats"](../../../.pkit/capabilities/project-management/README.md#topologies-of-seats--create-seats--check-topology--take-seat--release-seat--seats-per-project-managementdec-059-topology-of-seats)).
- **`PKIT_SESSION_NAME`** names the session that runs the seat's loop. Every reader of the issues sees it, so give the seat's name ([the reference, "Topologies of seats"](../../../.pkit/capabilities/project-management/README.md#topologies-of-seats--create-seats--check-topology--take-seat--release-seat--seats-per-project-managementdec-059-topology-of-seats)).
- **`--output-format json`** ends the run with its session id, its time and its cost ([Claude Code, "Run Claude Code programmatically"](https://code.claude.com/docs/en/headless)). "What a run measures" below adds them up.

In the recorded run, the planner took its seat, had the critic review its slicing, and showed this plan:

| # | Type | Title | Waits on |
| --- | --- | --- | --- |
| T1 | Task (feature) | Library converts mass (kg, g, mg) and time (s, min, h) | nothing |
| T2 | Task (feature) | Library converts temperature between C, F and K | nothing |
| T3 | Task (docs) | README documents converting length, mass, temperature and time | T1, T2 |
| T4 | Task (maintenance) | Version 0.2.0 ships mass, temperature and time | T1, T2, T3 |

Mass and time share one Task, since every converter adds code at the same place in one file.

This setup installs software-engineering, so a plan you get today also says whether the work takes a design brief (software-engineering DEC-020 point 1). Its line reads "Design brief: yes" or "Design brief: no, because …". For this work it would say no, because the Tasks share no main choice that is still open.

Such a plan also asks about each new kind of software, such as a first web page (software-engineering DEC-015 point 4). This work adds to a library already on `main`, so the plan would ask nothing.

Approve the plan in the same session, by the session id the first run printed:

```sh
PKIT_AGENT=project-manager PKIT_SESSION_NAME=planner claude -p --resume <session id> --agent project-manager --output-format json "Approved as planned. File the four Tasks and move them to Backlog."
```

The planner filed the four Tasks with no owner in the milestone, each waiting as the plan said. Its move of the Tasks to Backlog then failed in `promote-issue`:

```text
ModuleNotFoundError: No module named 'pathspec'
```

The Tasks could be taken all the same. An open Task with a milestone and no state label reads as Backlog ([the reference, "Closing, reopening and editing an issue"](../../../.pkit/capabilities/project-management/README.md#closing-reopening-and-editing-an-issue--close-issue--reopen-issue--edit-issue)). Your approval is not recorded on them, though.

## 7. Start the workers

Start one session in each worker's clone, each in a terminal of its own, so that both run at once. Give each nothing but its seat:

```sh
PKIT_AGENT=project-manager PKIT_SESSION_NAME=worker-1 claude -p --agent project-manager --output-format json "Take the seat worker-1 and run its loop."
```

In worker-2's clone, run the same with worker-2's name.

Each worker first goes on with what its clone has in flight. It then takes the next ready Task, builds it, and opens its pull request. Where agents review your changes, it also starts the review, once the checks let it ([the reference, "A seat's agent and its loop"](../../../.pkit/capabilities/project-management/README.md#a-seats-agent-and-its-loop--the-pm-skills-work-loop-per-project-managementdec-059-topology-of-seats-point-8)).

A session ends once nothing is ready for it and its reviews have ended. Start it again when a merge makes more Tasks ready ([the pm skill's work loop](../../../.pkit/capabilities/project-management/skills/pm/work-loop.md)).

In the recorded run, worker-1 took mass and time, and worker-2 took temperature, 20 seconds apart. Both changes added code at the end of one file. worker-1 later built the temperature Task too, and its report held that pull request behind the first:

> **Why #11 is held:** both pull requests add code to the end of the same file. #10 is ahead in line, so #11's review waits until #10 lands. After that, I bring the main branch into #11, fix the overlap once and push.

Once #10 landed, worker-1's next session merged `main` into #11, kept both sides and pushed. It did not ask for #11's review again, so the review came only with the landing ("Land each pull request" below). The loop as it stands starts that review itself.

## 8. Land each pull request

Land each pull request from any clone, such as the planner's. Whose Task it is decides no step of the landing, since your authorisation decides the merge (project-management DEC-093 point 1).

`land-work` reviews and merges in one command. Run it without `--yes` first. Its `ready:` line names the head, and the command that merges it ([the reference, "Landing a pull request in one command"](../../../.pkit/capabilities/project-management/README.md#landing-a-pull-request-in-one-command--land-work-1203)):

```sh
pkit pm land-work 6
```

- **A clone with no branch for the Task,** such as the planner's, stops first. It names the open pull request, and the `git fetch` that makes its branch here with no checkout. Run that fetch, then `land-work` again.
- **A project whose pull requests run no checks** says so with `pull_request_checks: false` in project-management's configuration. `land-work` then finds no workflow that runs on the pull request, no check the base requires and none reported. It goes on to the review without waiting.

The recorded run came before landing from any clone, and before the declaration. From the planner's clone, the merge refused another seat's Task:

```text
[refused] done-work #6: #6 is owned by seat worker-1, instance 2, and this clone is seat planner, instance 1. The clash guard refuses an ordinary command on another instance's issue (DEC-035 point 6). Leave it to its owner, or pass --bypass-owner "<reason>" to act anyway: the reason is posted on the issue as an audit comment.
```

Its project runs no checks on pull requests, and declared nothing. So `land-work` waited 30 minutes for a check nobody reports, and stopped. The run then reviewed and merged in two commands, each giving the Task's number:

```sh
pkit pm review-pr 6
pkit pm done-work 6 --yes
```

In the recorded run, these lines came from the two commands:

```text
  agents: pm-reviewer, docs-reviewer, code-reviewer, security-reviewer
  clash: none with main at 38269c8 or the 0 changes ahead
  [pm-reviewer] posted APPROVED
  [docs-reviewer] posted APPROVED
  [code-reviewer] posted APPROVED
  [security-reviewer] posted APPROVED
  ci-status: green (no check reported, and main requires none)
  merged PR #10
  deleted remote branch feat/6-library-converts-mass-kg-g
[ok] merged + closed #6
```

> [!WARNING]
> Where no check runs on pull requests, `done-work` merges what nobody tested. In the recorded run, the first pull request merged before anyone ran its tests. Run them first in the worker's clone, or allow the workers to run them ("Set up the permissions" above).

The four pull requests of the recorded run merged this way, each on its first review. The documentation change drew two reviewers, and each of the other three drew four.

## 9. Recover a dead worker's seat

A worker's seat stays taken when its session dies. Free it by force from the organizer's clone, the planner's here, or from any clone yourself. In the recorded run, worker-2's session was killed while it built temperature, its edits not yet committed:

```sh
pkit pm seats
pkit pm release-seat worker-2 --force --reason "worker-2's session died mid-build of #7; the person frees its seat so another worker can take #7" --yes
```

`seats` showed the seat still held, and the release freed it:

```text
  3. worker-2 (worker, …), #3: held by @<account>, clone 6a18e387…, at …/worker-2; session worker-2 …
[ok] released the seat worker-2 by force, on #3, from @<account>, clone 6a18e387…. The reason is on the state issue. Each claim its clone made as that seat stops counting, with no write to those issues (DEC-059 point 5).
```

- **Who may release by force:** the organizer seat's clone, or you in any clone. You authorise it at a terminal or with `--yes`, and an agent never passes `--yes` for itself ([the reference, "Topologies of seats"](../../../.pkit/capabilities/project-management/README.md#topologies-of-seats--create-seats--check-topology--take-seat--release-seat--seats-per-project-managementdec-059-topology-of-seats)).
- **What the release frees:** the dead clone's Task In Progress goes back to the pool, for the next free worker to take over. worker-1 took temperature once it had opened its first pull request. It started from `main`, since worker-2 had pushed nothing.
- **Without the release:** the dead clone's claim on its Task In Progress lapses once no renewal came within the limit, a day by default. The pool then offers the Task again, while the seat stays taken. The topology's `settings.claim_lapse_hours` sets the limit ([the reference, "Topologies of seats"](../../../.pkit/capabilities/project-management/README.md#topologies-of-seats--create-seats--check-topology--take-seat--release-seat--seats-per-project-managementdec-059-topology-of-seats)). The release frees the Task at once, and the seat too.
- **What the release leaves:** the dead session's edits stay in its clone. The next session there takes the seat up, then stops before any Task. Its loop takes work only in a clean folder ([the pm skill's work loop](../../../.pkit/capabilities/project-management/skills/pm/work-loop.md)).

That next session asks you what to do with the edits. In the recorded run, worker-2's new session asked:

> The loop takes a new task only when the folder is clean, because the next task's branch is cut from here. I didn't make these changes, so I won't throw them away without your go-ahead. … I recommend setting them aside rather than deleting them.

Answer in the same session, by its session id. Told "set them aside", worker-2 stashed them under a label, moved to the latest `main`, and went on with its loop.

## 10. End the run

When the pool is drained, release each seat from its own clone:

```sh
pkit pm release-seat
```

A seat nobody releases stays taken. The recorded run ended with all three seats held, since nobody released them. `pkit pm seats` shows each seat free once it is released.

## What a run measures

These measures let a run with seats be set against one agent and its subagents on the same backlog. The recorded run made no such second run, so its numbers stand alone:

| Measure | The recorded run |
| --- | --- |
| From the first Task filed to the last merge | 1 h 29 min 38 s. Of that, `land-work` waited 30 min 12 s for a check the project never runs, so about 59 min without it |
| Tasks | 4 planned, filed and merged |
| Pull requests | 4, each merged on its first review, with no fix round |
| Clashes | 1, caught before review and mended by one merge of `main`, with no conflict at merge |
| Dead workers | 1, whose seat one command freed, and whose Task the other worker took in the same round |
| The person's acts | Approve the plan. Release the dead seat. Run the tests 3 times, and tick 1 criterion. Answer 1 question on leftover edits. Review and merge 4 pull requests |

Each seat's runs of `claude -p`, from the JSON each printed at its end:

| Seat | Runs | Time in session | Cost | Output tokens | Cache read | Cache write |
| --- | --- | --- | --- | --- | --- | --- |
| planner | 3, one before its folder was trusted | 16 min 5 s | $2.51 | 23,426 | 3,856,021 | 123,530 |
| worker-1 | 4 | 31 min 15 s | $3.02 | 30,449 | 6,465,581 | 139,311 |
| worker-2 | 3 after its recovery | 10 min 1 s | $1.10 | 9,990 | 2,390,139 | 52,435 |
| **Total** | 10 | 57 min 21 s | **$6.63** | 63,865 | 12,711,741 | 315,276 |

How each was measured:

- **The elapsed time** runs from the time GitHub records for the first Task's creation to the last merge.
- **Each run's time and tokens** are the `duration_ms` and `usage` of its JSON, summed by seat.
- **The cost** counts each session once. A run resumed with `--resume` reports the session's whole cost, its earlier runs' included ([Claude Code, "Run Claude Code programmatically"](https://code.claude.com/docs/en/headless)). So each session's cost is its last run's `total_cost_usd`, summed by seat.
- **Not counted:** the reviewers that `review-pr` ran, and the killed session, which printed no JSON.
