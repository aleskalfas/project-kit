---
id: ADR-114
title: The agents take their pages of good practice from one answer at the change's base
status: proposed
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
overturns:
  - "ADR-113#2"
  - "ADR-113#3"
---

**In plain terms:** the builder, every reviewer and each design participant take the pages of good practice they read, and the files each page binds on, from one answer that a command of software-engineering gives at the change's base. A project declares its kinds of software in a file for a second data point, the *declaration of kinds*, whose schema holds the one list of kinds' names. Each entry in the *list of pages*, the data point ADR-113 decides as the point of pages, says what its page is written for: a kind, a language's files, both or neither, which also sets its place in the order. The answer joins the two as the change's base holds them, and gives the project's conventions from that same commit. A project with no declaration has no kind, and one whose declaration cannot be read stops the agents, save on a change that only repairs it. This is how the pages for kinds of [software-engineering:DEC-013-pages-by-kind-of-software] reach the agents.

Say a project declares a command-line tool covering `src/**`, and the Python capability is installed. The answer lists four pages: the general page, the command-line tool's page, Python's page and Python's page for command-line tools. Asked about `src/cli/export.py`, it names all four, Python's page for command-line tools holding over the rest. Asked about `scripts/release.py`, it names Python's page and the general page. Misspell the kind as `cli-tool`, and validation fails on the file, the answer is unresolved, and the builder reports it and changes nothing.

## Context

DEC-013 decides what the pages for kinds must give, and leaves how they reach the agents to an architecture record. This is that record.

[ADR-113](ADR-113-shipped-conventions-pages.md) cannot give it as it stands. Its point 2 has each agent read the list of pages alone, which knows no project's kinds and no files a page binds on (DEC-013 points 3 and 6). Its point 3 has the page read later hold, so a language's page read after a kind's page would hold over the kind's line on the kind's own code (DEC-013 point 8). Its other points meet DEC-013 and stand: the list of pages, additive, with inert policy `fail` (point 1); a page dropped by a removal override with its reason (point 4); nothing left behind on uninstall (point 5).

Two facts of the backbone's resolution of a data point ([COR-052](../../../.pkit/decisions/core/COR-052-slots.md)) carry point 3 below:

- **No file, no default:** a data point with no filler declared and no default ends with the outcome `unfilled`.
- **A file that exists is a declared filler.** Where it does not parse, its envelope is malformed, it targets another version of the data point, or the schema refuses its value, it answers nothing and is listed inert. Under inert policy `fail` the outcome is then `inert-fail`, and under `fallback` `no-answer`: never `unfilled`.

A third fact carries point 2: a capability's contribution that targets the data point's version is checked against the schema of the installed provider of the data point, and one that schema refuses is inert (COR-052 point 5).

## Decision

**software-engineering defines a second data point, the declaration of kinds, which the project's file alone fills, and whose schema holds the one list of kinds' names. Each entry in the list of pages may name its page's kind and its language's files. A query software-engineering registers joins the two at the change's base into one answer, giving each page its text, its place in a fixed order and the files it binds on, with the project's conventions at that commit, and every reader of the pages takes it. A project with no declaration has no kind, and a declaration that cannot be read stops the agents.**

### 1. The declaration of kinds holds the project's kinds, and its schema the list of names

- **The data point** is `pkit::good-practice:kinds`, under the role of the list of pages (ADR-113 point 1). It is `single`, with no default, and its inert policy is `fail`, since a reviewer blocks on a kind's page's lines (COR-052 point 6).
- **The project's file is its one filler.** Each entry names a kind, once, and the files it covers by path pattern, in the grammar the floor's bundles use ([software-engineering:DEC-005-floor-of-checks] point 4).
- **An entry may leave files out,** each exclusion a path pattern in the same grammar with its reason, which the schema requires. A file is the kind's where one of the entry's patterns matches it and none of its exclusions does.
- **The list of kinds' names** is the enumeration of names in the data point's companion schema, and is kept nowhere else. A name joins it in the change that adds its kind's page to software-engineering's default, and a test of software-engineering's holds the two in step, each way.
- **Checked by the backbone.** A file naming a kind not on the list, or holding an exclusion with no reason, holds a value the schema refuses: an error in validation, and an inert filler, which leaves the data point unresolved (COR-052 point 2). A name added widens the schema and raises no version (COR-052 point 5). A name removed breaks the files that declare it, and raises the version.
- **On uninstall** the file stays the project's. With no active provider of the role, the backbone checks its envelope, reads no value, and reports it.

### 2. Each entry in the list of pages says what its page is written for

- **`kind`,** optional: the name of the kind a page is written for.
- **`covers`,** optional: the files of the page's language, by path pattern in the same grammar. A language's capability gives it on each page it ships. One that also fills the floor's slot gives its pages the patterns its bundle covers, and a test of its own holds the two equal.
- **`id`:** for a page written for no kind, the name of the capability that ships it, as ADR-113 point 1 has it; for a page written for a kind, `<capability>.<kind>`. So one capability's pages never collide in the additive list, and a project drops a language's page for a kind apart from the language's page (DEC-013 point 7). The schema's pattern for an `id` widens to admit that one dot.
- **software-engineering's default** lists its general page and a page for each kind on the list. A language's capability contributes its page and its pages for kinds.
- **The list of pages' schema checks a `kind` for its form only, never against the list of names.** Under `fail`, a contribution the schema refused would leave the list of pages unresolved for every agent as soon as a language's capability newer than the installed software-engineering shipped a page for a kind not yet listed. The answer sets such a page aside instead (point 6).
- **A capability that ships `covers` or a page for a kind needs the software-engineering that reads them.** An older software-engineering's schema refuses both fields and the widened `id`, so the contribution would be inert, and under `fail` the list of pages unresolved for every agent (Context). So that capability declares software-engineering an optional dependency, from the release whose schema reads them ([COR-030](../../../.pkit/decisions/core/COR-030-capability-dependencies.md)). It is refused, with the fix, beside an older software-engineering, and installs where software-engineering is absent, its contribution silent.

### 3. No kind, a declaration, or unresolved

The answer reads the outcome of the declaration of kinds, and where it resolved, the origin of its value:

- **`unfilled` is no kind.** The project has no file for it, so the answer gives the pages written for no kind, and no agent stops or withholds approval for the absence (DEC-013 point 2).
- **`resolved`, with the value from the project's file,** is the declaration, whose kinds select the pages.
- **`undefined`, where the role's provider at that commit names no declaration of kinds, is no kind.** The answer reads which data points the provider defines from its files at that commit. Such a provider predates this record, so nothing could be declared there, and its pages carry no kind: the answer gives them all. So the change that upgrades software-engineering, whose base holds the older one, and a branch begun ahead of the upgrade that has not taken it in, are answered with the pages that carry no kind.
- **Anything else leaves the answer unresolved:** every other outcome, `inert-fail` among them, `undefined` where the provider at that commit names the declaration of kinds, and a value any filler but the project's file gave. A file that exists and cannot be read is inert, so it never ends `unfilled` (Context), and a misspelt kind stops the agents at their next run, whether or not validation ran first. A capability's contribution is no declaration of the project's (DEC-013 point 2), so the answer names it as the reason, rather than taking it.
- **One case stays outside.** A file written where the backbone looks for no data point is no filler: validation warns of it, the data point ends `unfilled`, and the answer gives no kind.

### 4. Which files each page binds on

- **A page with neither a kind nor `covers`,** the general page, binds on every file.
- **A page with `covers` and no kind,** a language's page, binds on the files its patterns match.
- **A page with a kind** binds on the files the declaration gives that kind, its exclusions applied, and where it also has `covers`, only on those its own patterns match too. So a language's page for a kind binds on its language's files among its kind's (DEC-013 point 6).
- **So code of no declared kind** is bound by the pages written for no kind alone, and a file two kinds cover is bound by both kinds' pages.
- **A language's page written ahead of `covers`** has neither field, so it binds on every file, at the third place beside the general page, as ADR-113 point 1 has every page bind. Its lines speak to its language alone, so on other files they find nothing to bind; what it loses is its place over the general page, and a clash between the two is settled as between peers. The answer reports it as information, naming its capability and the fix, upgrading it.
- **Such a page is told by its origin,** which the backbone gives each entry: an entry with neither field that a capability contributes. The general page, from software-engineering's default, is none, and nor is a page the project lists in its own file, which binds as its fields say and is not reported. So a project may list a page of its own with `covers` and no kind, binding on the files it names at the second place, the place DEC-013 point 1 gives a kind no name covers.
- **The answer matches the patterns,** not the agent: an agent gives the answer paths and takes, for each, the pages that bind on it. A path need not exist, so a path about to be written is asked like any other.

### 5. A page's place in the order follows from what it is written for

- **The places,** from the one that holds over the others: first, a page with a kind and `covers`, a language's page for a kind; second, a page with one of the two, a kind's page or a language's page; third, a page with neither, the general page. The project's conventions, which the answer gives from the same commit (point 6), hold over every page wherever they speak (DEC-013 point 8).
- **Where two pages speak to one choice on one file,** the page at the higher place holds. The number of files a page binds on moves it nowhere.
- **Pages at one place are peers,** and the answer gives them one place, ranking neither over the other.
- **The answer ranks pages, not lines.** It reads no line's mark. How blocking lines and lines an accepted record marks stand in the order, and how a clash of two blocking lines is settled, are DEC-013's (points 8, 10 and 11), which the agents apply to the pages they read.
- **Reading carries no precedence.** The answer lists the pages from the third place to the first, and the agent reads them in that order and then the project's conventions. A page read later holds nothing for being read later.

### 6. One answer, which every reader of the pages takes

- **A query software-engineering registers** ([COR-021](../../../.pkit/decisions/core/COR-021-capability-command-dispatch.md)), read-only and offline, resolves both data points through the backbone and answers in one document. The query's name and the document's form are software-engineering's README's.
- **For a commit it is given.** The query resolves both data points as that commit's tree holds them, read from a copy written in its own folder of the agent workspace and removed when it ends, as the floor's check reads a commit it is given (DEC-005 point 2). That copy is no file the project owns, so the query changes nothing in the project, as a query must ([COR-050](../../../.pkit/decisions/core/COR-050-anchors-and-friction.md) point 2). Given a change's head and its base branch instead, it takes the change's base itself, their merge base (DEC-013 point 4), from the base branch as the reader's clone holds it, which the reader fetches first.
- **At the change's base.** Each reader gives the query the base of the change it builds or reviews. Under the build command, the builder gives the commit its brief names, and a reviewer the review command starts gives the commit its brief names; every other reader gives the head it builds or reviews with its base branch. A build that takes in a later commit of its base branch asks again at the new base. The command that writes a design participant's brief gives the commit the piece's work starts from. So an edit to the declaration or to a page's text binds from the next change on.
- **A commit with no provider of the role gives no page and no kind.** Where no capability that provides the role of the list of pages is installed at the commit, such as at the base of the change that installs software-engineering, the list of pages ends `undefined`, and the answer lists no page and reads no declaration of kinds. It still gives the project's conventions. `undefined` where a provider is installed, several and none selected among them, leaves the answer unresolved.
- **A repair is answered as though the broken file were empty.** Where the answer at the commit is unresolved, its cause is the project's own file for the declaration of kinds or for the list of pages, and every path the reader gives is one of those two files, the answer is DEC-013 point 5's: no kind where the declaration is the cause, and no page where the list of pages is. Any other path, or another cause, leaves it unresolved. So the builder of a repair, asking for the paths it will write, and each reviewer, asking for the paths the diff touches, take one answer.
- **The conventions at the same commit.** The answer gives the project's conventions corpus, each file `<project-conventions>` names at that commit with its text there, so each reader takes the conventions from the answer, not from its working tree, the whole order is that commit's, and no entry a change adds binds that change.
- **Resolved,** it lists each page to read, in the reading order of point 5, with its id, its path and its text at that commit, its kind, its place and the patterns of the files it binds on. Given paths, any number in one run, it also names, for each, the pages that bind on it, by place.
- **Set aside:** a page whose kind is not on the list reaches no agent. The answer lists it apart, with the reason, as information (DEC-013 point 3), and lists as information too each page written ahead of `covers` (point 4), which it still lists to read.
- **Unresolved,** with the reason and the fix validation names, where the list of pages is not `resolved` (ADR-113 point 1) though a provider of the role is installed, where point 3 leaves it so, or where a page it would list is not in that commit's tree, save for a repair (above).
- **Every reader of the pages takes it, and none reads the list of pages or the conventions for itself.** The builder's and each reviewer's definitions run the query and take the pages and the conventions from its answer, and say point 5's order, with DEC-013's rules on lines, in place of "the later one holds". The command that writes a design participant's brief ([software-engineering:DEC-010-design-before-code] point 5) runs it with the paths the design's text names, and puts in the brief the pages it gives for them.
- **Resolved, the agent reads** each page and the conventions as the answer gives them, and holds each page to the files the answer gives it, never to its own reading of the patterns.
- **Unresolved, a query that cannot run, or a listed page the agent cannot read:** the software-engineer reports it, with the fix, and changes nothing. A reviewer withholds approval, naming it, as it does for a diff it cannot read. The command that writes a design participant's brief writes none, and reports it to whoever started it. None reads a page the answer does not list.

## Rationale

**Why a second data point, not a field of the project's file for the list of pages.** That file holds pages and their removals. The kinds are another value with another shape and another combination: one answer, the project's, where the pages are merged from every capability. A data point gives the declaration what the backbone already does for data points: validation against a versioned schema, the status report's line, and inertness on uninstall. A file in software-engineering's project folder, read by its own command, would have to build each of these again.

**Why the list of names lives in the data point's schema.** One list, read by the backbone at validation and by the answer, so a misspelt kind is the backbone's error and needs no validator of software-engineering's.

**Why exclusions in the declaration, each with its reason.** The floor's grammar of patterns has no negation, and DEC-013 point 2 has a project leave out of one kind the files another kind holds inside its tree. A reason the schema requires makes each such line a fact a reviewer can read and judge.

**Why a page's kind is not checked against the list.** The list of pages fails closed whole (ADR-113 point 1). A language's capability can be newer than the installed software-engineering, and a page for a kind not yet listed would then stop every agent of a project that declared nothing about it. Set aside and reported, it reaches no agent, as DEC-013 point 3 asks, and the other pages still do.

**Why a page written ahead of `covers` is still read.** The fields are optional, so the data point's version stays and an older language's capability still answers. Refused, its entry would be inert, and under `fail` one capability not yet upgraded would stop every agent. Read as a page with neither field, it binds as ADR-113 point 1 has every page bind, losing only its place over the general page, and the report names the upgrade that restores it.

**Why a newer language's capability declares the software-engineering it needs.** Keeping the data point's version covers only one direction, an older language's capability beside a newer software-engineering. In the other, the installed schema refuses the new fields, and one inert contribution would stop every agent. A version raised would only move that failure to the older language's capabilities. A floor on software-engineering refuses the mismatch at install or upgrade, with its fix, before any agent runs, and declared optional, it lets a language's capability install where software-engineering is not, as ADR-113 asks of a contribution.

**Why `covers` is given, and tested against the bundle, rather than derived from it.** Derived, a page's reach would follow the floor's slot: a bundle the project removed with its reason would leave its language's page binding on every file, and a capability that ships a page and no bundle would have nothing to derive from. Given on the page and held equal by the capability's own test, the two stay in step where both exist, and neither leans on the other.

**Why a page's place follows from its fields.** DEC-013 point 8 places a page by what it is written for, and the entry already says that. A rank written on each entry would be one more field to keep in step, and would let an entry claim a place its page is not written for. A page written for something narrower than a language, such as a framework's practice for one kind, is shipped as a page with a kind and `covers`, a peer of its language's page for that kind.

**Why the answer reads the outcome and the origin.** The backbone already tells the three cases apart (Context): no file ends `unfilled`, and a file that cannot be read ends otherwise. Reading `unfilled` as no kind keeps a project with no declaration reading the pages that carry no kind, and reading everything but the project's resolved file as unresolved keeps an unknown state from passing as no kind. project-management's readers of a data point read `unfilled` the same way; this answer differs only on `undefined` from a provider that predates the declaration of kinds.

**Why `undefined` from a provider that predates the declaration is no kind, and not answered at the head.** The agents read the base, so the change that upgrades software-engineering meets the older one there, and so does every branch begun ahead of the upgrade until it takes in a base that holds it. Read as unresolved, that `undefined` would stop every builder and review of those changes, though nothing could have been declared at that commit. Answered at the head, a branch begun ahead of the upgrade would meet the same `undefined`, and the upgrade's own change would be bound by the pages its diff brings. Where the provider names the declaration of kinds, an `undefined` is a defect, and stays unresolved.

**Why a query software-engineering registers.** The join gives meaning to software-engineering's two data points, so it is the capability's, and the backbone's resolution stays generic. A command filler cannot give it: a data point holds one value for the project, and the answer for a change's files takes those files (COR-052 point 6). Written into each agent's definition, the join would drift (DEC-013, Rationale).

**Why every reader takes it, the design's among them.** A reader that took the list of pages for itself would read every kind's page, with no files to bind it to. A design participant may block on a page's line (DEC-010 point 5), so its brief takes the answer too, for the paths the design names.

**Why at the change's base.** The declaration and the pages decide which document's lines bind on which file, and a judged block judges a change against its document at the base ([project-management:DEC-091-judged-blocks] point 1). Taken at the head, a change could narrow a kind's patterns, or drop a page in the diff that breaks its line, and so take its own files out of the line's reach. The query takes the base from the head and the base branch, so no reader works it out its own way, and the briefs name it where the build command or the review command starts the reader, so a reader whose clone holds an older tip still reads the builder's base.

**Why a commit with no provider of the role gives no page, and is not answered at the head.** Read as unresolved there, every builder and reviewer would stop on the change that brings the pages. Answered with no page, it is judged as its base gives, and the pages bind from the change after it. Answered at its head, it would be the one change bound by its own diff, and a head from elsewhere would have to be told apart, since resolving its tree could start what it registers ([project-management:DEC-067-heads-that-start-programs] point 1), which a query given only a commit cannot do. The cost is that the install change's own code is judged by no page, and that change seldom carries the project's code.

**Why a repair is answered as though the broken file were empty.** The query sees the paths the reader gives, so it can tell a change that touches nothing but the broken file, which has no code for a page to bind on, and answer it as DEC-013 point 5 asks, while any change that touches other code stays stopped. A page file missing from a capability's tree is no file of the project's, so a change that restores it is not told apart this way, a cost DEC-013 names.

**Why the conventions at the same commit, from the answer.** Read in the working tree, at the head, an entry the change adds could cancel a page's line in the diff that breaks it. Read at the commit by each reader by hand, they would be read each reader's own way, the drift the answer ends for the join. So the answer gives them with the pages, from its own copy of that commit's tree.

**Why the answer matches the patterns, and is asked of paths.** An agent matching `**/` by eye can match differently on each run, and the builder and a reviewer could then hold one file to different pages. Matched in code, every agent gets the same pages for the same path, and a pattern matches a path, not a file, so a builder can ask of a path before it writes it.

**Why a page for no kind keeps the capability's name as its id.** A removal override names a page by its id (ADR-113 point 4). Renamed, an id a project's override names would match nothing, and the page the project dropped would reach its agents again.

### Alternatives considered

- **The kinds as a field of the project's file for the list of pages.** Rejected: another value, of another combination (Rationale).
- **A file in software-engineering's project folder, read by a command of its own.** Rejected: validation, versions, the status line and uninstall built again (Rationale).
- **A page's kind checked against the list by the list of pages' schema.** Rejected: one newer capability would stop every agent (Rationale).
- **A contribution with neither `kind` nor `covers` refused, or the data point's version raised.** Rejected: one capability not yet upgraded would stop every agent (Rationale).
- **No floor on software-engineering, or a required one.** Rejected: with none, one capability upgraded ahead of software-engineering would stop every agent; required, a language's capability could not install without software-engineering (Rationale).
- **`covers` derived from the language's bundle; a rank field on each entry; each agent matching the patterns itself.** Rejected (Rationale).
- **The answer taken in the agent's tree, at the change's head, or at its merge onto the base.** Not taken: a change could take its own files out of a page's reach (Rationale; DEC-013, Alternatives).
- **A commit with no provider of the role, or one whose provider predates the declaration, left unresolved or answered at its head.** Not taken: the install or upgrade change, and every branch begun ahead of it, would stop every agent, or be bound by its own diff (Rationale).
- **`undefined` on the declaration of kinds read as no kind whatever the provider.** Rejected: where the provider names it, its absence is a defect (Rationale).
- **A repair of a broken file left unresolved.** Not taken: only a bypass of the gate would land it (Rationale).
- **The conventions read in the agent's working tree, or by each reader at the commit.** Not taken (Rationale).
- **A capability's contribution to the declaration of kinds taken as a declaration.** Rejected: installing a capability would choose the project's pages, where DEC-013 point 2 has the project declare.
- **The general page's id renamed, such as `<capability>.general`.** Rejected (Rationale).

## Implications

- **ADR-113 is overturned in part.** Its points 2 and 3 are named in `overturns`. Its top line then reads *Partially superseded by ADR-114*, with one sentence saying that pages for kinds of software reach the agents through one answer joining the point of pages with the project's declaration of kinds, taken at the change's base, that a fixed order of the kinds of page decides which holds, that points 2 and 3 are overturned, and that points 1, 4 and 5 stand. Its points stay as they stood.
- **ADR-113 point 1 is refined in place,** with a pointer `(refinement per ADR-114)`, in its first two bullets:
  - its first bullet's second sentence is replaced by two: *Its companion schema gives each entry an `id`, a `page`, the page's path in the repository, and optionally a `kind` and `covers`. A page's `id` is the name of the capability that ships it, and for a page written for a kind, `<capability>.<kind>`.*
  - its second bullet's first two sentences read: *software-engineering's pages are the default, its general page and a page for each kind of software, taking part always. A language's capability adds its page and its pages for kinds as a contribution.* Its third sentence reads *Each gives its entries as values, never through a command, so what the point lists depends on the tree's files alone.*
- **ADR-113's opening words that repeat point 1 are refined to match,** and no others:
  - in its plain-terms summary, *its own page is the point's default, and each language's capability adds its page to it* reads *its own pages are the point's default, and each language's capability adds its pages to it*;
  - in its top Decision line, *its own page as the default, always included, and each language's capability adding its page* reads *its own pages as the default, always included, and each language's capability adding its pages*.
- **ADR-113's Changesets item is refined,** with a pointer `(refinement per ADR-114)`: its *so the Python capability needs no floor on software-engineering* reads *so the Python capability needs no floor on software-engineering for its page alone; a language's capability that ships `covers` or a page for a kind declares the optional floor of ADR-114 point 2*.
- **The architect makes these edits** in this change, once a person accepts this record, their words shown to that person first ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5).
- **DEC-013** is accepted with this record, this record's words shown first, and nothing rests on either until both are accepted. DEC-013 names the edits to accepted records that this record's answer needs, among them its edits of DEC-010 point 5, for the design participant's brief, and of project-management's DEC-063 point 3 and DEC-028, for the builder's and each reviewer's brief, and everything accepting the two records authorises.
- **The build** is the mechanism Task DEC-013 names: the declaration of kinds and its schema with the list of names and the exclusions; `kind`, `covers` and the widened `id` in the list of pages' schema, and software-engineering's default with its kinds' pages, the command-line tool's page and name first, so the list is never empty and a declaration can pass validation from the first release; the query; the builder's and each reviewer's definitions and the command that writes a design participant's brief taking the pages and the conventions from its answer; and the base named in the build and review briefs. software-engineering's README names the query and where the project writes its declaration. The build tests each point of this record.
- **Each language's capability** that ships `covers` or a page for a kind tests that its pages' `covers` equal its bundle's, where it ships a bundle.
- **Changesets:** software-engineering declares a `minor` change. A language's capability declares a `minor` change for its `covers` and its pages for kinds, and declares the optional floor on software-engineering point 2 gives, as the release README has a capability declare one.
- **No migration:** no file a project owns changes. A page written for no kind keeps its id, so a removal override a project wrote still matches it. The declaration of kinds is new, and a project with no file for it ends `unfilled` and reads the pages that carry no kind. A name later removed from the list raises the data point's version, and that change carries a migration of the project's file.
