---
id: DEC-087
title: An issue claims a deferred build with a Builds line, and merges, closes and the view of the work check the claims
status: accepted
date: 2026-11-30
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a record may commit to build a part later, once something outside the planned work happens, and names that point in its front matter as a *deferred build* ([COR-076](../../../decisions/core/COR-076-deferred-builds-named.md)). The record names no issue. This record decides how an issue says it builds such a point, how its work is kept from starting too early, and when the capability checks the claims:

- **The line.** The issue that builds the part carries a typed line naming the record's point, in a section of its own. Say a project's record PRJ-NNN names its point 4 a deferred build: the issue's `## Deferred builds` section holds `Builds: PRJ-NNN#4`.
- **Its waits.** The issue waits on the issue that proposes the record, and on a *watch issue* that states what starts the build, so its work does not start before both have landed.
- **When a change makes a deferred build owed,** by accepting its record or otherwise, it is refused before review and before its merge unless an open issue claims each such build.
- **When an issue that builds one closes as completed,** the close is held for the person who authorises it unless an artefact marks the point as carried out. Their go-ahead ends the claim, and leaves a mark owed.
- **The view of the work** lists each deferred build nobody claims, each closed as completed and not shown built, each claim that names no deferred build, and each open watch issue.

## Context

COR-076 has an open issue in the project's issue tracker claim each deferred build from before its record is accepted until the part is built, a claimant closes as completed with a person judging the part built, or a later accepted record takes the point up. It has no work on the build start before its start holds. It leaves to the component that reads the tracker the form of the claim, how the start holds the work back, and the checks at three moments: when a change makes a deferred build owed, when a claiming issue closes, and in what is shown of the project's work. This capability reads the tracker. A deferred build counts as built only once an artefact marks its point (COR-067 point 1), and where the backbone gives no answer to which artefacts mark a point, the answer is "not shown built" (COR-076 point 5).

The capability already records one relation between an issue and other work in a typed line a command reads without guessing: a wait, `Blocked by: #N` ([project-management:DEC-085-issue-waits] point 1). One reader gives every command the waits of both forms, so each command reads them alike (DEC-085 point 3), and a Task is ready only once its waits have landed. Text in a Task naming a record not accepted is flagged unless a wait names the issue whose change proposes it (DEC-085 point 7). Where the capability puts a change into the default branch up for review, and again before it merges it, it already checks the change against what it makes accepted (DEC-085 point 9). And the command that lands work already holds a merge a person must see, a `[person]` finding among them ([project-management:DEC-055-pr-lists-answers] point 3). A person reads what remains of the project's work in the view of the work, a ladder of what is done, what can start now and what comes after (the capability's specification, "The ladder of the work").

The deferral this record would have caught is this capability's own. [project-management:DEC-025-parallelization-primitive] was accepted committing that a record of their own builds lanes "once lived evidence answers the open questions", and no issue was filed to build them.

## Decision

**An issue claims a deferred build with a typed `Builds:` line in its `## Deferred builds` section, naming the record's point as an anchor names it, and waits on the issue that proposes the record and on a watch issue that states the build's start. One reader reads the lines for every command. The capability refuses a change into the default branch that makes a deferred build of the project's own owed, at review and at the merge, unless an open issue claims it. It holds each completed close of a claiming issue that it makes, through a merge or not, for the person who authorises it unless an artefact marks the point, and their go-ahead ends the claim, leaving only a mark owed. The view of the work lists what is unclaimed, what closed as completed and is not shown built, each claim that names no deferred build, and each open watch. None of this waits for a key.**

### 1. An issue claims a deferred build with a typed `Builds:` line

An issue *claims* a deferred build (COR-076 point 4) when its `## Deferred builds` section holds a line naming the build's point. Say a project's record PRJ-NNN names its point 4 a deferred build, and a capability `billing` names point 2 of its DEC-004 one:

```
## Deferred builds

Builds: PRJ-NNN#4
Builds: billing:DEC-004#2
```

- **The point** is named as an anchor's value names one (the decision-record specification, "Citing"): the record's id, `#`, and the point's id. A core record, a project's own record and an architecture record are named by their ids alone. A capability's record is always named with its capability, as `<capability>:DEC-NNN#N`, so a line names one record wherever the issue sits. A bare `DEC-NNN` is not a claim.
- **Where it sits.** The line is read in the issue's `## Deferred builds` section alone, which is optional ([project-management:DEC-010-issue-body-minimum-structure]). A line of the same shape elsewhere in the body, such as a description that quotes it, is no claim.
- **One point a line.** After the point the line may go on with words that explain, as in `Builds: PRJ-NNN#4, the cache's read path`. A point its words name after that is explanation.
- **Written plain.** The line, and a watch issue's `Watches:` line (point 2), is written with no list marker, one a line, in a template, in an example and by each command that writes it. A line that opens with a list marker, bulleted or numbered, as one typed by hand may, is read as the same line written plain, as for a wait (DEC-085 point 1).
- **Not a line:** one inside an HTML comment, a fenced code block or a code span, as for a wait (DEC-085 point 1).
- **Any issue may claim,** whatever its type: a Task that builds the part, or a Feature or an EPIC that gathers the work. One issue may claim several points, and several issues one.
- **The line names no state.** Whether the build may start is read from the issue's waits (point 2), as for any issue.

### 2. The claiming issue waits on the record's issue and on a watch issue

An issue that claims a deferred build records, through the writer of waits (DEC-085 point 4):

- **A wait on the issue whose change proposes the record, or adds the name to it,** where the default branch does not yet hold the point as a deferred build owed by an accepted record. The claim is filed before the record is accepted (COR-076 point 4), so its line names a record not accepted yet, and this wait is the one DEC-085 point 7 asks for of text that names such a record. It lands once the change merges, or stays open, and reported, where that change closes unmerged.
- **A wait on a watch issue.** A build's start lies outside the planned work (COR-076 point 1), so no issue's work brings it about. A **watch issue** stands for it:
  - **Its line.** Its `## Deferred builds` section holds one line, `Watches:` followed by the start, word for word from the record's name, and no `Builds:` line. It names no record, so no text in it names a record not accepted (DEC-085 point 7), and it declares that it waits for nothing (DEC-085 point 6).
  - **It is a Task with no parent,** so it sits under no EPIC, shows as no step of the work, and no cascade moves or closes it ([project-management:DEC-006-state-machine-and-cascade]).
  - **It stays in Todo.** Watching is no work a pool hands out, so the capability refuses, as a hard reject ([project-management:DEC-014-validation-severity-model]), to move a watch issue into Backlog or In Progress.
  - **It closes as completed only through `manual-completed`** (DEC-006), once a person finds that the start holds, with the close naming the evidence. Its work then lands with no change to merge, and the claims that wait on it may start.
  - **One watch issue may serve** several claims with the same start.
  - **A watch issue closed as not planned** leaves the wait open, and the reader reports it (DEC-085 point 1), so a start nobody watches for any more is seen.

So a claiming Task is not ready, and is refused a start, until both have landed, as any Task with an open wait is (DEC-085 points 3 and 8). A claim on a Feature or an EPIC holds back each Task under it before it starts, as an ancestor's wait does (DEC-085 point 1). With DEC-085's checks off, the writer names each wait in the issue's `## Dependencies` section too, so readiness read from the section holds it the same way (DEC-085 point 11).

A claim on a part already built takes neither wait. Where the change that adds the name to an accepted record claims, in its own issue, a part already built (point 4, COR-076 point 4), the issue cannot wait on itself, and no start holds back work already done. It records neither wait, and the writer's warnings of a missing wait (point 3) are expected there.

### 3. One reader reads the lines, and the writer checks them

- **One reader** gives every command that reads claims or watches the `Builds:` and `Watches:` lines of an issue, so the checks and the view of the work read them alike. No command reads a body for them itself.
- **The writer,** whichever command files an issue or edits its body, checks each such line it writes:
  - it refuses, as a hard reject, a `Builds:` line whose point is not in the form of point 1, or that names a capability's record without its capability; a `Watches:` line with no start, or beside a `Builds:` line; and a watch issue given a parent;
  - it warns where the default branch holds no such point as a deferred build owed by an accepted record and the issue records no open wait on an issue other than a watch issue, since a record still proposed is claimed with such a wait (point 2), and a claim with none names nothing that owes a build;
  - it warns where a claiming issue records no wait on a watch issue (point 2).

### 4. A change that makes a deferred build owed is refused while it is unclaimed

Where a change merges into the default branch, the pull request that brings an integration branch in among them, the capability checks it where it puts the change up for review, and again before it merges it, a merge that lands work among them. Each check reads, through the backbone (COR-076 point 4), each deferred build of a record of the project's own that the head holds as owed and the base does not:

- each one named in a record the head holds as accepted and the base does not, a new record among them;
- each name the change adds to a record the base already holds as accepted;
- each one brought back into force, where the change overturns or supersedes whole the record that took it up, overturned it or replaced its record (COR-076 point 4).

A record of the project's own is one of a namespace the project authors (DEC-085 point 9). A deferred build that an artefact marks at the head is built, and owes no claim (COR-076 point 5).

For each, the command lists the project's open issues once, and reads their `Builds:` lines through the reader. **The change is refused, as a hard reject `--force` does not clear, unless an open issue that the change does not close claims each one.** An issue the change closes is not counted, since it is closed once the change lands. The one exception is a name the change adds to a record the base already holds as accepted: there the issue the change closes may claim the point, for a part already built (COR-076 point 4), and point 5 holds its close for the person. The refusal names each unclaimed point with its record and its start. A list of the open issues that could not be read in full refuses the change the same way, since it does not show that each point is claimed.

### 5. A completed close of a claiming issue is held until a mark shows the build

When the capability closes as completed an issue whose `## Deferred builds` section holds a `Builds:` line, it asks the backbone, for each point the lines name, which artefacts other than records mark it (COR-076 point 5). The closes it checks are every completed close it makes:

- **a merge that closes the issue,** as its pull request names it closed ([project-management:DEC-013-branch-and-pr-conventions]). The commands that merge and land a change ask at the change's head and at the default branch's tip, since the artefact that carries the build out may land with the change or may have landed before.
- **a close with no merge** that a user authorises: `manual-completed`, and `cascade-eligibility-close` of a container (DEC-006). The command asks at the default branch's tip, before it closes.

The answer, for each point:

- **Shown built:** some artefact in a state read marks the point. Nothing is held for it. An anchor on the point, with no mark, shows nothing built.
- **Not shown built:** **the close is held.** A merge is held as a `[person]` finding holds it (DEC-055 point 3), and a close with no merge goes on only on the word of the person who authorises it. Where a run may merge on the delegation setting, it holds the merge, which a finding for a person does not (refinement per DEC-109). The command shows the person the point, its record, its start, and each other open issue that claims the point, and a run authorised before the hold was shown stops ready. The person may have the change mark the point first, or go ahead. Their go-ahead ends the duty to claim the point (COR-076 point 4): the point then owes only a mark, and the view of the work lists it as closed as completed, not shown built (point 6).
- **No answer:** where the backbone gives no answer for a point, it is not shown built, and is held the same way, said to be unanswered.
- **No longer owed:** a point the head, or for a close with no merge the default branch, does not hold as owed, overturned whole, taken up by a later accepted record, or in a record superseded whole, is not asked about.

**Several issues may claim one point.** An issue that builds only part of it closes with the point unmarked, since a mark says the point is carried out (COR-067 point 1), and the reviewer of marks checks that one is not written for part of a point. The hold shows the other open claimants, so the person sees what else is planned for the point. Their go-ahead ends the duty to claim, and the point is listed as closed as completed, not shown built, until the change that completes the build marks it.

**What meets no hold.** A close as not planned ends no duty: where it leaves a point that no other open issue claims, the command says so, and the view of the work lists the point as unclaimed (point 6). A close made on the tracker's own page meets no check, since the capability does not make it. The view of the work lists what it leaves by how the issue closed: a completed close shows the point as closed as completed, not shown built, and a close as not planned shows it unclaimed where no other open issue claims it.

### 6. The view of the work lists the deferred builds

The view of the work shows the project's deferred builds too, whichever EPICs it shows, since a deferred build belongs to no EPIC until an issue claims it and a watch issue has no parent. Reading the default branch, through the backbone and the reader, it lists:

- **Each unclaimed deferred build:** owed by an accepted record of the project's own, marked by no artefact, claimed by no open issue, and by no issue closed as completed. Each is shown with its record and point, its start, and each closed issue that claimed it with how it closed, such as not planned.
- **Each deferred build closed as completed, not shown built:** owed, marked by no artefact, and claimed by an issue that closed as completed. Each is shown with its record and point, its start, the issue that closed, and each open issue that still claims it. It stays listed until an artefact marks the point.
- **Each claim that names no deferred build:** an open issue's line whose point the default branch does not hold as a deferred build an accepted record owes, such as a record whose proposing change closed unmerged, or a point overturned or taken up since. A claim whose issue has an open wait on an issue other than a watch issue is left out, since its record may be on its way (point 2). Each is shown with its issue, so a person re-points the line, or closes the issue.
- **Each open watch issue,** with its start and each open claim that waits on it. A watch issue no open claim waits on is said to be so, for a person to close as not planned.

A list of issues that could not be read in full is said above the view as `[partial]`, as any read that is not whole is. A deferred build the backbone gives no answer for is listed as could not tell, never shown built.

### 7. The checks need no key

The checks of points 4 and 5, the refusal to move a watch issue out of Todo (point 2), and the listings of point 6 apply in every project where the capability is installed. Each meets only a name a record gains under COR-076, or a line an issue gains under this record, so no project's existing work is refused or held by them.

## Rationale

**Why a typed line in the issue, not a field in the record.** COR-076 keeps issues out of records, so the mapping lives in the tracker. A typed line is read without guessing, as a wait's is, and stays where the planning changes: replacing the issue that builds a part moves the line, and the record is untouched.

**Why a section of its own.** A claim is no wait, so it does not belong in `## Dependencies`, whose typed lines are waits and whose rest is prose that explains (DEC-085 point 5). Reading one named section, rather than the whole body, keeps a description that quotes a line, or explains a build, from reading as a claim, and gives a person one place to look for what an issue builds or watches.

**Why the anchor's form, with the capability always named.** The form already names one point of one record, and resolves through the same lookup. An issue may sit in a tracker beside records of several capabilities, so a bare `DEC-NNN` names no single record there. Requiring the capability for a capability's record makes each line resolve alone.

**Why the claim waits on the record's issue.** The claim is filed while its record is proposed, so its line names a record not accepted, which DEC-085 point 7 flags unless a wait names the issue that proposes it. The wait is also true: the build rests on a record that has not landed, which is what a wait records (DEC-085 point 9). Leaving `Builds:` lines out of the flag instead would leave a claiming Task ready while its record could still be refused.

**Why the start is a wait on a watch issue.** Readiness already reads waits, through one reader, in every command that hands out work. A start is evidence, an event or a need, which no issue's work brings about, so a watch issue gives it an issue to wait on, closed by the person who finds it holds, as a person judges any evidence. A new state for a claim whose start has not come would need every reader of readiness taught it, and would say nothing a wait does not.

**Why a watch issue stays in Todo, with no parent, and names no record.** A watch issue holds no work to do: scheduling or starting it would put it in a pool for a worker who has nothing to build. With no parent, no cascade closes it when the work around it closes, and it shows in the view of the work apart from the steps, where its claims are. Naming no record keeps it free of the flag on records not accepted, so it waits on nothing; the record and its point are named by the claims that wait on it.

**Why the writer only warns of a point the default branch does not hold.** The issue that claims a build is filed before the record is accepted, while the record is still proposed on a branch. Refusing a line for a point not yet on the default branch would refuse the claim COR-076 asks for at that moment. The check of a change that makes a build owed (point 4) catches a claim that does not match, since it reads the record the change accepts, and the view of the work lists one left dangling (point 6).

**Why the checks run where a change is put up for review and merged.** That is where DEC-085 point 9 already checks what a change makes accepted. Checking before review finds an unclaimed promise while the change is still worked on; checking before the merge finds one a later commit brought.

**Why a change that brings a build back into force is checked too.** Overturning the record that took a point up, or that overturned it, makes the point owe a build again, as if newly accepted (COR-076 point 4). Checking only new acceptances would let such a point stand owed with nobody planning it.

**Why the change that makes a build owed is refused, and the completed close is held.** A record accepted with an unclaimed promise is the case COR-076 exists to stop, and an open issue is easy to file before the merge, so the refusal costs one filing. Whether a closed issue built its part is a judgement: the issue may have built part of it while another claims the rest, or the part may be built with no artefact yet marking it. A person decides that, so the close is held for them rather than refused.

**Why the go-ahead ends the claim.** COR-076 point 4 has it so: the person shown that nothing marks the point has judged the part built, and a new issue would plan work they judged done. The point stays listed in the view until a mark comes, so the judgement is never read as proof.

**Why the capability's own closes with no merge are held too.** A `manual-completed` close and a cascade's close are made by the capability, on a user's word, so showing the point to that user costs nothing and asks the judgement the hold exists for. A close made on the tracker's page is the only one the capability does not see, and the view of the work lists what it leaves.

**Why a read that is not whole refuses the change that makes a build owed.** Running the check again once the tracker answers costs a moment, while a hold would ask a person to merge a promise that nothing showed claimed, the failure the check exists to stop.

**Why only a mark shows the build.** COR-076 counts only a mark, since an anchor may sit on a page that only plans the part, and would release the hold from the day the page is written. Where nothing answers which artefacts mark a point, every completed close of a claiming issue is held, which asks a person to look at each; such closes are only those of issues that claim a deferred build, and so are few.

**Why the view of the work carries the listings.** An issue can close without the capability, on the tracker's page, and no check sees it; a record proposed and then dropped leaves its claims naming nothing; and a watch issue nobody reads is a start nobody sees hold. The view of the work is where a person reads what remains of the project's work, so a promise that has lost its issue, one closed and not shown built, an issue that has lost its promise, and a start still watched for show there beside the work that is planned.

**Why no key.** DEC-085's key protects work a project already has, which its checks would hold. These checks read only names and lines that did not exist before this record and COR-076, so nothing already filed or accepted meets them. A project that keeps no artefact in a declared place can write no mark, so each completed close of a claiming issue is held and each such build stays listed. That is the right answer for it: nothing in its files shows the part built, so a person judges each, and the listing is bounded by the deferred builds its records name, as COR-067 lists every point of such a project as debt. A key that switched the hold off would let a claim close with nobody looking whether the part was built.

### Alternatives considered

- **The record names the issue, and the capability checks that it is open.** Rejected by COR-076: a record holds no state of the planning.
- **Claims as a tracker link, such as a label naming the record.** Not taken. A label names no point, and a project's labels are shared vocabulary. A line names the point exactly, and the reader of waits shows the shape works.
- **`Builds:` lines in the `## Dependencies` section, or anywhere in the body.** Not taken, as "Why a section of its own" says.
- **An anchor on the point releases the hold.** Rejected by COR-076 point 5, as "Why only a mark shows the build" says.
- **Leave `Builds:` lines out of DEC-085 point 7's flag.** Rejected, as "Why the claim waits on the record's issue" says.
- **A state of its own for a claim whose start has not come.** Not taken, as "Why the start is a wait on a watch issue" says.
- **The scheduling gate is the start:** the claim sits in Todo, and the person who schedules it judges that the start holds. Rejected. Scheduling records a choice to do the work now, made for many reasons, such as planning a batch, and nothing at that gate names the start or asks whether it holds. A claim scheduled for another reason would start before its start, and a start nobody is asked about is never watched for. A watch issue names the start, is closed on the evidence, and holds the claim through the waits every command that hands out work already reads.
- **Refuse the completed close.** Rejected: whether the part is built is a judgement, as point 5 says, and a refusal would push an author to write a mark only to pass it.
- **Check only the change that makes a build owed.** Rejected: an unclaimed promise accepted is the failure COR-076 names, and a close that leaves a build unbuilt goes unseen until someone reads the view.
- **A key for the checks.** Rejected, as "Why no key" says.
- **A command of its own for the listings.** Not taken. A person reading what remains reads the view of the work, and a listing nobody runs finds nothing.

## Implications

**This change lands this record, and builds nothing.** Each build below is work of its own, which waits on this change, and those that read a deferred build's name wait also on the decision-record specification giving the name its field (COR-076 point 2).

- **The capability's specification** documents the `## Deferred builds` section with its `Builds:` and `Watches:` lines beside the typed waits, the claim's waits and the watch issue, the checks of a change where it is put up for review, merged and landed, the hold on completed closes with and without a merge, and, in "The ladder of the work", the listings of point 6, shown after the steps and before the legend.
- **The reader** of the section's lines is one seam, shared by the writer, the checks and the view of the work. It reads which deferred builds are owed, and which artefacts mark a point, through the backbone's reading commands (COR-076 Implications), and reads no record or artefact itself. Where those commands give no answer, it answers that no point is shown built.
- **The writer's checks** of point 3, and the refusal to move a watch issue out of Todo, join the commands that file, edit and move issues.
- **The commands that close issues** with no merge, the `manual-completed` close and the cascade's close, hold a completed close of a claiming issue as point 5 says.
- **The skill that files issues** files the claim: for a record that names deferred builds, it files or names the claiming issue with its `Builds:` line, its wait on the record's issue and its wait on a watch issue, filing the watch issue where the start has none. The issue templates show the section as optional.
- **The build is a surface change of the capability.** It adds a section and lines an issue may carry, refusals and holds on merges and closes, a refusal to move a watch issue, and listings in the view of the work, so the change that builds it declares it so.
- **This capability's own records** that commit to build later gain their names under COR-076 as changes touch them, each with an open issue that claims it. [project-management:DEC-025-parallelization-primitive] was converted to points first (COR-058 point 9); its lanes, named a deferred build, are overturned by the record that catches a clash between changes before review and before merge, [project-management:DEC-090-clashes-caught-before-review], so they owe nothing (COR-076 point 4).
- **No migration.** An issue body gains an optional section, and no installed state changes shape.
- **No accepted record is edited** by this record.
