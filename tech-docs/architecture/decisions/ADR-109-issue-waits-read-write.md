---
id: ADR-109
title: One seam reads an issue's waits and says whether its answer is whole, and one writer writes each form
status: accepted
date: 2026-11-29
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** this record is how project-kit builds [project-management:DEC-085](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md). An issue's waits are kept as the tracker's blocked-by links or as typed `Blocked by: #N` lines, and many commands need them: the pool, the gates that start and merge a Task, the checks at filing, a view of the work. One *waits seam* in the capability's library reads them for all of these and writes them for every command, so no command reads a link or a body for waits, or writes either, itself.

- **One reader.** It makes its own reads, and says apart, for the issue's own waits and for those of its ancestors, whether its answer is whole. A read of links that fails is attributed by asking the tracker whether its issues have blocked-by links at all, never read off the failure. Where that settles nothing, a project that selects typed lines may have declared in its substrate map that its tracker has none.
- **Its cost.** Where many issues are read, their links come in the one listing of issues, a hundred issues a call. A gate reads one Task: about two requests for each issue from the Task up to its top ancestor.
- **One issue apart from every issue.** A gate reads only the Task, its ancestors and what their waits name. Loops, and every other wait the writer would refuse, are found by checks that read every issue. Those run in the writer and in commands that read every issue, never in a gate.
- **Parents.** The walk up a Task's ancestors, and the writer's ancestor and loop checks, ask the containment seam of [ADR-035](ADR-035-containment-resolution-contract.md). A check that cannot finish refuses the wait, and says which read failed.
- **No severity.** The reader returns waits, whether its answer is whole, and findings. Each caller decides what holds or refuses, and how hard, as [ADR-043](ADR-043-seam-disposition-vs-consumer-severity.md) has every consumer of a seam do.
- **The section.** The capability's one section reader parses the typed line and the declaration that a Task waits for nothing, and gives the issues a section names. The pool's own reading of the section retires into it. ADR-035's guard on reading `<Label>: #<N>` lines excepts it.
- **One writer for each form.** One writer makes and removes links, another writes the section's lines, and guard tests fail any other script that writes either.
- **The order of writes.** In the native form, the body is written before the link, so a write cut short leaves the Task held, never offered.
- **The key.** One reader reads the key that turns the checks on, as the default branch holds it.

This record refines ADR-035 in place where its guard and its readers meet the waits seam (Implications).

## Context

**What stands.**

- **The containment seam** ([ADR-035](ADR-035-containment-resolution-contract.md)) answers an issue's parent from one read of its record (`resolve_parent`), holding its native parent to the parent its first line names. It answers a container's children from its native sub-issues and from a listing of every issue (`resolve_children`), which the seam makes under a ceiling of 5,000 rows and says whether it is whole (`fetch_issue_corpus`). A consumer that only reads follows the native parent and counts the first line's parent as well. A guard test (`tests/test_pm_parent_reading_guard.py`) fails any script but the first-line reader that carries a pattern matching a `<Label>: #<N>` line, save the exceptions ADR-035 point 1 names, each held to the number of patterns it carries.
- **One reader, one constructor.** Each axis is read through one seam ([ADR-026](ADR-026-substrate-map-read-path-contract.md)). Each write of a substrate is built in one place, under a guard test that fails any other script building it ([ADR-031](ADR-031-substrate-write-path-contract.md)). A seam says what a thing is, and each consumer decides how hard to react ([ADR-043](ADR-043-seam-disposition-vs-consumer-severity.md)).
- **The one read of issues** runs every listing of issues the capability makes, and leaves state issues out ([project-management:DEC-058](../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md) point 3).
- **The pool reads dependencies through a reader of its own.** It reckons a Task ready only where the Task's `## Dependencies` section names no open issue. Its reader takes every `#N` the section names, outside HTML comments, fenced code blocks and code spans, save another repository's issue, an issue named by its URL, and the Task itself. `next-task` stops where its listing reached its limit, since an open dependency could be missed.
- **No one section reader.** The capability reads a body's sections in several places, each by rules of its own: the pool's reading above, the use cases a body cites, the criteria and Doc impact boxes, and the check for a template's leftovers.
- **No code of the capability reads or writes a blocked-by link.**

**What GitHub offers,** as its documentation states it:

- **REST.** `GET /repos/{owner}/{repo}/issues/{issue_number}/dependencies/blocked_by` lists the issues that block an issue, as issue records, a hundred a page at most, and answers 404 or 410 where it fails. A `POST` on the same path adds one, naming the blocking issue's id, and may answer 403, 404, 410 or 422. A `DELETE` of `…/blocked_by/{issue_id}` removes one. A list of the issues an issue blocks answers alike. Adding or removing too quickly may meet the secondary rate limit.
- **GraphQL.** An issue has `blockedBy` and `blocking` connections and a summary of their counts. The `addBlockedBy` and `removeBlockedBy` mutations write the relation.
- **The `gh` command line.** `gh issue list` and `gh issue view` take `blockedBy` and `blocking` among their JSON fields, and ask for the first 50 of each with their count. `gh issue create` takes `--blocked-by` and `--blocking`, and `gh issue edit` takes `--add-blocked-by`, `--remove-blocked-by`, `--add-blocking` and `--remove-blocking`. `gh` tells whether a GitHub Enterprise Server has the relation by asking its schema whether an issue has a `blockedBy` field.
- **Rate limits.** REST allows a user 5,000 requests an hour and 900 points a minute, a read costing one point and a write five, and at most 80 requests that create content a minute and 500 an hour. GraphQL allows 5,000 points an hour and 2,000 a minute. A GraphQL query costs a point for each hundred requests its connections need, and at least one.

**What DEC-085 decides.** A wait is the tracker's blocked-by link by default, or a typed line in the `## Dependencies` section where the project selects it (points 1 and 2). One reader reads both forms for every command, and a Task's waits are its own and its ancestors' (point 3). The writer checks each wait it writes, and the reader reports what the writer would refuse (point 4). A Task declares its waits or that it waits for nothing (point 6). The gates read the waits once a key turns the checks on, and until then readiness reads the section's prose as before (points 8 and 11).

**What DEC-085 leaves to this record** (its Implications): the reader's and the writer's contract, how a project declares that its tracker has no links (point 3), and the key of point 11. Within those: how the reader tells a tracker with no links from a failed read, what reading links costs, the guards on the writers, how the checks reach parents, how a gate's read stands apart from the checks over every issue, where severity is set, how the typed line is parsed, and in what order the native form's writes go.

**Terms.**

- **A wait,** **open,** **landed,** **a link,** **a typed line,** **the declaration** that a Task waits for nothing, **the selection** of a form and **the key** are DEC-085's.
- **The no-links declaration** is a project's statement, in its substrate map, that its tracker has no links (point 2). It is not the declaration that a Task waits for nothing.
- **The waits seam** is the part of the capability's library this record decides: its reader, its two writers, and the one place that tells a tracker with no links (points 1, 2 and 8).
- **The section reader** is the capability's one reader of a body's sections (point 7).
- **An issue's chain** is the issue and its ancestors.
- **The graph** is every issue's waits, parents and children, read at once (point 4).

## Decision

**Every command reads an issue's waits through one reader, which makes its own reads and says, for the issue's own waits and for its ancestors', whether its answer is whole. It tells a tracker with no links by asking the tracker, finds parents and children only through the containment seam, and sets no severity. A gate reads one issue's chain, and the checks over every issue run apart. The capability's one section reader parses the typed line. One writer writes each form under a guard, in the native form the body before the link, and one reader reads the key as the default branch holds it.**

### 1. One reader gives every command an issue's waits, makes its own reads, and says whether its answer is whole

- **One reader.** Every command that reads waits reads them through the waits seam's reader (DEC-085 point 3): the pool, the gates, the checks at filing and at each edit, a view of the work, and the writer's checks.
- **Its answer, for one issue:**
  - **each wait,** the issue's own or an ancestor's, saying which ancestor, with the awaited issue named by its repository and number, the form or forms it was found in, and whether it is open, ended, or of an end the reader cannot tell
  - **whether the issue declares** that it waits for nothing
  - **the issues its `## Dependencies` section names,** which readiness reads while the key is off (DEC-085 point 11)
  - **two verdicts,** one on the issue's own waits and one on its ancestors', each whole or not, and why not
  - **findings** (point 6)
- **What it reads.** Both forms, whatever the selection: each issue's links, and the typed lines and declaration of its section, through the section reader (point 7). The record of each issue on the chain, read once through the containment seam, which gives the issue's body and its parent from that one read (point 5). Enough of each awaited issue to tell whether its work landed: its state and how it closed, the integration branch its body names and that branch's owner, and, for a container, its children.
- **It makes its own reads.** Whether an answer is whole turns on how its reads were made, so the reader makes them (ADR-035 point 5). A caller that listed issues through the one read of issues may hand the reader its rows. The reader takes from a row the links it carries whole, their count matched, and reads everything else itself.
- **Each awaited issue by its repository and number.** The reader places an awaited issue as ADR-035 point 2 places a sub-issue, holding the repository it names to this repository's own name, so another repository's issue is never taken for this repository's issue of its number. A wait on another repository's issue, or on a pull request, names no issue of the repository (DEC-085 point 4).
- **What leaves a verdict not whole** (DEC-085 point 3):
  - a read of links that failed, and that the seam does not attribute to a tracker without links (point 2)
  - a count of links beyond those the reader read
  - on the ancestors' verdict, a record on the chain that could not be read, or a parent in another repository, whose waits DEC-085 point 12 leaves unread (point 5)
  - a wait whose end the reader cannot tell
- **A caller that counts only the issue's own waits,** as the merge gate does (DEC-085 point 8), asks for them alone, and the reader walks no ancestor.

### 2. A failed read of links is attributed by asking the tracker, and a project's no-links declaration answers what that leaves open

- **The schema is asked.** Where a read of links fails, the seam asks the tracker's GraphQL schema whether its issue type has a `blockedBy` field, as `gh` asks an Enterprise Server. Where it has none, the tracker has no links: the absence is established, and the answer from the typed lines is whole. Where it has one, or the schema could not be read, the failure is not attributed to the absence, and the read stays failed. No status, error text or GraphQL error code is read as the absence.
- **Once a run, after a failure.** The seam asks only after a read failed, at most once a run, holds the answer for the run and never stores it. A tracker with links answers its reads, and pays nothing more.
- **A listing on a tracker without links.** A listing that asked for links fails whole there. Once the seam establishes the absence, the code that made the listing makes it again without them.
- **The writer asks the same.** A link write that fails is attributed in the same one place, so the read and the write hold one notion of the absence (ADR-035 point 3). Where the absence is established, the writer's report names the `waits: textual` selection (DEC-085 point 2).
- **The no-links declaration.** A project that selects typed lines may declare that its tracker has no links, by an entry in its substrate map beside the selector. The map's one parse reads the selector and the no-links declaration (ADR-026), and the caller hands both to the seam, which reads no configuration. The entry's spelling is the build's.
  - **The reader still reads links.** A read that answers counts, even with no link, and the reader reports the no-links declaration as false.
  - **A failed read it cannot attribute** falls back to the no-links declaration. The answer is whole from the typed lines, and says that the no-links declaration answered the read.
  - **Under `waits: native`** the no-links declaration counts for nothing, and the parse reports it, since a project that selects links says by that that its tracker has them (DEC-085 point 3).

### 3. Links are read in bulk where many issues are read, and each read's cost is stated

- **Many issues: in the listing.** Where the reader reads many issues, as for the pool or the graph, each issue's links come in the call that lists it, as a field of the one read of issues: the first 50 and their count. An issue with more is read alone, a hundred links a request.
- **One issue: one request.** A per-issue read of links lists them through REST, a hundred a page. Its answer carries each blocking issue's record, so an awaited issue costs no read of its own for its state, how it closed, and its body.
- **The costs:**
  - **The links in a listing** add about one GraphQL point to each call of a hundred issues, beyond what the listing costs without them.
  - **A gate** costs about two requests for each issue on the Task's chain, its record and its links, so a Task under a Feature under an EPIC costs about six. An awaited container whose landing turns on its children adds its child set, for which the containment seam lists every issue, as it does for a container's close. A wait across an integration branch's edge adds the reads that find the branch's owner and the pull request that merged the branch.
  - **The pool, with the key on,** costs its listing, with the links in it, and a record read for each Task it weighs and for each ancestor and closed awaited issue those reach, each issue read once a run. The record reads give each issue's native parent. A batched read of native parents is a later optimisation, not pinned here, as ADR-035 leaves a batched read of sub-issues.
  - **The graph** costs a call for each hundred issues, open and closed, and a request for each container whose children it needs.
  - **A link written or removed** is a write request that creates content. The conversion (DEC-085 point 10) paces its writes beneath 80 a minute and 500 an hour, and a run cut short is resumed by running it again, since it proposes no wait already recorded.
- **Against the limits.** A gate's read is a few requests for each issue on its chain and each awaited issue, far below 900 REST points a minute. The pool's reads grow with the Tasks it weighs, about one request each, and the graph's with the tracker's issues, a call a hundred, and its containers, a request each. A pool that weighs a few hundred Tasks spends a share of the hour's 5,000 REST requests at each run, which a batched read of native parents would save.

### 4. A gate reads one issue's chain, and the checks over every issue run apart

- **Per issue.** The gates that start a Task, put its change up for review and merge it, the checks at filing and at each edit, and a view of one issue read the issue's chain and what tells whether each of its waits ended. They look for no loop. What the walk passes, it reports: a wait on the issue itself, or on its own ancestor.
- **Over a listing.** A command that weighs many Tasks, such as the pool or a view of the work, gets for each Task the answer a per-issue read gives, from rows it listed, with every other read made once in its run. A test holds that both give one Task the same answer.
- **The graph.** The checks that need every issue read the graph:
  - **loops** (DEC-085 point 4)
  - **each other wait the writer would refuse,** wherever it was recorded
  - **the Tasks started under a container** whose wait is open (DEC-085 point 1)
  - **an issue that names an integration branch it is not under,** or that names none under an owner whose branch is unmerged (DEC-085 point 8)
- **What the graph reads.** Every issue, open and closed, through the containment seam's listing, with each issue's links, typed lines, state and how it closed, and the child sets of the containers the checks reach. Closed issues are read since a wait on an issue closed otherwise stays open, so a chain of waits can pass through closed issues.
- **Where the graph is read.** In the writer's loop check (point 5), in the conversion, and in a check of the project's waits that a person or a schedule runs. Never in a gate. A command that reads the graph for its own work reports what the graph's checks find.
- **The graph's verdict.** It is whole only where the listing is whole, under the containment seam's ceiling, each issue's links were read whole, and each child set it needs resolved whole. A check over a graph that is not whole says so, and reports no loop as absent.

### 5. The ancestor and loop checks ask the containment seam, and a check that cannot finish refuses the wait

- **Ancestors.** The reader and the writer find an issue's ancestors only through the containment seam, through `resolve_parent`, from the one read of each record. Each step follows every parent in this repository the seam gives, the native one and the one the first line names, as ADR-035 point 5 has a consumer that only reads do. A parent in another repository ends the walk, as every upward walk of that seam ends there.
  - **The reader.** A record that could not be read, or a parent elsewhere, leaves its verdict on the ancestors not whole, since an ancestor whose waits it cannot read in full makes the answer on the ancestors' waits incomplete (DEC-085 point 3).
  - **The writer.** Its ancestor check covers the part of the chain in this repository. A record that could not be read leaves the check unfinished. A parent elsewhere ends it there, finished.
- **Children.** A container's children, which the loop check counts among what the container waits on (DEC-085 point 4), come from `resolve_children`, handed the graph's listing with its completeness claim. In the graph, an issue's native parent may come from the native child sets already resolved, through `compare_parents`, as for the tree renderer (ADR-035 point 1). No script of the waits seam reads a first line or compares a native parent itself.
- **The writer's checks, cheapest first:**
  1. the awaited issue is not the waiting issue
  2. its record names an issue of this repository: no pull request, no other repository's issue, and no issue moved elsewhere
  3. it is none of the waiting issue's ancestors
  4. no loop: the awaited issue is not under the waiting issue, and reaches, through a chain of open waits in the graph, neither the waiting issue nor any issue under it. The chain counts each issue's own waits and those it inherits from its ancestors, and each container as waiting on its children (DEC-085 point 4). Every issue under the waiting issue inherits the wait it would write, so a loop may close through any of them, not only through the waiting issue: an EPIC's wait on its own Task has that Task wait on itself. Across an integration branch's edge, the branch's owner is checked as the awaited issue is (DEC-085 point 1).

  A wait the first three refuse never pays for the graph.
- **A check that cannot finish refuses.** Where a read a check needs is not whole, the writer refuses the wait (DEC-085 point 4). Its refusal says which read failed and why, and names no cause the read did not establish (ADR-035 point 5's bound on an account).
- **No lock.** Two writers that each write one half of a loop at once pass each other's checks. The graph's check reports the loop, as it reports one closed by a change of parent (DEC-085 point 4). The conversion checks each wait it writes against the graph with the waits it wrote before, so two waits it proposes cannot close a loop between them.

### 6. The reader sets no severity, and each caller decides what holds or refuses

- **What it returns:** waits, its two verdicts, and findings. A finding is a fact, of a kind, naming the issues it concerns:
  - a Task that declares neither its waits nor that it waits for nothing
  - the declaration beside a wait
  - a wait recorded only in the form the project did not select
  - an awaited issue closed with its work not landed
  - a wait that names no issue of the repository
  - a wait on the issue itself or on its ancestor, and, from the graph, a loop
  - a no-links declaration that a read showed false, or that answered a failed read
  - an open wait the issue's section does not name, which holds nothing while the key is off
  - a parent its two records disagree on, on the walk to the ancestors, in the containment seam's words (ADR-035 point 5)
- **Neither the key nor a severity.** The reader gives the same answer whether the key is on or off, and reads neither. Whether an answer holds or refuses, and how hard, is the caller's, by its role and its phase (ADR-043). The start gate refuses with a bypass, the merge gate as a hard reject, the pool takes the Task as not ready, a view shows its readiness unknown, and a report of the project's health may only advise (DEC-085 points 3 and 8). A wait on an issue the change itself closes is the merge gate's to set aside (DEC-085 point 8), not the reader's.
- **The writers** report what they did: the wait written, refused with why, or failed, and the Tasks started under a container. Each caller decides what that means for its own command, as ADR-031 point 6 has a driver do. A caller reports each wait not written, and never writes it in the other form (DEC-085 point 2).

### 7. The capability's one section reader parses the typed line, and the pool's own reading of the section retires into it

- **One section reader.** A body's section is read in one place of the capability's library. It reads every second-level section of the given title, each up to the next heading of the first or second level, outside HTML comments, fenced code blocks, code spans and the provenance footer. It gives the section's lines, each typed line of a given label, each line of that label that declares `nothing`, and every issue the section names.
- **A typed line,** as DEC-085 point 1 shapes it: an optional list marker, the label and a colon, then the first reference, an issue of this repository as `#N`. A line records one issue, the first it names.
  - **A first reference to another repository's issue,** or an issue named by its URL, makes a typed line that names no issue of the repository, which the reader reports (point 6).
- **The declaration** that a Task waits for nothing takes a typed line's shape, with the word `nothing` in place of the reference (DEC-085 point 6). It is no typed line, and names no wait, whatever issue its words go on to name.
- **A line of the label that names neither** an issue nor `nothing` is reported, and is no wait and no declaration.
- **The issues a section names,** read as the pool reads them: every `#N`, save another repository's issue, an issue named by its URL, and the issue itself. Readiness with the key off, and the report of a wait the section does not name, read this.
- **The pool's reader retires.** The pool asks the waits seam for the issues a Task's section names while the key is off, and for its answer once the key is on. No code reads the `## Dependencies` section but through the section reader.
- **Other sections keep their readers.** The use cases, the criteria and Doc impact boxes, and a template's leftovers are read by rules of their own, which this record does not change. A new reading of a body's section uses the section reader.
- **ADR-035's guard excepts it.** The section reader's pattern for a typed line matches a `<Label>: #<N>` line, which ADR-035 point 1 lets only the first-line reader and the exceptions it names carry. The section reader becomes one of those exceptions, held to the one pattern it carries, since it reads a line inside a section, never a first line. A typed line's label also holds a space, which no label the first-line reader takes holds, so that reader never takes a typed line for a parent.

### 8. One writer writes each form, and guard tests fail any other script that writes either

- **The link writer** adds and removes links in one construction point, whichever of GitHub's REST, GraphQL and `gh` forms the build takes. It reads the awaited issue's record before it writes (point 5), and that read gives the id the write names. A failed write is attributed through point 2, and a refusal is reported with GitHub's words.
- **The section writer** writes and removes the section's lines: typed lines, the declaration, which it writes only where its caller passes it, and, while the key is off in a project that selects links, a line of prose that names each awaited issue (DEC-085 point 11), in a form the section reader never takes for a typed line. It rewrites only the lines it writes, and leaves the rest of the body as it read it. It also renders the section for a body not yet filed.
- **A body filed or edited.** A typed line in a body a person gives is a line typed into a body (DEC-085 point 4), not a wait the writer writes. The command files or edits the body as given, save where DEC-085 itself refuses the filing or the edit with the key on (its points 6, 8 and 11). It compares the issues its typed lines await before and after, and reports each issue the body adds that the writer would refuse or that lies in the form the project did not select, with how to record it in the selected form (DEC-085 point 3).
- **The guard tests:**
  - **On writes,** no script but the link writer builds a write of the relation in any form: a write to the REST path, either GraphQL mutation, or a `gh` flag that adds or removes a relation at filing or at an edit, the blocking side among them, since a link written from the other issue is the same wait. No script but the section writer builds a typed line or the declaration.
  - **On reads,** no script but the waits seam asks for the relation, by its REST path or as a field of a listing, and no script but the section reader parses a typed line.
  - **Each** fails with what to call instead, and holds each script it excepts to the count it carries, as the parent-reading guard does. They are guards of their own, not a widening of ADR-031's or ADR-035's (ADR-035 point 3).

### 9. In the native form, the body is written before the link

- **Adding a wait:**
  1. the body, in one write: while the key is off, the section's line that names the awaited issue, and the branch's owner across an integration branch's edge; and the declaration removed where the Task holds it (DEC-085 point 6)
  2. the link to the awaited issue
  3. across an integration branch's edge, the link to the branch's owner (DEC-085 point 1)
- **Removing a wait:**
  1. where it is the Task's last own wait and the key is on, the declaration its caller passes with the removal. Without one, the writer refuses the removal, as DEC-085 point 6 refuses an edit that would leave the Task with neither.
  2. the link removed, and across an integration branch's edge, the owner's link before the awaited issue's
  3. while the key is off, the section's line that names the issue removed
- **What each stop leaves.** A write cut short between two steps leaves the Task held at least as long as the longer of the states before and after the write.
  - **With the key off,** the section names the awaited issue from the first step to the last, and only the section holds a Task.
  - **With the key on,** a Task whose declaration was removed before its link was written has neither, so it is undeclared: not ready, and its start and merge refused (DEC-085 points 3 and 8).
  - **Across an edge,** the wait on the awaited issue ends no earlier than the wait on the branch's owner (DEC-085 point 1), so the awaited issue's link alone holds as long as both.
- **A write cut short** is reported, naming what was written and what was not, and the reader reports what it left. Writing the wait again completes it, each step skipped where its result is there already.
- **The typed form** writes the body once for each change, its typed lines together with the declaration, removed as the first step of adding a wait removes it, or written where its caller passes it, so it has no order to keep. Without a declaration passed, it refuses the removal of a Task's last own wait with the key on, as the native form does.

### 10. One reader reads the key, as the default branch holds it

- **Where it lies.** The key is a setting of the capability's project configuration (DEC-085 point 11). Its spelling is the build's.
- **One reader** reads it from the configuration at the commit the backbone resolves the default branch to ([COR-054](../../../.pkit/decisions/core/COR-054-default-branch.md)), from git objects, never from the working tree. So a change turns the checks on or off only once it merges, and no change turns off a check that judges it.
- **Callers read it.** The gates, the checks at filing and at each edit, the pool and a view read it, and pass what it says into their own holding and refusing. The waits seam never reads it (point 6), and the section writer is told it by its caller (point 8).
- **Its three answers,** from how the backbone resolves the default branch (COR-054 points 2 and 4):
  - **resolved:** the key as the configuration at that commit holds it, which is off where the key is absent
  - **no remote, and the branch before its first commit:** the branch holds nothing yet, so the key is absent, and off
  - **unresolved,** or a configuration at that commit that cannot be parsed: the key cannot be read. The reader says which, with the fixes COR-054 point 4 names: fetch the branch, or declare the right name.
- **A gate fetches first.** The gates that start a Task, put its change up for review and merge it fetch the default branch from the project's remote, where it has one, before they read the key, since a copy that lags could read a key just turned on as off. A fetch that fails leaves the key unread.
- **A gate that cannot read the key refuses,** naming that as the cause, with its fix, and judging nothing else, as COR-054 point 4 has a reader report and never guess.
- **Everything else reads the copy it has,** without fetching, and where it cannot read the key, says so:
  - **The pool and a view** count a Task ready only where both readings, the key off and the key on, would.
  - **A filing or an edit** goes on as with the key off, and reports too what it would refuse with the key on.
- **Who writes it.** The install's question, with consent, and a change a person authorises. An upgrade never writes it (DEC-085 point 11).

### Boundaries — what this record is not

- **Not the flag on hints, nor the check of a change that rests on unfinished work** (DEC-085 points 7 and 9). Both read a Task's waits through the reader and set their own severity. How they read prose, records and a change's files is their build's.
- **Not the spelling** of the no-links declaration or of the key, which the build decides. DEC-085 point 2 spells the selector, and point 6 the declaration that a Task waits for nothing.
- **Not the conversion's proposal** (DEC-085 point 10). The conversion writes what a person accepts through the writer.
- **Not a reading of another repository's waits,** which DEC-085 point 12 leaves to a record of its own.
- **Not a change to how the containment seam reads.** The waits seam is one more of its consumers.

## Rationale

**Why one reader that makes its own reads.** DEC-085 point 3 has every command read waits through one reader, so the pool, the gates and a view hold the same Tasks back. Whether an answer is whole turns on how its reads were made, which only the code that made them knows. A reader handed rows by each caller could not tell a short listing from a whole one, the failure ADR-035 point 5 records for child sets (#846).

**Why two verdicts.** The start counts an ancestor's waits, and the merge only the Task's own (DEC-085 point 8). One verdict for both would refuse a merge for an ancestor's read that failed, though an ancestor's wait holds no merge.

**Why the schema is asked.** A failed read does not say why it failed. Over REST, GitHub answers 404 both for an endpoint that is not there and for a repository the caller may not see (ADR-035 point 5). A listing over GraphQL fails with an error naming a field, and a failure's words are no evidence of an absence (ADR-035 point 3). The schema answers the question itself, whether the tracker's issues have the relation, and `gh` asks it for that reason. ADR-035's probe of the issue settles a 404 by elimination, and a failed GraphQL listing has no 404 to settle. One question for both kinds of read keeps one definition of the absence.

**Why only after a failed read.** DEC-085 point 3 tells a tracker with no links from a failed read, and point 2 defers detecting the form. A tracker with links answers its reads, so a question asked first would settle nothing in every such run. The answer is held for a run and not stored, since a tracker can gain the relation.

**Why the no-links declaration lies in the substrate map.** The map says what the project's tracker offers and how the capability writes on it ([project-management:DEC-036](../../../.pkit/capabilities/project-management/decisions/DEC-036-substrate-pluggable-adoption.md)), and the selector of waits lies there (DEC-085 point 2). The no-links declaration beside it is read by the same parse, and the seam stays free of configuration, as the containment writer takes its mode from its caller.

**Why links come in the listing.** Read issue by issue, links cost a request for each issue a command weighs, at every run of the pool. The listing already returns each issue the pool weighs, and the links in it cost about a point for each hundred issues. Fifty links and their count tell the reader when it read them all, and an issue with more is read alone.

**Why a gate reads one chain.** A loop is a property of every issue's waits and children, so finding one needs the graph: a listing of every issue, and a request for each container it reaches. A gate that found loops would pay that at every start and merge. A gate decides on the Task's own waits and its ancestors', and a loop holds a Task as any open wait does (DEC-085 point 4), so the gate holds without finding the loop. The checks that find loops run where the graph is read anyway, or where a wait is written.

**Why the parents come from the containment seam.** The waits a Task inherits are its ancestors', and the wait the writer refuses names an ancestor. Both stand on the containment edge. A walk that read first lines itself, or followed only the native parent, could find other ancestors than the cascades and the close gate find (ADR-035 point 1). Following both parents can only hold a Task longer or refuse more.

**Why an unread parent leaves the answer not whole, where ADR-035's readers go on.** ADR-035's readers report, and a report can say what it could not compare. The waits reader's answer holds or releases work. A parent not read may carry the one open wait, and a wait missed lets work start early (DEC-085, "Why an answer that is not whole holds the issue back").

**Why a parent in another repository ends the walk.** DEC-085 point 12 leaves reading another repository's waits to a record of its own. The containment seam names such a parent and reads no further (ADR-035 point 5). With that parent's waits unread, the verdict on the ancestors is not whole, as DEC-085 point 3 decides for an ancestor whose waits the reader cannot read in full, and that holds the Task's start. The writer's ancestor check ends there and passes, as DEC-085 point 4, refined by this record, has it. Were it left unfinished, and so refused, every wait on such a Task would be refused, with the key on or off: the Task could record no wait, and with the key on could be filed only with a false declaration that it waits for nothing (DEC-085 point 6).

**Why the reader sets no severity.** One answer feeds a start that may be bypassed, a merge that may not, a pool that only offers, and a view that only shows (DEC-085 points 3 and 8). A severity in the reader would be one consumer's, imposed on the rest, the collapse ADR-043 forbids. The key is a caller's input for the same reason: it decides what holds, not what the waits are.

**Why one section reader, and why the pool's reader retires.** With the key off, readiness reads the issues the section names, and with it on, the typed lines. Two readers of one section could disagree on which lines they read, so a Task could hold under one and not the other. DEC-085 point 3 also has no command read a body for waits itself. The other readings of sections each have rules of their own, such as a heading matched by a part of its title, so moving them would change what they read, which no record has decided.

**Why ADR-035's guard can except the section reader.** The guard keeps one reading of which issue a first line names (ADR-035 point 1). The section reader reads lines below a heading, never a first line, and a typed line's label holds a space that no label the first-line reader takes holds. So the section reader names no parent, and, held to the one pattern it carries, it cannot grow a second reading under the exception.

**Why one writer for each form, under guards.** One construction point makes the checks structural rather than remembered (ADR-031, ADR-035 point 3). A link and a line of a body are different operations, each with its own failures, so each has its own writer and guard, and no other substrate's guard widens. The guard counts the blocking side and `gh`'s flags, since each writes the same relation.

**Why a body a person gives is filed as given.** A typed line in that body is a line typed into a body, which DEC-085 point 4 has the reader report, as it reports a link made on the tracker's page. It is not a wait the writer writes, so neither the writer's refusals (DEC-085 point 4) nor the bar on the capability writing a typed line where links are selected (DEC-085 point 5) reach it, and DEC-085 point 11 lists no refusal of it at filing or at an edit. The command reports at filing what the reader would report later, so the person sees it at once. With the key on, a wait that fails a check holds its Task as any such wait does (DEC-085 point 4), so the gates hold what the filing lets through. The issues the lines await are compared, not the lines, so a line reworded reports nothing anew.

**Why the body is written before the link.** Each order leaves something between its two writes. Link first, then body: with the key off, a stop between them leaves a wait that nothing holds, since only the section holds a Task then, and the pool could offer the Task before the work it waits on lands. Body first: with the key off the section holds the Task, and with the key on the Task is undeclared, which holds it too (DEC-085 point 3). A Task held for a moment costs a run of the writer again. A Task offered early costs work built on what has not landed.

**Why the key is read at the default branch, and what a key that cannot be read does.** DEC-085 point 11 counts the key as the default branch holds it. A reading from the working tree would let a change turn off a check that judges it. A key that cannot be read is neither on nor off, and neither reading is the safe one. With the key on, the section's prose holds nothing, so a Task that declares it waits for nothing, and whose prose names an open issue, is held with the key off and offered with it on. Taken as on, a fault in a checkout would refuse every merge in a project whose key is absent, every Task there being undeclared, and would name the wrong cause. Taken as off, it would let a change merge before the work it rests on, in a project whose key is on. So a gate guesses neither way. It fetches first, so a clone that fetched one branch, or a copy that lags behind a key just turned on, reads the key as the default branch holds it. Where it still cannot, for a branch the remote lacks, a name declared wrong or a fetch that failed, it refuses, and names that cause and its fix, as COR-054 point 4 has a reader report and never guess. The pool and a view only hold, so they hold where either reading would. A filing or an edit goes on, since the gates refuse what it lets through. Neither fetches, as the gates stand behind them.

### Alternatives considered

- **Read links issue by issue everywhere.** Rejected, as "Why links come in the listing" says.
- **Read links through GitHub's search.** Rejected: search lags, and gives no sign that it is whole (ADR-035 point 5).
- **Attribute a failed read from its status, or from a GraphQL error's code.** Rejected, as "Why the schema is asked" says.
- **ADR-035's probe of the issue itself after a 404.** Not taken: a failed GraphQL listing gives no status to start from, and the schema answers the very question for both kinds of read.
- **Ask the schema before every read.** Rejected, as "Why only after a failed read" says.
- **Find loops at each gate.** Rejected, as "Why a gate reads one chain" says.
- **Follow only the native parent, or only the first line.** Rejected, as "Why the parents come from the containment seam" says.
- **Take a parent that could not be read as no parent.** Rejected, as "Why an unread parent leaves the answer not whole" says.
- **Read the waits of a parent in another repository.** Not taken, as "Why a parent in another repository ends the walk" says.
- **Refuse each wait on a Task under a parent in another repository, its ancestor check being unfinished.** Rejected, as the same paragraph says.
- **The reader returns a verdict of ready or not.** Rejected, as "Why the reader sets no severity" says.
- **Keep the pool's reader for readiness with the key off.** Rejected, as "Why one section reader" says.
- **Move every reading of a section onto the section reader now.** Not taken, as the same paragraph says.
- **One writer for both forms.** Rejected, as "Why one writer for each form" says.
- **Refuse, with the key on, a body a person gives whose typed line fails a check, or that adds a typed line where links are selected.** Rejected, as "Why a body a person gives is filed as given" says.
- **Write the link before the body.** Rejected, as "Why the body is written before the link" says.
- **Read the key from the working tree, hold a key that cannot be read as on or as off, or read it at a gate without fetching.** Rejected, as "Why the key is read at the default branch" says.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5):
  - **Refined in place,** each edit ending "(refinement per [ADR-109](ADR-109-issue-waits-read-write.md))", or "(refinement per [pkit:ADR-109])" in a capability's record:
    - **DEC-085 point 4,** after its sentence on a check that cannot read what it needs: a parent in another repository ends the ancestor and loop checks there, which pass, since the writer reads neither that parent's parents nor its waits until a record answers its point 12's question 8. The reader's answer on such a Task's ancestors stays not whole (its point 3). This narrows the writer's refusal, so the maintainer accepts it with this record.
    - **ADR-035's Summary,** invariant (i): the consumers that route through `resolve_children` for a parent's children, and those that route through `resolve_parent` for an issue's parent, gain the waits seam.
    - **ADR-035 point 1,** its first paragraph: the consumers that resolve a container's children through `resolve_children` gain the waits seam.
    - **ADR-035 point 1,** "The edge is resolved from either end by the seam": the consumers that resolve a parent only through `resolve_parent` gain the waits seam.
    - **ADR-035 point 1,** "One reader of the first line": the readings that match a `<Label>: #<N>` line and sit outside the rule become three, the third the capability's one section reader, which reads a typed line inside a section of a body and never a first line. So the guard's named exceptions include it.
    - **ADR-035 point 5,** on a parent the two records do not agree on: the consumers that only read gain the waits seam, which follows the native parent and counts the first line's as well. Where a record could not be read, or a parent lies in another repository, the waits seam's answer on the ancestors is not whole. Where a record could not be read, its writer refuses the wait. A parent in another repository ends its writer's ancestor check, as it ends every upward walk of the seam.
    - **ADR-035's Implications,** the bullet on the one containment read seam: the consumers that resolve through `resolve_children` gain the waits seam.
    - **ADR-035's Implications,** the bullet on resolving the edge from either end: the consumers that resolve a parent only through it gain the waits seam, and the guard's exceptions gain the section reader.
    - **ADR-035's Implications,** the bullet on a consumer's posture on two records that do not agree: the consumers that only read gain the waits seam.
  - **Overturned in part:** none.
  - **An edit that changes no decision:** none in this change. ADR-035's Context, which names the seam's consumers as built, gains the waits seam in the build's change, once it is built.
- **The build** (#3553) realizes this record: the reader and its three entries, for one issue, over a listing and over the graph (points 1 and 4); the schema's question and the no-links declaration (point 2); the links in the listing (point 3); the walk and the writer's checks through the containment seam (point 5); the findings (point 6); the section reader, the pool's reader retired, and the parent-reading guard's exception (point 7); the two writers, the filing and edit paths through them, and their guards (point 8); the order of the native form's writes (point 9); and the key's reader (point 10). It decides the spelling of the no-links declaration and of the key, and its changeset declares the surface change (DEC-085 Implications).
- **Tests,** each faking GitHub where it reads it:
  - the per-issue read and the read over a listing give one Task the same answer
  - a failed read of links where the schema has no field, has one, and cannot be read, with and without the no-links declaration, under each selection
  - the walk over each way ADR-035's records can stand, an unread record, and a parent in another repository, and the waits seam among the consumers ADR-035's parity suite drives over the same pairs of records
  - a loop the writer refuses, a graph that is not whole, and two waits of a conversion that close a loop between them
  - a container's wait that closes a loop only through an issue under it: an EPIC that waits on its own Task, and a Feature that writes a wait on a Task that waits on one of the Feature's own Tasks
  - a body filed and edited with a typed line, with the key on and off: filed as given, with each issue it adds that the writer would refuse, or that lies in the form the project did not select, reported; and an edit that only rewords a typed line, which reports nothing anew
  - the native form's writes, cut short after each step, with the key on and off
  - the removal of a Task's last own wait with the key on, in each form, with a declaration its caller passes and without one
  - the key read at the default branch, resolved, before the first commit with no remote, and unresolved, at a gate and in readiness, and a gate's fetch before it reads the key
  - the guards, each with a script it fails
- **What a parent in another repository costs** (point 5), until a record answers DEC-085's question of waits across repositories (its point 12):
  - **Its start is held.** A Task under such a parent has an answer on its ancestors that is never whole. Once the key is on, the pool never offers it, and its start is refused save by the bypass (DEC-085 point 8). Its merge, which counts only its own waits, is not held by that parent.
  - **The writer's checks stop at that parent.** A wait on an issue of this repository above it is not refused as the Task's ancestor, and a loop that runs through it is not found.
- **No migration.** Nothing a project holds changes until the build lands, and the build adds a reader and writers, a selector and a key whose absence keeps a project as it was (DEC-085 point 11).
- **Doc impact.** The project-management README says how the pool reads waits, and lists the guards, with the build.
- **Acceptance.** A person accepts this record on its own: DEC-085's acceptance does not cover it. It builds on DEC-085 and the records DEC-085 rests on, and on COR-054, ADR-026, ADR-031, ADR-035 and ADR-043, all accepted.
- **No behaviour changes** until the build lands. This record changes no code.
