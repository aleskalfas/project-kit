---
id: DEC-092
title: An idle change that holds another goes back to draft
status: accepted
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a pull request left ready for review that its author stopped working on keeps its place in the line of changes ([project-management:DEC-090-clashes-caught-before-review]), so a later change that edits the same lines waits behind it for good. This record sends such a pull request back to draft, where the line leaves it out, at the moment it holds someone up:

- **Only where it holds a change.** When the check before a review or a merge finds a change ahead that clashes, and that change is idle, it goes back to draft and the check runs again without it. An idle change that holds nobody is left alone.
- **Idle means stuck on its own author:** no commit, review or mark as ready for seven days, it is not held itself, and it waits on no person. A project sets the days, or turns this off.
- **Its author is told** in a comment, which says how to come back. Its commits, reviews and verdicts stay.

Say a pull request that fixes the login page was marked ready three weeks ago and nobody has touched it since. Today another change edits the same page and its review starts. The check finds the old pull request ahead, clashing; it turns it back into a draft, comments there, and the new change's review goes on.

## Context

The clash checks order every open pull request that is not a draft by the moment it was last marked ready for review, and test each change against the changes ahead of it before its review and before its merge ([project-management:DEC-090-clashes-caught-before-review] points 1 to 4). A change ahead that clashes holds the later one until it lands or leaves the line. A pull request its author abandoned while ready never lands and never leaves. DEC-090 names the cost and leaves the cure to a person, who turns the abandoned change back into a draft by hand, or lets each held change go first, one bypass at a time (point 7). Nothing tells the person such a change is there. In project-kit, thirteen pull requests had stood ready and untouched for weeks to months when a change that only re-laid out documents' anchor lists was held behind one of them, which itself had stood held for two days (#3772, #3693, #3782).

Silence alone does not make a change abandoned. A held change is silent because DEC-090 tells it to wait. A change awaiting a person's review, or a person's authorisation to merge, is silent because someone other than its author has the next move. Only a change whose next move is its author's, left unmade, is abandoned.

## Decision

### 1. An idle change

A change, as [project-management:DEC-090-clashes-caught-before-review] point 1 defines it, is *idle* where all three hold:

- **No work on it for seven days.** Its *last activity* is the latest of: the last commit on its head, the last review or verdict given on it, in whatever form the host carries the verdict, and the moment it was last marked ready for review. It is seven days or more in the past. Any other comment is not activity, whoever posts it: an author's "still on it", a bot's report, this record's own comment and a bypass's audit neither keep an abandoned change alive nor hide one.
- **It is not held by a live change:** no change ahead of it that is not idle itself clashes with it (DEC-090 points 3 and 4). A held change waits because the line tells it to, and keeps its place (DEC-090, "Why a held change keeps its place"). A change held only by idle changes waits on nobody who will move, so it can be idle too. The line is ordered, so this is read from its front: whether a change is idle rests only on the changes ahead of it.
- **It waits on no person:** no review the host shows requested from a person stands unanswered; no verdict at its head carries a finding for a person ([project-management:DEC-055-pr-lists-answers] point 3); and, where the merge gate requires verdicts, not every one it requires approves its head, since a change its reviewers approved waits on the person who authorises the merge. Where the gate requires none, the first two conditions decide.

A key in the capability's project configuration, `idle_change_days`, sets the number of days, and `0` turns this record off. The key counts as the default branch holds it, as `clash_checks` does (DEC-090 point 11), and where `clash_checks` is `false` there is no line, and this record does nothing either.

### 2. A change held by an idle change sends it back to draft

When the test before a review or before a merge (DEC-090 points 3 and 4) finds a change ahead that clashes with the change it tests, and that change is idle, the command returns it to draft (point 3) and tests again without it. Changes ahead that do not clash, and every change behind, are left as they are.

- **Only those two tests.** The view of the work (DEC-090 point 6), a read that writes nothing ([project-management:DEC-073-reads-take-no-gate]), and a review run before its pull request is ready, which is outside the line, return nothing to draft. The view marks a holding change that is idle, so a reader sees that the next test will return it, and does not show as held a change held only by idle changes.
- **No schedule and no person starts it.** The test runs before every review and every merge, which is exactly when an idle change holds one.
- **Any run of those tests makes it,** under any seat or none, without the person's authorisation. It changes the pull request's draft flag alone: not its content, its Task's state or its owner's claim, so the ownership guards that stop one owner moving another's Task ([project-management:DEC-035-instance-ownership] point 6, [project-management:DEC-059-topology-of-seats] point 9) have nothing to guard. The account that runs it needs the same right on the host as the author's own `back-to-draft`.
- **A failed return** is reported and does not stop the run: the idle change stays in the line and holds the change as before.

### 3. How it returns, and what it keeps

The command turns the pull request back into a draft, then posts one comment on it. The comment names the date of its last activity, the change it held, and that marking it ready again gives it a new place at the end of the line (DEC-090 point 1). A run that stops before the comment leaves a draft with no comment, which the next run that returns anything, or the author's own look, finds; a run that repeats the comment writes the same words, so it is posted once, as an audit comment is ([project-management:DEC-026-work-ownership-lifecycle]).

- **Its commits, reviews and verdicts stay.** Verdicts count as fresh or stale by the head they were given on, as before. This gives up one guard `back-to-draft` keeps: where reviews are a person's, an approval the host does not tie to a commit stays, so an author who comes back, pushes more work and marks the change ready again could see it merged on that old approval. A project whose reviews are a person's keeps the host's setting that dismisses an approval on a new push, which DEC-026 notes gives the same guard.
- **A change let go ahead of it** keeps the place it was given (DEC-090 point 7). The idle change takes its new place behind it when it comes back.
- **Where the project runs seats,** the Task stays in Review with its owner, and the claim rules of DEC-059 point 9 are unchanged. The owner's work loop finds its pull request a draft that this record returned, and marks it ready again once it has made its move, save while its Task is kept, which it marks ready only once the Task's base build is borne out and pushed (refinement per [project-management:DEC-099-stuck-tasks] point 5). Its claim does not lapse while the Task is in Review, as after `back-to-draft`, so a Task whose owner never comes back keeps its claim until a person releases the seat.

## Rationale

The clash checks already decide that a draft holds nothing. So an idle change needs no new exception in the line, only to become what it has turned into: work nobody is moving. Draft is the one state the host and every reader already know, and its author undoes it with the step they would take anyway. Its place is lost, but that place was holding others while nobody used it.

Acting only on a change that clashes with the one being tested ties the act to the harm: an idle change that holds nobody costs nobody, and returning every idle pull request at the first review after an upgrade would move work that holds no one up. The three conditions of idle keep the act to abandonment: a held change and a change waiting on a person are silent through no fault of their author. Activity is work on the change, its commits, its reviews and its marks as ready, not every update the host records, so neither a bot that comments on every pull request nor a comment that only says the work goes on keeps an abandoned change alive.

### Alternatives considered

- **The line skips an idle change but leaves it ready.** No pull request is touched, but the host still shows it ready for review while the line ignores it, so two readers disagree on what waits for review.
- **A scheduled job returns idle pull requests.** It needs a scheduler the project may not run, and between two runs an idle change still holds others.
- **Warn first, return later.** A second deadline delays the held change by as long again, for an author whose work already stood still for the first one.
- **Return it with `back-to-draft`.** That command dismisses the approvals ([project-management:DEC-026-work-ownership-lifecycle]), which is right where the author has more work to do, but would cost an untouched pull request its reviews for being left alone.
- **Ask a person each time.** It keeps the wait this record removes, and nothing tells the person there is a change to ask about.

## Implications

- The commands that test before review and before merge return an idle change that holds the change they test, post the comment, and say in their output which pull requests they returned. The view of the work marks a holding change that is idle.
- The capability's project configuration gains `idle_change_days`, seven days where it is absent. The release notes say that the first test after an upgrade may return an old idle pull request to draft.
- The project-management README's section on the clash checks says when a change counts as idle, what happens to it and how its author brings it back. The pm skill's work loop says that a worker marks ready again its pull request this record returned to draft, once it has made its move, save while its Task is kept ([project-management:DEC-099-stuck-tasks] point 5).
- `schemas/workflow.yaml` gains no row: its rows bind a command to an issue's move, and this return moves no issue and has no command of its own.
- The change that adds this record is a decision only, and declares no surface change; the change that builds it declares one.
- Edits to accepted records, made once this record is accepted:
  - **[project-management:DEC-090-clashes-caught-before-review] point 3:** "A clash with a change ahead holds the review" then reads "A clash with a change ahead holds the review, save where that change is idle, which the command returns to draft before it tests again (refinement per [project-management:DEC-092-idle-changes-leave-line])".
  - **DEC-090 point 4:** "A clash with a change ahead holds the merge" then reads "A clash with a change ahead holds the merge, save where that change is idle, as in point 3".
  - **DEC-090 point 6:** "so a hold ends when the change ahead lands or closes, with no step of anyone's" then reads "so a hold ends when the change ahead lands, closes or goes back to draft, which the test makes it do where it is idle (refinement per [project-management:DEC-092-idle-changes-leave-line])"; and "shows a held change as held, and by which change" then reads "shows a held change as held, and by which change, and marks a holding change that is idle".
  - **DEC-090 point 7:** after "from then on the line reads the held change's place as just before that change's." it adds "It keeps that place where the change it went ahead of leaves the line and comes back with a new place (refinement per [project-management:DEC-092-idle-changes-leave-line])."
  - **DEC-090, Rationale, "What it costs":** its last sentence then reads "Where such a change has gone idle and holds another, the test returns it to draft, which takes it out of the line; otherwise a person turns it back into a draft, rather than letting each held change go first one by one (point 7) (refinement per [project-management:DEC-092-idle-changes-leave-line])."
  - **[project-management:DEC-026-work-ownership-lifecycle], the PR sub-lifecycle table:** the Draft row's commands then read "`create-draft` (from In Progress, no transition), `back-to-draft` (from Review, no transition), or the clash checks' return of an idle change (from Review, no transition; refinement per [project-management:DEC-092-idle-changes-leave-line])".
  - **DEC-026, the summary table's row on modelling the PR sub-lifecycle:** "Draft↔Ready transitions get explicit commands (`create-draft`, `back-to-draft`)" then reads "Draft↔Ready transitions get explicit commands (`create-draft`, `back-to-draft`), and the clash checks return an idle change to draft (refinement per [project-management:DEC-092-idle-changes-leave-line])".
  - **DEC-026, "Schema-level commitment":** a sentence is added after its first paragraph: "The clash checks' return of an idle change to draft has no row: it moves no issue and has no command of its own (refinement per [project-management:DEC-092-idle-changes-leave-line])."
