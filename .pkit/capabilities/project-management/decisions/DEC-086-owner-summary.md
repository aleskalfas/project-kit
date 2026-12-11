---
id: DEC-086
title: Listings read an issue's owner from a summary, and every write on one issue folds its comments
status: accepted
date: 2026-11-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

> **Partially superseded by [DEC-095](DEC-095-state-issues-hidden-by-lock.md).** The person chooses where owner summaries live, at the seats' setup, and the setup records the place chosen, which a later setup may change, clearing the place not chosen; a label that fails to be created stops the setup with nothing recorded. Overturned there: in "In plain terms", the third bullet's "on a label for each seat where the project can create labels, and in a block of the issue's description where it cannot" and its "The setup that creates the seats tries the labels and records its choice in the topology"; in point 4, the first bullet's "where the project can create labels" and the second's "where it cannot"; in point 4's "The setup chooses.", its first sentence and its "It records the label where it created them all, and the description otherwise", while its "which stops where it cannot create it" stands; in the Rationale, "Why a label where it can be created, and the description otherwise" as the ground on which the setup chooses, and in "Why the setup chooses, and each take proves the write", its "trying the labels there learns once what the project allows". Each gives way to DEC-095 point 2.

**In plain terms:** replaying an issue's whole comment history to learn its owner costs a listing a read for every issue it shows. In a project with a topology of seats, where the project chooses it, pkit keeps a **summary** of who owns each issue now, rewritten whenever the owner changes, which the listings read in the one call that lists the issues. Whatever allows or refuses a write on one issue still folds that issue's comments, as today, and its verdict never turns on the summary.

- **The comments decide.** A summary steers the listings only, and never allows or refuses a write. A write on one issue folds its comment log, one call for most issues, as every fold does today. Its verdicts are those of the whole history, so it holds in every project with a topology.
- **DEC-035's tie-break holds.** A taker posts its claim, reads the Task's comments again, and keeps its claim only where it wins by the lower number, the rule every clone computes ([project-management:DEC-035-instance-ownership] point 6). The winner writes the summary that names it.
- **Where the summary lives:** on a label for each seat where the project can create labels, and in a block of the issue's description where it cannot. The setup that creates the seats tries the labels and records its choice in the topology. Where the topology records none, pkit writes no summary, and the listings replay each issue's history, as DEC-059 has them do.
- **A stale summary costs a listing, never a write.** The pool offers a Task whose summary names no owner or cannot hold, and the comments decide. A summary write that fails is retried by the clone's next command.
- **A seat's release clears its summaries,** and the seat's next take clears any the release left, before it takes work. One that a late writer leaves after that costs a listing too.

This record overturns in part [project-management:DEC-043-ownership-substrate-selection] and [project-management:DEC-059-topology-of-seats], and refines DEC-059 in place. A new architecture record says how the code builds it (Implications).

## Context

In a project with a topology, every command that needs an issue's owner folds the issue's log, paged to its end where it is long. The listings fold it too, the pool a worker takes from among them. None takes the owner from the description mirror (DEC-059 Implications). The fold is safe against two agents that take one Task at once. But it costs a call for each hundred of an issue's comments, so a listing pays for every issue it shows, and the cost grows with each issue's history.

The maintainer decided on 28 November that a summary written at each change of owner answers the listings, and that "the take reads that Task's latest comments to confirm its claim came first", the winner alone writing the summary (#3570). The same frame had a seat's own holder read from a summary, so that checking a seat reads no history either. This record departs from the frame in four places:

- **The comments are read before every write on one issue,** at the clash guard and the check before writing too, not only at a take. A check that trusted a summary could let the wrong seat write: a seat whose claim lapsed, and whose successor's summary write failed, would pass its check and push to the Task's branch.
- **The take confirms that its claim wins, by the lower number,** not that its claim came first. Clones cannot all switch to a new tie-break at once, and two that judge by different rules can each keep one Task ("Break ties by the earliest claim", among the Alternatives).
- **The take reads the Task's whole log,** not only its latest comments, though for most Tasks the whole log is one call. A read short of the whole log could miss a claim the fold cannot judge ("Why a write reads the whole log").
- **A seat's checks fold its state issue's log.** The seat's region steers only the pool and the listing of seats ("Why the seats' checks fold their logs").

## Decision

**In a project with a topology, whatever allows or refuses a write on one issue folds that issue's comments, never its summary. Where the topology records where owner summaries live, the listings read who owns an issue from its summary, which pkit writes whenever the owner changes.**

### 1. A write on one issue folds that issue's comments

Whatever allows or refuses a write on one issue folds that issue's comment log, and its verdict never turns on the summary: the clash guard (DEC-035 point 6), the check before writing as the owner (DEC-059 point 9), the release that a close or a move back from In Progress or Review makes (refinement per [project-management:DEC-097-step-back] point 3), a handoff (DEC-035 point 4), and a take's checks (point 5). This holds in every project with a topology, whether or not it keeps summaries.

- **Judged as the fold judges.** The comments are folded in the order of their ids. Each claim is judged against the seats' holders, which come from folding each seat's state issue, never from a summary or a seat's region. A handoff to a seat counts as that seat's claim, made when the handoff was posted. An end event, a release or an abandon, ends the claims of its number made before it, in every clone's fold, though it names too the seat, the number and the clone's key of the claim it ends, read from that claim's event, as a handoff names its target's ("Why end events name the seat and key, and end claims by number"). An end event for a claim that names no seat names none. The lower number breaks a tie among the claims that count or cannot be judged (DEC-035 point 6).
- **The whole log.** The read takes the whole log, paged to its end, as DEC-059's Implications have every fold do: one call for most issues, which hold fewer comments than one call returns. So it holds every claim, with its renewals, its handoffs and its build's wait events ([project-management:DEC-063-task-builder] point 6), and every claim the fold cannot judge, wherever it lies ("Why a write reads the whole log").
- **A read that fails.** A read that cannot read the whole log fails, and every consumer treats it as an unjudged claim, never as free (DEC-043 point 3): the guard refuses, the check before writing does not write, and a taker backs off.

So the guard blocks the everyday clash as DEC-035 point 6 has it, and no summary, stale or edited, lets a seat write. A seat whose claim lapsed finds it so at its check, and parks its work before it would renew the claim (DEC-059 point 9).

### 2. The topology records where summaries live

The topology holds the summaries' place among the settings its seats share (DEC-059 point 2): a seat's label, or a block in the description, each under a value that no value of the ownership selector shares (DEC-043 point 2), so that the setting is never read as the place of the ownership marker.

- **Where the topology a clone reads records it,** the clone writes summaries, and its listings read them (points 3 to 7).
- **Where it records none,** pkit writes no summary, and the listings fold each issue's log, as DEC-059's Implications have every command do. Point 1 holds either way.
- **Code that does not know the setting** writes no summary. From a copy of the topology that records it, it takes no work ([project-management:DEC-061-pools-of-workers] point 9), and from a copy that lacks it, it works as in a project that keeps no summaries. Either way its writes can leave a summary stale, which costs only a listing (point 7).

### 3. A summary says who owns each issue now, for the listings

Each issue of work that an instance owns carries a summary that names the owner's seat. pkit writes it whenever the owner changes:

- a claim, at the issue's creation or at a take, and a handoff to another seat
- a release, an abandon, a close and a move back from In Progress or Review (refinement per [project-management:DEC-097-step-back] point 3)
- a change of assignee made through pkit, which strips the owner (DEC-035 point 5)

A renewal changes no owner, and writes no summary. An issue that no instance owns carries none.

- **What reads it.** The listings read the summary, in the call that lists the issues: the listing signed by owner, the pool a worker takes from, and the listing of seats. A seat's release and its take find the summaries they clear in the same listing (point 6). No listing replays an issue's comment history, save the listing of seats where it names the Tasks in Review a released seat left: it folds each Task in Review once a seat's state issue logs a release (DEC-059 points 5 and 9), since the release clears the summaries that named them. No summary allows or refuses a write (point 1).
- **A write that fails** reports it and names the issue, and never fails the command that made it. The clone's next command retries it, writing what the issue's comments say at the retry, not what failed. A take's clears also hold back the clone's work until they land (point 6).

### 4. The summary is a seat's label, or a block in the description

- **A seat's label,** where the project can create labels. Each seat's label has a name that starts with a prefix the capability reserves, and a description that carries a marker saying it is the seat's. An issue carries the label of its owner's seat, and a write that lands leaves at most one seat's label on it. An issue that carries two seats' labels has a summary that cannot hold (point 7).
- **A block in the description,** where it cannot. The block names the owner's seat, in the region that held the ownership mirror, which it replaces (DEC-043 point 4). Each write changes only the block, and writes nothing where the block is unchanged. A person's edit made between the write's read and the write itself is lost, as with the mirror's write. A write of the block that a concurrent edit loses before pkit reads the description again is written once more. One that an edit loses after that leaves a stale summary, and a block that appears twice is a summary that cannot hold (point 7).
- **The setup chooses.** The setup that creates the seats' state issues tries to create each seat's label, with its marker. It records the label where it created them all, and the description otherwise, and says which it chose and why. It never adopts a label of that name that lacks the marker, which may be the adopter's ([project-management:DEC-036-substrate-pluggable-adoption] point 5): it stops and names it. Where labels are recorded, a seat added later gets its label from the same setup, which stops where it cannot create it. Its change adds the seats and is reviewed.
- **Each take proves the write.** Before a clone that has taken a seat takes work, it proves that its credential can write a summary in the place the topology records, by a write of that kind that changes the seat's state issue at each take. Where the proof fails, the take refuses, names the setting and the write that failed, and releases the seat where it claimed it.
- **Not the marker.** The comments decide who owns an issue. The ownership marker stays the comment log, and a seat's label is neither a marker nor a classification axis (DEC-035 point 2, DEC-059 point 9).

### 5. A take keeps its claim only where it wins

An agent takes a Task in five steps:

1. **It chooses a Task** from the listing: where summaries are kept, one whose summary names no owner, or one the pool offers (point 7).
2. **The clash guard folds the Task's comments** (point 1). Where another seat's claim counts, the agent does not claim. On a Task In Progress, it claims only where the Task's log holds a claim that no longer counts (DEC-059 point 7). A log that holds no claim leaves the Task nobody's to take over, as with a Task that a clone holding no seat started (DEC-059 point 6), and the agent passes it by.
3. **It posts its claim,** a comment (DEC-059 point 9).
4. **It reads the Task's comments again,** and confirms that its claim wins: among the claims that count or cannot be judged, its own has the lowest number (DEC-035 point 6).
5. **If its claim wins, it writes the summary naming itself,** where summaries are kept, save where the fold leaves a claim it cannot judge, where it writes none. Otherwise it backs off with an abandon event.

- **A mend.** Where a take finds, at step 2 or 4, that another seat's claim holds the Task, the fold leaves no claim it cannot judge, and the summary does not name that seat, it writes the summary that names it.
- **A race.** A taker whose second read came before another's claim keeps its claim, since the guard is no lock (DEC-035 point 6). Where the later claim has the lower number, both takers keep theirs. The earlier finds the later claim at its next check before writing (point 1), with its own claim counting, but another seat's claim with a lower number counting too. It then posts an abandon naming its seat and the clone's key, as step 5's loser does, parks before it pushes, and mends the summary to name the winner.
- **A renewal just after a lapse.** A check made just before a lapse passes, so the renewal that follows it can land just after the lapse. A lapse is judged from the claim's last renewal, so that renewal revives the claim. Where another seat took the Task over meanwhile, both claims count, and the lower number decides between them. The loser backs off at its next check, as in a race.

### 6. A seat's release clears its summaries, and its next take clears the rest

- **The release.** When a seat is released, by its clone or by force, the release clears the seat's summary from each issue that carries it, and names each one. Its claims stop counting at the release, judged when read, whether or not every clear lands (DEC-059 point 5).
- **The take.** A clone whose claim makes it a seat's holder first clears the seat's summaries left on any issue, and names each one it cleared. No claim made before the take counts (point 1), so such a summary names no claim that counts. The take's clears reach every open issue, however many there are. The clone takes no work until every clear has landed, so no listing shows it owning what it never claimed. A new session in a clone that already holds the seat makes no such claim, and clears nothing.
- **What holds.** The release and the next take each clear the seat's summaries. A summary written after the take's clear, by a released holder still running or by a mend whose read came before the take, can name a claim that no longer counts. It costs a listing, as any stale summary does (point 7).

### 7. What the pool offers, and how a stale summary ends

The pool reads each Task's summary, and each seat's holder from the region of its state issue's description (DEC-058 point 4). The same listing returns the state issues' rows, which the state-issue seam takes, so every other consumer of the listing gets the issues of work alone (DEC-058 point 3). It offers a worker, as it offers a free Task:

- **a Task whose summary names no owner,** in Backlog or In Progress. Its seat's release (point 6) clears the summary of a Task In Progress, so such a Task returns to the pool at once.
- **a Task whose summary cannot hold:** it names two seats or cannot be read, or it names a seat whose region shows it free, shows it held under an account that is not among the Task's assignees, or does not say who holds it
- **a Task In Progress that has not changed for longer than the limit.** The listing gives the time GitHub last changed each issue, and every renewal is a comment, which changes it. So no renewal reached such a Task within the limit, and its claim has lapsed unless its build waits (DEC-059 point 9).

The take's guard and check decide each offer from the comments (point 1), and take a Task In Progress over only where its log holds a claim that no longer counts (point 5). A stale summary misleads only the listings:

- **Free, for a taken Task.** A taker's guard or check finds the claim, and writes the summary that names it (point 5).
- **Taken, for a free issue.** The pool passes it by until one of these ends it: the clone's next command, where the summary is a write it failed (point 3); the seat's release or next take (point 6); the region or the assignee showing that it cannot hold; a lapse; or the owner's own clone, whose listing shows the Task as its own, and whose guard finds no claim when it starts it. Any other lasts until its seat is released or taken again.
- **Edited by hand.** A summary a person edited is a hint the same way, in either direction.

### 8. What the two seams guarantee

The ownership seam and the state-issue seam keep the roles DEC-043 point 5 and DEC-058's Implications give them.

- **The ownership seam** writes and reads every summary, and is the one code that judges a claim, from the fold of an issue's whole log. Every consumer takes an issue's owner, and the winner of a tie, from it, and computes neither itself.
- **Its verdicts are the whole log's.** Where it cannot read an issue's whole log, the read fails, and every consumer treats it as an unjudged claim.
- **The state-issue seam** stays the one code that writes to a state issue, the seat's label a take writes among its writes. It gives the pool and the listing of seats each seat's holder as its region shows it, or unknown where the region does not say.

## Rationale

**Why a summary for the listings.** A fold costs a call for each hundred of an issue's comments, and a listing pays it for every issue it shows. The summary comes with the listing, at no call of its own, whatever the history.

**Why a summary may steer the listings, while no command takes ownership from the mirror.** The mirror steers no command for two reasons. A guard or a pool that trusted it would hold an issue for as long as it stayed stale, a container perhaps for good. And it has no author a command can check, so it could not make an issue free. No guard or check decides from the summary, so a stale one refuses no write. The pool offers a Task whose summary the listing itself shows cannot hold. What is left, a stale "taken" the listing cannot see through, holds back only the pool, until a retry, its seat's release or its next take. No summary frees an issue either, since the comments decide every take.

**Why the comments decide every write on one issue, and not only a take.** A summary is overwritten, has no author a check can trust, and can stay stale. Read at the check before writing, a summary that still names a seat whose claim lapsed, because its successor's summary write failed, lets that seat write on the Task and parks the rightful owner. Read at the guard, a stale "taken" refuses a take of a Task the pool offers once its claim lapsed, and a stale "free" lets another seat's command through. A write on one issue touches one issue. Its read costs a call for each hundred of its comments, and the seats its claims name, as today. The listings keep the saving, and the comments stay the record wherever a write is allowed or refused.

**Why the lower number breaks a tie.** Every clone folds an issue's whole log and judges a tie by the lower number, as clones on older code do. So clones on older code or newer, and on any copy of the topology, reach the same holder from the same comments, save that a clone whose copy lacks a seat leaves that seat's claims unjudged. The race the guard admits, a taker whose second read came before a later claim with a lower number, ends at that taker's next check before writing, which folds the Task's comments, so it posts an abandon and parks before it pushes. The cost is a taker that kept its claim for a moment and then parks. The earliest claim would spare it, but only were every clone to switch at once, which none can.

**Why a write reads the whole log.** Most issues hold fewer comments than one call returns, so their whole log is one call. A read of a longer log bounded back past the current take of every held seat would hold every claim that can count, since a claim counts only after its seat's current take ([pkit:ADR-041] point 7) and GitHub numbers every issue's comments from one sequence. But the guard refuses on a claim the fold cannot judge, such as one by an author of a kind unknown ([project-management:DEC-079-bots-are-no-person] point 2) or one that names a seat the holders lack, and such a claim may lie before every take. Nothing in the comments a bounded read holds shows that none does, so only the whole log gives the whole log's verdicts. Nor would a first call of the latest comments save a call: a short log is that call, and a long one needs every page. The listings keep the saving, since they read summaries, and a command on one issue costs what it costs today.

**Why the setting records only where summaries live.** A write on one issue folds the whole log, as today, so it needs no switch. The summary is new state, which only code that knows the setting writes. Code that does not writes and clears none, which costs the listings only. So the setting gates the summaries alone, and a project that records none keeps its listings as they are.

**Why end events name the seat and key, and end claims by number.** An end event that ends the claims of its number can end the claim of that number that the seat's next holder made, once the seat was taken again (#2214). Ending only the claim of the seat and key it names would mend that, but code that ends claims by number keeps running beside code that would not. Then a release posted late by a clone whose seat was taken by force would end the new holder's claim in the older fold alone: older code would offer the Task to another seat while the new holder kept building, and two seats would write one Task. So every fold ends claims by number, and clones on older code and newer agree. The end events name the seat and key, so that a later record, whose order of work waits until no code that ends claims by number runs, can switch the fold to them and judge by them every end event that names a seat and key, leaving those that name none to end claims by number. An end event names the seat and key of the claim it ends, not of the clone that posts it, since one clone may end another's claim, as a move back from In Progress does. The seat and key go into the stamp as fields of its current version, as the seat and key a claim names went in. A reader skips a field it does not know, but reads a stamp of a later version as nothing. A new version would make every clone on older code blind to every claim and end event that newer code writes, so its guard would pass and its pool would offer held Tasks. One version serves the state issues' events too, so two clones could also hold one seat.

**Why the loser posts an abandon.** A losing claim left open would hold the Task once the winner's claim ends, though its clone does no work on it. A claim in Review never lapses, so nothing else would end it. So a taker that loses at its take's second read posts one, and so does one that finds at its check before writing that its claim counts, but another seat's claim with a lower number counts too.

**Why a taker writes the summary of a claim it lost to.** It mends a stale "free", which would otherwise send every worker after the same Task. It names only a claim that its own guard or check judged to count against the seats' folded holders, so it never revives a released seat's claim.

**Why the seats' checks fold their logs.** A seat's confirmation before each write, and the seats' holders a check judges claims against, fold the state issue's log, one or two calls, since a seat's log grows slowly. A region one event old could keep a released holder at work, or count a released seat's claims. Only the pool and the listing of seats read the region, as a hint that the take's check confirms.

**Why a label where it can be created, and the description otherwise.** A label comes in every listing, and its write never touches the description, so it never races a person's edit. The description works in every repository, like DEC-043's default, so it is the fallback.

**Why the setup chooses, and each take proves the write.** The setup writes the topology in the change that adds seats, which a person reviews, so trying the labels there learns once what the project allows. It runs under the credential of whoever runs it, while agents write under their own, [project-management:DEC-076-app-credentials]'s among them. A clone whose credential cannot write a summary would leave every summary unwritten. Every Task would then read free, and every worker would take and back off from each. So each take proves its own credential, by a write that changes something each time, since a write that changes nothing may be skipped and so proves nothing. The description's write is proven too, since editing an issue's description may need rights that adding a label does not.

**Why a failed summary write never fails its command.** The summary steers only listings, so a failed write costs a listing. Failing the command would leave its ownership event posted and the rest of its work undone. The next command retries the write, so the cost does not last.

**Why a summary that cannot hold goes to the pool.** Read as taken and as no seat's own, a doubled summary would hold its Task from every pool and every owner until a release or a take, and two writes at once can make one. Offered, the Task is decided by its guard from the comments, and the next write leaves one summary.

**Why both the release and the take clear.** Claims stop counting at a seat's release with no write, since they are judged when read (DEC-059 point 5). A summary is not judged, so it must be cleared, and a clear can stop halfway. The next take finishes it before it works, since no summary it clears can name a claim that counts. Its clears reach every open issue, since a clear cut short at a listing's limit would hold back the seat's work for good wherever the open issues outnumber the limit.

**Why a take on a Task In Progress needs a claim that no longer counts.** A summary that names no owner cannot tell a Task whose claim no longer counts from one whose log holds no such claim, such as one a person started from a clone that holds no seat, or one whose claim was abandoned. The pool offers both, so that a released seat's Task returns at once. The take tells them apart from the log, as DEC-059 point 7 has a ready Task In Progress, and leaves the person's work alone.

**Why a lapse is read from the time an issue last changed.** A lapse needs the time of the owner's last renewal, which a summary cannot carry. Every renewal changes the issue, so an issue unchanged within the limit has no renewal within it. Any other edit changes the issue too, so the time can hide a lapse, never invent one, and the take's check decides.

### Alternatives considered

- **Keep folding the whole log for every listing.** Rejected: its cost grows with each issue's history and each listing's length.
- **The summary at the guard and the check before writing, the comments only at a take,** as the frame had it. Rejected, as "Why the comments decide every write on one issue" says.
- **One call of the latest comments, never further back.** Rejected: on a long log, a claim that counts can lie before them, and a later claimant would displace it.
- **Break ties by the earliest claim.** Rejected: every clone would have to switch at once, and none can. Each reads the topology it last fetched (DEC-059 point 1), and some run older code, so a clone that judged by the earliest claim beside one that judged by the lower number could each keep one Task. Traces of a switch by a setting, and of a mark on each claim made under it, each left two seats holding one Task. A clone that could not judge a marked claim, such as one whose seat its copy lacked, kept the lower number, and a third claim's arrival or end changed which rule decided between two others.
- **End events that end only the claim of the seat and key they name, from this record's build.** Rejected, as "Why end events name the seat and key, and end claims by number" says. Nor can a setting in the topology switch the fold: two clones on newer code that read different copies of the topology would disagree.
- **A new version of the ownership stamp for the end events' fields.** Rejected, as "Why end events name the seat and key, and end claims by number" says.
- **Keep the mirror, regenerated from a fold.** Rejected: every listing would fold to regenerate it.
- **A summary that carries the claim's last renewal.** Rejected: a label has no room for a time, and each renewal would rewrite the summary.
- **A seat's region for every check of a seat.** Rejected, as "Why the seats' checks fold their logs" says.
- **A long log read back only past the current take of every held seat.** Rejected, as "Why a write reads the whole log" says: a claim the fold cannot judge may lie before every take. Bounding it by the seats its latest comments name, or by the run's own copy of the topology, would miss more.
- **A first call of the latest comments, then the whole log where that call does not hold it.** Rejected, as "Why a write reads the whole log" says: it saves no call, and a second way to read comments could give one comment two ways.
- **The pool offers a Task In Progress whose summary names no owner only once it has not changed for longer than the limit.** Rejected: a released seat's Task would wait out the limit, and a Task that no claim was ever made on would still be offered after it.
- **Leave a dead agent's Tasks to its seat's release alone.** Rejected: in the tolerant mode no seat is freed for silence (DEC-059 point 5), and a lapse is how a dead session's Task returns to the pool.

## Implications

- **Edits to accepted records.** Each follows this record's acceptance, in its change.
  - **DEC-043:** a partial-supersession line naming this record: where the topology records where summaries live, the listings read the summary, and a write on one issue still folds its log. Overturned there, where the topology records where summaries live: point 4's mirror, whose region holds the summary's block or, under a seat's label, nothing; the Implications' "A listing reads the comment log of each issue it shows", with its "no command takes ownership from it", for the listings; and the Rationale's read cost of comments for a listing. A project with no topology, or whose topology records no such place, keeps the record whole.
  - **DEC-059:** its partial-supersession line adds this record, saying the same. Overturned there, in the Implications, where the topology records where summaries live: "No command takes ownership from the description mirror, for any issue: each folds the issue's log", with the sentence on lapse after it, for the listings. Refined in place:
    - point 2, whose settings hold the summaries' place
    - point 5, where a release also clears the seat's summaries and its next take clears any the release left, while the claims stop counting with no write to those issues, so a clear cut short leaves a stale summary and never a claim half ended
    - point 7, where, with summaries kept, the pool offers a Task in Backlog or In Progress whose summary names no owner, or cannot hold since it names two seats, cannot be read, or names a seat whose region does not show it held under an account among the Task's assignees, and a Task In Progress that has not changed for longer than the limit; the take decides from the comments, and takes a Task In Progress over only where its log holds a claim that no longer counts
    - point 9, where a seat's label is no marker, and where a check before writing that finds its own claim counting, but another seat's claim with a lower number counting too, posts an abandon naming its seat and the clone's key before it parks
- **A new architecture record.** The maintainer's acceptance of this record covers an architecture record, which the architect writes in this change once this record is accepted, as DEC-061's acceptance covers its own. It says how the ownership seam and the state-issue seam build what this record decides and point 8 guarantees. It partly supersedes [pkit:ADR-041] and [pkit:ADR-071], holds a section "What this overturns in ADR-041 and ADR-071, and what stands", and gives each of the two a partial-supersession line naming it. A project with no topology, or whose topology records no such place, keeps both whole.
  - **ADR-041's line** says that, where the topology records where summaries live, the summary's writes at each change of owner take the place of the mirror's regenerator, the listings take an issue's owner from its summary, though ADR-041 has no command take ownership from the mirror, and the pool reads each seat's holder from its region rather than reading every seat.
  - **ADR-071's line** says that, where the topology records where summaries live, the pool and the listing of seats read each seat's holder from its region as a hint the take's check confirms, the pool rather than reading every seat, though ADR-071 has nothing read the region as the state, and the state-issue seam's writes include the seat's label where labels are recorded.
- **Unchanged:**
  - DEC-035, whose tie-break by the lower number and whose guard stand, the guard folding the issue's log as before
  - DEC-058, whose fold of a state issue every check of a seat keeps
  - DEC-044, whose stamp's current version takes the seat, its number and the clone's key on an end event, as it takes them on a claim, so the end events carry them with no change to the stamp's shape, which DEC-044 point 2 allows only by a version bump
  - DEC-009, whose third class of body content holds the block, since the block is derived and authorises nothing: its next write, at the next change of owner, is the next render that overwrites a person's edit, nothing is lost, since the comments are the record, and until then the edit misleads only the listings (this record's point 7)
  - DEC-036, since a seat's label is the capability's own: unlike the lazy `instance:N` label that DEC-043's Context calls the write DEC-036 point 5 forbids, it is created at a reviewed setup, carries a reserved prefix and a marker, and the setup stops rather than adopt a label of its name that lacks the marker (this record's point 4)
  - the reads before a write of DEC-059 points 6 and 9
- **The follow-ups that #2214 found:**
  - **An end event by instance number, which can end a newer claim of that number:** not decided here. End events name the seat and the clone's key of the claim they end, and every fold ends the claims of their number, so clones on older code and newer agree (point 1). A later record, with its own order of work, decides when the fold ends only the claim of the seat and key an end event names.
  - **The mirror, which shows a claim it cannot judge as unclaimed:** where the topology records where summaries live, no mirror is rendered. Elsewhere this record leaves it as it stands.
  - **A clone that takes its seat again, not told that its claims no longer count:** where summaries are kept, the take clears the seat's summaries and names each issue (point 6). Elsewhere this record leaves it as it stands.
  - **The cap of 10,000 comments, and paging that can skip a comment deleted mid-read:** they bind a fold of a long log, and a seat's take and release, which read a state issue's whole log. This record leaves them as they stand.
  - **The seats' holders read before the Task's logs, when a worker takes its next Task:** where summaries are kept, the pool reads no log, and a take's check reads the seats right after the Task's comments. Elsewhere this record leaves it as it stands.
- **The build** writes each summary through the ownership seam, and reads it with the one read of issues. The end events carry the seat, its number and the clone's key as fields of the ownership stamp's current version, and the fold ends claims by number (point 1). The setting's schema and values, and the label's prefix and marker, are the build's. A project with seats in place gets its summaries when its setup runs again and records the setting, which writes or clears the summary on every open issue of work from one fold of its log, in a change that lands once every clone that may take a seat runs code that knows the setting, the order of work DEC-061 point 9 keeps.
- **Doc impact:** the project-management README, where it says how a claim and its owner are read.
- **Acceptance:** this record overturns in part the accepted DEC-043 and DEC-059, and refines DEC-059 in place, so accepting it needs the maintainer's sign-off. The sign-off covers the edits above, the new architecture record and the record's four departures from the maintainer's frame. The record changes no code. Its build declares the surface change.
