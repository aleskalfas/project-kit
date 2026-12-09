---
reader: user
kind: guide
pkit:
  friction:
    anchors:
      record:
        - "project-management:DEC-006"
        - "project-management:DEC-008"
        - "project-management:DEC-027"
        - "project-management:DEC-029"
        - "project-management:DEC-035"
        - "project-management:DEC-059"
        - "project-management:DEC-093"
      artefact:
        - ACT-planner
        - ACT-worker-agent
        - JRN-012
        - JRN-013
        - docs/capabilities/project-management/010-run-a-planner-and-two-workers.md#
        - docs/capabilities/project-management/010-run-a-planner-and-two-workers.md#what-a-run-measures
        - docs/capabilities/project-management/010-run-a-planner-and-two-workers.md#a-first-look
        - .pkit/capabilities/project-management/README.md#adopter-setup
---

# project-management

project-management keeps your project's work as GitHub issues, which agents file, take, build and land by one rulebook. This guide says why it exists, and gives a page to each of its tasks. What an agent needs to use it, such as what each command writes and how it fails, is in [the capability's reference](../../../.pkit/capabilities/project-management/README.md#adopter-setup).

## Why it exists

Work that agents file and build goes wrong in these ways, and more so when several agents work at once:

- **An agent files work you never approved.** A plan of twenty issues reaches your tracker before you have read it.
- **An issue's state says nothing you can trust.** A Task moves from Todo straight to Done, and nothing shows that its review never happened.
- **A change merges before its reviewers have seen it.** The merge button allows it, so an agent presses it.
- **Two agents build the same Task.** Nothing tells the second agent that the first began, and one of the two changes is thrown away.
- **A Task a dead session held waits for nobody.** No other agent learns that it may take the Task over.

### One run, from an intent to four merges

In a run recorded on 4 December 2026, a planner and two workers built four Tasks. Each ran as a Claude Code session in a clone of its own ([Run a planner and two workers](010-run-a-planner-and-two-workers.md#what-a-run-measures)):

- The person gave the planner one intent, and the planner showed a plan of four Tasks. The planner filed them only once the person approved the plan.
- Two workers took the two Tasks that could start at once. Neither built a Task the other held.
- One worker's session was killed while it built. One command freed its seat, and the other worker took its Task.
- Each of the four pull requests merged on its first review, once the person authorised the merge.

### Compared with the alternatives

Without project-management, you keep the issues by hand, and the agents follow whatever their instructions say. Issues kept by hand cost no setup, and work with any tracker:

| What you need | Issues kept by hand | project-management |
| --- | --- | --- |
| Approve a plan before its issues are filed | ❌ An agent files what it planned, unless you remember to ask first | ✅ The planner files a plan's Tasks only once you approve it |
| Trust an issue's state | ❌ Any label or close is taken as it stands | ✅ Each move of an issue is checked against its lifecycle |
| Merge only what its reviewers approved | ❌ Whatever the merge button allows | ✅ The merge waits for each reviewer the change requires, and for you |
| Keep two agents off one Task | ❌ Nothing tells the second agent | ✅ A claim on the Task keeps every other agent off it |
| Free a Task a dead session held | ❌ You find it and hand it over yourself | ✅ With seats, its claim lapses once its work stops, or you free its seat at once |
| Setup | ✅ None | ❌ A configuration, its labels on GitHub, and seats for parallel work |
| Cost of each change | ✅ Nothing more | ❌ Each body follows its template, and each review takes agents' time |
| Trackers other than GitHub | ✅ Any tracker | ❌ GitHub only |

### When you do not need it

project-management is meant for work that agents plan and build on a shared backlog. You do not need it in these cases:

- **You work alone, with one agent, on a handful of issues.** GitHub's own issues, kept by hand, serve you.
- **Your tracker is not GitHub.** project-management keeps its work in GitHub's issues, Milestones and pull requests, and reaches no other tracker.

## The tasks

The page below teaches one task:

- [Run a planner and two workers in their own clones](010-run-a-planner-and-two-workers.md): take one run from an empty repository to a drained backlog, and measure it.
