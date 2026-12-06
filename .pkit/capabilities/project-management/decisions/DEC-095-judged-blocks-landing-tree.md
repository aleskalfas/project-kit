---
id: DEC-095
title: A judged block reads its document in the tree the change would land, and a clash of two blocking lines goes to the person
status: proposed
date: 2026-12-06
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a judged block judges a change against a document's blocking line. A reviewer given the means to build the tree the change would land, its head merged onto the base its brief gives, reads that document there; a reviewer given none reads it at the base, as before. An edit the change makes to a document the project writes, such as its conventions, counts only once a person accepts it, by a comment in a fixed form on the pull request that names each file and its content at a head. So no change chooses for itself what blocks it, and the edit and the code resting on it still land in one pull request. That comment, or a change to a file the reviewer read, makes the reviewer's verdict stale, so the next review reads it, and the landing command merges the change only once each such edit is accepted. Where a change can follow one blocking line only by breaking another, and nothing settles which holds, the builder asks the person, as a decision question, rather than contesting the block.

Say a project's conventions mark as blocking the line "a module's name says what it holds", and a pull request rewords it to add "save `util`, which holds the helpers the commands share", with a new helper in `util`. The reviewer reads the merge onto the base. No acceptance names the conventions file, so it reads the line as the base holds it, and its judged block on the helper stands, naming the edit. The person reads the file and posts the acceptance, naming it with its content at the head. That makes the verdict stale, and the next review reads the reworded line and blocks no more. Had nobody accepted it, the change could not land.

## Context

A judged block is a `[block]` finding that judges a change against a line a document marks as blocking, where seeing the break takes a reading ([project-management:DEC-091-judged-blocks] point 1). DEC-091 point 1 judges it against the document as it stands at the change's base. The builder may contest it, saying why the change does not break the line, and the person who authorises the merge rules (DEC-091 points 2 and 3).

The documents a judged block reads are, for the most part, the pages of good practice and the project's conventions. [software-engineering:DEC-013-pages-by-kind-of-software] point 3 has software-engineering's builder and reviewers read those, for every block they raise, in the merge of the change's head onto its base, with an edit the change makes to a file the project writes counting only once a person accepts it. Judged at the base while every other block is judged in that merge, a builder that followed an edit the person accepted would meet a judged block on the line the edit settles.

[project-management:DEC-028-agent-as-approver-paths] keeps a verdict fresh until the author changes something its reviewer checks, and scopes some approvals to code, so that a Markdown fix leaves them standing ("Stale-verdict handling"). Both assume that a verdict depends on the change's code alone. Read in the merge, it also depends on the documents the change edits, and on whether a person has accepted those edits.

[software-engineering:DEC-013-pages-by-kind-of-software] point 6 also has two blocking lines that the order of its pages leaves equal go to the person, since the builder can follow only one. Under DEC-091 a builder answers a judged block by fixing it or contesting it, and the build command's decision questions name no such clash ([project-management:DEC-063-task-builder] point 6). project-management decides these for its own records. A record replaces only a record of its own id-space (the decisions README, "Statuses"), and a point is overturned in part the same way, as DEC-091 overturned DEC-028 and DEC-050.

## Decision

**A reviewer given the means to build it judges a judged block against its document in the merge of the change's head onto the base its brief gives. An edit the change makes to a document the project writes counts there only once a person accepts it, by a comment in a fixed form naming each file and its content at a head, and the landing command merges the change only once each such edit is accepted. That acceptance, or a change to a file a verdict's reviewer read, makes the verdict stale. Where a change can follow one blocking line only by breaking another, and nothing settles which holds, the builder's step is a decision question to the person, never a contest.**

### 1. The tree a judged block reads

- **The merge onto the base its brief gives.** A reviewer given a means to build the tree a change would land judges a judged block against its document as it stands in the merge of the change's head onto the base its brief gives, which its verdict names (DEC-028, "Stale-verdict handling"). That is the tree the change would land, as near as a review can read it. software-engineering's reviewers have such a means for the pages and the conventions they read ([ADR-114](../../../../tech-docs/architecture/decisions/ADR-114-pages-by-kind-reach-agents.md) point 6).
- **A reviewer given no such means,** such as another capability's, a project's own, or a remote reviewer whose setup gives none, judges a judged block against its document at the change's base, as DEC-091 point 1 has it, and reads an edit the change makes to that document with the rest of its diff.
- **The base where no brief gives one.** A reviewer started outside `review-pr`, or a remote reviewer whose verdict's marker carries no base, takes the base branch's tip as its clone holds it, as a builder does. Whoever sets up a remote reviewer gives it the means and its base, as they have it write the finding tags (DEC-028, "What a reviewer tags").
- **What the project writes, and what it receives.** A document the project *receives* arrives as a copy, written by a sync from the methodology's source or pulled whole from the source a capability is pinned to: it is a file that the methodology's predicate for synced copies, `is_synced_copy`, answers true for (the lifecycle README, "The ownership predicates"). Every other document the project *writes*: its conventions corpus, a page it lists of its own, and, in a project that authors a capability, that capability's pages.
- **An edit to a document the project writes counts once accepted** (point 4). Until then the reviewer reads the document as the base holds it, so a block the edit would lift stands, and the finding names the edit as waiting for the person's acceptance where the reviewer sees that it would lift it. Authorising the merge accepts no edit.
- **A document the project receives** is read as the merge holds it.
- **A conflict in a file the reviewer reads.** The reviewer withholds its approval, naming the conflict, as for a change it cannot read. A conflict in a file it does not read leaves it a tree to read. The change takes in its base, as [project-management:DEC-064-base-merge-named] names that merge for a conflict.
- **A base that moves after the review is not re-read.** A clean merge of the base keeps a verdict fresh (DEC-028), so a document the base tightens after the review is read by no reviewer of this change, as when the document was read at the base.

### 2. A clash of two blocking lines is a decision question, never a contest

- **A clash.** A change meets a clash where it can follow one blocking line only by breaking another, and no line or entry of the documents its reviewers read settles which holds.
- **The builder asks.** It names the clash, both lines and the files, as a decision question to the person ([project-management:DEC-063-task-builder] point 6). It does not contest the block on the line it breaks: a contest says the change does not break the line (DEC-091 point 2), and here it does. A builder that holds its change breaks neither line contests the block as DEC-091 point 2 has it.
- **The answer is carried by the documents.** What the person's answer becomes, and how a reviewer of a later head reads it, is for the record that has its reviewers judge by those documents to say. For the pages and the conventions software-engineering's agents read, [software-engineering:DEC-013-pages-by-kind-of-software] point 6 says it.
- **The answer's form.** Where that record writes the answer as an entry in a file the project writes, the answer is posted on the pull request only at the person's word, in this form, the audit marker on a line of its own ([project-management:DEC-049-audit-journal-model]):

  ```
  <!-- pkit-audit -->
  Clash answered: <the path of the file the entry goes in>
  <the entry, word for word>
  ```

  It accepts that file at any head where the file differs from the base's only by that entry, word for word (point 4). Under the build command, the command posts the person's answer so, as it posts a ruling (DEC-091 point 2). <!-- decision 3 -->
- **A block no answer clears.** Where the person's answer leaves a block standing that no document can lift, such as one on a break a reviewer's own definition holds, the person's ways out are a change built another way, or the override of that reviewer at the merge ([project-management:DEC-050-per-reviewer-override]), their own act, which binds that merge alone (DEC-050 point 3). The landing command passes no reviewer on such an override, so that merge runs through `done-work` and skips the list of answers ([project-management:DEC-055-pr-lists-answers]), the checks at the landing ([project-management:DEC-089-landing-checks-slot]) and the check of the merge, the steps DEC-091 point 5 keeps for a ruling.

### 3. The fix round and the worker's loop carry both

- **A clash a builder names** goes to the person as a question, from whoever runs the fix round. A worker that builds in its own session asks the person itself. The change waits on the person, not on its builder.
- **A block waiting on a person's acceptance.** A person's word stands behind an answer to a clash, an edit the Task's body asks for, and an edit a person wrote in the change, and a walking skeleton's entries wait on a person by their own record ([software-engineering:DEC-004-skeleton-conventions-in-corpus] point 3, [project-management:DEC-060-foundation-before-slices] point 2). Where a block's finding names an edit waiting for acceptance that is one of these, the change waits on the person, and no fix round carries the block. The change names which word stands behind the edit, and where it lies.
- **Any other such block** a fix round carries as any block, and the builder fixes its code, dropping its edit. So the builder drops only an edit it wrote on its own initiative. A person who refuses an edit they stood behind says so, and the next fix round then drops it too.

### 4. An acceptance is a comment in a fixed form

- **Its form.** A person accepts a change's edits to documents the project writes by a comment on the pull request in this form, the audit marker on a line of its own (DEC-049):

  ```
  <!-- pkit-audit -->
  Edits accepted at <head>:
  - <path> <blob>
  ```

  with one line for each file. `<head>` is the commit the person read, and `<blob>` the file's content at that commit, or `none` where the change removes the file, each by its full object name.
- **Posted only at the person's word,** by the person or by whoever they tell, never on an agent's own reading, and never on a caller's relay of it.
- **A file, whole.** It accepts each file it names, whole, as that content holds it. A file whose content at a later head differs is unaccepted at that head, so a file a fix round edits is accepted again. A file holding an edit the person does not accept goes unnamed, and the change brings that file back to the base, or waits.
- **One carrier, which a record may add to.** The comment, with the answer to a clash (point 2), is the one carrier of an acceptance that project-management's review and landing read. The record that has its reviewers judge by a document may ask more of an acceptance, such as a status the document keeps, and never less. Where two records ask different things of one document, an edit to it counts only once it meets both.
- **A person's own edit** binds only once accepted so too. A person who writes an entry in their own pull request still posts the comment.
- **A head from elsewhere** ([project-management:DEC-067-heads-that-start-programs] point 1): an acceptance or an answer posted by the account that wrote the head counts for nothing.
- **No security boundary.** Where every clone works under one account, a comment's author does not prove who accepted. Like the rulings of DEC-091 point 4, this catches mistakes.
- **Read by every reviewer given the means.** `review-pr`'s brief names where the acceptances and the answers are, and the reviewer gives them to its means of building the tree.

### 5. A verdict goes stale on a file its reviewer read, or on an acceptance after it

- **The verdict names what its reviewer read.** A reviewer given the means names in its verdict each file of the documents it read in the merge, and among them each file the project writes that the change edits.
- **A change to a file it read.** A verdict goes stale where the author's changes since its head (DEC-028, "Stale-verdict handling") touch a file it names as read, whatever floor scopes the reviewer. So an approval does not outlive an edit that tightens what binds the code, such as an entry, a kind declared or a page's text.
- **An acceptance after it.** A verdict goes stale where an acceptance or an answer to a clash is posted after it, and the verdict either withholds approval or names as read a file that acceptance names. So the next `review-pr` runs the reviewer again, and the person's acceptance reaches the review with no `--force`.
- **A verdict that names nothing read** keeps the freshness DEC-028 gives it.

### 6. The landing command merges only accepted edits

- **The check.** The landing command merges a change only where each file that a verdict standing for its head names as the project's own edit is accepted at that head, by an acceptance or an answer to a clash (point 4). Otherwise it stops, as waiting on the person's acceptance, naming each such file, never as a change to hand back to its builder.
- **So no unaccepted edit lands through it,** and none binds the changes after it unaccepted. A merge through `done-work` on its own or another merge command checks nothing, and nor does a verdict that names nothing read, so an edit landed so binds the changes after it from the base, accepted by nobody.
- **The cost.** Every edit to a file the project writes that a reviewer reads waits for a person's explicit acceptance before its change lands, a person's own edits and a first declaration among them.

## Rationale

**Why the merge onto the base the brief gives.** A change lands onto the base, so what judges it is the base's documents with the change's own edits. Judged at the head alone, a convention the base tightened after the branch was cut would go unread. Judged at the base alone, an edit the person accepted would bind only the changes after it, so the edit and the code resting on it would land in two pull requests where one does. The merge gives one tree, the one software-engineering's agents read, so an objective block and a judged block on one change read the same documents. A reviewer needs the base as a commit, since its clone's base branch may lag or point elsewhere, so the brief gives it. A base that moves after the review is a gap this record does not close: DEC-028 keeps a verdict fresh over a clean merge of the base, as it did when the documents were read at the base.

**Why only a reviewer given the means.** Building the merge and reading each unaccepted edit at the base takes code, and only software-engineering's query does it today, for its own documents. A rule for every reviewer would bind readers with no way to keep it. A reviewer given none reads at the base, which DEC-091 decided and which still errs toward the block.

**Why an edit counts only once accepted.** A blocking line binds because the document's owner chose it (DEC-091, "Why never the reviewer's own definition"). An edit no person accepted is its author's choice, so letting it bind would let a change choose what blocks it. The person's acceptance is an act within the change, so it costs no second pull request. Read as not made until then, an unaccepted edit errs toward the block. By role, the conventions the reviewers judge by and what a project receives are on [pkit:COR-072]'s floor (point 7), so once the methodology declares the floor's files with these among them, a change to one waits for a person at its merge at every level. At ask, the only level project-management offers, a person authorises every merge anyway, so the floor adds nothing there, and what holds an edit in its own change is the acceptance alone.

**Why the predicate for synced copies sorts received from written.** A copy is what a sync or a pinned source writes, and it changes only by an install, an upgrade or an uninstall, never by a line the change's author writes. Everything else someone in the project writes. The predicate for what the methodology manages would count the pages a capability's own source repository authors as received there, so a change in that repository could soften a page and rely on it unaccepted. The predicate for synced copies answers false there, since that tree is what a sync copies from.

**Why a comment in a fixed form.** The change's description is written by its author, a fork's among them, and an agent that edits the pull request's body can drop or reword a person's line unseen. Nothing there ties the words accepted to a head, no reviewer is pointed there, and no command can read prose. A comment carrying the audit marker, posted only at the person's word, names each file and the content accepted, as DEC-091 point 4 keeps a ruling. A reviewer and the landing command compare content mechanically, so an acceptance of an earlier head never passes for a later one, and the author of a head from elsewhere cannot accept its own edits.

**Why a file whole.** A reader reads a file whole. Accepted edit by edit, a file with one edit accepted and another not would be read either with the accepted edit dropped or with the other kept. Accepted whole, by its content, there is nothing to apply in part.

**Why the answer to a clash accepts its entry.** The person gave the entry's words, so an entry that matches them word for word, in a file that differs from the base's only by it, asks nothing more of them. The match is mechanical, so no account of an agent's stands between the person's words and the file. <!-- decision 3 -->

**Why a verdict goes stale on a file it read, and on an acceptance.** A verdict read in the merge depends on the documents it read and on which edits a person accepted. Kept fresh by DEC-028 alone, an acceptance would never reach the reviewer, since it changes no commit, and the change would sit held until someone ran `review-pr --force`. An approval scoped to code would outlive a later edit that tightens what binds that code, such as a kind declared, so the code would land unjudged against what judges it. The verdict names what it read, so the rule needs no list of documents of its own.

**Why the landing command checks every edit.** Were an edit with no block waiting on it free to land unaccepted, authorising the merge would accept it for every change but its own: a change could add an entry its own code does not need, and the next change could rest on it with no person ever reading it. Holding the merge until each edit is accepted closes that, as DEC-060 point 2 holds a skeleton's change for its entries. The cost is an explicit acceptance on every such edit, even where nothing rests on it in its own change.

**Why a builder drops only an edit of its own initiative.** An edit a person asked for, wrote or answered with is waiting for their acceptance, not wrong. A fix round that dropped it would undo the person's word, and would make the one pull request this record keeps work only where the person accepted before the first review. A walking skeleton's entries are pending by their own record until the person accepts them.

**Why a clash is a question, not a contest.** A ruling settles one finding on one line. Upheld or not, the fix that follows one line breaks the other, whose block is a new finding, so the clash would come back for a second ruling. A decision question says which line holds, so it settles the pair.

**Why the override is the way out of a block no answer clears.** An answer can only change what a document says. A reviewer that blocks on its own definition, such as on a security defect, is not moved by any document, and only the person may judge it wrong for this change. The per-reviewer override is that judgement, given at the merge and audited. It runs through `done-work`, so the person who takes it gives up the landing command's steps for that merge.

### Alternatives considered

- **DEC-091 point 1 refined in place by software-engineering's record, to read at the head any document a record has its readers read there.** Rejected: it decides otherwise than DEC-091, and project-management's rule would change with any record of any component that said so.
- **The head alone.** Rejected: a convention the base tightened after the branch was cut would not be read.
- **The base, as DEC-091 had it, for every reviewer.** Not taken: an accepted edit and the code resting on it would land in two pull requests, and a judged block would read a tree the change's other blocks do not. It stays for a reviewer given no means.
- **The merge for every reviewer.** Rejected: a reviewer with no means to build it could not keep the rule (Rationale).
- **An unaccepted edit binding, with the reviewer reporting each edit the change's code relies on as a `[person]` finding.** Rejected: a `[person]` finding cites an accepted rule (DEC-028, "Finding tags"), and whether code relies on an edit is a judgement of what would block without it, which passes unseen where the reviewer misses it.
- **The acceptance written in the change's description.** Rejected: the change's author writes it, it ties no words to a head, and no reviewer or command reads it (Rationale).
- **An acceptance of each edit within a file.** Rejected: a reader would have to apply part of a file (Rationale).
- **The answer to a clash, then an acceptance of the same words.** Not taken: the person would be asked twice for words they gave (Rationale). <!-- decision 3 -->
- **DEC-028's freshness left as it stands.** Rejected: an acceptance would never reach the reviewer, and an approval would outlive an edit that tightens what binds the code (Rationale).
- **An edit no block waits on landing unaccepted, to bind the changes after it.** Not taken: authorising the merge would accept it for every change but its own (Rationale).
- **Every block that names an edit waiting for acceptance carried to the builder, who drops the edit.** Rejected: a fix round would undo a person's word and a skeleton's entries (Rationale).
- **A clash contested as a judged block.** Rejected: a ruling settles one finding, and the clash returns on the other line (Rationale).

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record, their words shown first ([pkit:COR-066] point 5):
  - **[project-management:DEC-091-judged-blocks]** takes a *Partially superseded by DEC-095* line: a reviewer given the means to build the tree a change would land judges a judged block against its document in the merge of the change's head onto the base its brief gives, an edit the change makes to a document the project writes counting once a person accepts it. It names as overturned point 1's "A judged block judges the change against the document as it stands at the change's base", for such a reviewer. Point 1 stays as it stood.
  - **DEC-091 point 2,** a refinement: its "A builder fixes every other `[block]` finding, as before." reads "A builder fixes every other `[block]` finding, save one it can fix only by breaking another blocking line, which it names to the person as a decision question and contests on no such ground, and one that waits on a person's acceptance of an edit a person's word stands behind (refinement per [project-management:DEC-095-judged-blocks-landing-tree] points 2 and 3)."
  - **[project-management:DEC-063-task-builder] point 6,** a refinement: its decision row adds "a clash of two blocking lines", with the same pointer. The build contract's version stays (point 2), since a builder that never names a clash builds as before.
  - **[project-management:DEC-028-agent-as-approver-paths]** folds DEC-095 into its *Partially superseded* line. That line names as overturned, in "Stale-verdict handling": its "A verdict stays fresh until the author changes something its reviewer checks.", for an acceptance or an answer posted after the verdict; the `touches-code` bullet's "A Markdown fix leaves `code-reviewer`'s and `security-reviewer`'s approvals standing.", for a file the verdict names as read; and the `CHANGES_REQUESTED` bullet's "While a `CHANGES_REQUESTED` is fresh (nothing changed since, or only clean merges of the base), `review-pr` does not re-run its reviewer", for a verdict an acceptance or an answer postdates. Each passage stays as it stood, and the rest stands, its finding tags among it: a `[person]` finding still cites an accepted rule.
- **The pm skill,** in this change once this record is accepted: the fix-round rule of `transition-state`'s review step, and the step of `work-loop` for a verdict that asks for changes, bring a builder's named clash to the person, leave to the person a block waiting on the acceptance of an edit a person's word stands behind, post an acceptance or an answer to a clash only at the person's word and in its form, and run the review again once one is posted (points 2 to 5). This change declares project-management's changeset for it.
- **project-kit's own `CLAUDE.md`, "Builders",** in this change once this record is accepted: the coordinator brings a builder's named clash to the person, posts their answer and their acceptance only at their word, in their forms, and carries in no fix round a block waiting on a person's acceptance (points 2 to 4).
- **A Task under project-kit#3628,** citing this record and declaring its changeset:
  - `review-pr`'s brief gives the base commit it stamps in the verdict, and makes sure that commit is present in the reviewer's clone before the reviewer runs. It says that a reviewer given the means reads a judged block's document in the merge onto that base, reads an edit no acceptance covers as not made, and withholds approval on a conflict in a file it reads; it names where the acceptances and the answers to a clash are; and it has the reviewer name in its verdict the files it read and the project's own edits among them (point 5).
  - Every command that judges whether a verdict stands applies point 5.
  - A command posts an acceptance and an answer to a clash in their forms. Until it does, whoever the person tells posts them with the command that comments on a pull request.
  - The landing command checks point 6. Until it does, the person who authorises the merge checks that each such edit is accepted.
  - This capability's README, "Findings a person judges".
- **[software-engineering:DEC-013-pages-by-kind-of-software] and [ADR-114](../../../../tech-docs/architecture/decisions/ADR-114-pages-by-kind-reach-agents.md)** are accepted with this record, and nothing rests on any of the three until all are.
- **No migration:** no file a project owns changes.
