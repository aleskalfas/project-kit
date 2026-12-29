---
id: DEC-093
title: The person lands from any clone, without waiting for checks a project does not run
status: accepted
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** two rules let the person land a pull request with the landing command wherever they work, and whatever checks their project runs:

- **The person lands from any clone.** Who may merge is decided by the person's authorisation, not by which seat owns the Task. So the guard that stops one clone working on another clone's Task stays out of the landing and the merge.
- **A project that runs no checks on its pull requests says so, and its landing does not wait for them.** Where the project declares it, the head's own files run no checks on pull requests, the base requires none, and the head shows none, the landing command goes on at once. It still runs every other step: the review, the findings for the person, the answers, the merge check.

Say worker-1 opened a pull request and the person, working in the planner's clone, runs the landing command on its Task. The run reviews the pull request and, on the person's authorisation, merges it, though worker-1's seat owns the Task. In a project with no checks on pull requests, it does so without waiting for any.

## Context

The landing command composes the review and the merge of an issue's pull request ([project-management:DEC-055-pr-lists-answers], [project-management:DEC-089-landing-checks-slot]), and no role authorises a merge: the person lands each pull request ([project-management:DEC-059-topology-of-seats] point 8). In a recorded run of one planner and two workers in separate clones (#2144), the person ran the landing command from the planner's clone, and the ownership guard refused it: the Task was owned by worker-1's seat, and the guard refuses an ordinary lifecycle verb, the merge command among them, on an issue another instance owns ([project-management:DEC-035-instance-ownership] point 6). A clone that holds no seat is guarded by nothing (DEC-059 point 6), so the refusal fell on exactly the clones a person works in when the project runs seats. The guard exists to catch two agents working on one Task; who may merge is already the authorisation's question (DEC-055 point 3).

The same run's project ran no checks on its pull requests. The landing command waited for checks on the head, and read "no check reported yet" as never green, rightly: one read cannot tell a project with no checks from checks not started yet. So DEC-055 point 5 and [project-management:DEC-065-answers-read-from-check] point 6 sent such a project to the review command and the merge command instead, which skip what the landing command shows the person: the findings for a person, the answers the change wrote, the landing checks and the merge check. In the run, the wait was a third of the whole time.

## Decision

### 1. The landing and the merge are outside the ownership guard

The ownership guard (DEC-035 point 6) does not refuse the landing command, nor the merge command's merge and the moves that follow it, on an issue another instance owns. Whether they merge is decided by the person's authorisation (DEC-055 point 3). The guard stays on every other ordinary lifecycle verb, and on the merge command's writes that are not the merge and its moves, such as a bypass it posts.

- **The whole landing run is outside it,** the run that stops ready and names the head included, since the person needs that run's head to authorise. Its writes before the merge, the pull request's description and the reviewers' verdicts, are the review's, not the owner's work.
- **The moves after the merge** (the Task's close and its move to Done) are made by the merge command for the merge, so they are outside the guard as the merge is.
- **The owner's claim.** The close after the merge releases the owner's claim where the running clone's account made it, as it releases any claim it may (DEC-059 point 9). A claim another account made stays on the closed Task, since an event releasing it from another account is not trusted ([pkit:ADR-041] point 2). There it holds nothing back: a closed Task is offered to no worker.
- **What the run says.** The merge comment names the seat the running clone holds, or that it holds none, never a path on its machine.
- **An agent in another seat** that runs the landing command with an up-front authorisation merges only the head the person named, or a later head DEC-055 point 3 lets the authorisation cover. A push outside that is not merged, which is the cross-agent harm the guard would catch at the merge.

### 2. A project declares that its pull requests run no checks

A key in the capability's project configuration, `pull_request_checks: false`, declares that the project runs no checks on its pull requests. It counts as the default branch holds it, as the capability's other switches do. Where it is absent or `true`, the landing command waits for checks.

### 3. The landing command confirms the declaration and does not wait

Where the project declares `pull_request_checks: false`, the step of the landing command that waits for the pull request's checks confirms the declaration three ways, none of which waits:

- **The head's own files** hold no workflow the host would run on a pull request, so a pull request that adds the project's first workflow, or a key left in place after one was added, does not pass.
- **The base requires no check** for a merge, as the merge command's gate on checks reads it.
- **The head shows no check** in one read. This covers checks that no file in the repository defines, such as those a service connected to the host reports.

Where all three hold, the step says so and the run goes on to the review and every step after it. Where any fails, the declaration does not hold: the run warns, names which, and waits for the checks as it would without the key. The merge command's gate on checks passes a head with no check only where the base requires none.

## Rationale

The ownership guard and the person's authorisation answer different questions. The guard asks whether this clone may work on the Task; the authorisation says the person decided to merge a head. At the merge the authorisation already decides, and adding the guard only blocks the clones the person works in. Taking the landing and the merge out of the guard whole, rather than only an authorised merge, keeps one rule for the command and lets the person's first run, the one that names the head, run anywhere too.

A declaration alone cannot be checked, and one read alone cannot tell "no checks" from "checks not started". The two checks that do not race, the head's workflows and the base's required checks, catch what one read misses: a pull request that adds checks, and a declaration left behind after checks were added. Only checks no file defines rest on the one read.

### Alternatives considered

- **The landing command passes the owner bypass through to the merge command.** It works, but makes every landing from the person's clone an audited exception with a reason to type, though it is the normal case where the project runs seats.
- **Exempt only a merge whose head the authorisation names.** It leaves the first landing run, which the person needs for the head, refused, and a head is copyable, so it does not tell a person from an agent anyway.
- **The organizer seat may land.** A clone with no seat already may, and the person's clone in a project with seats is usually the planner's, which need not be the organizer.
- **Infer no checks from the base's history.** A base whose recent commits show no check may still run checks on pull requests only.
- **Read only the declaration.** It merges past checks added later and not removed from the key.
- **Two records.** The two rules could be superseded apart, but they change one command and were found by one run; each keeps its own points, so either can be replaced alone.

## Implications

- The ownership guard leaves out the landing command and the merge command's merge and the moves after it. The merge comment names the running clone's seat.
- The capability's project configuration gains `pull_request_checks`, `true` where absent. The landing command's step that waits for checks confirms a `false` as point 3 says.
- The project-management README's landing section says both, and the runbook of seats (#2144) drops its way round them once built.
- The change that builds this declares a surface change: a new configuration key and a change in what the landing command does. It needs no migration, since a project without the key behaves as before.
- Edits to accepted records, made once this record is accepted:
  - **[project-management:DEC-035-instance-ownership] point 6:** after "reclaim is the clean alternative." it adds "The landing command is not refused, nor `done-work`'s merge and the moves after it: whether they merge is decided by the person's authorisation. `done-work`'s other writes stay guarded (refinement per [project-management:DEC-093-landing-anywhere-without-ci])."
  - **[project-management:DEC-055-pr-lists-answers] point 5:** the sentence "A project that runs no checks on its pull requests lands through those other merge commands, since the landing command waits for checks, so its merges take no such step either." then reads "A project that runs no checks on its pull requests and declares it lands through the landing command without waiting for checks ([project-management:DEC-093-landing-anywhere-without-ci]); one that does not declare it lands through those other merge commands, so its merges take no such step either."
  - **[project-management:DEC-065-answers-read-from-check] point 6:** the sentence "A project that runs no checks on its pull requests lands only this way, since the landing command waits for checks (DEC-055 point 5)." then reads "A project that runs no checks on its pull requests and does not declare it lands only this way, since the landing command waits for checks (DEC-055 point 5); one that declares it lands through the landing command (refinement per [project-management:DEC-093-landing-anywhere-without-ci])."
