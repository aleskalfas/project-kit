---
id: DEC-101
title: One mechanism writes and reads every note the capability's commands read in the tracker
status: proposed
date: 2026-12-11
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** project-management's commands leave small notes in the tracker that they read back later: hidden lines in comments, regions in issue and pull-request bodies, and marks in label descriptions. Many forms are in use, each read by its own code. This record decides that one mechanism writes and reads all of them: one grammar for every new note, one parser, a writer for each kind, and one set of checks. Notes already on GitHub are never rewritten and keep being read, and each writer keeps writing exactly what it writes, save two named additions. Each new kind of note is born in the one grammar.

The mechanism also decides three things every reader had decided apart. A comment counts as the person's decision only from the reading account or an account with write access, and, for what the person's own words grant, only unedited and not hidden: one shared check, which every reader of a person's decision calls. A note copied or quoted into another comment never counts. A note this copy of pkit cannot read, usually one a newer pkit wrote, never lets anything through that its absence would not. So a few notes already posted stop counting: a go-ahead for a held change that was edited, hidden or posted from an account without write access, an idle bypass inside fenced code or quoted, and a ruling posted with the free-form comment command. A check that only reads lists each at upgrade, so the person can post it again first.

Say the person answers "run the build again" on the trip planner's Task "Cache flight prices", and the planner's clone, working under another account, reads it: the person has write access, so the answer counts, and the build runs once. A friend with read access who types the same answer counts for nothing. An agent's free-form note carrying the same hidden answer is refused when posted. A later pkit's note on the Task that this copy cannot read holds the build back until the clone upgrades, rather than letting it start.

## Context

The capability's commands read their own earlier output back from the tracker's text: an ownership claim from a comment ([project-management:DEC-044-audit-log-facility]), a state issue's marker ([project-management:DEC-058-state-issues]), an owner summary in a body region ([project-management:DEC-086-owner-summary]), a reviewer's verdict ([project-management:DEC-028-agent-as-approver-paths]), a person's word letting a held change go first ([project-management:DEC-090-clashes-caught-before-review] point 7), and others. Each form grew with its feature, and each has its own reader with its own rules on placement, versions, unknown fields and whose comment counts. Only the audit-log facility has a shared writer and parser.

Accepted records now add notes that grant something on the person's word: an answer that lets a build run again ([project-management:DEC-099-stuck-tasks]), a ruling that lets a judged block pass ([project-management:DEC-091-judged-blocks]), and a step back made ([project-management:DEC-097-step-back]). DEC-099 point 6 has every such record read through "the checks of the mechanism for machine-read notes against a record forged in, or quoted from, another comment", and orders its whole build after those checks; [software-engineering:DEC-014-design-round-limit] point 5 counts a person's answer "only as the tracking role counts" it. No record yet decides that mechanism.

Three facts shape it:

- **Every clone may post as one account** ([project-management:DEC-078-one-actor-per-act]), so a comment's author cannot tell the person from an agent, and an agent's free-form note can carry any hidden line.
- **No copy of pkit can be made to upgrade at once.** Each checkout runs the code it has checked out, so an older reader meets what a newer writer posts, and a note already posted is read for as long as its issue is.
- **GitHub's association of a comment's author does not prove write access** (DEC-058, Implications): an organisation member or a collaborator may hold read access only.

The person chose, in this order: every note through one library, existing notes keeping their text save named additions, and new kinds in one grammar; one shared check of whose comment counts, built on the write check state issues use, with no switch, which the clash reader moves onto too; an unreadable note judged by what its reader decides, never widening it; edits and hides voiding only what the person's own words grant, and a named way out of every hold; and, at upgrade, a read-only check and a step that only warns.

## Decision

**The capability writes and reads every note its commands read in the tracker through one mechanism, which keeps the text of every note already posted, decides in one check whose comment counts as the person's decision, never counts a note copied or quoted into another comment, and never lets a note a copy cannot read widen what its reader lets happen.**

### 1. One mechanism for every machine-read note

- **What it covers.** A *machine-read note* is text the capability writes into the tracker and one of its commands reads back to decide or show something: a hidden line in an issue's or pull request's comment or in a native review's body, a region of an issue's or pull request's body, and a mark in a label's description. The *mechanism for machine-read notes* is the one library through which the capability writes and reads them: one grammar, one parser, a writer for each kind, and the checks below. Every command of the capability that writes or reads such a note goes through it.
- **What stays as it is.** Lines a person types or reads, such as a typed wait in a body ([project-management:DEC-085-issue-waits]), the `Approved` line, the verdict's first line and a finding's tag, stay visible text, read as they are. Label names stay as they are. The backbone's channel for reports to the upstream project keeps its own marker and reader: it lives in another repository, grants nothing, and the backbone imports no capability.
- **Each reader still decides.** The mechanism offers the grammar, the parser and the checks. What a note means, and whether a command acts on it, stays with the code that reads it for its feature, as the ownership seam judges a claim (DEC-086 point 8). Where the architecture puts the library is [pkit:ADR-119]'s to decide.

### 2. One grammar, and how it may change

- **A stamp.** A *stamp* is one hidden line, alone on its line and outside fenced code, that names its kind and the kind's version and carries the note's fields as values the grammar encodes. Its spelling, `<!-- pkit:<kind> v=<n> field=value … -->`, is the registry of kinds' to hold (ADR-119 point 3); the prefix is reserved in tracker text only, since other capabilities use similar markers inside their own files.
- **Events are event types.** A note that records something that happened on an issue or a pull request is an event type of the audit-log facility's stamp (DEC-044 point 2), as the ownership events are, not a stamp of a kind of its own: an older copy's reader already passes by an event type it does not know, while moving an existing event into a kind of its own would hide it from every older copy. One audit stamp is written per comment, and the comment's kind marker is still written beside it ([project-management:DEC-052-comment-house-style]).
- **A label's mark.** A label's description cannot hold a hidden line, so a mark there takes the grammar's one visible form, `(pkit:<name>=…)`, which the mechanism reads alone.
- **Versions.** A kind's version changes only for a change of grammar or meaning, never for an added field, which readers that do not know it pass by. Until no copy that writes runs code older than the holding release (point 6), a new version hides the note from those copies, so it is not taken ([pkit:ADR-108] point 3).
- **Names never change, and never repeat.** A kind keeps its name for good; a rename is a new kind that reads the old as its earlier form. A new event type never takes a name any kind or event type already uses, since an older reader filters by name and would read it as the old one. A kind another capability declares (point 9) carries that capability's name as the prefix of its type, so it can never take one of this capability's.
- **What grants is frozen.** No release adds, drops or respells a hidden line in a kind of note that grants something (point 5); its visible lines may change. Otherwise a reader that checks those lines would refuse what a later release writes. A change there is a new kind.

### 3. Existing notes keep their form, and every new kind is born in the grammar

- **Nothing posted is rewritten.** An edit would change what others wrote and when, and turn every reader that trusts only unedited comments against the note. Every form a released pkit wrote is read for as long as an issue can be read. A kind whose notes only matter for a while, such as an idle bypass or a clash's go-ahead, may drop its reader of an earlier form once a read-only scan shows no open issue or pull request carries it.
- **Every existing reader and writer moves onto the mechanism.** Each writer then writes the same text as before, byte for byte, save two additions, named here so none other slips in:
  - **a stamp added** to the three audit writers DEC-044 point 5 re-expresses as events, beside their present lines, as the event types `promote`, `assignee-handoff` and `gate-bypass`;
  - **`<!--` escaped** in words a person or an agent typed that a command embeds in its own note (point 7).
- **A move that changes what a reader counts is a behaviour change,** named in its own change with its own changeset, never inside a move that keeps behaviour. Six are decided here:
  - the clash reader's, which takes the shared check and the frame check (points 4 and 5);
  - the idle-bypass reader's, which takes the frame check (point 5);
  - the build hand-back reader's, which holds on a note it cannot read (point 6);
  - the ownership fold's, which takes the narrow quarantine (point 5) and reads a stamp it cannot read as point 6 has it;
  - the state-issue fold's, likewise;
  - the reviewers' brief, which hands a reviewer only the rulings the landing command counts (point 7).

  Any other reader that comes to read a note it cannot read otherwise than it did, by point 6's category, changes behaviour too, and is named so in its own change.
- **Every new kind is born in the grammar,** among them the records of each build ([project-management:DEC-063-task-builder] point 1), the records of escalations, answers, tellings, waits and steps back (DEC-099 points 1 and 6, DEC-097 point 2), and contests and rulings (DEC-091 points 3 to 5). The build hand-back's stamp, which checkouts already read, is written exactly as they read it. A new kind leaves every earlier note read as before, so it owes no `migrate` step.
- **The verdict's marker is read for good,** whatever later form a verdict takes, since reviewer bots that no release reaches write it (DEC-028).

### 4. One shared check says whose comment counts as the person's decision

- **The check.** The mechanism offers one *decision-author check*, with no switch. For a comment it reports three facts: the author's *standing*, *trusted* where the author is the account that reads, as the backbone's comparison of accounts tells it ([pkit:ADR-094] point 3), or an account with write access as DEC-058's write check judges it (a member, where the membership gate is closed), a *stranger* where it is neither, and *cannot tell* where the read that would tell failed; whether the comment was *edited*; and whether it was *hidden*.
- **Who calls it.** Every reader of a note that records the person's decision, or an act on one, calls it as its trust filter, and none keeps a copy of the rule: the clash reader's go-ahead (DEC-090 point 7) and go-on (DEC-090 point 8), and the records of DEC-097, DEC-099 and DEC-091. Each reader still decides what a comment that passes means: a go-ahead, an answer that stands, a ruling, a spent grant.
- **The clash reader moves onto it.** Moved, it counts a go-ahead or go-on only from a trusted author, unedited and not hidden; the person posts a fresh one through the command. That narrows a live reader, so its move is a named behaviour change (point 3).
- **A reader of a note that records no person's decision keeps its own trust filter,** as its own record decides it.
- **What it is not.** Any account with write access can type a note shaped like a command's, and an agent session with raw tracker writes can compose one. Like the guard of [project-management:DEC-035-instance-ownership], the check catches mistakes and notes carried in other text, and is no security boundary (DEC-091 point 4).

### 5. A record counts only where it stands as its writer wrote it

- **Words a person typed** (an answer, a ruling, a go-ahead or go-on) grant only from a trusted author, unedited, not hidden, and passing the frame check. Edited or hidden, such a record grants nothing, yet still withdraws an earlier answer, spends a grant or holds.
- **Machine records** (an escalation's, a contest's, the record that the person was told, a wait's, a step back made, a build's start, resume and end) count from a trusted author whether edited or hidden, since tidying a page by hiding comments must not have the person told again, nor leave a hold with no way out. A record that releases a hold passes the frame check too. One exception stands: a build's end that says the build did not start gives back what its start or resume spent only unedited (DEC-099 point 6).
- **A stranger's record counts for nothing,** in any part. *Cannot tell* grants nothing and still holds, naming its cause.
- **The frame check.** A record that grants counts only where its stamp stands alone on its line outside fenced code, every hidden line after it is one a released writer of its kind writes, and nowhere else in the body is another line some reader counts, or the free-form note's closing marker ([project-management:DEC-047-freeform-comment-verb] point 6). So a note quoted in a free-form note, a reviewer's prose or another agent's findings never grants.
- **The parts of a record that withdraw, spend or hold** take the frame check's last condition alone, and the narrow quarantine.
- **The narrow quarantine** ignores every event in a comment the free-form comment command closed with its marker. The ownership fold and the state-issue fold take it, and no other part of the frame check, since failing an old claim on its placement would free its Task.
- **The merge gate keeps its own frame** (DEC-028).
- **The idle bypass takes the frame check.** A bypass lets a start through, so, while its reader keeps its own trust filter (point 4), a bypass counts only where it passes the frame check: one inside fenced code, quoted in another comment or beside another counted line counts for nothing.
- **A record is the first comment that carries it.** A later comment that carries the same record is that record, never a new one, and the mechanism counts it only from the first comment that carries it, created at the time the record states (DEC-099 point 6). So a copy of an answered escalation reopens nothing, and a copy of an old answer never becomes the latest.
- **A writer posts nothing only where a record its reader counts for the same effect already stands,** and no open escalation the new record answers was raised after it. So the same answer given again after a timeout posts nothing, while an answer that stopped granting, edited or hidden, can always be given again.
- **Every hold has a named way out,** which the hold's message names and a test holds: for a stuck Task, a fresh answer, its close or a move back (DEC-099 point 1); for a build started with no end, its end recorded without a person (DEC-099 point 6); for a contested merge, the person's ruling, and, where two rulings that count on one contest differ, deleting one, the landing command stopping until then (DEC-091 point 5, as refined below); for a note from a newer pkit, an upgrade. Deleting a comment releases a hold, never a spend.

### 6. A note this copy cannot read never widens what its reader lets happen

- **Who wrote it comes first.** Each reader applies its trust filter before it reads a note's version or fields, so a stranger's note of a newer version freezes nothing.
- **Then by what the reader does.** Each reader of a note is in one *category*: it *grants* (lets an act through, counts a claim or an approval for its holder, or lets a writer skip a post), *excludes* (takes something out of counting or a listing), *restricts* (stops or holds an act) or *hints* (steers a listing or a display, and decides nothing). A stamp of a newer version, with a field its kind refuses, or otherwise unreadable:
  - **grants nothing;**
  - **excludes as though readable;**
  - **restricts as though readable,** from an author its reader trusts; the build hand-back, which reads a readable stamp from anyone, since a stranger's can only stop a run, counts an unreadable one only from a trusted author by point 4's check, so a stranger cannot hold every build of a Task;
  - **hints as unknown,** and a reader that rewrites derived text leaves a newer form as it found it, rather than writing it down to its own version.
- **The folds.** An unreadable stamp from the author the ownership fold trusts is a claim the fold cannot judge, which counts for no one and frees nothing. One from an author who may write a state issue makes the state-issue seam's read incomplete, naming an upgrade as its cause. [pkit:ADR-119] point 5 places both.
- **Placement is never narrowed where it would open something.** A reader that excludes or restricts counts a note wherever it counted it before. Only readers that grant are held to point 5's frame.
- **The holding release.** The *holding release* is the first release of the capability in which every reader reads a note it cannot read by its category. Code before it reads a newer note as nothing (point 2).

### 7. The comment commands refuse hidden lines a reader counts, and words typed into a note are escaped

- **The refusal.** The free-form comment commands refuse a body with a line that opens a hidden pkit line, inside fenced code too, since older readers do not see fences; save the bare markers the mechanism lists as let through, each with the reader of it, if any, and when that reader ends. The audit marker is one: the brief that hands reviewers their rulings reads it, until the landing command reads rulings. A note posted before the refusal stays readable, and is read by point 5's rules.
- **The remedy is escaping, never a code block.** The refusal names the line and offers escaping it, and the commands escape the author's text where the author asks. They never rewrite words silently, since pass-through text is never restyled (DEC-052).
- **Words embedded in a command's own note are escaped:** a person's reason for a bypass, an override, a clash or a ruling, and a reviewer agent's prose in a verdict. Hook messages and other text an adopter's committed templates supply are trusted configuration, and pass through.
- **A ruling counts only as the mechanism's writer of rulings writes it.** From the release in which the landing command reads rulings, it counts a ruling only where the mechanism's writer of the ruling kind wrote it, whichever command calls that writer at the person's word, the build command among them (DEC-063 point 6). The frame check tells it: a ruling posted with the free-form comment command carries that command's closing marker (point 5). The command that runs reviewers hands a reviewer only the rulings the landing command counts. A ruling posted earlier with the comment command is posted again through a command that writes rulings, at the person's word.

### 8. At upgrade: a check that reads and a step that warns

- **The readiness check** only reads, and lists, each with its way out: every note already posted that a behaviour change of point 3 would treat otherwise, stamps in free-form notes or quoted text among them; every stamp this copy cannot read; and earlier forms of short-lived kinds still on open items.
- **A step that only warns** runs the check once at each upgrade into a release that carries a behaviour change of point 3, where it can reach the tracker. It writes nothing, and where it cannot reach the tracker it says so and ends cleanly.
- **Not decided here:** whether a pending upgrade step holds the capability's commands.

### 9. Another capability reaches these notes only through the tracking role

- **It builds and parses no note of this capability's.** A capability that records something on a piece, or counts the person's answers and rulings there ([software-engineering:DEC-014-design-round-limit] point 5), reaches the tracker through what the tracking role offers, which this capability fills as its provider: a writer that posts a record of a kind the calling capability declares, through the mechanism, and a reader that reports the person's answers and rulings as this capability counts them, through point 4's and point 5's checks. So one code counts a person's answer, and the other capability never names this one.
- **Its kinds are its own.** A kind another capability posts is declared in its own files, its type carrying the declaring capability's prefix (point 2), and reaches this capability through a point of the tracking role.
- **The route is the companion record's.** How the other capability's command calls the role, the role's points, and the point through which its kinds are declared are [software-engineering:DEC-010-design-before-code]'s companion record's to decide.

## Rationale

**Why one mechanism, and not a form for each use.** Each reader that grew with its feature decided apart where a note may sit, what a newer version means and whose comment counts, and four let something through on a mistake: the clash reader trusts an organisation member or a collaborator, who may hold read access only, and checks no edit; the idle-bypass reader takes the last bypass line anywhere in a comment, fenced or quoted; and the ownership fold and the build hand-back read a newer stamp as nothing, so an older copy reads the Task as free, or starts a build's programs outside the sandbox. A guard every reader of a person's decision needs cannot be kept the same in many places, and one library puts it where a test can hold it.

**Why existing notes keep their text.** An older copy reads a note by its bytes, so a changed note is one it reads wrongly. Moving each form's code onto the library gains one code path while risking only the move itself, which tests from real old notes guard.

**Why write access, and one check with no switch.** A seat's clone may read under another account than the person's, so the reading account's own comments alone would never count the person's answer, and GitHub's association counts a read-only collaborator. One check with no switch keeps every reader of a person's decision on one rule, and the clash reader's narrowing fails closed: a held change stays held until the person posts again.

**Why edits void only what the person's words grant.** An edited answer may say something the person never posted, but an edited withdrawal or start record must still withdraw or spend, or editing would hand back what the person took away.

**Why refuse at the comment command, and escape rather than fence.** Older readers do not see code fences, so a fenced line still counts on every older copy. Refusing fails toward a note its author mends by escaping, rather than toward a note that counts.

**The cost.** About ten live readers move onto new code, each guarded by tests from real old notes and frozen copies of the readers. A note a behaviour change stops counting must be posted again, and the readiness check lists each first. Copies on earlier code stay as exposed as before. Each existing kind keeps its own form for good, beside the one grammar every new note takes.

### Alternatives considered

- **New kinds only on the mechanism, existing code left until touched.** Not taken: the old readers would stay beside the library, so the next reader would have two ways to be built.
- **Writing both forms for good, or until a check showed no old copy writes the old one.** Not taken: every fact written twice, no copy able to trust the new form while older copies live, and no check can prove the old writers gone.
- **Rewriting old notes, or posting a restatement of each issue's state.** Not taken: an edit voids every check that trusts only unedited comments, and a restated claim is a new claim that can void or create one while state moves.
- **Whose comment counts: the reading account's alone; a separate account for the person; each record deciding; GitHub's association.** Not taken: the first strands a Task read under another account, the second stops projects that work under one account, the third lets readers of one decision drift apart, and the last counts a read-only collaborator.
- **An "edits allowed" switch on the shared check for the clash reader.** Not taken: the person chose one check with no exceptions.
- **Edits and hides voiding every part of every record.** Not taken: an edited "drop it" would withdraw nothing, and a hidden end record would block a resume for good.
- **Each reader treating an unknown note as it did.** Not taken: the ownership fold and the build hand-back stay open on a newer version.
- **At upgrade, nothing.** Not taken: a go-ahead or a ruling would stop counting with no one told.
- **A library shared with other capabilities.** Not taken: another capability would build its own fold of the person's answers, so two codes would count one answer (point 9).

## Implications

- **What accepting this record authorises:** its nine points, the edits to accepted records below, and the Tasks below under the Feature that brings the capability's notes onto one mechanism. It is accepted with [pkit:ADR-119], which decides where the library lives and carries the edits of the architecture records.
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown to that person first, and accepted with it (COR-066 point 5). Each changes what its record decides, so it is a decision of its own, which accepting this record accepts:
  - **DEC-044 points 1, 2 and 4,** refined. In point 1, "(e.g. `promote`, `bypass`, `handoff`, `claim`, `abandon`, `release`)" reads *(e.g. `promote`, `gate-bypass`, `assignee-handoff`, `claim`, `abandon`, `release`)*, "`from`/`to` for a handoff" reads *`from`/`to` for an assignee handoff*, and "`gate` for a bypass" reads *`gate` for a gate bypass*. Point 2's first bullet adds at its end *Its grammar is the one grammar of the capability's mechanism for machine-read notes: a field added to it is no change of its shape, a new kind of event is a new event type of this stamp, and a new event type never takes a name any kind or event type already uses (refinement per [project-management:DEC-101-machine-notes-one-mechanism] point 2).* In point 4, "(promote, bypass, handoff)" reads *(promote, gate bypass, assignee handoff)*.
  - **DEC-047 point 5,** refined: after "Refusal is a plain usage error (reword the first line), not a DEC-014 severity finding." it adds *The verb also refuses a body any line of which, inside fenced code too, opens a hidden pkit line, save the bare markers the capability's mechanism for machine-read notes lists as let through; the refusal names the line and offers escaping it, never a code block (refinement per [project-management:DEC-101-machine-notes-one-mechanism] point 7).*
  - **DEC-091 point 4,** refined: in its bullet "So every later step can read them.", after "A reviewer that reviews a later head is given the rulings, and raises no finding a ruling decided." it adds *From the release in which the landing command reads rulings, that reviewer is given only the rulings the landing command counts (point 5) (refinement per [project-management:DEC-101-machine-notes-one-mechanism] point 7).*
  - **DEC-091 point 5,** refined: in its bullet "The landing command reads the rulings.", after "Any other `[block]` finding stops the run as before." it adds *It counts a ruling only where the writer of rulings of the capability's mechanism for machine-read notes wrote it, as that mechanism's frame check tells: a ruling posted with the free-form comment command carries that command's marker and counts for nothing, and the person posts it again through a command that writes rulings. Where two rulings that count on one contest differ, the run stops until a person deletes one (refinement per [project-management:DEC-101-machine-notes-one-mechanism] points 5 and 7).*
  - **DEC-017, its same-PR discipline,** completed: at the end of its first paragraph it adds *A change that adds a machine-read note, whose readers read every earlier note as before and which leaves no existing state stale, owes no manifest entry (refinement per [project-management:DEC-101-machine-notes-one-mechanism] point 3).*
- **The Tasks, under the Feature,** each in its own change, in an order that breaks nothing: no reader moves before the library and its frozen copies of the readers exist, and no behaviour change of point 3 ships before the readiness check that lists what it stops counting.
  - **The library Task:** the mechanism's library, its registry of kinds and its checks, the label mark's reader and writer among them, with no change of behaviour. DEC-099's first Task, the walking skeleton's build records, the label [project-management:DEC-100-escalation-label-name] marks, and the landing command's reader of rulings each wait on it.
  - **The readers' moves,** one kind to a change, each keeping behaviour: the verdict marker's, the gate's read kept apart from the exclusion of an agent's review from a person's approval; the ownership fold's; the state issues'; and the readers that only hint.
  - **The guards:** the readiness check with the warning step, the comment commands' refusal, and the escaping of typed words.
  - **The six behaviour changes of point 3,** each a change of its own.
  - **The writers' move,** byte for byte save point 3's two additions.
  - **The tracking role's writer and reader** for another capability, and the collection of the kinds it declares, once DEC-010's companion record names the route. DEC-010's order of work plans that record (its Implications), so this is ordered planning, not a build deferred on an outside condition. Only they wait on it: the fold of the person's answers the reader reports is DEC-099's first Task's, which waits on the library alone.
- **Surface change:** each Task that changes behaviour declares a `minor` changeset naming what it changes; the moves that keep behaviour declare none.
- **No migration that changes a file (COR-010):** no file a project owns changes shape, and nothing on GitHub is rewritten. The warning step is a migration script of the capability's, in each release that carries a behaviour change of point 3, which reads the tracker and writes nothing, as the 0.58.0 release's warnings do.
- **What stays open, said plainly.** An agent session with raw tracker writes can compose a whole note shaped like a command's, and only the permission layer could close that by denying those writes, as it denies them to the project-manager agent.
