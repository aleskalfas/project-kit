---
id: DEC-086
title: Listings read an issue's owner from a summary, and each write on one issue reads its latest comments
status: proposed
date: 2026-11-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** in a project with a topology of seats, pkit keeps a **summary** of who owns each issue of work now, and rewrites it whenever the owner changes. The listings read it, in the one call that lists the issues, and replay no issue's comment history.

- **Where it lives:** on a label for each seat where the project can create labels, and in a block of the issue's description where it cannot. The setup that creates the seats tries the labels and records its choice in the topology. A topology that records no choice keeps the reads [pkit:ADR-041] decides.
- **The comments decide.** A summary steers the listings only, and never allows or refuses a write. Whatever allows or refuses a write on one issue reads that issue's latest comments, in one call, and reads further back only where a claim that counts may lie before them.
- **The earliest claim that counts holds a Task.** A taker posts its claim, reads the Task's latest comments, and writes the summary naming itself only where its claim came first. A loser backs off. Each claim made under the setting carries a mark, so every clone that knows the setting breaks a tie alike, whichever copy of the topology it last fetched.
- **No summary outlives its seat's next take.** A seat's release clears the seat's summaries, and the seat's next take clears any the release left before it takes work.
- **A stale summary costs a listing, never a write.** The pool offers a Task whose summary names no owner or cannot hold, and the comments decide. A Task In Progress that no claim was ever made on stays nobody's to take over.
- **One departure from the maintainer's frame.** The frame read the comments only at a take. This record reads them before every write on one issue, at the clash guard and the check before writing too, since a stale summary could otherwise let the wrong seat write (Rationale).

This record overturns in part how ADR-041 and [project-management:DEC-043-ownership-substrate-selection] read an owner, the tie-break that [project-management:DEC-035-instance-ownership], [project-management:DEC-058-state-issues] and [project-management:DEC-059-topology-of-seats] keep for a Task, and what [pkit:ADR-071] says of reading a seat's region and of the seats a command on one Task reads (Implications).

## Context

In a project with a topology, every command that needs an issue's owner folds the issue's whole comment log, the listings and the pool a worker takes from among them (ADR-041 point 1). No command takes the owner from the description mirror, since a mirror can stay stale with no limit and has no author a command can check (ADR-041, "Why no command takes ownership from the mirror"). The fold is safe against two agents that take one Task at once. But it costs a call for each hundred of an issue's comments, so a listing pays for every issue it shows, and the cost grows with each issue's history.

The maintainer decided on 28 November that a summary written at each change of owner answers the listings, and that a take reads the Task's latest comments to settle a race, the winner alone writing the summary (#3570). A check before writing that trusted a summary could let the wrong seat write: a seat whose claim lapsed, and whose successor's summary write failed, would pass its check and push to the Task's branch. So this record reads the comments before every write on one issue, not only at a take. That changes one word of the frame, and the maintainer decides it with this record.

## Decision

**In a project whose topology records where owner summaries live, the listings read who owns an issue from its summary, which pkit writes whenever the owner changes. Whatever allows or refuses a write on one issue reads that issue's latest comments, where the earliest claim that counts holds a Task.**

### 1. The topology records where summaries live, or keeps ADR-041's reads

The topology holds the summaries' place among the settings its seats share (DEC-059 point 2): a seat's label, or a block in the description, each under a value that no value of the ownership selector shares (DEC-043 point 2).

- **Where the topology a clone reads records it,** this record applies.
- **Where it records none,** every read folds the whole log, as ADR-041, DEC-035 and DEC-043 have it, and the lower number breaks a tie, except where a claim made under the setting counts (next bullet). A project with no topology keeps those records whole.
- **A claim says it was made under the setting.** Each clone reads the topology at the commit it last fetched (DEC-059 point 1), so the clones do not switch together. Each claim and each handoff made where the clone's topology records the setting therefore carries a mark that says so, in the ownership stamp's new version (Implications). Code that knows the setting breaks a tie among the claims that count on a Task by the earliest claim wherever one of them carries the mark, whatever its own copy of the topology records, and by the lower number otherwise. Every such clone reads the same comments, so each computes the same tie-break.
- **Code that does not know the setting** takes no work from a copy of the topology that records it ([project-management:DEC-061-pools-of-workers] point 9). From an older copy it would take work and read no mark, so the setting enters the topology only once every clone that may take a seat runs code that knows it, the order of work that DEC-061 point 9 has the operator keep, and that no check enforces.

### 2. A summary says who owns each issue now, for the listings

Each issue of work that an instance owns carries a summary that names the owner's seat. pkit writes it whenever the owner changes:

- a claim, at the issue's creation or at a take, and a handoff to another seat
- a release, an abandon, a close and a move back from In Progress
- a change of assignee made through pkit, which strips the owner (DEC-035 point 5)

A renewal changes no owner, and writes no summary. An issue that no instance owns carries none.

The listings read the summary, in the call that lists the issues: the listing signed by owner, the pool a worker takes from, and the listing of seats. A seat's release and take find the summaries they clear the same way (point 6). No listing replays an issue's comment history, and no summary allows or refuses a write (point 4).

### 3. The summary is a seat's label, or a block in the description

- **A seat's label,** where the project can create labels. Each seat's label has a name that starts with a prefix the capability reserves, and a description that carries a marker saying it is the seat's. An issue carries the label of its owner's seat. Each write leaves at most one seat's label on an issue, removing any other before it adds its own, so a write cut short leaves the issue reading free. An issue that carries two seats' labels reads as taken in every listing, and as no seat's own.
- **A block in the description,** where it cannot. The block names the owner's seat, in the region that held the ownership mirror, which it replaces (DEC-043 point 4). Each write reads the description just before, changes only the block, and writes nothing where the block is unchanged. A person's edit made between that read and the write is lost, as with the mirror's write. A concurrent edit can lose the block in turn, which leaves a stale summary (point 7).
- **The setup chooses.** The setup that creates the seats' state issues tries to create each seat's label, with its marker. It records the label where it created them all, and the description otherwise, and says which it chose and why. It never adopts a label of that name that lacks the marker, which may be the adopter's ([project-management:DEC-036-substrate-pluggable-adoption] point 5): it stops and names it. Where labels are recorded, a seat added later gets its label from the same setup, which stops where it cannot create it. Its change adds the seats and is reviewed.
- **Each clone proves it can write the label.** A clone that takes a seat where labels are recorded first adds its seat's label to the seat's state issue, where no listing reads it, through the seam that writes state issues ([pkit:ADR-071] point 5). Where it cannot, its credential cannot write summaries, so the take refuses and names the setting, which a reviewed change can move to the description.
- **Not the marker.** The comments decide who owns an issue. The ownership marker stays the comment log, and a seat's label is neither a marker nor a classification axis (DEC-035 point 2, DEC-059 point 9).

### 4. A write on one issue reads that issue's latest comments

Whatever allows or refuses a write on one issue reads that issue's latest comments, in one call, and never its summary: the clash guard (DEC-035 point 6), the check before writing as the owner (DEC-059 point 9), the release that a close or a move back from In Progress makes, a handoff (DEC-035 point 4), and a take's check (point 5).

- **Judged as the fold judges.** The comments read are folded in the order of their ids, as ADR-041 points 2 and 7 fold a log. Each claim is judged against the seats' holders, which come from folding each seat's state issue, never from a seat's summary. A handoff to a seat counts as that seat's claim, made when the handoff was posted. An end event, a release or an abandon, ends the claim of the seat and the clone's key it names. One that names no seat, written before end events named one, ends the claims of its number made before it. A tie among the claims that count on a Task is broken as point 1 says.
- **How far back.** A claim counts only where it was made after its seat's current take, and GitHub numbers every issue's comments from one sequence (ADR-041 point 7). So comments that reach back past every held seat's current take hold every claim that can count, with its renewals, its handoffs and its build's wait events ([project-management:DEC-063-task-builder] point 6).
  - **Where the comments read hold the whole log,** as where it fits in one call, the read judges their claims against the holders of the seats those claims name, as ADR-041 point 7 has it.
  - **Otherwise it reads every seat:** each seat the run's topology names, and each whose state issue the one read of issues finds by its marker, a seat the run's copy of the topology lacks among them. Where the comments read do not reach back past the current take of each such seat that is held, the read goes further back until they do. A seat it cannot read, or a listing of issues that reaches its limit, sends the read to the whole log. A claim that names a seat the run's topology lacks stays unjudged there (ADR-041 point 7). Reading the whole log at once always reaches far enough.
- **A read that fails.** Where the comments needed cannot be read, every claim is unjudged, and no consumer treats an unjudged claim as free (ADR-041 point 5): the guard refuses, the check before writing does not write, and a taker backs off.

So the guard blocks the everyday clash as DEC-035 point 6 has it, and no summary, stale or edited, lets a seat write. A seat whose claim lapsed finds it so at its check, and parks its work before it would renew the claim (DEC-059 point 9).

### 5. The earliest claim that counts holds a Task

An agent takes a Task in five steps:

1. **It reads the summary** from the listing, and starts a Task whose summary names no owner, or one the pool offers (point 7).
2. **The clash guard reads the Task's latest comments** (point 4). Where another seat's claim counts, the agent does not claim. On a Task In Progress, it claims only where the Task's log holds a claim that no longer counts (DEC-059 point 7). Any ownership event among the comments read shows that a claim was made. Where they hold none, the guard reads further back, as far as the whole log. A log that holds no claim leaves the Task nobody's to take over, as with a Task that a clone holding no seat started (DEC-059 point 6), and the agent passes it by.
3. **It posts its claim,** a comment (DEC-059 point 9).
4. **It reads the Task's latest comments again,** and confirms that its claim is the earliest claim that counts. Comment ids settle which came first, whatever the clocks say.
5. **If its claim is the earliest, it writes the summary naming itself.** Otherwise it backs off with an abandon event, so that no later check reads its claim as one that counts.

Where a take finds, at step 2 or 4, that another seat's claim counts and the summary does not name it, it writes the summary that names it.

The earliest claim that counts holds a Task wherever a claim made under the setting counts on it (point 1), in place of the tie-break by the lower number (DEC-035 point 6). A taker's own claim is made under the setting, so the earliest claim decides its take. A take never displaces a claim that counts, even past the guard's override. A handoff passes a Task from one seat to another (DEC-035 point 4).

### 6. A seat's release clears its summaries, and its next take clears the rest

- **The release.** When a seat is released, by its clone or by force, the release clears the seat's summary from each issue that carries it, and names each one. Its claims stop counting at the release, judged when read, whether or not every clear lands (DEC-059 point 5).
- **The take.** A clone whose claim makes it a seat's holder first clears the seat's summaries left on any issue, and names each one it cleared. No claim made before the take counts (ADR-041 point 7), so such a summary is only one a release did not clear. The clone takes no work until every clear has landed, so no listing shows it owning what it never claimed. A later command retries a clear that failed. A new session in a clone that already holds the seat makes no such claim, and clears nothing.
- **How they find the summaries.** In the listing of open issues, which returns each issue's labels and description, filtered by pkit itself. Never through GitHub's search, whose results lag (DEC-058 point 2), as gh answers a listing filtered by label. A listing that reaches its limit is a clear cut short.

### 7. What the pool offers, and how a stale summary ends

The pool reads each Task's summary, and each seat's holder from the region of its state issue's description, which the same listing returns (DEC-058 point 4). It offers a worker, as it offers a free Task:

- **a Task whose summary names no owner,** in Backlog or In Progress. An abandon, or its seat's release (point 6), clears the summary of a Task In Progress, so such a Task returns to the pool at once.
- **a Task whose summary cannot hold:** it names a seat whose region shows it free, or held under an account that is not among the Task's assignees
- **a Task In Progress that has not changed for longer than the limit.** The listing gives the time GitHub last changed each issue, and every renewal is a comment, which changes it. So no renewal reached such a Task within the limit, and its claim has lapsed unless its build waits (DEC-059 point 9).

The take's guard and check decide each offer from the comments (point 4), and take a Task In Progress over only where its log holds a claim that no longer counts (point 5). A stale summary misleads only the listings:

- **Free, for a taken Task.** A taker's guard or check finds the claim, and writes the summary that names it (point 5).
- **Taken, for a free issue.** The pool passes it by until one of these ends it: the seat's release or next take (point 6); the region or the assignee showing that it cannot hold; a lapse; or the owner's own clone, whose listing shows the Task as its own, and whose guard finds no claim when it starts it. Any other lasts until its seat is released or taken again.
- **Edited by hand.** A summary a person edited is a hint the same way, in either direction.

## Rationale

**Why a summary for the listings.** A fold costs a call for each hundred of an issue's comments, and a listing pays it for every issue it shows. The summary comes with the listing, at no call of its own, whatever the history.

**Why a summary may steer the listings where ADR-041 refused the mirror.** ADR-041 refused the mirror for two reasons. A guard or a pool that trusted it would hold an issue for as long as it stayed stale, a container perhaps for good. And it has no author a command can check, so it could not make an issue free. No guard or check reads the summary, so a stale one refuses no write. The pool offers a Task whose summary the listing itself shows cannot hold. What is left, a stale "taken" the listing cannot see through, holds back only the pool, until its seat's release or next take. No summary frees an issue either, since the comments decide every take.

**Why the comments decide every write on one issue, and not only a take.** This is the record's one departure from the maintainer's frame. A summary is overwritten, has no author a check can trust, and can stay stale. Read at the check before writing, a summary that still names a seat whose claim lapsed, because its successor's summary write failed, lets that seat write on the Task and parks the rightful owner. Read at the guard, a stale "taken" refuses a take of a Task the pool offers once its claim lapsed, and a stale "free" lets another seat's command through. A write on one issue touches one issue. Where its log fits in one call, its read costs that call and the seats its claims name, as a fold of the whole log does. A longer log costs more ("Why the latest comments suffice"). The listings keep the saving, and the comments stay the record wherever a write is allowed or refused.

**Why the earliest claim that counts.** Under the lower number, a late claimant with a lower number would displace an owner already at work, and a stale "free" summary invites a late claimant. The earliest claim keeps the owner that came first. Comment ids order the claims with no clock, as they order a claim and a seat's take (ADR-041 point 7). DEC-035 rejected an earliest-claim tie-break because it needs reads of the history and ties on the same second. A take reads the latest comments anyway, and two comments never share an id.

**Why the latest comments suffice.** A claim counts only after its seat's current take, so a read that reaches past each held seat's take holds every claim that can count, and judges it as the whole log would. Most issues hold fewer comments than one call returns, and their read is the whole log, with the seats its claims name. A longer log needs every seat's take to bound the read. It costs the listing of open issues and a read of each seat's log, one or two calls each, besides the comments back past the takes. Reading such a log whole is never wrong, and costs less where the log is a few hundred comments long.

**Why every seat a marker finds bounds the read.** A clone reads the topology it last fetched, which may lack a seat added since. Where it reads that seat's claim, it leaves the claim unjudged and its guard refuses, as a fold of the whole log does. A read bounded by the seats of its own copy alone could stop short of that claim, and pass. The one read of issues finds every open state issue by its marker, whatever topology the clone read.

**Why the read of a long log reads every seat.** A comment that names no seat shows nothing of how far back the claims that count may lie. A Feature claimed at its filing may collect any number of comments after its claim, which neither lapses nor renews. So reading only the seats that the latest comments name would pass a write that the claim before them forbids.

**Why the loser posts an abandon.** A losing claim left open could count for a later check whose comments do not reach the winner's claim.

**Why a taker writes the summary of a claim it lost to.** It mends a stale "free", which would otherwise send every worker after the same Task. It names only a claim that its own guard or check judged to count against the seats' folded holders, so it never revives a released seat's claim.

**Why the seats' checks fold their logs.** A seat's confirmation before each write, and the seats' holders a check judges claims against, fold the state issue's log, one or two calls (ADR-071 point 8). A region one event old could keep a released holder at work, or count a released seat's claims. Only the pool and the listing of seats read the region, as a hint that the take's check confirms.

**Why a label where it can be created, and the description otherwise.** A label comes in every listing, and its write never touches the description, so it never races a person's edit. The description works in every repository, like DEC-043's default, so it is the fallback.

**Why the setup chooses, and each take proves the label.** The setup writes the topology in the change that adds seats, which a person reviews, so trying the labels there learns once what the project allows. It runs under the credential of whoever runs it, while agents write under their own, [project-management:DEC-076-app-credentials]'s among them. A clone whose credential cannot add a label would leave every summary unwritten. Every Task would then read free, and every worker would take and back off from each. So each take checks its own credential.

**Why a topology with no setting keeps ADR-041's reads, and a claim says it was made under the setting.** New code that took the earliest claim beside old code that takes the lower number would let two clones each keep one Task, as both would read their own claim as the one that holds. So the earliest claim waits for the setting, which enters the topology only once every clone runs code that knows it (DEC-061 point 9). Even then the clones do not switch together. Each reads the topology at the commit it last fetched (DEC-059 point 1), and a clone that fetched before the setting merged reads none. Were each clone to break a tie by its own copy, a clone that judged by the earliest claim and one that judged by the lower number could each keep one Task until the second fetched. The mark makes the choice a fact of the comments, which every clone reads alike.

**Why both the release and the take clear.** Claims stop counting at a seat's release with no write, since they are judged when read (DEC-059 point 5). A summary is not judged, so it must be cleared, and a clear can stop halfway. The next take finishes it before it works, since no summary it clears can name a claim that counts.

**Why a take on a Task In Progress needs a claim that no longer counts.** A summary that names no owner cannot tell a Task whose claim ended from one that no claim was ever made on, such as one a person started from a clone that holds no seat. The pool offers both, so that an abandoned Task, or a released seat's, returns at once. The take tells them apart from the log, as DEC-059 point 7 has a ready Task In Progress, and leaves the person's work alone.

**Why a lapse is read from the time an issue last changed.** A lapse needs the time of the owner's last renewal, which a summary cannot carry. Every renewal changes the issue, so an issue unchanged within the limit has no renewal within it. Any other edit changes the issue too, so the time can hide a lapse, never invent one, and the take's check decides.

### Alternatives considered

- **Keep folding the whole log for every read.** Rejected: its cost grows with each issue's history and each listing's length.
- **The summary at the guard and the check before writing, the comments only at a take,** as the frame had it. Rejected, as "Why the comments decide every write on one issue" says.
- **The latest comments at every read, the listings' included.** Rejected: a call for each issue a listing shows, the cost this record removes.
- **One call of the latest comments, never further back.** Rejected: on a long log, a claim that counts can lie before them, and a later claimant would displace it.
- **Keep the mirror, regenerated from a fold.** Rejected: every listing would fold to regenerate it.
- **A summary that carries the claim's last renewal.** Rejected: a label has no room for a time, and each renewal would rewrite the summary.
- **A seat's region for every check of a seat.** Rejected, as "Why the seats' checks fold their logs" says.
- **Keep the tie-break by the lower number.** Rejected, as "Why the earliest claim that counts" says.
- **The earliest claim in every project with a topology.** Rejected, as "Why a topology with no setting keeps ADR-041's reads" says.
- **Each clone breaks a tie by its own copy of the topology.** Rejected: a clone that last fetched before the setting merged would judge by the lower number while another judges by the earliest claim, and each could keep one Task.
- **A taker keeps its claim only where it is both the earliest that counts and the lowest-numbered.** Rejected: where the earliest claim is not the lowest-numbered, both claimants back off, and the Task waits for a take that races no one. Under the mark, every race leaves one owner.
- **The read of a long log bounded by the seats of the run's own topology.** Rejected, as "Why every seat a marker finds bounds the read" says.
- **A command on one issue reads only the seats its latest comments name.** Rejected, as "Why the read of a long log reads every seat" says.
- **The pool offers a Task In Progress whose summary names no owner only once it has not changed for longer than the limit.** Rejected: an abandoned Task, or a released seat's, would wait out the limit, and a Task that no claim was ever made on would still be offered after it.
- **A listing filtered by label on GitHub's side.** Rejected: gh answers it from GitHub's search, whose results lag.
- **Leave a dead agent's Tasks to its seat's release alone.** Rejected: in the tolerant mode no seat is freed for silence (DEC-059 point 5), and a lapse is how a dead session's Task returns to the pool.

## Implications

- **Edits to accepted records.** Each follows this record's acceptance, in its change, and each is drafted for the person who accepts it. Each holds where the topology records the summaries' place.
  - **DEC-035:** its partial-supersession line adds this record: the earliest claim that counts holds a Task wherever a claim made under the setting counts on it, judged from the Task's latest comments. Overturned there, for such a Task: point 6's tie-break by the lowest number, where the higher-numbered instance backs off, with the Rationale's "(lowest number wins)" and the Alternatives' rejection of an earliest-claim tie-break.
  - **DEC-043:** a partial-supersession line naming this record: the listings read the summary, a write on one issue reads its latest comments, and the earliest claim that counts holds a Task wherever a claim made under the setting counts on it. Overturned there: point 3's first bullet, on the lowest-wins back-off, for such a Task; point 4's mirror, whose region holds the summary's block or, under a seat's label, nothing; the Implications' "A listing reads the comment log of each issue it shows", with its "no command takes ownership from it" and "a fold never reads one cut short"; and the Rationale's read cost of comments for a listing.
  - **DEC-058:** a partial-supersession line naming this record: the earliest claim that counts holds a Task wherever a claim made under the setting counts on it. Overturned there, for such a Task: point 6's "A Task keeps DEC-035's tie-break by the lower number", and the Rationale's "breaks a tie by the lower number" for a Task's fold.
  - **DEC-059:** its partial-supersession line adds this record: the listings read the summary, a write on one issue reads its latest comments, and the earliest claim that counts holds a Task wherever a claim made under the setting counts on it. Overturned there: in point 6, the tie-break among what the number serves, and in "Stands in DEC-035", the clash guard's tie-break by the lower number, each for such a Task; and the Implications' "No command takes ownership from the description mirror, for any issue: each folds the issue's log", with the sentence on lapse after it and "The fold pages a long log, so it never reads one cut short". Refined in place: point 2, whose settings hold the summaries' place; point 5, where a release also clears its summaries and the seat's next take clears the rest, while its claims stop counting judged when read; point 7, where the pool offers a Task In Progress whose summary names no owner or cannot hold, by the seats' regions and its assignees, or that has not changed for longer than the limit, and the take decides from the comments, taking it over only where its log holds a claim that no longer counts; and point 9, where a seat's label is no marker.
  - **ADR-041:** a partial-supersession line naming this record: the listings and the seat's release take the owner from the summary; the clash guard, the check before writing, a release, a handoff and a take's check fold the issue's latest comments, reading further back only where a claim that counts may lie before them; such a command reads the seats the claims name where the comments read hold the whole log, and otherwise every seat, each the topology names and each whose state issue the one read of issues finds by its marker, a seat it cannot read sending the read to the whole log; and the earliest claim that counts holds a Task wherever a claim made under the setting, which its stamp marks, counts on it. Overturned there: the account of every consumer as a fold of the whole log, in the Summary, the Context, the Decision's plain terms, point 1 and the Implications; point 3's mirror regenerator, which writes the summary's block at a change of owner; point 4's mirror and its "No command of the capability takes ownership from it", with the Rationale's "Why no command takes ownership from the mirror" and, for a listing, the Alternatives' rejection of reading the mirror first; the tie-break by the lower number in points 2, 5 and 7, for such a Task; and in point 7, the pool's read of every seat, the read of only the seats a Task's claims name, in the seats' bullet and in the paragraph on a run, for a command whose comments read do not hold the whole log, and a log not read whole, which for the latest comments is a read that cannot reach a claim it must judge.
  - **ADR-071:** a partial-supersession line naming this record: the pool and the listing of seats read each seat's holder from its state issue's region, as a hint, while every check of a seat folds the log, and a command on one Task whose comments read do not hold the whole log reads every seat. Overturned there: point 5's "nothing reads it as the state" and point 7's "The description as the state", for those two; point 8's "the shared pool reads every seat"; and, for such a command, point 8's read of only the seats a Task's claims name, in "One snapshot" and in "The seats' holders". Refined in place: point 5, and the Summary's list of the seam's writes, which gain the seat's label that a take adds to the seat's state issue to prove that its credential can write a summary (point 3).
  - **Unchanged:** DEC-044, whose point 2 provides the stamp's new version below; DEC-009, whose third class of body content holds the block; DEC-036, since a seat's label is the capability's own; DEC-035 point 6's guard, which blocks the everyday clash from the comments; DEC-059 points 6 and 9's reads before a write, which fold the seat's state issue and read the issue's comments; and DEC-058 points 4 and 5 and ADR-071's other reads, their cost and point 8's release by force among them, since every check of a seat folds its log.
- **Left to the architecture record,** which ADR-041's revision decides under the architect's review:
  - how the latest comments are read in one call, and when a log longer than one call is read whole at once rather than bounded by every seat's take. The read must give each comment's id in the sequence a seat's take is numbered in, and each author with the kind that [pkit:ADR-094] point 3 compares. GitHub's GraphQL interface gives an issue's latest comments in one call. Its `fullDatabaseId` was measured equal to the REST id, while its `databaseId` is declared a 32-bit integer, which the ids have outgrown. It gives a bot's login with no suffix and the type `Bot`, which ADR-094 point 3 reads as a kind unknown.
  - which code reads a seat's region for the pool and the listing of seats, beside the state-issue seam
- **The follow-ups that #2214 found,** where the topology records the summaries' place:
  - **An end event by instance number, which can end a newer claim:** decided. An end event names the seat and the clone's key (point 4).
  - **The mirror, which shows a claim it cannot judge as unclaimed:** moot, since no mirror is rendered. It stands elsewhere, left to a follow-up Task under Feature #2136.
  - **A clone that takes its seat again, not told that its claims no longer count:** moot. The take clears the seat's summaries and names each issue (point 6).
  - **The cap of 10,000 comments, and paging that can skip a comment deleted mid-read:** kept for a read that goes further back, and for a seat's take and release, which read a state issue's whole log. Left to a follow-up Task under Feature #2136.
  - **The seats' holders read before the logs in next-task:** moot, since the pool reads no log, and a take's check reads the seats right after the Task's comments.
- **The build** writes the summary through the ownership seam's one write point, as the mirror is written (ADR-041 point 3), and reads it with the one read of issues. In a new version of the ownership stamp, as DEC-044 point 2 provides, the end events gain the seat, its number and the clone's key, and each claim and handoff made under the setting gains the mark that says so (point 1). Readers accept the earlier versions. The setting's schema and values, the mark's form, and the label's prefix and marker, are the build's. A project with seats in place gets its summaries when its setup runs again and records the setting, from one fold of each issue an instance owns, in a change that lands only once every clone runs code that knows the setting (DEC-061 point 9).
- **Doc impact:** the project-management README, where it says how a claim and its owner are read.
- **Acceptance:** this record overturns in part the accepted DEC-035, DEC-043, DEC-058, DEC-059, ADR-041 and ADR-071, and refines DEC-059 and ADR-071 in place, so accepting it needs the maintainer's sign-off, which covers the edits above and its one departure from the maintainer's frame. The record changes no code. Its build declares the surface change.
