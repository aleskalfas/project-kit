---
id: ADR-114
title: The builder and the reviewers take the pages of good practice, and the files each binds on, from one answer software-engineering gives
status: proposed
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
overturns:
  - "ADR-113#2"
  - "ADR-113#3"
---

**In plain terms:** [software-engineering:DEC-013-pages-by-kind-of-software] has a page of good practice for each kind of software, such as a command-line tool, reach a project's agents only for the kinds the project declares, each page binding on its kind's files, with a fixed order deciding which page holds. This record decides how. The project writes its declaration, with the files each kind leaves out and why, in its file for a second data point software-engineering defines, the *point of kinds*, whose schema holds the one list of kinds' names. Each entry in the point of pages says what its page is written for: a kind, a language's files, both or neither. A command software-engineering registers reads both points, as they stand at the change's base, and gives one answer: each page to read, its place in the order, and the files it binds on. The builder, every reviewer and the brief of each design participant take that answer, in place of reading the point of pages alone. A project with no declaration has no kind; a declaration that cannot be read leaves the answer unresolved, and the agents stop. A language's capability that ships pages for kinds needs a software-engineering recent enough to read them, and says so.

Say a project declares a command-line tool covering `src/**`, and the Python capability is installed. The answer lists four pages: the general page, the command-line tool's page, Python's page and Python's page for command-line tools. Asked about `src/cli/export.py`, it names all four, Python's page for command-line tools holding over the rest. Asked about `scripts/release.py`, it names Python's page and the general page. Misspell the kind as `cli-tool`, and validation fails on the file, the answer is unresolved, and the builder reports it and changes nothing.

## Context

DEC-013 decides what the pages for kinds must give and leaves how they reach the agents to an architecture record. This is that record.

[ADR-113](ADR-113-shipped-conventions-pages.md) cannot give it as it stands. Its point 2 has each agent read the point of pages alone, in the tree it works in, which knows no project's kinds and no files a page binds on (DEC-013 points 3 and 4). Its point 3 has the page read later hold, so a language's page read after a kind's page would hold over the kind's line on the kind's own code (DEC-013 point 6). Its other points meet DEC-013 and stand: the point of pages, additive, with inert policy `fail` (point 1); a page dropped by a removal override with its reason (point 4); nothing left behind on uninstall (point 5).

Two facts of the backbone's resolution of a data point ([COR-052](../../../.pkit/decisions/core/COR-052-slots.md)) carry point 3 below, and a reader can check both in the resolver's `single` combination and its tests of a broken project filler:

- **No file, no default:** a point with no filler declared and no default ends with the outcome `unfilled`.
- **A file that exists is a declared filler.** Where it does not parse, its envelope is malformed, it targets another version of the point, or the point's schema refuses its value, it answers nothing and is listed inert. Under inert policy `fail` the outcome is then `inert-fail`, and under `fallback` `no-answer`: never `unfilled`.

A third fact carries point 2: a capability's contribution that targets the point's version is accepted on that version, then checked against the schema of the installed provider of the point (COR-052 point 5). A contribution the installed schema refuses is inert.

## Decision

**software-engineering defines a second data point, the point of kinds, which the project's file alone fills with its kinds, their files and the files each leaves out with its reason, and whose schema holds the one list of kinds' names. Each entry in the point of pages may name the kind its page is written for and its language's files, and a capability that ships either needs the software-engineering that reads them. A query software-engineering registers joins the two points, as they stand at the change's base, into one answer, giving each page its place in a fixed order and the files it binds on, and every reader of the pages takes it. `unfilled` on the point of kinds is no kind, a declaration the project's file gives selects the pages, and anything else leaves the answer unresolved.**

### 1. The point of kinds holds the declaration, and its schema the list of names

- **The point** is `pkit::good-practice:kinds`, under the role of the point of pages (ADR-113 point 1). It is `single`, with no default, and its inert policy is `fail`: a reviewer blocks on a kind's page's lines, so its use is enforcing (COR-052 point 6).
- **The project's file is its one filler.** Each entry names a kind, once, and the files it covers by path pattern, in the grammar the floor's bundles use ([software-engineering:DEC-005-floor-of-checks] point 4).
- **An entry may leave files out,** each exclusion a path pattern in the same grammar with its reason, which the schema requires, as the floor's project file carries its exclusions' (DEC-005 point 8). A file is the kind's where one of the entry's patterns matches it and none of its exclusions does.
- **The list of kinds' names** is the enumeration of names in the point's companion schema, and is kept nowhere else. A name joins it in the change that adds its kind's page to software-engineering's default, and a test of software-engineering's holds the two in step, each way.
- **Checked by the backbone.** A file naming a kind not on the list, or holding an exclusion with no reason, holds a value the schema refuses: an error in validation, and an inert filler, which leaves the point unresolved (COR-052 point 2). A name added widens the schema and raises no version (COR-052 point 5). A name removed breaks the files that declare it, and raises the version.
- **On uninstall** the file stays the project's. With no active provider of the role, the backbone checks its envelope, reads no value, and reports it.

### 2. Each entry in the point of pages says what its page is written for

- **`kind`,** optional: the name of the kind a page is written for.
- **`covers`,** optional: the files of the page's language, by path pattern in the same grammar. A language's capability gives it on each page it ships. A language's capability that also fills the floor's slot gives its pages the patterns its bundle covers, and a test of its own holds the two equal.
- **`id`:** for a page written for no kind, the name of the capability that ships it, as ADR-113 point 1 has it; for a page written for a kind, the capability's name and the kind's, as `<capability>.<kind>`. So one capability's pages never collide in the additive point, and a project drops a language's page for a kind apart from the language's page (DEC-013 point 5). The schema's pattern for an `id` widens to admit that one dot.
- **software-engineering's default** lists its general page and a page for each kind on the list. A language's capability contributes its page and its pages for kinds.
- **The point's schema checks a `kind` for its form only, never against the list.** Under `fail`, a contribution the schema refused would leave the point of pages unresolved for every agent, as soon as a language's capability newer than the installed software-engineering shipped a page for a kind not yet listed. The answer sets such a page aside instead (point 6).
- **A capability that ships `covers` or a page for a kind needs the software-engineering that reads them.** The schema of an older software-engineering refuses both fields and the widened `id`, so such a contribution beside it would be inert, and under `fail` the point of pages would be unresolved for every agent (Context). So that capability declares software-engineering an optional dependency, from the release whose schema reads them ([COR-030](../../../.pkit/decisions/core/COR-030-capability-dependencies.md)). It is refused, with the fix, beside an older software-engineering, and installs as before where software-engineering is absent, its contribution silent.

### 3. No kind, a declaration, or unresolved

The answer reads the outcome of the point of kinds, and where it resolved, the origin of its value:

- **`unfilled` is no kind.** The project has no file for the point, so the answer gives the pages written for no kind, and no agent stops or withholds approval for the absence (DEC-013 point 2).
- **`resolved`, with the value from the project's file,** is the declaration, whose kinds select the pages.
- **`undefined`, where the role's provider at that commit names no point of kinds, is no kind.** The answer reads which points the provider defines from its files at that commit. A provider that names no point of kinds predates this record, so nothing could be declared there, and its pages carry no kind: the answer gives them, the pages that commit's agents read. So the change that upgrades software-engineering, whose base holds the older one, and a branch begun before the upgrade, read by agents deployed after it, are answered as before.
- **Anything else leaves the answer unresolved:** every other outcome, `inert-fail` among them, `undefined` where the provider at that commit names the point of kinds, and a value any filler but the project's file gave. A file that exists and cannot be read is inert, so it never ends `unfilled` (Context), and a misspelt kind stops the agents at their next run, whether or not validation ran first. A capability's contribution to the point is no declaration of the project's (DEC-013 point 2), so the answer names it as the reason, rather than taking it.
- **One case stays outside.** A file written where the backbone looks for no point is no filler: validation warns of it, the point ends `unfilled`, and the answer gives no kind. That warning is how the project learns of it.

### 4. Which files each page binds on

- **A page with neither a kind nor `covers`,** the general page, binds on every file.
- **A page with `covers` and no kind,** a language's page, binds on the files its patterns match.
- **A page with a kind** binds on the files the declaration gives that kind, its exclusions applied, and where it also has `covers`, only on those its own patterns match too. So a language's page for a kind binds on its language's files among its kind's (DEC-013 point 4).
- **So code of no declared kind** is bound by the pages written for no kind alone, and a file two kinds cover is bound by both kinds' pages.
- **A language's page written before `covers`** has neither field, so it is read as a page with neither: it binds on every file, at the third place beside the general page, as ADR-113 read it before. Its lines speak to its language alone, so on other files they find nothing to bind; what it loses is its place over the general page, and a clash between the two is settled as between peers. The answer reports such a page as information, naming its capability as older than `covers` and the fix, upgrading it (point 6).
- **Such a page is told by its origin,** which the backbone's resolution gives each entry of the point: an entry with neither field that a capability contributes. The general page, from software-engineering's default, is none, and nor is a page the project lists in its own file for the point, whose origin is the project's. The project's page binds as its fields say, as a shipped page with the same fields would (ADR-113 point 1), and the answer reports nothing of it. So a project may list a page of its own with `covers` and no kind, binding on the files it names at the second place, below a language's page for a kind, beside the conventions DEC-013 point 1 gives a kind no name covers.
- **The answer matches the patterns,** not the agent: an agent gives the answer paths and takes, for each, the pages that bind on it. A path need not exist, so a path about to be written is asked like any other.

### 5. A page's place in the order follows from what it is written for

- **The places,** from the one that holds over the others: first, a page with a kind and `covers`, a language's page for a kind; second, a page with one of the two, a kind's page or a language's page; third, a page with neither, the general page. The project's conventions, read through `<project-conventions>` as the commit the answer is taken at holds them, hold over every page wherever they speak (DEC-013 point 6).
- **Where two pages speak to one choice on one file,** the page at the higher place holds. The number of files a page binds on moves it nowhere.
- **Pages at one place are peers,** whatever puts them there, and the answer gives them one place, ranking neither over the other.
- **The answer ranks pages, not lines.** It reads no line's mark. How two blocking lines the order leaves equal are settled, that a blocking line stays blocking under a page higher in the order, that a line whose mark an accepted record sets stands outside the order, where the codebase's own patterns stand, and that what an accepted record asks binds above the pages and the conventions alike, are DEC-013 point 6's, and the agents apply them to the pages they read.
- **Reading carries no precedence.** The answer lists the pages from the third place to the first, and the agent reads them in that order and then the project's conventions. A page read later holds nothing for being read later.

### 6. One answer, which every reader of the pages takes

- **A query software-engineering registers** (COR-021), read-only and offline, resolves both points through the backbone and answers in one document. The query's name and the document's form are software-engineering's README's.
- **For a commit it is given.** The query resolves both points as that commit's tree holds them. It reads the tree from a copy written in its own folder of the agent workspace and removed when it ends, as the floor's check reads a commit it is given ([software-engineering:DEC-005-floor-of-checks] point 2, "What it writes"). That copy is no file the project owns and tracks, so the query keeps a query's obligation to change nothing in the project ([COR-050](../../../.pkit/decisions/core/COR-050-anchors-and-friction.md) point 2).
- **At the change's base.** The builder and each reviewer give the query the base of the change they build or review, the tip of its base branch as the reader's clone holds it, and the command that writes a design participant's brief gives it the commit the piece's work starts from. So a change that edits the declaration, or changes a page's text by upgrading a capability, is answered by the base's points, and its edit binds from the next change on.
- **A change whose base holds no point of pages is answered at its head,** such as the change that installs software-engineering. Its own declaration and conventions then bind it, the edit the base keeps out of every other change. That is accepted for this change because its base has nothing to read: answered there, the point of pages would be unresolved, and every agent would stop on the change that brings the pages. A head from elsewhere ([project-management:DEC-067-heads-that-start-programs] point 1) is not answered so, since resolving its tree could start what it registers: the answer is unresolved.
- **The conventions at the same commit.** Each reader reads `<project-conventions>` as the commit it gave the query holds them, not as its working tree does, so the whole order is that commit's and no entry a change adds binds that change. A clash of two blocking lines the person settled reaches the held change through the entry the answer becomes, once that entry, landed in a change of its own, is at the held change's base (DEC-013 point 6). <!-- decision 3 -->
- **Resolved,** it lists each page to read, in the reading order of point 5, with its id, its path at that commit, its kind, its place and the patterns of the files it binds on. Given paths, any number in one run, it also names, for each, the pages that bind on it, by place, from one copy of the commit's tree.
- **Set aside:** a page whose kind is not on the list reaches no agent. The answer lists it apart, with the reason, as information (DEC-013 point 3). It lists as information too each page written before `covers` (point 4), which it still lists to read.
- **Unresolved,** with the reason and the fix validation names, where the point of pages is not `resolved` (ADR-113 point 1), where point 3 leaves it so, or where a page it would list is not in that commit's tree.
- **Every reader of the pages takes it, and none reads the point of pages for itself:** the builder's and each reviewer's definitions run the query before they read `<project-conventions>` at the same commit, in place of the backbone's command for reading one point on the point of pages, and say point 5's order, with DEC-013 point 6's rules, in place of "the later one holds". The command that writes a design participant's brief ([software-engineering:DEC-010-design-before-code] point 5) runs it with the paths the design's text names, the structure's declared modules and files among them, and puts in the brief the pages it gives for them.
- **The builder asks in batches, before it writes a path it has not asked about.** It gives the query every path it expects to write, those its design names among them, in one run, and asks again only for a path it had not foreseen. So the pages it holds a new file to are the answer's, never its own reading of the patterns.
- **Resolved, the agent reads** each page listed and holds each to the files the answer gives it.
- **Unresolved, or a query that cannot run, or a listed page the agent cannot read:** the software-engineer reports it, with the fix, and changes nothing. A reviewer withholds approval, naming it, as it does for a diff it cannot read. The command that writes a design participant's brief writes none, and reports it to whoever started it. None reads a page the answer does not list.

## Rationale

**Why a second point, not a field of the project's file for the point of pages.** That file holds pages and their removals. The kinds are another value with another shape and another combination: one answer, the project's, where the pages are merged from every capability. A point gives the declaration what the backbone already does for points: validation against a versioned schema, the status report's line, and inertness on uninstall. A file in software-engineering's project folder, read by its own command as the floor's reasons are, would have to build each of these again.

**Why the list of names lives in the point's schema.** One list, read by the backbone at validation and by the answer, so a misspelt kind is the backbone's error and needs no validator of software-engineering's. A list in a file of its own would be a second place for validation to be taught to read.

**Why exclusions in the declaration, each with its reason.** The floor's grammar of patterns has no negation, and DEC-013 point 2 has a project leave out of one kind the files another kind holds inside its tree. A reason the schema requires makes each such line the project draws a fact a reviewer can read and judge, as the floor's exclusions are.

**Why a page's kind is not checked against the list.** The point of pages fails closed whole (ADR-113 point 1). A language's capability can be newer than the installed software-engineering, and a page for a kind not yet listed would then stop every agent of a project that declared nothing about it. Set aside and reported, it reaches no agent, as DEC-013 point 3 asks, and the other pages still do.

**Why a page written before `covers` is still read.** The fields are optional, so the point's version stays and a language's capability older than this record still answers. Refused, or targeting another version, its entry would be inert, and under `fail` one capability not yet upgraded would stop every agent, as with a page of an unlisted kind. Read as a page with neither field, it binds as it did under ADR-113, losing only its place over the general page, and the report names the upgrade that restores it.

**Why a newer language's capability declares the software-engineering it needs.** Keeping the point's version covers only one direction, an older language's capability beside a newer software-engineering. In the other, the installed schema refuses the new fields, and one inert contribution would stop every agent, the failure this record avoids for an unlisted kind. A version raised would only move that failure to the older language's capabilities. A floor on software-engineering refuses the mismatch at install or upgrade, with its fix, before any agent runs. Declared optional, it keeps what ADR-113 asks of a contribution: a language's capability still installs where software-engineering is not.

**Why `covers` is given, and tested against the bundle, rather than derived from it.** A language's page and its bundle meet the same files, so one could be read from the other. Derived, a page's reach would follow the floor's slot: a bundle the project removed with its reason would leave its language's page binding on every file, and a capability that ships a page and no bundle would have nothing to derive from. Given on the page and held equal by the capability's own test, the two stay in step where both exist, and neither leans on the other.

**Why a page's place follows from its fields.** DEC-013 point 6 places a page by what it is written for, and the entry already says that: a kind, a language's files, both or neither. A rank written on each entry would be one more field to keep in step with the other two, and would let an entry claim a place its page is not written for. A page written for something narrower than a language, such as a framework's practice for one kind, has no field of its own: its capability ships it as a page with a kind and `covers`, at the first place, a peer of its language's page for that kind. So the two hold different matters, as two languages' pages do, and a clash between them is settled as between peers.

**Why the answer reads the outcome and the origin.** The backbone already tells the three cases apart (Context): no file ends `unfilled`; a file that cannot be read ends otherwise. Reading `unfilled` as no kind keeps every project installed today working as before, and reading everything but the project's resolved file as unresolved keeps an unknown state from passing as no kind. project-management's readers of a point read `unfilled` the same way and anything but `resolved` as unread; this answer differs only on `undefined` from a provider that predates the point of kinds.

**Why `undefined` from a provider that predates the point is no kind, and not answered at the head.** The agents read the base, so the change that upgrades software-engineering meets the older one there, and so does every branch begun before the upgrade. Read as unresolved, that `undefined` would stop every builder and withhold every review of those changes, though nothing could have been declared at that commit. Answered at the head instead, a branch begun before the upgrade would meet the same `undefined` there, and the upgrade's own change would be bound by the pages its diff brings, the edit the base keeps out. Where the provider names the point of kinds, one provider defines both points, so an `undefined` is a defect, not a choice, and stays unresolved.

**Why a query software-engineering registers.** The join gives meaning to software-engineering's two points, so it is the capability's, and the backbone's resolution stays generic. A command filler cannot give it: a point holds one value for the project, and the answer for a change's files takes those files (COR-052 point 6). Written into the builder's and each reviewer's definitions, the join would be written once in each and drift (DEC-013, Rationale). A query run when the agent runs reads the points as the commit it is given holds them, with nothing kept between runs (ADR-113, Rationale).

**Why every reader takes it, the design's among them.** Once the point of pages lists every kind's page, a reader that took the point for itself would read every kind's page, with no files to bind it to. A design participant's brief is such a reader, and its participant may block on a page's line (DEC-010 point 5), so it takes the answer too, for the paths the design names.

**Why at the change's base.** A judged block judges a change against its document at the base ([project-management:DEC-091-judged-blocks] point 1), and the declaration and the pages are now what decides which document's lines bind on which file. Taken at the head, a change could narrow a kind's patterns, or drop a page in the same diff that breaks its line, and so take its own files out of the line's reach. Taken at the base, every reader answers from the same commit, and the edit is reviewed as part of the diff.

**Why a change whose base has no point of pages is answered at its head.** At its base the point of pages is not resolved, so the answer would be unresolved, and every builder and reviewer would stop on the change that installs software-engineering, the one change that brings the pages. Answered at its head, the change is bound by its own declaration and conventions, the self-serving edit the base keeps out. That cost falls on one change, the install, where the alternative is no agent at all, so it is accepted there and nowhere else. A head from elsewhere stays unresolved, since resolving a tree may run a command a filler names, and DEC-067 point 1 lets no such head start programs.

**Why the conventions at the same commit.** The conventions hold over every page, so read in the working tree, at the head, an entry the change adds could cancel a page's line in the diff that breaks it, which the base keeps out for the declaration and the pages. Read at the commit the query was given, they make the whole order one commit's. A reviewer that reads them in the tree it reviews reads the head, so the build has each reader read them at the commit instead (Implications).

**Why the answer matches the patterns, and is asked of paths.** An agent matching `**/` by eye can match differently on each run, and the builder and a reviewer could then hold one file to different pages. Matched in code, as the floor's check matches its bundles' patterns, every agent gets the same pages for the same path. A pattern matches a path, not a file, so a builder can ask of a path before it writes it, and need never match by eye.

**Why a page for no kind keeps the capability's name as its id.** A removal override names a page by its id (ADR-113 point 4). Renamed, an id a project's override names would match nothing, and the page the project dropped would reach its agents again.

### Alternatives considered

- **The kinds as a field of the project's file for the point of pages.** Rejected: another value, of another combination (Rationale).
- **A file in software-engineering's project folder, read by a command of its own.** Rejected: validation, versions, the status line and uninstall built again (Rationale).
- **The list of names in a file of its own.** Rejected (Rationale).
- **A page's kind checked against the list by the point of pages' schema.** Rejected: one newer capability would stop every agent (Rationale).
- **A contribution with neither `kind` nor `covers` refused by the point's schema, or the point's version raised.** Rejected: one capability not yet upgraded would stop every agent (Rationale).
- **No floor, a newer language's capability left to go inert beside an older software-engineering.** Rejected: one capability upgraded ahead of software-engineering would stop every agent (Rationale).
- **A required dependency on software-engineering.** Not taken: a language's capability would no longer install without it, which ADR-113 keeps open (Rationale).
- **`covers` derived from the language's bundle.** Not taken: a page's reach would follow the floor's slot (Rationale).
- **A rank field on each entry.** Rejected (Rationale).
- **Each agent matching the patterns itself.** Rejected (Rationale).
- **The answer taken in the tree the agent works in, at the change's head, or at its merge onto the base.** Not taken: a change could take its own files out of a page's reach, against the base DEC-091 point 1 judges by (Rationale). Making each such edit bind only once a person accepts it would buy one pull request for an edit and the code resting on it, at the cost DEC-013's Alternatives give.
- **A change whose base has no point of pages answered at its base.** Rejected: every agent would stop on the change that installs software-engineering (Rationale).
- **`undefined` on the point of kinds read as no kind, whatever the provider.** Rejected: where the provider names the point, its absence is a defect, not a choice (Rationale).
- **`undefined` on the point of kinds unresolved, whatever the provider.** Rejected: the change that upgrades software-engineering, and every branch begun before it, would stop every agent (Rationale).
- **A change whose base predates the point of kinds answered at its head.** Not taken: a branch begun before the upgrade predates it at its head too, and the upgrade's own change would be bound by its own diff (Rationale).
- **The conventions read in the agent's working tree.** Not taken: a change could cancel a page's line by an entry in the diff that breaks it (Rationale).
- **A capability's contribution to the point of kinds taken as a declaration.** Rejected: installing a capability would choose the project's pages, where DEC-013 point 2 has the project declare.
- **The general page's id renamed, such as `<capability>.general`.** Rejected (Rationale).

## Implications

- **ADR-113 is overturned in part.** Its points 2 and 3 are named in `overturns`. Its top line then reads *Partially superseded by ADR-114*, with one sentence saying that pages for kinds of software reach the agents through one answer joining the point of pages with the project's point of kinds, taken at the change's base, that a fixed order of the kinds of page decides which holds, that points 2 and 3 are overturned, and that points 1, 4 and 5 stand. Its points stay as they stood.
- **ADR-113 point 1 is refined in place,** with a pointer `(refinement per ADR-114)`, in its first two bullets:
  - its first bullet's second sentence is replaced by two: *Its companion schema gives each entry an `id`, a `page`, the page's path in the repository, and optionally a `kind` and `covers`. A page's `id` is the name of the capability that ships it, and for a page written for a kind, `<capability>.<kind>`.*
  - its second bullet's first two sentences read: *software-engineering's pages are the default, its general page and a page for each kind of software, taking part always. A language's capability adds its page and its pages for kinds as a contribution.* Its third sentence reads *Each gives its entries as values, never through a command, so what the point lists depends on the tree's files alone.*
- **ADR-113's opening words that repeat point 1 are refined to match,** and no others:
  - in its plain-terms summary, *its own page is the point's default, and each language's capability adds its page to it* reads *its own pages are the point's default, and each language's capability adds its pages to it*;
  - in its top Decision line, *its own page as the default, always included, and each language's capability adding its page* reads *its own pages as the default, always included, and each language's capability adding its pages*.
- **ADR-113's Changesets item is refined,** with a pointer `(refinement per ADR-114)`: its *so the Python capability needs no floor on software-engineering* reads *so the Python capability needs no floor on software-engineering for its page alone; a language's capability that ships `covers` or a page for a kind declares the optional floor of ADR-114 point 2*.
- **The architect makes these edits** in this change, once a person accepts this record, their words shown to that person first ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5).
- **DEC-013** is accepted with this record, this record's words shown first, and nothing rests on either until both are accepted. DEC-013 names the edits to software-engineering's records that this record's answer needs, its edit of DEC-010 point 5, for the design participant's brief, among them. It also names everything accepting the two records authorises, this record's overturn of ADR-113 points 2 and 3 among them.
- **The build** is the Task DEC-013 names under project-kit#3628 for the mechanism: the point of kinds and its schema with the list and the exclusions; `kind`, `covers` and the widened `id` in the point of pages' schema, and software-engineering's default with its kinds' pages. It ships the command-line tool's page and name with them, so the list is never empty and a declaration can pass validation from the first release. It builds the query, for a commit it is given and any number of paths. The builder's and each reviewer's definitions, and the command that writes a design participant's brief, take its answer and read `<project-conventions>` at the same commit.
- **The build's README:** software-engineering's README names the query and where the project writes its declaration, since this record does not reach a project that installs the capability. The build's tests:
  - a page of a kind the project does not declare stays out of the answer;
  - no file for the point of kinds gives the pages written for no kind;
  - a file naming a kind not on the list, or an exclusion with no reason, fails validation and leaves the answer unresolved;
  - a file an entry's exclusion matches is bound by no page of that kind;
  - a contribution to the point of kinds leaves the answer unresolved;
  - `undefined` on the point of kinds, at a commit whose provider of the role names no point of kinds, gives the pages written for no kind, and `undefined` at a commit whose provider names it leaves the answer unresolved;
  - each reader reads the project's conventions at the commit it gave the query, not in its working tree;
  - a page whose kind is not on the list is set aside, as information;
  - a contribution with neither `kind` nor `covers` binds on every file at the third place, reported as information, and an entry of the project's file with neither binds the same way, unreported;
  - a language's page for a kind binds on its language's files among its kind's, and the places follow point 5;
  - the answer for a commit reads that commit's declaration and pages, not the working tree's, and leaves no file outside its own folder of the agent workspace;
  - a change whose base holds no point of pages is answered at its head, and a head from elsewhere then leaves the answer unresolved;
  - a path not yet written is answered by the patterns it matches;
  - the list and the default's pages for kinds are in step.
- **Each language's capability** that ships `covers` or a page for a kind tests that its pages' `covers` equal its bundle's, where it ships a bundle.
- **Changesets:** software-engineering declares a `minor` change. A language's capability declares a `minor` change for its `covers` and its pages for kinds, and needs software-engineering, as point 2 says:
  - **on its branch,** it adds software-engineering to its `requires_capabilities` with `optional: true`, at a floor no higher than the version the tree carries, as the release README has a branch do;
  - **in its changeset,** it declares the floor the release writes: `release` where software-engineering's schema change ships in the same release, and otherwise the version that shipped it.
- **No migration:** no file a project owns changes. A page written for no kind keeps its id, so a removal override a project wrote still matches it. The point of kinds is new, and a project with no file for it ends `unfilled` and reads the pages it read before. A name later removed from the list raises the point's version, and that change carries a migration of the project's file.
