# pm transition-state — move an issue through the lifecycle state machine

Sub-procedure of the pm composite skill (`pm.md` in this folder). Per [project-management:DEC-020-methodology-as-executable-commands], this sub-procedure is a thin intent-to-command router: the state-machine rules + cascade live in `workflow.yaml` + the deterministic `scripts/move-issue.py` / `close-issue.py` / `reopen-issue.py` scripts; this file maps user intent to a script invocation and surfaces the result.

## When to use this operation

- The user wants to **move** an issue forward through the lifecycle (Todo → Backlog → In Progress → Review).
- The user wants to **start work** on an issue, or a session starts several Tasks at once, each in a worktree of its own (the start-work block below).
- The user wants to **move back** an issue In Progress that nobody is working on, to Backlog or Todo ([project-management:DEC-006-state-machine-and-cascade], "Moving back from In Progress").
- The user wants to **close** an issue (PR-merge-driven closure, a Task whose work was not a pull request closed as completed, or explicit won't-do gesture per [project-management:DEC-006-state-machine-and-cascade]).
- The user wants to **reopen** a closed issue (e.g., it regressed).
- The PR of an issue in Review needs its **reviewer verdicts**, or landing — checks, verdicts, merge (the review step below).
- The agent is running a cascade pass after a child's state changed (the scripts handle the cascade internally; this sub-procedure is the entry point).

This operation **does mutate** issue state. Every mutation is gated by the membership predicate (per [project-management:DEC-021-team-membership-gate]) + the schema's authorisation field + the checkbox close-gate (on closure paths) per [project-management:DEC-007-checkbox-validation].

## What the scripts enforce

The deterministic enforcement lives in the three verb-subject scripts. Each reads `workflow.yaml` + `issue-types.yaml` + the adopter's config at every invocation; rule changes propagate automatically without skill edits.

Behaviour summary (the scripts are the source of truth — read them for the exact contract):

- **Membership gate** (DEC-021) — closed mode refuses non-members with the standard refusal template.
- **Transition lookup** — `move-issue.py` looks up the requested transition in `workflow.yaml`'s `transitions:` list and refuses any move not in the schema, with a diagnostic listing the legal targets.
- **Authorisation gate** — user-authorised transitions (Todo → Backlog; Review → Done; Backlog/Todo → Done; In-progress → Done parent close; Todo, Backlog or In Progress → Done for a Task completed without a pull request; In Progress → Backlog or Todo, the move back) require `--yes` from the caller as the explicit authorisation signal; bypassable-with-audit transitions accept `--bypass --bypass-reason "..."` to record an audit comment.
- **Move back** (DEC-006) — `move-issue.py` takes an issue from In Progress back to Backlog where it is in a milestone, or to Todo where it is in none; a container in no milestone lands in Backlog where a child of it is in Backlog. The other target is refused, naming the right one. `--reason` is required: it is posted as the move's audit comment before the label changes and journaled with the move. The owner's claim is released after the move; where this clone cannot release an owner (it takes no part in instance ownership, or another account made the claim), the move is refused before anything is written, naming the owner, and is left to the owner's clone. A container is refused while a child of it is In Progress or in Review, each such child named, or while its children cannot all be told; an open child in another repository holds it until that child closes. Where the substrate map binds the state to the board, the move back is refused (DEC-006). No other issue moves with it, and a Task's branch and draft PR stay as they are.
- **Forward cascade** (DEC-006) — `move-issue.py` walks every ancestor to the top, following the parent each issue's first line names, and brings any that is behind up to the moved issue's state, capped at In Progress, through declared transitions only: an ancestor in Todo goes to Backlog and then to In Progress, each step journaled, where a journal is kept, like the issue's own move, with that move as its reason. It is not an authorisation and needs none from the user: no override audit comment, no hook. At the `full` audit projection each ancestor it moves gets the provenance comment a governed move gets, naming the move that caused it; at the other projections a cascaded move posts nothing. A won't-do close from Todo or Backlog moves no ancestor, while a close as completed, a Task's completed close from Todo or Backlog included, brings them up: completed work is progress. The preview lists each ancestor's steps; a cascade that did not complete ends with a `[warn]` block naming each ancestor's outcome — run the same `move-issue` again to finish it (an issue already at its target still walks). Skip with `--no-cascade`.
- **Closure cascade** (DEC-006) — `close-issue.py` surfaces parent-eligibility findings after the close, never auto-closes parents.
- **Checkbox close-gate** (DEC-007) — `close-issue.py --mode=wont-do` refuses if any `- [ ]` box remains unticked in the body. Tick the satisfied criteria with `check-criterion <N> <index>...` (per DEC-038) before re-running the close; reach for `--skip-checkbox-gate` only when a criterion is genuinely won't-do (discouraged). In `--mode=completed` the gate is not skippable: a Task closes as completed only with every box ticked.
- **Completed close** (DEC-006) — `close-issue.py --mode=completed` closes a Task whose work was not a pull request as completed, posting where the work's result lives (`--result`, required) before the close. A Task in Todo, Backlog or In Progress closes; a Task in Review has a pull request open and is refused, naming `done-work`, and anything but a Task is refused. After the close it runs the forward cascade, through `move-issue <N> --to done`, and then the closure cascade; `--no-cascade` skips both.
- **Deferred build held** ([project-management:DEC-087-deferred-builds-claimed] point 5) — a completed close of an issue that claims, in its `Builds:` lines, a deferred build no artefact marks is held, whichever command makes it: `close-issue --mode=completed`, `--mode=cascade-eligibility-close` and `--mode=pr-merge --pr <M>`, and a merge through `land-work`, `done-work` or `merge-pr` that closes the issue. Each point held prints as `[deferred build not shown built]`. `--yes` alone was given before the hold was shown, so the run refuses, or `land-work` stops at `ready:`, and nothing is written. The close goes ahead only on the user's go-ahead for each point, given once they were shown it: `--close-unmarked <point>`, or their yes at a terminal. On every path below, pass `--close-unmarked` only on that go-ahead.

## How to invoke

Dispatch to the script via the kit-level capability-command dispatcher (per [pkit:COR-021]):

**Move forward:**
```
pkit project-management move-issue <N> --to <todo|backlog|in-progress|review|done> \
  [--bypass --bypass-reason "<text>"] [--no-cascade] [--dry-run] [--yes]
```

**Start work** on an issue in Backlog: `start-work` cuts its branch, `<type>/<N>-<slug>`, from the default branch, or the integration branch its `Integration:` marker names, and checks it out, assigns the issue to your account, and moves it to In Progress ([project-management:DEC-026-work-ownership-lifecycle]). Starting is the agent's own move, which no person authorises (`workflow.yaml`), so `--yes` is yours to pass.
```
pkit project-management start-work <N> [--dry-run] [--yes]
```

**Start several Tasks at once, in a project with no topology of seats.** `start-work` checks the branch out in the checkout it runs in. Run in the session's own clone, it takes the clone off its branch, and the clone must go back to it before a worktree can take the Task's branch. So start each Task in a git worktree of its own, and the session's clone stays on its branch:

1. **Make the worktree under the project's root, detached at the default branch:** `git worktree add --detach <path> origin/<default branch>`, with a path such as `.claude/worktrees/<name>`. Detached, since a branch is checked out in one worktree at a time, and the clone may hold the default branch. Under the root, since each write outside the session's repository meets the permission hook's ask, and where nobody is there to answer, the ask refuses the write or holds the turn. Where version control does not ignore the folder, the clone lists the worktree as untracked: leave it out of every commit.
2. **Run `start-work <N> --yes` inside the worktree.** It cuts the Task's branch and checks it out there. Where the Task's branch exists already, it cuts none and checks none out, so check it out in the worktree yourself.
3. **Build the Task in its worktree, and run its commands there,** since `pkit` reads the project from the folder it runs in.

With a topology, a seat takes its Tasks through [work-loop](work-loop.md).

**Move back** an issue In Progress that nobody is working on — only on the user's authorisation for that issue, with the reason the work stopped in the user's words. Ask before running it: whether work has stopped is the user's judgement, never one to make from an issue's inactivity alone (DEC-006).
```
pkit project-management move-issue <N> --to <backlog|todo> --reason "<why the work stopped>" [--dry-run] [--yes]
```

**Land the PR** of an issue in Review — wait for its checks, request the reviewer verdicts it still needs (agent review mode, per [project-management:DEC-028-agent-as-approver-paths]), merge — with one verb, run twice: once to check and review, once to merge on the user's authorisation.
```
pkit project-management land-work <N> [--wait-minutes <M> | --no-wait]
pkit project-management land-work <N> --yes --expect-head <sha> [--close-unmarked <point> ...] [--expect-warning <digest>]
```
`land-work` pins the PR's head and runs `review-pr` once the checks the project names to start the review have passed on that head, or once every check has where it names none. A check that has failed starts no reviewer. The rest run beside the review, and the run waits for them once the review has ended, so a round costs the longer of CI and those checks plus the review ([project-management:DEC-063-task-builder] point 8). A run with `--yes` or `--no-wait` starts no reviewer until every check has passed, so land first without either. It merges only with every check passed and every required verdict fresh for that head. The reviewers judge that head, and a later commit that changes what a reviewer checks makes its verdict stale (the freshness rule: the [capability README](../../README.md), "When a verdict stays fresh"). So a check run again on the same head leaves every verdict as it stood, and a push that fixes a failure runs again only the reviewers it makes stale. Run it first without `--yes`: it merges nothing (a PR that has already merged it completes, as `done-work` does — the issue moves to Done, the closure cascade runs and the branch is cleaned up), and when the checks, the review and `done-work`'s gates all pass it stops on a `ready:` line naming the head and the command that merges it. Review → Done is user-authorised (the authorisation gate above): show the user the verdicts, the advisories, and every finding the step whose line begins `findings to judge:` printed, whole — never a summary or a count — and tell them what the lines just above the `ready:` line say: what changed in each updated document, in its author's sentence, which documents are left out of date until which follow-up, each answer the change check did not ask for, and any change to which documents are checked ([project-management:DEC-065-answers-read-from-check] point 4). That is information, not a gate: the review checks the change's answers, through a reviewer other than their writer where the project chose one, and a change with answers merges under the same authorisation as any other ([project-management:DEC-055-pr-lists-answers] point 3). Where a warning of the checks at the landing prints above the `ready:` line — the lines under `Checks at the landing, read from …` — show it to the user whole too, as you show the findings to judge, never a summary or a count, with its last sentence: it only slows this merge, and the project's own gate is what holds one ([project-management:DEC-089-landing-checks-slot] points 7 and 9). Run the `ready:` line's command — `--yes --expect-head <sha>`, with `--close-unmarked <point>` for each deferred build held and `--expect-warning <digest>` where the line names a warning — only on the user's authorisation, given after they were shown the warning and each deferred build held. Never add `--expect-warning` yourself, or take a digest from an earlier run: the command merges past a warning only on the digest of the one it shows. Pass `--close-unmarked <point>` here, as on every path, only on the user's go-ahead on that point, given once they were shown it: it closes an issue with a deferred build nothing shows built. A finding to judge is a reviewer's `[person]` finding, an accepted decision record the change alters, or a deferred build held: a point an issue the merge closes claims in its `Builds:` lines, which no artefact marks, printed as `[deferred build not shown built]` ([project-management:DEC-087-deferred-builds-claimed] point 5). The user judges it, and may authorise the merge or ask for a change: for a deferred build held, a change that marks the point, or the go-ahead that closes the issue with the point unmarked. An authorisation the user gave before this `ready:` line does not cover the findings: show them and ask. The command cannot tell when the authorisation was given: a run authorised up front that finds each verdict carrying a finding to judge already posted for the head merges, so never run it before the findings were shown. That authorisation is for that head, per-issue and in-session ([project-management:DEC-006-state-machine-and-cascade]). The command decides whether it also covers a later head, after a round that only merged the base cleanly or wrote answers again ([project-management:DEC-055-pr-lists-answers] point 3). After such a round, run the same command, with the same `--expect-head`, once. A run that stops `ready:` on a later head names it: show the user what it printed, and ask again. The last line of a run says why it stopped. The exit codes are listed once, in the [capability README](../../README.md)'s "Landing a pull request in one command"; act on each:
- **0** — merged, or a PR that had merged completed, and the issue done. Where it merged into the default branch, run the fixers in this session next ([fix-drift](fix-drift.md)).
- **1** — the PR needs a change: hand it back to the builder with the last line, which says why, and any blocking findings printed above it, each with its reviewer.
- **2** — nothing was merged: a usage error, a refused invocation, or something that could not be read. What a step did before the stop stands, such as a verdict the review posted, a list removed from the description or the issue's move to Review ahead of the merge. Fix the invocation, or run `land-work <N>` again — without `--yes` — once GitHub answers or the change check's answers, or the verdicts, can be read; act on how that run ends.
- **3** — the head moved, or is not the one authorised and not a later head that authorisation covers: report it to the user and stop. Do not run `land-work` again on your own: the new head needs its checks, its review and its own authorisation. A 3 after a merge round means the round changed more than answers, or the backbone could not tell. A 3 can follow a merge: where the head moved while a merge queue held the PR, the last line may say that the queue merged it before it could be taken out, or may still merge it. Tell the user so, since that merge may hold commits nobody checked. A 3 whose last line says nothing was done takes nothing out of a queue an earlier run left the PR in, and the queue may merge the new head meanwhile: tell the user that too, and that taking it out is theirs, in the PR's merge box, or with `gh pr merge <PR> --disable-auto` while it waits to enter.
- **4** — accepted, not yet seen merged: queued, or the merge is unconfirmed, as `done-work` reported it or because a `done-work` run failed merging and the PR could not be read after it. Run the same command again once it merges, but first read the head it merged at (`pkit pull-request read <PR> --json`, its `reading.head_oid`): a run on a merged PR compares no heads. Where that head is not the one the stopped run's `head:` line named, the queue merged a later head: tell the user so, and run the command only on their word. Where the last line says the PR reads neither merged nor queued, run it again now: it merges the PR if it has not merged.
- **5** — the checks are still running, or none has been reported: run again to keep waiting. Never fall back to `review-pr <N>` and `done-work <N>` because a wait ran out: `done-work`'s own gate does not wait for a check nobody reported, and passes a head with none wherever the base requires no check, so that could merge a head no check ran on. That path is only for a project known to run no checks on pull requests.
- **6** — a reviewer could not run: run `land-work <N>` again once it can — without `--yes` — and act on how that run ends: a re-run with `--yes` could merge on a finding to judge that the stopped run posted, before the user was shown it.
- **7** — a step failed that a re-run completes (a request that failed, a list of answers an earlier run left not removed from the description, a PR that merged meanwhile, a PR `done-work` reported queued that has left the queue unmerged, an open PR `done-work` found where the run found none, a `done-work` run that failed, a step after the merge): run `land-work <N>` again — without `--yes` — and act on how that run ends: a re-run with `--yes` could merge on a finding to judge that the failed run posted and nobody was shown.
- **8** — ready, not merged: show the user the verdicts, every finding the `findings to judge:` step printed and any warning of the checks at the landing, whole, tell them what the lines above the `ready:` line say changed and is left out of date, and ask; on the authorisation, run the `ready:` line's command. A `ready:` line held for a sentence no reviewer checks needs that sentence removed first, and one held for an updated document with no sentence needs it written: hand the PR back to the builder with the line. A `ready:` line held for a warning of the checks at the landing whose digest the authorisation does not name — `held for the warning of the checks at the landing (above)` — needs the user shown that warning and asked again; on their word, run the line's command, which names its digest. A `ready:` line held for a deferred build nothing shows built — `held for <point>, which nothing shows built (above)` — needs the user shown that point and asked whether to go ahead or have the change mark it; on their go-ahead, run the line's command, which names `--close-unmarked` for each point. A `ready:` line that names a review a finding waits for — its verdict does not stand for the head — needs that review first: run `review-pr <N>` (or have a remote reviewer review the head again), run `land-work <N>` again without `--yes`, and show the user the findings it prints. With no open PR, an 8 also ends a run at a terminal where the user declined to complete a PR that had merged: nothing after that merge ran, and no `ready:` line is printed. Where the last line says so, run `land-work <N>` again to complete it, on the user's word.
- **9** — the head is from elsewhere, such as a fork's, and its change check needs a program it holds, so nothing was merged ([project-management:DEC-067-heads-that-start-programs] point 3). Stop, and do not run `land-work` again: a second run changes nothing, and you have no terminal to name the head from. Tell the user what the last line says, and ask them to run `land-work <N>` themselves at a terminal. Do not offer `done-work` or `merge-pr` in its place: a merge through them runs no change check and tells no answer. The user may still choose one.

`review-work` stops the same way on such a head, at the move to review, with exit 2 and a line saying a second run changes nothing. Stop there too, and ask the user to run `review-work <N>` at a terminal. `--force` moves on with the sentences unchecked and starts nothing, but it is the user's override, as every other.

**Do not take in the base only because it moved on.** Take it in where the PR conflicts with it, where `land-work` names the merge, or where you judge that a check failing only on the host's merge or the queue's needs it. The change check's report of an outdated base names no merge. [project-management:DEC-064-base-merge-named] point 4 decides it, and the [capability README](../../README.md), "When the branch takes in its base", lists the merges `land-work` names.

To request the verdicts without merging, run `pkit project-management review-pr <N>` once `land-work` would start them: the checks the project names to start the review have passed, or every check where it names none. In a project that runs no checks on pull requests, `land-work` has no run to wait for: land with `review-pr <N>` and then, on the user's authorisation, `done-work <N> --yes`. Without `--yes` and with no terminal to ask at, `done-work` refuses and merges nothing. That merge is held only for a deferred build: where an issue it closes claims one that no artefact marks, `done-work` shows each point and refuses `--yes` alone. Show the user each point, and add `--close-unmarked <point>` for each only on their go-ahead, given once they were shown it. It is not held for the other findings to judge: before asking for the authorisation, show the user every `[person]` finding in the verdicts — `show-pr <N> --field review` — whole, and each accepted record the change alters — `pkit decisions check-diff` from a checkout at the PR's head — and tell them what `show-pr <PR> --field answers` prints: what `land-work` would tell them, derived at the PR's head against its base. Where it prints no answer, since only the head's own programs could derive them, say so, and that the user reads the sentences and the answer files in the diff. Run it from a checkout at the head only on the user's word. (`<N>` is the issue, `<PR>` its pull request.) Once it merged into the default branch, run the fixers in this session next ([fix-drift](fix-drift.md)).

When the verdicts come back, a fix round carries the `[block]` findings only — the findings a reviewer marks blocking ([project-management:DEC-028-agent-as-approver-paths], "Finding tags"; a former `pm-reviewer` severity written alone counts as `[block]` where it blocked: `hard-reject`, and `bypassable-with-audit` in a `CHANGES_REQUESTED`). Each `[advisory]` finding, and each with no tag, is answered in the PR body or filed as a follow-up, scoped by [create-issue](create-issue.md)'s intent recognition. A `[person]` finding is not a blocking finding, and a fix round does not carry it: it goes to the user, who authorises the merge, shown whole when the PR lands. When the user asks for a change on it, that change is the user's own fix round: make it, push, and land again from the start — the reviewers judge the new head, and their findings are shown again.

**Close (won't-do):**
```
pkit project-management close-issue <N> --mode wont-do --reason "<text>" \
  [--skip-checkbox-gate] [--no-cascade] [--dry-run] [--yes]
```

**Close a Task whose work was not a pull request, as completed** (an audit, an investigation, a decision walked with the user). Ask the user before running it, and name where the result lives in their words or from the issue: an issue, a record or a comment. Every box must be ticked first. The close is the person's, so off a terminal it needs `--yes`. Where the Task claims a deferred build no artefact marks, `--yes` alone is refused, naming each point: show the user each, and add `--close-unmarked <point>` for each only on their go-ahead:
```
pkit project-management close-issue <N> --mode completed --result "<where the result lives>" \
  [--close-unmarked <point> ...] [--no-cascade] [--dry-run] [--yes]
```

**Close (PR-merge cascade hook)** (an issue GitHub closed as its PR merged: the label is reconciled to done and the cascade runs; an open issue is refused):
```
pkit project-management close-issue <N> --mode pr-merge [--no-cascade]
```

**Close a leaf its merged PR did not close** (merged into a base GitHub does not close issues on, or from the leaf's branch with a body that does not name it). PR `M` must be merged and relate to the leaf: its body closes the leaf, or its head branch is named for the leaf, `<type>/<N>-<slug>`. The relation found is named, and the close is checkbox-gated, commented and made as completed. The close is the person's, so off a terminal it needs `--yes`. It is held, as the completed close above is, for each deferred build the leaf claims that no artefact marks at M's head or at the default branch's tip: show the user each point, and add `--close-unmarked <point>` for each only on their go-ahead:
```
pkit project-management close-issue <N> --mode pr-merge --pr <M> [--close-unmarked <point> ...] [--dry-run] [--yes]
```

**Reopen** (removes the state label, so the issue reads as backlog with a milestone and todo without; also repairs an open issue still labelled done):
```
pkit project-management reopen-issue <N> [--reason "<text>"] [--dry-run] [--yes]
```

**Attach an issue to a milestone, or move it to another** (no state change; the first-line milestone ref follows; the reason goes into an audit comment — a Todo issue is scheduled with `promote-issue --milestone` instead):
```
pkit project-management edit-issue <N> --milestone <number|title> | --clear-milestone --reason "<why>" [--dry-run] [--yes]
```

**Close a milestone, rolling its open children forward** (a date-based Milestone, or an `either` one from its due date: each open child moves to the rollforward target through the `edit-issue --milestone` move above, its state kept, with one audit comment naming the close; closed children stay, and a parent on the Milestone moves with its open children. The target is `--target`, else the Milestone's `Rollforward target:` line, else the next-numbered open Milestone of its category — with no candidate or more than one, nothing is moved or closed until the user names it. A content-based close, or an `either` one before its due date, moves nothing: open children hold it unless `--force`. `--dry-run` lists every move. Exit 4 means the Milestone closed but a move failed — re-run the same command to finish). The close is the person's, so off a terminal it needs `--yes`:
```
pkit project-management close-milestone <n> [--target <number|title>] [--force] [--dry-run] [--yes]
```

**Tick / untick acceptance criteria** (DEC-038 batch substrate primitives — prefer these over a whole-body `edit-issue` for a checkbox flip; address by 1-based index matching `show-issue --field criteria`, with an optional expected-text guard):
```
pkit project-management check-criterion <N> <index> [expected-text] [<index> [expected-text]] ...
pkit project-management uncheck-criterion <N> <index> [expected-text] ...
pkit project-management check-criterion <N> --section doc-impact <index> ...   # `## Doc impact` boxes (show-issue --field doc-impact)
```

**Set classification field(s)** (DEC-038 — declarative, batch, idempotent; reuses create-issue's classification resolution rather than hand-editing labels):
```
pkit project-management set-field <N> [--priority X] [--workstream Y] [--parent M] [--dry-run] [--yes]
```

Direct-path is equivalent for adopters whose kit predates the dispatcher:
```
.pkit/capabilities/project-management/scripts/move-issue.py 42 --to in-progress
```

## Handling the script's output

- **Success** — the script prints `[ok] transitioned #N: <old> → <new>` (or the equivalent for close/reopen) on the final line. Surface verbatim.
- **Refusal** — surface the script's stderr message verbatim. Refusals carry structured remediation; do not paraphrase.
- **`gh` failure** (exit 3) — surface the stderr; remediation usually lies outside the methodology.

## Intent recognition before invocation

Three judgments belong to the LLM before invoking the script — these are interpretation, not deterministic:

1. **Pick the operation.** Map the user's natural-language intent to `start`, `move`, `close`, or `reopen`. "Start work on #42" → start-work; "nobody is working on #42, put it back" → move-issue --to backlog (or todo) --reason; "won't fix this" → close-issue --mode wont-do; "the audit is done, its findings are #908" → close-issue --mode completed --result; "this regressed" → reopen-issue.
2. **Pick the target state for `move`.** Default to the next-forward state from the issue's current state unless the user names a specific target. For a move back, pick Backlog where the issue is in a milestone and Todo where it is in none; the script's refusal names the right one where that differs.
3. **Resolve authorisation prompts.** When the script returns a refusal mentioning `--yes`, `--bypass` or `--close-unmarked`, surface the prompt to the user; re-invoke once the user has authorised, with `--close-unmarked` only for each point they went ahead on.

Everything else is the scripts' job — pass the inferred arguments through and surface the result.
