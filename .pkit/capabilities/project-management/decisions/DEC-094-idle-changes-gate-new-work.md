---
id: DEC-094
title: An author with an idle pull request starts no new work until it is dealt with
status: accepted
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** before someone starts a new Task, the command that starts it checks whether they have a pull request of their own that has sat idle: no commit, review or mark as ready for seven days, and not waiting on a person. If they do, it refuses and lists them, so they finish or close those first. A bypass with a reason lets them start anyway for a while, a day unless they ask for longer, up to a week; then the gate is back.

Say the login page fix has sat ready for three weeks with no work on it, and its reviewers have not approved it. Its author runs the command that starts their next Task, and it stops: "first deal with #1234, idle 21 days". They push the fix it still needs and mark it ready, or close it, and the start goes on. Or, if the next Task is urgent, they start it with a reason and two days, and the gate leaves #1234 alone for two days.

## Context

[project-management:DEC-092-idle-changes-leave-line] returns an idle change to draft when it holds someone up, which clears the line after the harm. Pull requests are left idle when their authors move on to new work: in project-kit thirteen had stood ready and untouched for weeks to months. The moment an author moves on is a moment the capability sees: the command that starts a Task. Asking there costs the author one look, and stops the pile-up before it holds anyone.

## Decision

### 1. Starting a Task checks the author's idle pull requests

The commands that start work on a Task, the one that moves a Task to In Progress and the one by which a worker takes the next ready Task from the pool ([project-management:DEC-026-work-ownership-lifecycle], [project-management:DEC-059-topology-of-seats] point 7), first look for the author's own idle pull requests:

- **The author's own:** the open pull requests whose author is the account that runs the command. Where the project runs seats, only those that close a Task the running clone's seat owns, since one person's account often holds every seat. Where it runs none, every open pull request of that account, those opened by hand included.
- **Idle,** as DEC-092 point 1 defines it, for a draft too: a draft is held by nothing, and is idle where it had no work for the days and waits on no person. Turning a pull request into a draft is no work on it, so it clears nothing; a draft its author left never lands either. A pull request whose Task is kept or escalated, draft or ready, is not idle for this gate, since it waits on another change or on the person, not on its author (refinement per [project-management:DEC-099-stuck-tasks] points 1 and 5).

Where there is one or more, the command refuses, writes nothing, and lists each with how long it has been idle and the ways to deal with it: finish it, which a push and a mark as ready show; close it, and send its Task back to Backlog or close it as won't-do; or bypass the gate (point 2). A worker takes no Task from the pool while it is refused, a Task it would take over from a lapsed claim included, and deals with its idle pull requests first.

### 2. A bypass with a reason opens the gate for a while

The command takes a bypass, `--bypass-idle "<reason>"`, with an optional `--bypass-idle-for` of whole days, its companion ([project-management:DEC-046-override-flag-convention] point 1), one where it is not given and at most seven. The bypass is posted, as its audit, on the Task being started, and names each idle pull request it passes over and the moment the bypass ends ([project-management:DEC-014-validation-severity-model]). Until then, the gate passes those pull requests over for every start by the same account. It reads the bypasses from the audits the capability posted, under the account that runs it, unedited, within the last seven days, and from nothing else.

- **Who bypasses:** the person, or an agent on the person's word, as for any bypass. Where the project runs seats, a worker's role does not stand in for that word ([project-management:DEC-059-topology-of-seats] point 8).
- **What it does not pass over:** a pull request that goes idle after the bypass, which the gate lists until it is bypassed too.
- **It is not activity.** The audit sits on the Task, not on the pull requests, and a comment is no work on a pull request anyway (DEC-092 point 1), so a bypass never makes a pull request look worked on.

### 3. The switch

The gate counts the days DEC-092 counts, `idle_change_days`, and `0` turns both off. `clash_checks: false` turns off DEC-092 alone, since this gate holds no line.

## Rationale

The gate asks where the author is, at the moment they choose new work over old, so it needs no schedule and reaches every author who is still working. It does not reach an author who never comes back, which is why it sits beside DEC-092 rather than in its place. Sharing DEC-092's definition keeps one answer to "is this abandoned": a pull request held by the line, or one its reviewers approved and the person has yet to merge, never stops its author, and a comment never clears it.

A bypass that lasts lets an author with a real reason, such as a release that cannot wait, get on without repeating the reason for every Task. Its length is chosen when it is given, up to a week, so a bypass cannot switch the gate off. Posting it on the Task being started keeps the audit where DEC-014 posts every bypass, on what the act changes, and keeps it off the pull requests whose idleness it is about.

### Alternatives considered

- **Count only ready pull requests.** An author could then park every old change as a draft and never deal with it.
- **A limit on how many pull requests an author keeps open.** It caps work in progress, but stops an author whose pull requests are all moving and lets one whose single old change is abandoned go on.
- **Warn instead of refusing.** A warning at every start costs nothing to read past, and nothing then makes the old work end.
- **A bypass for one start only.** It would make an author with an urgent day of work give the same reason for each Task.
- **A bypass length set once for the project.** The person's need varies from bypass to bypass; a project setting fixes it for all.

## Implications

- The commands that start a Task check the author's idle pull requests as point 1 says, take the bypass of point 2, and say in their output what they passed over and until when. The pool's take refuses while the gate does.
- The project-management README says, beside the clash checks, when a start is refused and how to deal with it or bypass it. The pm skill's work loop says that a refused worker deals with its idle pull requests before it takes new work, and asks the person for a bypass rather than give one itself.
- The validation-severity schema gains the gate as a rule, `bypassable-with-audit`. The audit's `Bypassed: <reason>` line ([project-management:DEC-078-one-actor-per-act]) is unchanged; the idle gate's audit adds lines of its own after it, the pull requests it passes over and the moment it ends.
- The change that adds this record lands with or after DEC-092, whose definition and switch it uses. It is a decision only and declares no surface change; the change that builds it declares one.
- Edits to accepted records, made once this record is accepted:
  - **[project-management:DEC-026-work-ownership-lifecycle], the table of commands, the `start-work` row:** its command reads `start-work <N> [--bypass-idle "<R>" [--bypass-idle-for <days>]]`, and its gates gain "the author has no idle pull request the gate does not pass over (refinement per [project-management:DEC-094-idle-changes-gate-new-work])".
  - **DEC-026, audit-trail comments:** "`start-work` and `review-work` write no comment because the action itself is the audit trail" then reads "`start-work` and `review-work` write no comment because the action itself is the audit trail, save the audit of a bypass of the idle gate on the Task `start-work` starts (refinement per [project-management:DEC-094-idle-changes-gate-new-work])".
  - **[project-management:DEC-059-topology-of-seats] point 7:** after "The owner keeps two agents off one Task ([project-management:DEC-035-instance-ownership] point 6)." it adds "A worker with an idle pull request takes no Task until it deals with it or the person bypasses the gate (refinement per [project-management:DEC-094-idle-changes-gate-new-work])."
  - **[project-management:DEC-014-validation-severity-model], `bypassable-with-audit`:** after "Override syntax: `--bypass "<reason>"` (or the configured equivalent), with a non-empty reason required." it adds "A bypass may last for a time its audit names, where a record decides so, as the idle gate's does (refinement per [project-management:DEC-094-idle-changes-gate-new-work])."
