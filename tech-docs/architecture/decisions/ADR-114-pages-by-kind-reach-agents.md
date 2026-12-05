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

**In plain terms:** [software-engineering:DEC-013-pages-by-kind-of-software] has a page of good practice for each kind of software, such as a command-line tool, reach a project's agents only for the kinds the project declares, each page binding on its kind's files, with a fixed order deciding which page holds. This record decides how. The project writes its declaration in its file for a second data point software-engineering defines, the *point of kinds*, whose schema holds the one list of kinds' names. Each entry in the point of pages says what its page is written for: a kind, a language's files, both or neither. A command software-engineering registers reads both points and gives one answer: each page to read, its place in the order, and the files it binds on. The builder and every reviewer take that answer when they run, in place of reading the point of pages alone. A project with no declaration has no kind; a declaration that cannot be read leaves the answer unresolved, and the agents stop.

Say a project declares a command-line tool covering `src/**`, and the Python capability is installed. The answer lists four pages: the general page, the command-line tool's page, Python's page and Python's page for command-line tools. Asked about `src/cli/export.py`, it names all four, Python's page for command-line tools holding over the rest. Asked about `scripts/release.py`, it names Python's page and the general page. Misspell the kind as `cli-tool`, and validation fails on the file, the answer is unresolved, and the builder reports it and changes nothing.

## Context

DEC-013 decides what the pages for kinds must give and leaves how they reach the agents to an architecture record. This is that record.

[ADR-113](ADR-113-shipped-conventions-pages.md) cannot give it as it stands. Its point 2 has each agent read the point of pages alone, which knows no project's kinds and no files a page binds on (DEC-013 points 3 and 4). Its point 3 has the page read later hold, so a language's page read after a kind's page would hold over the kind's line on the kind's own code (DEC-013 point 6). Its other points meet DEC-013 and stand: the point of pages, additive, with inert policy `fail` (point 1); a page dropped by a removal override with its reason (point 4); nothing left behind on uninstall (point 5).

Two facts of the backbone's resolution of a data point ([COR-052](../../../.pkit/decisions/core/COR-052-slots.md)) carry point 3 below, and a reader can check both in the resolver's `single` combination and its tests of a broken project filler:

- **No file, no default:** a point with no filler declared and no default ends with the outcome `unfilled`.
- **A file that exists is a declared filler.** Where it does not parse, its envelope is malformed, it targets another version of the point, or the point's schema refuses its value, it answers nothing and is listed inert. Under inert policy `fail` the outcome is then `inert-fail`, and under `fallback` `no-answer`: never `unfilled`.

## Decision

**software-engineering defines a second data point, the point of kinds, which the project's file alone fills with its kinds and their files, and whose schema holds the one list of kinds' names. Each entry in the point of pages may name the kind its page is written for and its language's files. A query software-engineering registers joins the two points into one answer, giving each page its place in a fixed order and the files it binds on, and the builder and every reviewer take it when they run. `unfilled` on the point of kinds is no kind, a declaration the project's file gives selects the pages, and anything else leaves the answer unresolved.**

### 1. The point of kinds holds the declaration, and its schema the list of names

- **The point** is `pkit::good-practice:kinds`, under the role of the point of pages (ADR-113 point 1). It is `single`, with no default, and its inert policy is `fail`: a reviewer blocks on a kind's page's lines, so its use is enforcing (COR-052 point 6).
- **The project's file is its one filler.** Each entry names a kind, once, and the files it covers by path pattern, in the grammar the floor's bundles use ([software-engineering:DEC-005-floor-of-checks] point 4).
- **The list of kinds' names** is the enumeration of names in the point's companion schema, and is kept nowhere else. A name joins it in the change that adds its kind's page to software-engineering's default, and a test of software-engineering's holds the two in step, each way.
- **Checked by the backbone.** A file naming a kind not on the list holds a value the schema refuses: an error in validation, and an inert filler, which leaves the point unresolved (COR-052 point 2). A name added widens the schema and raises no version (COR-052 point 5). A name removed breaks the files that declare it, and raises the version.
- **On uninstall** the file stays the project's. With no active provider of the role, the backbone checks its envelope, reads no value, and reports it.

### 2. Each entry in the point of pages says what its page is written for

- **`kind`,** optional: the name of the kind a page is written for.
- **`covers`,** optional: the files of the page's language, by path pattern in the same grammar. A language's capability gives it on each page it ships.
- **`id`:** for a page written for no kind, the name of the capability that ships it, as ADR-113 point 1 has it; for a page written for a kind, the capability's name and the kind's, as `<capability>.<kind>`. So one capability's pages never collide in the additive point, and a project drops a language's page for a kind apart from the language's page (DEC-013 point 5).
- **software-engineering's default** lists its general page and a page for each kind on the list. A language's capability contributes its page and its pages for kinds.
- **The point's schema checks a `kind` for its form only, never against the list.** Under `fail`, a contribution the schema refused would leave the point of pages unresolved for every agent, as soon as a language's capability newer than the installed software-engineering shipped a page for a kind not yet listed. The answer sets such a page aside instead (point 6).

### 3. No kind, a declaration, or unresolved

The answer reads the outcome of the point of kinds, and where it resolved, the origin of its value:

- **`unfilled` is no kind.** The project has no file for the point, so the answer gives the pages written for no kind, and no agent stops or withholds approval for the absence (DEC-013 point 2).
- **`resolved`, with the value from the project's file,** is the declaration, whose kinds select the pages.
- **Anything else leaves the answer unresolved:** every other outcome, `inert-fail` and `undefined` among them, and a value any filler but the project's file gave. A file that exists and cannot be read is inert, so it never ends `unfilled` (Context), and a misspelt kind stops the agents at their next run, whether or not validation ran first. `undefined` means the role's provider defines the point of pages and not the point of kinds, which no provider meeting this record does. A capability's contribution to the point is no declaration of the project's (DEC-013 point 2), so the answer names it as the reason, rather than taking it.
- **One case stays outside.** A file written where the backbone looks for no point is no filler: validation warns of it, the point ends `unfilled`, and the answer gives no kind. That warning is how the project learns of it.

### 4. Which files each page binds on

- **A page with neither a kind nor `covers`,** the general page, binds on every file.
- **A page with `covers` and no kind,** a language's page, binds on the files its patterns match.
- **A page with a kind** binds on the files the declaration gives that kind, and where it also has `covers`, only on those its own patterns match too. So a language's page for a kind binds on its language's files among its kind's (DEC-013 point 4).
- **So code of no declared kind** is bound by the pages written for no kind alone, and a file two kinds cover is bound by both kinds' pages.
- **A language's page written before `covers`** has neither field, so it is read as a page with neither: it binds on every file, at the third place beside the general page, as ADR-113 read it before. Its lines speak to its language alone, so on other files they find nothing to bind; what it loses is its place over the general page, and a clash between the two is settled as between peers. The answer reports such a page as information, naming its capability as older than `covers` and the fix, upgrading it (point 6).
- **Such a page is told by its origin,** which the backbone's resolution gives each entry of the point: an entry with neither field that a capability contributes. The general page, from software-engineering's default, is none, and nor is a page the project lists in its own file for the point, whose origin is the project's. The project's page binds as its fields say, as a shipped page with the same fields would (ADR-113 point 1), and the answer reports nothing of it.
- **The answer matches the patterns,** not the agent: an agent gives the answer its files and takes, for each, the pages that bind on it.

### 5. A page's place in the order follows from what it is written for

- **The places,** from the one that holds over the others: first, a page with a kind and `covers`, a language's page for a kind; second, a page with one of the two, a kind's page or a language's page; third, a page with neither, the general page. The project's conventions, read through `<project-conventions>`, hold over every page wherever they speak (DEC-013 point 6).
- **Where two pages speak to one choice on one file,** the page at the higher place holds. The number of files a page binds on moves it nowhere.
- **Pages at one place are peers,** whatever puts them there, and the answer gives them one place, ranking neither over the other.
- **The answer ranks pages, not lines.** It reads no line's mark. How a clash between peers is settled, that a blocking line stays blocking under a page higher in the order, where the lines [software-engineering:DEC-009-structure-lines-block] decides and the codebase's own patterns stand, and that what an accepted record asks binds above the pages and the conventions alike, are DEC-013 point 6's, and the agents apply them to the pages they read.
- **Reading carries no precedence.** The answer lists the pages from the third place to the first, and the agent reads them in that order and then the project's conventions. A page read later holds nothing for being read later.

### 6. One answer, which every agent takes when it runs

- **A query software-engineering registers** (COR-021), read-only and offline, resolves both points through the backbone and answers in one document. The query's name and the document's form are software-engineering's README's.
- **Resolved,** it lists each page to read, in the reading order of point 5, with its id, its path, its kind, its place and the patterns of the files it binds on. Given the paths of files, it also names, for each path, the pages that bind on it, by place.
- **Set aside:** a page whose kind is not on the list reaches no agent. The answer lists it apart, with the reason, as information (DEC-013 point 3). It lists as information too each page written before `covers` (point 4), which it still lists to read.
- **Unresolved,** with the reason and the fix validation names, where the point of pages is not `resolved` (ADR-113 point 1), where point 3 leaves it so, or where a page it would list is not in the tree.
- **The builder's and each reviewer's definitions** run the query before they read `<project-conventions>`, in place of the backbone's command for reading one point on the point of pages, and say point 5's order, with DEC-013 point 6's rules for peers and for blocking lines, in place of "the later one holds".
- **Resolved, the agent reads** each page listed and holds each to the files the answer gives it.
- **Unresolved, or a query that cannot run, or a listed page the agent cannot read:** the software-engineer reports it, with the fix, and changes nothing. A reviewer withholds approval, naming it, as it does for a diff it cannot read. Neither reads a page the answer does not list.
- **Taken when the agent runs, in the tree it works in.** A declaration changed reaches the next run with no step between. A run in a clone at a pinned commit reads that commit's points, so a reviewer judges by the pages and the kinds of the tree it reviews.

## Rationale

**Why a second point, not a field of the project's file for the point of pages.** That file holds pages and their removals. The kinds are another value with another shape and another combination: one answer, the project's, where the pages are merged from every capability. A point gives the declaration what the backbone already does for points: validation against a versioned schema, the status report's line, and inertness on uninstall. A file in software-engineering's project folder, read by its own command as the floor's reasons are, would have to build each of these again.

**Why the list of names lives in the point's schema.** One list, read by the backbone at validation and by the answer, so a misspelt kind is the backbone's error and needs no validator of software-engineering's. A list in a file of its own would be a second place for validation to be taught to read.

**Why a page's kind is not checked against the list.** The point of pages fails closed whole (ADR-113 point 1). A language's capability can be newer than the installed software-engineering, and a page for a kind not yet listed would then stop every agent of a project that declared nothing about it. Set aside and reported, it reaches no agent, as DEC-013 point 3 asks, and the other pages still do.

**Why a page written before `covers` is still read.** The fields are optional, so the point's version stays and a language's capability older than this record still answers. Refused, or targeting another version, its entry would be inert, and under `fail` one capability not yet upgraded would stop every agent, as with a page of an unlisted kind. Read as a page with neither field, it binds as it did under ADR-113, losing only its place over the general page, and the report names the upgrade that restores it.

**Why a page's place follows from its fields.** DEC-013 point 6 places a page by what it is written for, and the entry already says that: a kind, a language's files, both or neither. A rank written on each entry would be one more field to keep in step with the other two, and would let an entry claim a place its page is not written for.

**Why the answer reads the outcome and the origin.** The backbone already tells the three cases apart (Context): no file ends `unfilled`; a file that cannot be read ends otherwise. Reading `unfilled` as no kind keeps every project installed today working as before, and reading everything but the project's resolved file as unresolved keeps an unknown state from passing as no kind. project-management's readers of a point read `unfilled` the same way and anything but `resolved` as unread; this answer differs only on `undefined`, since one provider defines both points here.

**Why a query software-engineering registers.** The join gives meaning to software-engineering's two points, so it is the capability's, and the backbone's resolution stays generic. A command filler cannot give it: a point holds one value for the project, and the answer for a change's files takes those files (COR-052 point 6). Written into the builder's and each reviewer's definitions, the join would be written once in each and drift (DEC-013, Rationale). A query run when the agent runs is never out of date (ADR-113, Rationale).

**Why the answer matches the patterns.** An agent matching `**/` by eye can match differently on each run, and the builder and a reviewer could then hold one file to different pages. Matched in code, as the floor's check matches its bundles' patterns, every agent gets the same pages for the same file.

**Why a page for no kind keeps the capability's name as its id.** A removal override names a page by its id (ADR-113 point 4). Renamed, an id a project's override names would match nothing, and the page the project dropped would reach its agents again.

### Alternatives considered

- **The kinds as a field of the project's file for the point of pages.** Rejected: another value, of another combination (Rationale).
- **A file in software-engineering's project folder, read by a command of its own.** Rejected: validation, versions, the status line and uninstall built again (Rationale).
- **The list of names in a file of its own.** Rejected (Rationale).
- **A page's kind checked against the list by the point of pages' schema.** Rejected: one newer capability would stop every agent (Rationale).
- **A contribution with neither `kind` nor `covers` refused by the point's schema, or the point's version raised.** Rejected: one capability not yet upgraded would stop every agent (Rationale).
- **A rank field on each entry.** Rejected (Rationale).
- **Each agent matching the patterns itself.** Rejected (Rationale).
- **`undefined` on the point of kinds read as no kind.** Rejected: one provider defines both points, so its absence is a defect, not a choice.
- **A capability's contribution to the point of kinds taken as a declaration.** Rejected: installing a capability would choose the project's pages, where DEC-013 point 2 has the project declare.
- **The general page's id renamed, such as `<capability>.general`.** Rejected (Rationale).

## Implications

- **ADR-113 is overturned in part.** Its points 2 and 3 are named in `overturns`. Its top line then reads *Partially superseded by ADR-114*, with one sentence saying that pages for kinds of software reach the agents through one answer joining the point of pages with the project's point of kinds, that a fixed order of the kinds of page decides which holds, that points 2 and 3 are overturned, and that points 1, 4 and 5 stand. Its points stay as they stood.
- **ADR-113 point 1 is refined in place,** with a pointer `(refinement per ADR-114)`, in its first two bullets:
  - its first bullet's second sentence is replaced by two: *Its companion schema gives each entry an `id`, a `page`, the page's path in the repository, and optionally a `kind` and `covers`. A page's `id` is the name of the capability that ships it, and for a page written for a kind, `<capability>.<kind>`.*
  - its second bullet's first two sentences read: *software-engineering's pages are the default, its general page and a page for each kind of software, taking part always. A language's capability adds its page and its pages for kinds as a contribution.* Its third sentence reads *Each gives its entries as values, never through a command, so what the point lists depends on the tree's files alone.*
- **ADR-113's opening words that repeat point 1 are refined to match,** and no others:
  - in its plain-terms summary, *its own page is the point's default, and each language's capability adds its page to it* reads *its own pages are the point's default, and each language's capability adds its pages to it*;
  - in its top Decision line, *its own page as the default, always included, and each language's capability adding its page* reads *its own pages as the default, always included, and each language's capability adding its pages*.
- **The architect makes these edits** in this change, once a person accepts this record, their words shown to that person first ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5).
- **DEC-013** is accepted with this record, this record's words shown first, and nothing rests on either until both are accepted.
- **The build** is the Task DEC-013 names under project-kit#3628: the point of kinds and its schema with the list; `kind` and `covers` in the point of pages' schema, and software-engineering's default with its kinds' pages; the query; the builder's and each reviewer's definitions taking its answer; and software-engineering's README, which names the query and where the project writes its declaration, since this record does not reach a project that installs the capability. Its tests:
  - a page of a kind the project does not declare stays out of the answer;
  - no file for the point of kinds gives the pages written for no kind;
  - a file naming a kind not on the list fails validation and leaves the answer unresolved;
  - a contribution to the point of kinds leaves the answer unresolved;
  - a page whose kind is not on the list is set aside, as information;
  - a contribution with neither `kind` nor `covers` binds on every file at the third place, reported as information, and an entry of the project's file with neither binds the same way, unreported;
  - a language's page for a kind binds on its language's files among its kind's, and the places follow point 5;
  - the list and the default's pages for kinds are in step.
- **Changesets:** software-engineering declares a `minor` change, and a language's capability a `minor` change for its `covers` and its pages for kinds.
- **No migration:** no file a project owns changes. A page written for no kind keeps its id, so a removal override a project wrote still matches it. The point of kinds is new, and a project with no file for it ends `unfilled` and reads the pages it read before. A name later removed from the list raises the point's version, and that change carries a migration of the project's file.
