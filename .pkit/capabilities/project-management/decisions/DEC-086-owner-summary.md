---
id: DEC-086
title: Who owns an issue now is read from a summary, and its comments only when a Task is taken
status: proposed
date: 2026-11-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** in a project with a topology of seats, pkit keeps a **summary** of who owns each issue of work now, and rewrites it whenever the owner changes. Every command that only needs to know who owns an issue now reads the summary, which comes in the same single call that lists the issues. No such command replays an issue's comment history.

- **Where the summary lives:** on a label for each seat where the project can create labels, and in a block of the issue's description where it cannot. The setup that creates the seats tries to create the labels, records the choice in the topology, and says which it made.
- **The comments are the record** of who took what. They are read only when an agent takes a Task, only for that Task, and only its latest comments, to confirm that the agent's claim is the earliest one that counts. The winner writes the summary, and the loser backs off.
- **No summary outlives its seat's take.** A seat's release clears the seat's summary from every issue that carries it.
- **A stale summary is safe.** One that says taken for a free Task only holds it back until pkit mends it. One that says free for a taken Task lets an agent try, and the take's own check stops it and mends the summary.
- **A seat's holder has a summary too,** on its state issue, so checking a seat reads no history either.
- **A dead agent's Tasks** keep their summaries, and other agents pass them by, until a claim on a Task In Progress lapses (DEC-059 point 9), or the seat is released by force.

This record overturns in part how [pkit:ADR-041] and [project-management:DEC-043-ownership-substrate-selection] read an owner, and what DEC-035, DEC-058, DEC-059 and [pkit:ADR-071] say of those reads and of a race for a Task (Implications).

## Context

Every command that needs an issue's owner folds the issue's whole comment log: a claim, a release, the clash guard, the move back from In Progress, the pool that a worker takes from, the check before writing and the seat's release. No command takes the owner from the description mirror, since a mirror can stay stale with no limit and has no author a command can check ([pkit:ADR-041] points 1 and 4, and its "Why no command takes ownership from the mirror"). Checking a seat folds its state issue's whole log the same way ([pkit:ADR-071] point 8).

The fold is safe against two agents that take one Task at once. But a read costs a call for the issue and one for each hundred of its comments, so it grows with each issue's history and with every issue a listing shows.

Only one moment needs the history: a take, where two agents may race for one Task. Every other read needs only who owns the issue now. The maintainer decided on 28 November that a summary written at each change answers those reads, and that the comments are read only at the race (#3570).

## Decision

**In a project with a topology of seats, who owns an issue now is read from a summary that pkit writes whenever the owner changes. The comments are the record of who took what, and are read only when an agent takes a Task.**

### 1. A summary says who owns each issue now

In a project with a topology ([project-management:DEC-059-topology-of-seats]), each issue of work that an instance owns carries a summary that names the owner's seat. pkit writes it whenever the issue's owner changes:

- a take, and a handoff to another seat
- a release, an abandon, a close and a move back from In Progress
- a change of assignee, which strips the owner ([project-management:DEC-035-instance-ownership] point 5)

A renewal changes no owner, and writes no summary. An issue that no instance owns carries none.

Every command that only needs to know who owns an issue now reads the summary, which comes in the same single call that lists the issues. That covers a listing signed by owner, the pool a worker takes from, the seats' overview, the clash guard, the move back from In Progress and the check before writing as the owner. No such command replays an issue's comment history.

A project with no topology keeps DEC-035, DEC-043 and ADR-041 as they stand.

### 2. The summary is a seat's label, or a block in the description

- **A seat's label,** where the project can create labels. Each seat has a label that names it, and an issue carries the label of its owner's seat. A listing filtered by that label gives a seat's issues in one call.
- **A block in the description,** where it cannot. The block names the owner's seat, in the region of the description that held the ownership mirror (DEC-043 point 4). Where the summary is the block, the block replaces the mirror. Where it is the label, no mirror is written.
- **How the project records which.** The topology holds the choice among the settings its seats share, as `label` or `description` (DEC-059 point 2). The setup that creates the seats' state issues tries to create each seat's label. It records `label` where it created them all and `description` otherwise, and says which it chose and why. Its change adds the seats and is reviewed. A seat added later gets its label from the same setup, which stops where it cannot create one in a project that uses labels, naming the label it could not create. A topology that records no choice uses the description. So a person runs nothing by hand in normal use.
- **Written to the description, read again.** An edit of the description has no compare-and-set, so a concurrent edit can lose the block. pkit reads the description again right after writing it, and writes the block again where it was lost. A block lost a second time is a stale summary (point 5).
- **Not the marker.** The comments decide who owns an issue, and the summary only tells. In a project with a topology the ownership marker is the comment log, the selector's `comment`, and the topology's check refuses the selector's `label` (DEC-043 point 2, DEC-059 point 9). A seat's label is no classification axis, as DEC-035 point 2 says of the marker's label.

### 3. A take reads the Task's latest comments, once

An agent takes a Task in four steps:

1. **It reads the summary.** It has it from the listing, and may read that one Task's summary again just before it claims. It claims a Task whose summary names no owner, or one the pool offers once its claim may have lapsed (point 7).
2. **It posts its claim,** a comment (DEC-059 point 9).
3. **It reads the Task's latest comments** in one call, then the seats' summaries (point 6), and confirms that its claim is the earliest claim that counts. GitHub numbers comments in the order they are posted, so their ids settle which claim came first, whatever the clocks say. Each claim the comments show is judged as ADR-041 point 7 judges whether a claim counts, against the seats' summaries. An end event, a release or an abandon, ends only the claim of the seat and the clone's key it names.
4. **If its claim is the earliest, it writes the summary.** Otherwise it backs off with an abandon event, so that no later check reads its claim as one that counts, and writes the summary that names the claim that holds, where the summary does not already name it.

Where the check cannot judge a claim it reads, the agent backs off, since no consumer treats a claim it cannot judge as free (ADR-041 point 5). In a project with a topology, the earliest claim that counts holds a Task, in place of the tie-break by the lower number (DEC-035 point 6).

The comments are the record of who took what. GitHub creates each comment whole, names its author and numbers it in order, so no claim overwrites another. They are read only at this moment, only for the Task being taken, and only the latest of them.

A claim older than the comments the check reads is not seen. Then the new owner's summary names its own seat, and the earlier owner's next check before writing finds it and parks its work (DEC-059 point 9). The clash is caught, not prevented, as DEC-035's guard catches and never locks.

### 4. A seat's release clears its summaries

When a seat is released, by its clone or by force, the release clears the seat's summary from each issue that carries it. It finds them with one listing of the issues that carry the seat's label, never GitHub's search, whose results lag ([project-management:DEC-058-state-issues] point 2). Where the summary is in the description, it finds them in the listing of open issues. The claims stop counting at the release, as DEC-059 point 5 has it, whether or not every clear lands.

A clone whose claim makes it a seat's holder first clears the seat's summaries left on any issue, before it takes work, and names each issue it cleared. A new session in a clone that already holds the seat makes no such claim, and clears nothing. A claim made before the take does not count (ADR-041 point 7), so such a summary is only one that a release did not clear. So no summary outlives its seat's take, and a clone that takes its seat again sees its earlier issues free.

### 5. A stale summary is safe

- **Taken, for a free issue.** The pool passes it by, and the guard refuses an ordinary verb on it, overridable with a reason. The summary holds the issue back until a release or a take clears it (point 4), the pool offers it once its claim may have lapsed (point 7), or a take made with the override mends it.
- **Free, for a taken Task.** An agent may try to take it. The take's check finds the earlier claim, and the agent backs off and writes the summary that names its owner (point 3). An ordinary verb other than a take passes the guard, which catches clashes and never locks (DEC-035 point 6).
- **Edited by hand.** A summary that a person edited is a hint the same way, in either direction.

### 6. A seat's holder has a summary too

A seat's state issue keeps its region of the description as the seat's summary (DEC-058 point 4). The summary names the holder by its account, its clone's key and its take's comment id, beside the parts that other records add to a seat's state. The state-issue seam rewrites it after each event, reads it again after writing, and writes it again where a concurrent edit lost it, as point 2 has for an issue's block.

Every check of a seat reads the summary:

- the confirmation of a clone's seat before each write (DEC-059 point 6)
- the seats' holders that a take's check judges claims against (point 3)
- the seats' overview

So checking a seat reads no history. Taking and releasing a seat read the state issue's whole log, where the first claim on a free state holds (DEC-058 point 6).

### 7. A dead agent's Tasks wait for a lapse, or for its seat's release

An agent that dies holding issues leaves their summaries, so other agents pass those issues by. A Task In Progress comes back to the pool once its claim lapses (DEC-059 point 9). The pool learns that from the listing, with no history:

- **What it reads:** the listing gives the time GitHub last changed each issue. A renewal is a comment, and a comment changes the issue.
- **What it offers:** a Task In Progress whose summary names a seat, and that has not changed for longer than the limit. No renewal reached it within the limit, so its claim has lapsed, unless its build waits. The pool offers it to a worker as it offers a free Task.
- **Who decides:** the take's check (point 3). Where the claim did not lapse, such as one whose build waits ([project-management:DEC-063-task-builder] point 6), the taker backs off.

Every other issue the dead agent held waits until its seat is released, by its clone or by force (DEC-059 point 5). The release clears the summaries (point 4).

## Rationale

**Why a summary.** A fold costs a call for each issue and grows with its history, and a listing pays it for every issue it shows. The summary comes with the listing, at no call of its own, whatever the history. Only a take needs more, and it reads one call's worth of one Task's comments.

**Why the comments are the record, and are read only at a take.** A comment is created whole, names its author and takes its place in the order of posting. A summary has none of these: it is overwritten, its author cannot be checked, and it has no order. Those properties settle a race between two agents, and a race happens only at a take. Every other read needs only who owns the issue now.

**Why a summary may be read where ADR-041 refused the mirror.** ADR-041 refused the mirror for two reasons. The mirror could stay stale with no limit, so a guard or a pool that trusted it would hold an issue as long. It also had no author a command could check, so it could not make an issue free. The summary answers both:

- **A stale "taken" has an end.** pkit writes the summary at each change of owner, and both a release and a take clear what a release left. So a stale "taken" ends at a release, a take, a lapse (point 7) or an override.
- **No summary frees an issue.** A summary that says free only lets an agent try, and the comments decide at the take.

**Why the earliest claim that counts.** Under the lower number, a late claimant with a lower number would displace an owner already at work. A stale "free" summary invites exactly that case. The earliest claim keeps the owner that came first. Comment ids settle the order with no clock, as they settle a seat's take (ADR-041 point 7).

**Why the loser posts an abandon.** The check reads only the latest comments. A losing claim left open would count for a later check whose comments do not reach back to the winner's claim.

**Why a label where it can be created, and the description otherwise.** A label comes in every listing and filters a listing to one seat in one call. It shows on the issue's page with no write to the description, so it never races a person's edit. The description works in every repository, like DEC-043's default, so it is the fallback.

**Why the setup chooses.** The setup already writes the topology, in the change that adds seats, which a person reviews. Trying the labels there learns once what the project allows, and records it where every clone reads it (DEC-059 point 1).

**Why both the release and the take clear.** Claims stop counting at a seat's release with no write, since they are judged when read (DEC-059 point 5). A summary is not judged, so it must be cleared, and a clear can stop halfway. The next take of the seat finishes it, since no summary it clears can name a claim that counts.

**Why a seat's take reads the whole log.** A take or a release of a seat is rare, about once at a session's start and once at its end. A seat held by two clones would let both act as one instance. A whole read of a short log costs a call or two at those moments, and closes that case.

**Why a lapse is read from the time an issue last changed.** A lapse needs the time of the owner's last renewal, which a summary cannot carry. GitHub gives each issue in a listing the time it last changed. Every renewal changes the issue, so an issue that has not changed within the limit has no renewal within it. Any other edit changes the issue too, so the time can hide a lapse, never invent one. It only offers a Task, and the take's check decides. A Task the time hides waits as point 7's other issues wait.

### Alternatives considered

- **Keep folding the whole log for every read.** Rejected: its cost grows with each issue's history and each listing's length.
- **Read the latest comments at every read, not only at a take.** Rejected: a call for each issue a listing shows, the cost this record removes.
- **Read a Task's whole log at a take.** Rejected: the race a take can lose is with claims posted close to its own, which the latest comments show. An older claim that a stale summary hides is caught by its owner's check before writing (point 3), and the cost of a long history would return.
- **Keep the mirror, regenerated from a fold.** Rejected: every command would have to fold to regenerate it. The summary is written at the change itself.
- **A summary that carries the claim's last renewal,** so the pool judges a lapse itself. Rejected: a label has no room for a time, and each renewal would rewrite the summary.
- **A label for a seat's own summary.** Rejected: a label cannot carry the clone's key and the take, which a take's check judges claims against.
- **Keep the tie-break by the lower number.** Rejected, as "Why the earliest claim that counts" says.
- **Leave a dead agent's Tasks to its seat's release alone.** Rejected: in the tolerant mode no seat is freed for silence (DEC-059 point 5), and the lapse is how a dead session's Task returns to the pool while its seat stays held (DEC-059 point 9).

## Implications

- **Edits to accepted records.** Each follows this record's acceptance, in its change. Their words are drafted for the person who accepts it.
  - **DEC-035:** its partial-supersession line adds this record. In a project with a topology, the earliest claim that counts holds a Task. Overturned there: point 6's tie-break by the lower number, and the Alternatives' rejection of a tie-break by the earliest claim.
  - **DEC-043:** a partial-supersession line, naming this record. In a project with a topology, an owner is read from the summary, and the description carries the summary or nothing. Overturned there: point 4's mirror folded from the log and regenerated by the read, the Implications' "A listing reads the comment log of each issue it shows" with "no command takes ownership from it", and the Rationale's read cost of the comment log for a listing.
  - **DEC-058:** a partial-supersession line, naming this record. Overturned in a project with a topology: point 6's "A Task keeps DEC-035's tie-break by the lower number". Point 4 is refined in place: the description's region is the summary that a check of the state reads, and the fold of the comments is read at a claim and a release.
  - **DEC-059:** its partial-supersession line adds this record, which overturns the Implications' "No command takes ownership from the description mirror, for any issue: each folds the issue's log", with the sentence on lapse after it. Points 2, 5, 6, 7 and 9 are refined in place:
    - point 2: the settings hold the summary's place
    - point 5: a release clears its summaries, while its claims stop counting with no write
    - point 6: the confirmation before each write reads the seat's summary
    - point 7: a ready Task whose claim no longer counts is found by its summary, or offered once its claim may have lapsed
    - point 9: the check before writing reads the summaries, and the seat's label is a summary, no marker
  - **ADR-041:** a partial-supersession line, naming this record. In a project with a topology, the listing, the pool, the clash guard, the check before writing and the seat's release take the owner from the summary, and a take's check judges the Task's latest comments. Overturned there: the Summary's and Context's account of those consumers, point 1's "whenever the seam folds a log, it reads the whole log" for a take, point 4's "No command of the capability takes ownership from it" with the mirror's regeneration, points 2 and 7's tie-break by the lower number, the Rationale's "Why no command takes ownership from the mirror", and the Alternatives' rejection of reading the mirror first.
  - **ADR-071:** a partial-supersession line, naming this record. The description's region is a seat's summary, which every check of a seat reads. Overturned there: point 5's "nothing reads it as the state", point 7's "the description as the state", and point 8's read of the state issue before a write as the holder and the cost of the seats' holders.
- **The follow-ups that #2214 found:**
  - **An end event by instance number, which can end a newer claim:** kept, and decided for the take's check, where an end event ends only the claim of the seat and key it names (point 3). In a project with no topology, a number belongs to one clone, so its end event ends that clone's own claim.
  - **The mirror, which shows a claim it cannot judge as unclaimed:** moot in a project with a topology, where the summary replaces the mirror and no fold renders it. It stands in a project with none, and is left to a follow-up Task under Feature #2136.
  - **A clone that takes its seat again, not told that its claims no longer count:** moot. The take clears the seat's summaries and names each issue it cleared (point 4).
  - **The cap of 10,000 comments:** moot for issues of work, whose logs no read takes whole. Kept for a seat's take and release, which read a state issue's whole log, far shorter than the cap.
  - **Paging that can skip a comment deleted mid-read:** moot for issues of work, which a take reads in one call. For a seat's take and release, which page a state issue's whole log, it is left to a follow-up Task under Feature #2136.
  - **The seats' holders read before the logs in next-task:** moot, since the pool reads no log. A take's check reads the seats' summaries right after the Task's comments (point 3).
- **The build** writes the summary through the ownership seam's one write point, as the mirror is written (ADR-041 point 3), and reads it with the one read of issues. It adds the summary's place to the topology's settings. Code that does not know the new setting takes no work, so the setting enters a project's topology only once every clone runs code that knows it ([project-management:DEC-061-pools-of-workers] point 9). A project with seats in place gets its summaries when its setup runs again, from one fold of each issue an instance owns.
- **Doc impact:** the project-management README, where it says how a claim and its owner are read.
- **Acceptance:** this record overturns in part the accepted DEC-035, DEC-043, DEC-058, DEC-059, ADR-041 and ADR-071, so accepting it needs the maintainer's sign-off, which covers the edits above. The record changes no code. Its build declares the surface change.
