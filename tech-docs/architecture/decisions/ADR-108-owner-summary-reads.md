---
id: ADR-108
title: The ownership seam judges an issue's latest comments as its whole log, and writes and reads every owner summary
status: accepted
date: 2026-11-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** this record is how project-kit builds [project-management:DEC-086](../../../.pkit/capabilities/project-management/decisions/DEC-086-owner-summary.md). In a project with a topology of seats, a command that allows or refuses a write on one issue reads the issue's latest comments, and reads further back only as far as the seats' current takes require. The ownership seam judges what was read as it judges the whole log, and leaves every claim unjudged where the read did not reach far enough. Where the topology records where owner summaries live, the ownership seam builds every summary write and reads every summary, the state-issue seam gives each seat's holder from its region, and the listings read both in the one call that lists the issues.

- **One call, then back to the seats' takes.** The shared reader of a comment log gains a second entry point, which reads an issue's latest hundred comments, and their count, in one call, and gives each comment as the read of the whole log gives it. A longer log reads every seat, and reads back past each held seat's current take. It takes the whole log instead where that costs less, or where the run cannot bound the read.
- **The fold judges how far the read reached.** It takes how far back the read went, returns every claim unjudged where that falls short, and alone names the winner of a tie.
- **End events name the claim they end,** in the ownership stamp's current version, and every fold ends claims by number, so clones on older code and newer agree.
- **One reader and one set of writers of a summary,** both in the ownership seam. A label's write removes before it adds. A block is read again once after its write. A failed write is retried by the clone's next command, from a list in the clone's runtime folder.
- **The release and the take** find the seat's summaries in the whole listing of open issues, filtered by pkit, never by GitHub's search.
- **The state-issue seam** writes the seat's label on its state issue, and gives each seat's holder from a hidden line of its region that names the take. The pool and the listing of seats read it as a hint, which the take's check confirms.
- **Each take proves its write** on the seat's state issue, by a write that changes it, before it clears and takes work.

This record overturns in part [ADR-041](ADR-041-instance-ownership-substrate-contract.md) and [ADR-071](ADR-071-state-issue-seam.md), as "What this overturns in ADR-041 and ADR-071, and what stands" lists. A project with no topology keeps both whole.

## Context

**What stands.**

- **The ownership seam** folds an issue's comment log to its owner (ADR-041). Its fold takes the seats' holders, the time of reading, the limit and the issue's state from its caller, and reads no other seam (point 7). Whenever it folds a log, it reads the whole log through the shared reader, which pages the comments through GitHub's REST interface from the oldest to the end (point 1). A command on one Task reads the seats its claims name, and the pool reads every seat (point 7). In `comment` mode, a derived mirror of the owner is regenerated into the issue's description, and no command takes ownership from it (point 4).
- **The state-issue seam** does every read and write of a state issue (ADR-071). It rewrites the region of the description whole after each event, and nothing reads the region as the state (point 5). The one read of issues gives the state issues' rows apart from the issues of work (point 6).
- **The ownership stamp** is built and parsed by the audit-log facility ([project-management:DEC-044](../../../.pkit/capabilities/project-management/decisions/DEC-044-audit-log-facility.md)). It is versioned, and its parser reads a stamp of a later version as no event.

**What DEC-086 decides.** In a project with a topology, whatever allows or refuses a write on one issue reads that issue's latest comments, judges them as a fold of the whole log would, and reads further back only where a claim that counts may lie before them (point 1). Where the topology records where summaries live, pkit writes a summary of each issue's owner at each change of owner, on a seat's label or in a block of the description, and the listings read it (points 2 to 4). A take keeps its claim only where it wins by the lower number (point 5). A seat's release clears its summaries, and its next take clears the rest (point 6). The pool offers a Task whose summary names no owner or cannot hold, and the comments decide each take (point 7). Its point 8 is the guarantee this record builds: the ownership seam writes and reads every summary and is the one code that judges a claim, its verdicts are the whole log's, and the state-issue seam stays the one code that writes to a state issue.

DEC-086 leaves to this record:

- how the shared reader reads the latest comments, and how a comment read so matches one read with the whole log
- how far back a read goes, where it judges that it reached far enough, and when it reads the whole log
- how the end events name the claim they end without a new version of the stamp
- where a summary is read and built, the order of a label's write, and the read of a block after its write
- how a failed summary write reaches the clone's next command
- how the release and the take find the summaries
- how the state-issue seam gives a seat's holder from its region, and writes the seat's label
- how each take proves its write

**Terms.**

- **The latest comments** of an issue are its comments read from the newest back.
- **A read short of the whole log** holds the latest comments but not the first. It **reached back to** the oldest comment it holds.
- **A seat's current take** is ADR-041 point 7's: the claim, on the seat's state issue, that made its holder the holder.
- **Every seat** is each seat the run's topology names.
- **A summary,** **the setting** that records where summaries live, and **the listings** (the pool, the signed listing and the listing of seats) are DEC-086's.
- **The region** of a state issue is ADR-071 point 5's.
- **The caller** is the code that decides when an ownership write fires and what its outcome means, the posture ADR-041 point 5 leaves to it. It passes the fold its inputs from the run's snapshot (ADR-071 point 1).
- **The clone's runtime folder** is [ADR-100](ADR-100-runs-in-seat-clone.md)'s: the git-ignored folder of the clone's working tree that holds its identity and key.

## Decision

**In a project with a topology, a command on one issue reads the issue's latest comments through a second entry point of the shared reader, and reads back as far as every held seat's current take. The ownership fold judges what was read as the whole log, and leaves every claim unjudged where the read did not reach far enough. Where the topology records where summaries live, the ownership seam builds every summary write and reads every summary, and the state-issue seam writes the seat's label and gives each seat's holder from its region. The listings read both in the one call that lists the issues, and each take proves its write before it works.**

### 1. A command on one issue reads its latest comments, and back past every held seat's take

Every command that allows or refuses a write on one issue reads the issue's comments this way: the clash guard, the check before writing, the release that a close or a move back from In Progress makes, a handoff, and a take's checks (DEC-086 point 1). It does so in every project with a topology, whether or not the topology records where summaries live. The caller runs the read, and passes the fold what it read and how far back it reached (point 3).

1. **One call.** The read takes the issue's latest hundred comments, and GitHub's count of them, in one call (point 2).
2. **A read that holds the whole log** is judged as ADR-041 point 7 has a command on one Task judge it, against the holders of the seats its claims name, read right after it.
3. **A longer log reads every seat.**
   - **The topology shown to be the latest.** The caller asks the code host, in one call, for the content id of the topology file at the default branch's head, and compares it with that of the copy the run read. The module that reads the topology does not, since it reads no other part of GitHub (ADR-072 point 1). Where the two differ, or the call fails, the read takes the whole log, since a seat missing from the copy whose state issue a person closed is found by no listing of open issues.
   - **Every seat.** The run reads each seat the topology names, by the state-issue number the topology records for it, a closed state issue among them. It asks the state-issue seam once for the open state issues of seats, which the seam finds by their marker through the one read of issues (ADR-071 point 2).
   - **Back to the whole log.** A seat it cannot read, a listing of open issues that reaches its limit, and a seat's state issue found by its marker that the topology does not name each send the read to the whole log. The fold leaves a claim that names such a seat unjudged wherever it lies (ADR-041 point 7), so only the whole log gives the fold every such claim.
   - **Back past every take.** Where the oldest comment read is not older than every held seat's current take, the read goes further back, a page at a time, until it is, or until it holds the whole log. GitHub numbers every issue's comments from one sequence, so a take on a state issue and a comment on the issue compare by id.
4. **A Task In Progress at a take's guard.** Where the read holds no claim, the guard reads further back until it finds a claim or a handoff to a seat, as far as the whole log (DEC-086 point 5). One that lies behind every held seat's take is a claim that no longer counts.
5. **One instant.** The seats are read after the issue's first call, and the further pages extend that call's read backward. So one run judges every claim against one state of the seats, as ADR-041 point 7 has it. The run keeps the comparison of the topology, the listing and the seats it read for its later reads of other issues, as it keeps its other reads (ADR-071 point 8).

- **When the whole log costs less.** Where GitHub's count shows that the whole log takes no more pages than the least that bounding the read would add, the read takes the whole log at once: one call for the comparison of the topology, one for the listing of open issues, and two for each seat, each counted only where the run has not made it yet. Reading the whole log is never wrong (DEC-086, "Why the latest comments suffice"), so the rule only chooses the cheaper read.

### 2. The shared reader reads the latest comments, and gives each comment as the read of the whole log gives it

- **A second entry point.** Beside the read of the whole log (ADR-041 point 1, ADR-071 point 3), the shared reader of a comment log reads an issue's latest comments through GitHub's GraphQL interface, which gives the latest hundred comments, and their count, in one call. Asked to, it reads further back, a hundred comments a call, a page at a time or until the oldest comment it holds is older than an id its caller gives, and never past the first.
- **Three outcomes:** the whole log; the comments back to the oldest it read, with that comment's id; or incomplete, with its cause, as the read of the whole log reports one. It shows that it holds the whole log by GitHub's count of the issue's comments, or by GitHub's answer that no page lies before its oldest.
- **One comment, whichever path read it.** It gives each comment as the read of the whole log does: its id in the sequence a seat's take is numbered in, its author with the author's kind, the time GitHub records for its creation, and its body, in the order of their ids.
  - **The id** is the GraphQL interface's `fullDatabaseId`, which equals the id the REST interface gives, never its `databaseId`, which the interface declares a 32-bit integer the ids have outgrown.
  - **A bot's account** comes from the GraphQL interface by its login with no suffix and the type `Bot`, which [ADR-094](ADR-094-acting-account-reading.md) point 3 reads as of a kind unknown. The read gives it in the form the REST interface gives an app's account, with the suffix.
  - **A comment it cannot give so,** such as one with no id, makes the read incomplete, as it makes the read of the whole log.
- **One test, both paths.** A test gives one log to both entry points, and finds the same comments.
- **What binds both.** The reader's cap on the pages it reads, and paging that can pass over a comment deleted while it reads, bind both entry points as they stand (DEC-086 Implications).

### 3. The fold judges a read short of the whole log as the whole log, and alone names the winner

- **What it takes.** Beside ADR-041 point 7's inputs, the fold takes how far the read reached: the whole log, or back to the id of its oldest comment. Where the read is short of the whole log, the caller passes every seat among the holders, and says so.
- **Far enough, judged in the fold.** A read short of the whole log reached far enough where the holders hold every seat, none of them unread, each held seat's current take is known, and the oldest comment read is older than every held seat's current take. Otherwise the fold returns every claim it holds unjudged, with that reason, and no consumer treats an unjudged claim as free (ADR-041 point 5). The fold stays a function of what it is given, so the rule is tested with no GitHub. The caller's procedure (point 1) decides how far to read, and the fold checks that it read far enough.
- **Judged as the whole log.** The fold reads the comments it is given as it reads the whole log. It takes them in the order of their ids. A handoff to a seat counts as that seat's claim, made when the handoff was posted. An end event ends the claims of its number made before it (point 4). The lower number breaks a tie among the claims that count or cannot be judged ([project-management:DEC-035](../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md) point 6). Each claim is judged against the holders the caller read from each seat's state issue, never against a summary or a seat's region.
- **The winner is the seam's.** The fold returns the winner of the tie, and every consumer takes it from there, the take's second read and the check before writing among them. No consumer computes it itself: the pool's test of whether another seat holds a Task asks the seam.

### 4. The end events name the claim they end, in the stamp's current version

- **Their fields.** A release and an abandon name the seat, its number and the clone's key of the claim each ends. Each reads them from the event that made that instance the owner in its poster's fold, the claim or the handoff to it. A release that one clone posts for another's claim names that claim's. One that ends a claim naming no seat names none.
- **No new version.** The fields go into the ownership stamp's current version, whose table of fields lists them for every ownership event, so the stamp's shape does not change, which DEC-044 point 2 allows only by a version bump. The stamp's parser reads a stamp of a later version as no event, for both seams' events, and the ownership seam's reader of events reads only the fields it knows. So a clone on older code reads the new end events whole, and a new version, which would hide every newer event from it, is not taken (DEC-086, "Why end events name the seat and key, and end claims by number").
- **Ended by number.** At each end event, the fold ends the claims of its number made before it, whatever seat and key the event names, as the fold of the whole log does, so clones on older code and newer agree. Ending only the claim an end event names waits for a later record, with an order of work that waits until no code that ends claims by number runs (DEC-086 Implications).

### 5. The ownership seam builds every summary write, and reads every summary through one function

- **The setting comes from the caller.** Where summaries live, on a seat's label, in a block of the description or nowhere, is a setting among the topology's shared settings. The one parse of the topology reads it, and the run's snapshot carries it. The ownership seam reads no configuration (ADR-041's Boundaries), so its caller passes the setting. Code that does not know the setting meets it as a key or a value the parse marks, and takes no work ([ADR-072](ADR-072-pool-lookup.md) point 5, [project-management:DEC-061](../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md) point 9).
- **One reader.** One pure function of the ownership seam reads an issue's labels and description, as a listing or a read of one issue gives them, under the setting, and answers in one of four ways:
  - **a seat named;**
  - **none;**
  - **doubled,** with the seats it names, where the issue carries two seats' labels, or two blocks;
  - **unreadable,** where a seat's label or a block names no seat of the run's topology, or a block cannot be parsed.

  A label is a seat's only where its name starts with the prefix the capability reserves and its description carries the seat's marker. Every reader of a summary calls the function: the pool, the listing of seats, the signed listing once it is built, the release's and the take's clears, and a command on one issue that compares a summary with its fold. So does the setup, to ask whether a label of a seat's name carries the marker.
- **The writes.** Each summary write is built only by a constructor of the ownership seam, beside the constructor of the ownership label's arguments (ADR-041 point 3). The constructors are the label's write on an issue, the label's creation at setup with its marker, and the block. ADR-041's guard against building an ownership write inline extends to each of them. The label's prefix and marker, and the block's form, are the build's (DEC-086 Implications), the block's form kept in instance-ownership's schema home as the mirror's is ([project-management:DEC-043](../../../.pkit/capabilities/project-management/decisions/DEC-043-ownership-substrate-selection.md) Implications).
- **What a write names.** Each write at a change of owner names the seat that the issue's comments make its owner, as the command's fold gives it, its own event counted: the winner, or no owner. A command whose fold leaves a claim unjudged writes no summary there, and lists the issue for its clone's next command (point 6). So a loser's abandon leaves the winner's summary standing. A take or a check that finds another seat's claim holding the Task, where the summary does not name it, writes the summary that names it (DEC-086 point 5).
- **The label's write.** It removes the label of each other seat that the issue carries, as the command's read of the issue or the listing's row shows, and then adds its own, in two writes. A write cut short so leaves the issue reading free, which the pool offers and a take's guard decides from the comments, and never names a seat that does not own it.
- **The block's write.** The block sits in the region that held the mirror, which it replaces (DEC-086 point 4). A write changes only the block, writes nothing where the block is unchanged, and leaves one block where it found two. Right after it writes, the code that ran the write reads the description again in one call, writes the block once more where a concurrent edit lost it, and writes it no third time. That carries out DEC-086 point 4's guarantee: a write lost before pkit reads the description again is written once more, and one lost after it leaves a stale summary.
- **The mirror.** Where the topology records where summaries live, the seam renders no mirror: under a seat's label the region holds nothing, and under the description it holds the block. Where the topology records none, ADR-041's mirror stands.
- **The setup.** The command that creates the seats' state issues tries to create each seat's label through the creation's constructor, and records the setting (DEC-086 point 4). Where a label of a seat's name exists, it asks the reader whether the label carries the marker, and stops and names a label that does not. The run that records the setting writes or clears the summary of every open issue of work from one fold of its whole log (DEC-086 Implications).

### 6. A summary write that fails is reported, and the clone's next command retries it

- **One rule for every failure.** A summary write that fails, a clear among them, says so and names the issue, and never fails the command that made it.
- **The clone keeps the list.** The command adds the issue to a list in the clone's runtime folder, beside its identity, never committed, as the clone's register of runs lies there (ADR-100 point 5). A take's clear goes in marked as one.
- **The next command retries.** Each command of the capability that writes, in the same clone, retries each entry before its own writes. It reads the issue as a command on one issue does (point 1), and writes what the issue's comments say at the retry, never what failed. Where its fold leaves a claim unjudged, it writes nothing, reports it and keeps the entry, save for a take's clear, which clears the seat's summary all the same, since no claim the seat made before its take counts (DEC-086 point 6). An entry leaves once its write lands, or once the issue is closed or gone. An entry whose write GitHub refuses for want of rights is reported with the setting and leaves the list, since no retry mends it, save a take's clear, which stays.
- **A take's clears hold back work.** While a take's clear stays on the list, the commands that take work, the choice of the next Task and the claim that starts one, refuse before they take anything, and name each clear (DEC-086 point 6).
- **What the folder steers.** The list lies where a sandboxed command writes, so [ADR-095](ADR-095-hook-out-of-reach.md) point 1 binds what a command outside the sandbox does with it. The list decides only whether a command writes the summary of an issue it names, and that summary comes from the issue's comments on GitHub, a write the agent's own commands make on its call. The list and its lock are written, read and made as ADR-100 point 5 has the register and its lock: as regular files inside the folder, following no link, the list replaced whole by a rename, the lock made by an exclusive create. A list that cannot be read so is reported, naming the file and echoing nothing of it, and the commands that take work refuse while it lies there, since it may hold a take's clear.
- **A doubled summary.** Two seats' labels, or two blocks, read as a summary that cannot hold. The pool offers the Task, its guard decides from the comments, and the next write leaves one summary (point 5).

### 7. A seat's release and its take find the seat's summaries in the whole listing of open issues

- **In the one listing.** The release and the take list the open issues through the one read of issues, which gives each issue's labels and description, and pick each issue whose summary names the seat, alone or doubled, by point 5's reader. pkit does the filtering. A listing that `gh` filters by label goes through GitHub's search, whose results lag ([project-management:DEC-058](../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md) point 2), and could miss a summary just written.
- **Past the listing's limit.** Where a listing comes back at its limit of open issues, they list again with a higher one, until a listing comes back short of it. So no clear stops at the limit, and no seat's take stalls there, however many issues are open.
- **The release** clears the seat's summary from each such issue, and names each one. Its claims stop counting at the release, whether or not every clear lands ([project-management:DEC-059](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md) point 5).
- **The take** clears each summary of the seat, after its proof (point 9) and before it takes work, and names each one. The clone takes no work until every clear has landed (point 6). A new session in a clone that already holds the seat makes no take, and clears nothing.

### 8. The state-issue seam writes the seat's label, and gives each seat's holder from its region

- **One writer of a state issue.** The state-issue seam stays the one code that writes to a state issue (ADR-071 point 1). Where the topology records that summaries live on a seat's label, its writes include that label, which its caller passes, built by the ownership seam's constructor (point 5). The caller passes what one seam returns to the other, as ADR-071 point 1 has it. The seam reads no state issue's labels (ADR-071 point 7).
- **A machine line in the region.** The region of a seat's state issue gains a hidden line, which the seam builds and writes in the same rewrite as the region's text. It names the holder's account in the one spelling (ADR-094 point 3), the clone's key and the id of its current take, or says the seat is free. The text is for a person and the line is for the code, as DEC-044 point 2 splits a stamp from what a person reads.
- **One reader of the region.** A pure function of the state-issue seam, beside the reader of the marker, reads the line from a state issue's description, and answers held, with the account, the key and the take; free; or unknown, where the region holds no line it can read. It reads no GitHub.
- **From the listing's state rows.** The one read of issues gives the open state issues' rows apart from the issues of work (ADR-071 point 6). The caller hands those rows to the state-issue seam unread, with each seat's state-issue number from the topology. The seam gives each seat's holder as its region shows it, or unknown where the seat's row is missing, as for a state issue a person closed. So only the state-issue seam reads a state issue.
- **A hint, never a check.** Only the pool and the listing of seats take a holder from a region. Every check of a seat folds the state issue's log: the confirmation before each write, and the holders a check judges claims against (DEC-058 point 4, DEC-086, "Why the seats' checks fold their logs").

### 9. Each take proves its summary write before it clears and takes work

- **When.** At each take, once the take's second read finds that the clone holds the seat (ADR-071 point 5), and before its clears (point 7). A new session in a clone that already holds the seat makes no take, and proves nothing.
- **Under a seat's label.** The state-issue seam removes the seat's label from the seat's state issue, and then adds it, in two writes. So the add changes the issue's labels whether or not the label was there, and a client that skips a write that changes nothing skips neither. A removal that GitHub answers with the label not on the issue counts as done. The proof is the add that lands.
- **Under the description.** The proof is the take's rewrite of the seat's region, which changes at each take, since the region's machine line names the take (point 8). Under this setting, a rewrite that fails fails the proof, where elsewhere a failed rewrite is only reported (ADR-071 point 9).
- **The rights each needs.** On GitHub, applying and removing an issue's labels needs a person's account to hold the triage role or more. Editing a description another account wrote needs a role above triage, as creating a label does. A credential that is no person's holds the permissions on issues its installation or token grants. The proof tests the credential rather than reading its rights. Where the clone's own account opened the state issue, the description's proof shows only an author's right, and a write it then cannot make on an issue another account opened is reported with the setting, as point 6 has a write GitHub refuses for want of rights.
- **A proof that fails.** The take refuses, names the setting and the write that failed, and releases the seat where it claimed it (DEC-086 point 4).

### 10. The listings read summaries and regions in the one call that lists the issues

- **One call.** Where the topology records where summaries live, the pool, the signed listing and the listing of seats read, in the call that lists the issues, each issue's labels, description and assignees and the time GitHub last changed it, through the one read of issues. None reads an issue's comment log. Each takes an issue's owner from point 5's reader, and each seat's holder from point 8's.
- **What the pool offers** is DEC-086 point 7's:
  - a Task in Backlog or In Progress whose summary names no owner;
  - a Task whose summary cannot hold: it reads doubled or unreadable, or it names a seat whose region shows it free, does not say who holds it, or shows it held under an account that is not among the Task's assignees, as the backbone's one function that compares accounts answers, its *cannot tell* read as not among them (ADR-094 point 3);
  - a Task In Progress that GitHub last changed longer than the limit before the time of reading, which is GitHub's (ADR-041 point 7).
- **The take decides.** The take's guard and check decide each offer from the Task's latest comments (point 1), and take a Task In Progress over only where its log holds a claim that no longer counts (DEC-086 point 5).
- **Where the topology records none,** the listings fold each issue's log, as ADR-041 has them do.

### What this overturns in ADR-041 and ADR-071, and what stands

Overturned, each a passage whose words this record makes untrue for the case it names. The line each record gains points here (Implications). A project with no topology keeps both records whole.

**In ADR-041, in a project with a topology, for a command on one issue,** whose read may be short of the whole log (point 1):

- point 1's "Whenever the seam folds a log, it reads the whole log, paged to its end.", with its restatements: the Context's first participant's "Reads the issue's whole comment log, paged to its end, whenever it folds one, so a fold never reads a log cut short", the Context's "Every command that folds a log reads it whole through the shared reader." and its "the shared reader meets that case before any fold: it reads a log whole or fails, so no command folds a log cut short", and the Implications' "Reads the issue's whole comment log, paged to its end, whenever it folds one" and "every fold reads its log whole through the shared reader";
- point 7's "A command on one Task reads the seats its claims name, which the seam gives from the Task's log", in its bullet on the seats' holders, and its "A command on one Task reads the seats that Task's claims name right after it reads the Task's log.", in its paragraph on a run, each for a read short of the whole log, which reads every seat (point 1);
- point 7's first case of a claim the fold leaves unjudged, "the seam could not read the log whole", which for a read short of the whole log is a read that cannot show that it reached far enough (point 3).

**In ADR-041, where the topology records where owner summaries live:**

- point 3's bullet "**The description-mirror region** is constructed in one regenerator that writes the region by **full overwrite** from the folded log", with the Context's fourth and sixth participants, the mirror's renderer and its regenerator, and the Context's "In `comment` mode, a claim, a back-off and a release regenerate the mirror from the fold, by full overwrite.": the summary's writes at each change of owner take the regenerator's place, and no mirror is rendered (point 5);
- point 4's mirror, "a **derived view the read seam regenerates by full overwrite** from the folded log", whose region holds the summary's block, or under a seat's label nothing (point 5);
- for the listings, which take an issue's owner from its summary (point 10): the Summary's "no command of the capability takes ownership from it (point 4)"; the Decision's plain terms' "every command takes ownership from its fold"; point 1's "No consumer takes ownership from the mirror (point 4)."; point 4's "**No command of the capability takes ownership from it:** every command, a listing among them, takes ownership from the fold of the issue's whole log (point 1), in every project. So a listing costs a read of the log of each issue it shows, not one call (DEC-043 Implications)."; the Boundaries' "and that no command takes ownership from it (point 4)"; the Rationale's "Why no command takes ownership from the mirror", in its "A stale mirror on the issue's page hides the issue from no command, since each folds" and its "Folding costs a listing a read of the log of each issue it shows, not one call."; the Alternatives' rejection of "**A command reads the mirror first, and folds only where the mirror settles nothing,**", for a listing; and the Implications' restatement, in the bullet on the relationship to records, that "no command takes ownership from the mirror, so a listing costs a read of the log of each issue it shows, not one call";
- for the signed listing and the pool, which read the summary rather than the fold: the Summary's "the clash guard (DEC-035 point 6), the signed listing (DEC-035 point 7), and the description-mirror renderer all route through the fold, and in a project with a topology the pool a worker takes from, the check before writing and the seat's release do too"; point 1's "The clash guard (DEC-035 point 6), the signed listing (DEC-035 point 7), and the description-mirror renderer all resolve through it" and its "In a project with a topology, the pool a worker takes from (DEC-059's shared pool, or the seat's pools where the topology declares pools of workers, DEC-061), the check before writing and the seat's release resolve through it too (point 7)."; the Context's third participant, the signed listing, which "**Resolves through the fold.**", and its seventh, for the pool; and the Implications' first bullet, where the signed listing and the pool resolve through the fold;
- point 7's "and the pool reads every seat": the pool reads each seat's holder from its region (point 10).

**In ADR-071, where the topology records where owner summaries live:**

- the Summary's "Its reads" bullet, "Each read takes the whole comment log, judges each author's right to write, and folds the counted comments to the current state.", for the read of a seat's region (point 8);
- point 5's "The region is a view, and nothing reads it as the state (DEC-058 point 4).", and point 7's "**The description as the state.** The seam reads the description for its marker and to rewrite the region, and never takes the state from it.", for the pool and the listing of seats, which read each seat's holder from its region as a hint the take's check confirms (points 8 and 10);
- point 8's "and the shared pool reads every seat (ADR-041 point 7)", in its bullet on the seats' holders: the pool reads each seat's region (point 10);
- the Summary's "Its writes" bullet, "a new state issue, one comment for each change, the description's region rewritten whole, and a reopen or a close.", whose list gains the seat's label where labels are recorded (points 8 and 9).

**In ADR-071, in a project with a topology, for a command on one issue whose read is short of the whole log,** which reads every seat (point 1):

- point 8's "A command on one Task reads the seats that Task's claims name right after it reads the Task's log (ADR-041 point 7).", in "One snapshot", and its "A command on one Task reads the seats its claims name", in "The seats' holders".

**What stands.** The rest of both records. In ADR-041, the one seam and its authenticity filter, comment-log-wins, the event writer, the fold's inputs from its caller and point 7's rules on when a claim counts, failure-posture neutrality and realm-blindness stand. So does every passage above for a case it does not name: a read that holds the whole log, a project whose topology records no setting, a project with no topology. A command on one issue takes ownership from the fold of the comments it read, and the take's guard and check resolve through the fold. In ADR-071, the seam and the split between the two seams stand, with the whole log for a state issue, the marker and its one reader, the fold, the writes and their builder, and the cost of a read and its reuse. Point 6's "only the state-issue seam asks for state issues" stands too, since the caller hands the listing's state rows to the seam unread (point 8).

## Rationale

**Why the fold judges how far the read reached.** DEC-086 point 8 makes the ownership seam the one code that judges a claim, and makes its verdicts the whole log's. A caller that judged whether its read reached far enough would hold half of that rule, and a second caller could hold it differently. The caller decides how far to read, and the fold checks that it read far enough, from what it is given. A caller that reads too little then costs a retry, never a wrong verdict.

**Why the read takes the whole log where a seat's state issue is not in the topology.** The fold leaves a claim that names a seat missing from the run's topology unjudged, wherever it lies in the log. A read bounded by that seat's take could leave out such a claim made before the take, which the whole log leaves unjudged and the guard refuses on, so its verdict would differ from the whole log's. Such state issues are rare: a seat reverted out of the topology, a setup whose change has not landed, or a stray, which the listing of seats names. Only a long log pays for them.

**Why one call compares the copy of the topology.** A clone reads the topology it last fetched (DEC-059 point 1). A seat added since, whose state issue a person closed, appears in no listing of open issues, so a read bounded by the copy's seats could stop short of its claims. The code host's content id of the file at the default branch's head shows in one call whether the copy is the latest, with no fetch. The caller makes that call, since the module that reads the topology reads no part of GitHub but the seats' state issues, through the state-issue seam (ADR-072 point 1).

**Why the whole log where it costs less.** Reading the whole log is never wrong, and bounding a read costs the comparison, a listing and a read of each seat before the first further page. Most logs fit in a few pages. A rule from GitHub's count keeps each command on the cheaper read.

**Why the GraphQL interface for the latest comments.** The REST interface lists an issue's comments from the oldest. Reaching the latest takes the count first and then the last page, which may hold a single comment, so two calls or three. The GraphQL interface gives the latest hundred and the count in one.

**Why one form of a comment on both paths.** The fold compares a claim's id with a take's, across issues, and judges a claim's author by its kind (ADR-094 point 3). An id read from a field narrower than the ids, or an author spelled one way on one path and another way on the other, would count a claim on one path that the other leaves unjudged. Then two clones, or one clone on two reads, could disagree on a Task's owner.

**Why one reader of a summary.** The pool, the listings, the clears and the mend must agree on what a summary says, and the setup must agree on which label is a seat's. Two parsers could disagree, and a summary would then steer the pool one way and the clears another. A pure function is tested with no GitHub.

**Why the label's write removes before it adds.** A write cut short then leaves the issue reading free. The pool offers it, and the take's guard finds the claim and writes the summary that names it. An add made first, cut short, would leave two seats' labels, which the pool offers too, but which names a seat that does not own the issue until the next write.

**Why the block is read again once.** DEC-086 point 4 promises that a write a concurrent edit loses before pkit reads the description again is written once more. One read, right after the write, keeps that promise for one call. An edit after it costs a listing, as any stale summary does (DEC-086 point 7).

**Why the clone keeps a list, and the next command retries.** Only the command whose write failed knows that it failed. A listing cannot tell a stale summary from a true one without folding each issue's log, the cost the summary exists to remove. A list in the clone carries that knowledge to the next command. A retry writes what the comments say then, so it never restores a write that something has since overtaken.

**Why the list steers only whether a command writes.** A sandboxed command can write the clone's runtime folder (ADR-095 point 1, ADR-100 point 5). A list forged there can make a command write the summary of an issue it names, but the summary is what that issue's comments say, a write the agent's own commands make on its call. So a forged list gains a sandboxed command nothing. It chooses no file the command writes and no code it runs.

**Why a machine line in the region.** The region's text is written for a person, and its wording may change. A reader of prose would break when it does, as DEC-044's stamp exists to avoid. A hidden line that names the take also makes the region change at each take, which the description's proof needs.

**Why the caller hands the state rows to the seam unread.** ADR-071 point 6 keeps one reader of a state issue. The one listing already returns the state issues' rows apart, at no call of their own. Handing them to the seam keeps the reader one and the call one.

**Why the proof removes and then adds.** A client may skip an add of a label already present, and a write that changes nothing proves nothing (DEC-086, "Why the setup chooses, and each take proves the write"). Reading the state issue's labels first would make the seam read what ADR-071 point 7 has it never read. A removal first makes the add a change either way.

**Why the take's clears page past the limit.** A clear cut short at the listing's limit would leave the seat's summary on the issues past it, and the take holds back its clone's work until every clear lands. So wherever the open issues outnumber the limit, the seat would stall for good (DEC-086, "Why both the release and the take clear").

### Alternatives considered

- **The latest comments through the REST interface, from its last page.** Rejected: it needs the count first, as "Why the GraphQL interface for the latest comments" says.
- **The GraphQL interface's `databaseId`.** Rejected: the interface declares it a 32-bit integer, which the ids have outgrown.
- **A read bounded by the takes of seats found only by their marker.** Rejected, as "Why the read takes the whole log where a seat's state issue is not in the topology" says.
- **The caller judges whether its read reached far enough.** Rejected, as "Why the fold judges how far the read reached" says.
- **Bound every long log, and never choose the whole log by its cost.** Rejected: most logs cost less read whole, and the result is the same.
- **The pool computes the winner of a tie itself.** Rejected: DEC-086 point 8 has every consumer take the winner from the ownership seam.
- **A new version of the stamp for the end events' fields.** Rejected by DEC-086, as point 4 says.
- **Read the state issue's labels, and add the seat's label only where it is absent.** Rejected, as "Why the proof removes and then adds" says.
- **One `gh` call that removes and adds the seat's label.** Rejected: the order of the two writes, and whether either is skipped, would be the client's rather than the seam's.
- **The region's holder read from its text.** Rejected, as "Why a machine line in the region" says.
- **The caller reads the state rows itself.** Rejected, as "Why the caller hands the state rows to the seam unread" says.
- **The failing command retries its own write, and nothing more.** Rejected: a write that fails for a cause outside the command, such as the network, often fails again at once, and DEC-086 point 3 has the clone's next command retry it.
- **The list of failed writes kept as events on the seat's state issue.** Rejected: the seat's record would carry events that are no change of its state, and every check of a seat would fold them.
- **What to retry worked out from the listings.** Rejected, as "Why the clone keeps a list, and the next command retries" says.
- **The clears through a listing `gh` filters by label.** Rejected: it goes through GitHub's search, whose results lag (DEC-058 point 2).

## Implications

- **Edits to accepted records,** made in this change, which the maintainer's acceptance of DEC-086 covers ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5):
  - **Overturned in part.** ADR-041 and ADR-071 each gain a line at the top of the body, before the Summary, and their words stay as they stood under it. ADR-041 gains:

    > **Partially superseded by [ADR-108](ADR-108-owner-summary-reads.md).** In a project with a topology of seats, a command on one issue reads the issue's latest comments rather than folding its whole log. Wherever that read is short of the whole log, it reads every seat rather than only those the issue's claims name, and it leaves a claim unjudged where the read cannot show that it reached far enough, as point 7 leaves one where "the seam could not read the log whole". Where the topology records where owner summaries live, the summary's writes at each change of owner take the place of the mirror's regenerator, the listings take an issue's owner from its summary, though this record has no command take ownership from the mirror, and the pool reads each seat's holder from its region rather than reading every seat. Overturned, each for the case it names: passages of the Summary, the Context, the Decision's plain terms, points 1, 3, 4 and 7, the Boundaries, the Rationale, the Alternatives and the Implications, each quoted in ADR-108's "What this overturns in ADR-041 and ADR-071, and what stands". A project with no topology keeps this record whole, and the rest stands.

    ADR-071 gains:

    > **Partially superseded by [ADR-108](ADR-108-owner-summary-reads.md).** Where the topology records where owner summaries live, the pool and the listing of seats read each seat's holder from its region, as a hint the take's check confirms, the pool rather than reading every seat, though point 5 has nothing read the region as the state. The state-issue seam's writes include the seat's label where labels are recorded. In a project with a topology, a command on one issue reads every seat wherever its read of the issue is short of the whole log, rather than only the seats the issue's claims name. Overturned, each for the case it names: passages of the Summary and of points 5, 7 and 8, each quoted in ADR-108's "What this overturns in ADR-041 and ADR-071, and what stands". The rest stands.

  - **Refined in place:** none.
  - **An edit that changes no decision:** none.
- **The build of DEC-086** realizes this record: the shared reader's second entry point (point 2); the procedure of point 1 in the caller, the comparison of the topology among it; the fold's input of how far the read reached, its check and its winner (point 3); the end events' fields (point 4); the summary's reader, its constructors and the guard's reach over them, the label's and the block's writes, and the setup's labels (point 5); the list of failed writes and its retries (point 6); the clears (point 7); the region's machine line and its reader, and the seat's label on the state issue (point 8); the proof (point 9); and the listings (point 10). It decides the setting's schema and values, the label's prefix and marker, and the block's form, and its changeset declares the surface change (DEC-086 Implications). Until it lands, every fold reads the whole log, and no summary is written.
- **Tests,** each faking GitHub where it reads it: one log given to both entry points of the shared reader, which give the same comments; the fold given a read short of the whole log, for each reason it leaves every claim unjudged, and for a read that reached far enough, whose verdicts match the whole log's; the summary's reader, for each of its four answers; the label's write, which removes before it adds; the block's write, read again once; the region's reader; and the proof, under each setting.
- **No migration.** A project whose topology records no setting writes no summary, and the end events' fields are new fields of the stamp's current version, which older readers skip. A project with seats in place gets its summaries when its setup runs again and records the setting, in a change that lands once every clone that may take a seat runs code that knows it (DEC-086 Implications, DEC-061 point 9).
- **Doc impact.** The project-management README says how a claim and its owner are read (DEC-086 Implications). It also tells a person that a stray seat's state issue, which the listing of seats names, has each long log read whole until the person closes it (point 1).
- **Acceptance.** The maintainer's sign-off on DEC-086 covers this record, as DEC-086's Implications say, and as DEC-061's covered ADR-072. It builds on DEC-086 and on the records DEC-086 rests on, DEC-035, DEC-043, DEC-044, DEC-058, DEC-059 and DEC-061, all accepted, and on ADR-041, ADR-071, ADR-094, ADR-095 and ADR-100.
- **No behaviour changes** until the build lands. This record changes no code.
