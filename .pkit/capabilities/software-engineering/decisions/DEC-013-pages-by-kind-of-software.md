---
id: DEC-013
title: A project declares the kinds of its software once, and only those kinds' pages of good practice reach its agents
status: proposed
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** software-engineering's pages of good practice can be written for a kind of software, such as a command-line tool, a web service, a web frontend or a library. A project declares once, in a file of its own, which kinds its code is and which files each kind covers. Its builder and reviewers then read the pages of those kinds beside the general ones, each kind's page binding only on its kind's files. Where two pages speak to one choice, a fixed order decides which holds, and two blocking lines that contradict go to the person. There are two costs. Everything is read at the change's base, so a declaration, or a conventions entry that code relies on, lands in a change of its own first. And where the person settles a clash, a small Task writes their answer down first, while the Task that met the clash steps back, giving up its work, and is rebuilt once the answer lands.

Say a project keeps a command-line tool in Python under `src/` and its build scripts under `scripts/`. It declares one kind, a command-line tool covering `src/**`. A builder changing `src/cli/export.py` reads four pages: the general page, the command-line tool page, the Python page and Python's page for command-line tools, and then the project's conventions. A change to `scripts/release.py` is judged by the general and Python pages alone. The web service page reaches no agent, and the project dropped nothing to keep it out.

## Context

The pages of good practice reach the builder and the reviewers through a list software-engineering keeps, to which each language's capability adds its page and from which a project drops a page with its reason. This record calls it the *list of pages*; [pkit:ADR-113] decides it as the point of pages. The general page holds what holds for every kind of software, and a language's page what its language adds ([software-engineering:DEC-007-page-of-good-practice] point 5).

Code also differs by what it is to those who use it. A command-line tool has exit codes and output streams, a web service has requests and their errors, a library has an interface others import, and none of that belongs on the general page. A review of one design, every kind's page listed by default for a project to drop where it does not fit, found three faults (project-kit#3751): the drops multiply with every language's capability installed; a language's page read after a kind's page would override the kind's line on the kind's own code; and nothing says which code a kind's page binds on.

DEC-007 point 6 asks that the pages reach the agents with no line a project writes. Only the project knows which kinds its code is, so this record has it write one line, its declaration of kinds, which overturns that requirement in part, for pages for kinds (Implications). DEC-007 point 6 leaves how the pages reach the agents to an architecture record, and [pkit:ADR-114] decides it for the kinds' pages.

## Decision

**A project declares which kinds of software its code is, and only those kinds' pages of good practice reach its agents, each binding on its kind's files, with a fixed order deciding which page holds.**

### 1. software-engineering names the kinds and ships a page for each

- **A kind of software** is what code is to those who use it: a command-line tool, run as a command; a web service, answering requests over a network; a web frontend, run in a browser for a person; a library, imported by other code.
- **One list of names, software-engineering's.** It adds a name only with that kind's page, in one change. A language's capability gives a page a kind only by a name on that list, and a project declares only those names.
- **A kind no name covers** has no page. The project writes its practice in its own conventions, or lists a page of its own with the files it covers, which binds on them at a language's page's place in the order ([pkit:ADR-114] point 4).

### 2. A project declares its kinds once, in a file of its own

- **Each kind, with the files it covers,** by path pattern, as the floor's bundles declare theirs ([software-engineering:DEC-005-floor-of-checks] point 4), and the files it leaves out, by pattern, each with its reason. A file is the kind's where one of its patterns matches it and none of its exclusions does. One declaration serves every language, those installed later among them, and validation fails on a kind not on the list or an exclusion with no reason.
- **Where one kind's tree holds another's files,** the project leaves them out of the one. Say a Python library ships a command-line entry point inside its package: the library leaves out the entry point's module, with the reason that it is the tool's, and the tool covers it.
- **No declaration, no kind.** A project with no declaration has no kind, and so has one that saved it under a name nothing reads, which validation warns of, and a commit whose software-engineering predates the declaration. Its agents read the pages that carry no kind, and none stops for the absence.
- **A declaration that cannot be read is never taken for none.** The pages to read are unresolved: the builder reports it with the fix and changes nothing, and a reviewer withholds approval, naming it (point 5).
- **Uninstalling software-engineering** leaves the declaration the project's, read by no agent.

### 3. Only the declared kinds' pages reach the agents, through one answer

- **A page that carries no kind,** the general page and each language's page, reaches the agents whatever the project declares. **A page that carries a kind** reaches them only where the project declares that kind. A page whose kind software-engineering does not name reaches none, and is reported as information.
- **One answer for every reader:** each page to read, with the files each binds on, worked out once for the builder, every reviewer and the brief of each participant in a design step ([software-engineering:DEC-010-design-before-code] point 5). No reader takes the list of pages for itself.
- **A removal override** still drops any page, a kind's among them, with its reason ([pkit:ADR-113] point 4).

### 4. Everything is read at the change's base

- **The change's base** is the merge base of the change's head and its base branch, one commit for each head, as [project-management:DEC-097-step-back-and-base] point 1 defines it. The build and review commands name it in their briefs. A build that takes in a later commit of its base branch asks for the answer again.
- **Read there:** the declaration, the pages and the project's conventions, by the builder and the reviewers alike, as a judged block is judged at the base ([project-management:DEC-091-judged-blocks] point 1). A design takes the answer at the commit its piece's work starts from.
- **A change's own edits bind from the next change on.** An edit of the declaration, of an entry of the conventions or of a page's text, as a capability's upgrade makes, is reviewed with the rest of its diff. So a declaration or an entry that code relies on lands in a change of its own first, and that code takes two changes.
- **A commit with no software-engineering gives no page,** so the change that installs it is judged by no page.

### 5. A declaration or list of pages that cannot be read stops every change but its repair

- **A change that edits only the project's own file for the declaration or for the list of pages,** and no other file, is answered as though that file were empty: with no kind where the declaration is the cause, and with no page where the list of pages is. So the repair is built, reviewed and landed as any change.
- **Every other change** takes the unresolved answer, so its builder changes nothing and its reviewers withhold approval until the repair lands.
- **A page file missing at the base from a capability's tree** is no file of the project's, so it stops every change, its repair among them, which lands only by a bypass of the gate or an override of every reviewer.

### 6. A kind's page binds only on its kind's files

- **A kind's page** binds on the files its kind covers, and a language's page for a kind on that language's files among them. A file two kinds cover is bound by both kinds' pages.
- **Code of no declared kind,** such as a build script outside every kind's patterns, is bound by the general page and its language's page alone.
- **A file not yet written is bound as its path says,** so a builder asks which pages bind on a path before it writes it, and a design's reviewers are given the pages for the paths the design names.

### 7. A language's practice for one kind lives in a page of its own

- **The language's capability ships it** as a page that carries the kind's name, which a project drops apart from the language's page. A language's page holds only what holds for every kind in its language.
- **A kind's page names no language.** A *language*, here, is one a program of the kind may be written in. The formats and protocols every program of a kind meets, such as HTML and the browser's document model for a web frontend, are the kind's own.
- **Where no installed capability ships a page for a kind's language,** the form a line takes there goes in the project's conventions. Say a command-line tool is written in Go: the tool's page asks that a failure end the command with a non-zero exit, and the project's conventions say how its Go code does so.

### 8. A fixed order of the kinds of page decides which holds

- **The order,** from the one that holds over all: the project's conventions, wherever they speak; a language's page for a kind; a kind's page and a language's page, as peers; the general page. A page's place is set by what it is written for, never by how many files it binds on, and the order of reading carries none.
- **Which line holds.** Where two pages speak to one choice on one file, the higher page holds, save over a blocking line below it: it may refine that line's form, and never makes it advisory or sets it aside. A blocking line holds over an advisory one wherever the two stand. Two blocking lines of two pages that contradict are point 10's, whatever their places.
- **Peers** are pages at one place, such as two kinds' pages on a file both cover. Where two peers speak to one choice and the project's conventions leave it open, the builder names the clash as a judgement call ([software-engineering:DEC-008-senior-engineer-method] point 1).
- **The project's conventions hold over every page** wherever they speak (DEC-008 point 2), so an entry of theirs is how a person's answer to a clash of two blocking lines binds (point 10).
- **A line whose mark an accepted record sets stands outside the order,** such as a Security line point 12 marks. What such a record asks binds above the pages and the conventions (DEC-008 point 2), so neither changes the line's mark or how it blocks, though either may give the form it takes in a language or a kind. A project that will not keep the line drops its page whole.
- **The codebase's own patterns** rank against every page's lines as DEC-008 point 3 ranks them against the general page's: below the blocking lines, above the advisory ones.

### 9. An entry that departs from a blocking line at the base lands before the code brought to it

- **Two Tasks, the entry's first.** An entry whose code would break a blocking line the change's base holds, a page's or the conventions' own, lands in a Task of its own, before a second Task that brings the code to it, as [project-management:DEC-097-step-back-and-base] point 5 decides for every builder. Two cases meet this: an entry a person chooses on refusing a walking skeleton's entry, and a foundation's convention a later Task changes ([software-engineering:DEC-004-skeleton-conventions-in-corpus] points 3 and 5).
- **The software-engineer keeps to it.** In a skeleton's change it writes no such entry, and builds the skeleton's code to the base's lines. In a Task narrowed to the entry it writes the entry alone. On its Task it names the Tasks that follow and what each waits on.

### 10. Two blocking lines that contradict go to the person, and the held Task steps back

- **The question.** Where two pages' lines marked blocking contradict on one choice on one file (point 8), and no accepted record marks either (point 11), the builder can follow only one. It stops and asks the person which line holds, and on which files. The Task that met the clash is the *held Task*. Under the build command this is a decision question, counting once toward the Task's limit ([project-management:DEC-063-task-builder] point 6), not a contest of a judged block, since the builder grants that the change breaks one line. Its hand-off names the clash as a fault of the pages.
- **The place, asked first.** Where DEC-004 point 4 finds no location or place for the entry, the builder asks the person where it goes, in the same question, before any act is asked for. The place lies inside a location `<project-conventions>` names and passes both of point 4's tests. Where no such place exists, the entry's Task waits for the project to name one, or the person takes another way out.
- **The answer becomes an entry, written by a Task of its own,** in the person's words. It is filed under the held Task's parent and on its integration branch where it names one, declaring at filing that it waits on nothing ([project-management:DEC-085-issue-waits]). The person accepts the entry with its change, as a skeleton's entry is accepted (DEC-004 point 3).
- **The held Task steps back** to wait on the entry's Task, from In Progress or from Review, as [project-management:DEC-097-step-back-and-base] points 2 and 3 decide: its change given up, every act confirmed by the person before any is made, and none made on a refusal. Once the entry lands, the Task is rebuilt from a fresh branch, and designs afresh (DEC-010 point 6).
- **Other ways out.** Where the person refuses an act, or the step back cannot be made, the person takes another way out: the Task's scope changed so its change makes that choice on no such file, or an override of the reviewer that blocks. Where the person takes another way out once the route has run, refusing the entry among them, the held Task's wait is removed.
- **On an integration branch,** the entry reaches the default branch only with that branch ([project-management:DEC-013-branch-and-pr-conventions], "Cascade and closure"), so a change outside it that meets the clash asks the person again.
- **Met at review or at design.** A reviewer blocks on the line left broken and names the other. The fix round's builder, or a design participant's block that the design can meet only by breaking such a line, takes the clash to the person the same way.

### 11. A clash with a line an accepted record marks has its own ways out

- **One line so marked holds** (DEC-008 point 2), so the person is not asked and no entry is written. The builder follows it, and names the clash in its change as a fault of the other page.
- **The reviewer reports it.** That the two lines meet is a reading that sets a blocking line aside. So the reviewer the other line belongs to does not block on it, and reports it as a `[person]` finding naming both lines, which the person sees at the merge ([project-management:DEC-055-pr-lists-answers] point 3). It reports it at each change to that file, until the other page changes.
- **Both lines so marked:** no entry can answer. A form of the change that keeps both lines shows they do not clash. Otherwise the person chooses one of three ways out:
  - a change built another way;
  - one of the two pages dropped whole, with its reason, in a change of its own, which the held Task steps back to wait for, as point 10 says;
  - the person's override of the reviewer that blocks ([project-management:DEC-050-per-reviewer-override]). It holds for that head alone. It merges outside the landing command's steps, so whoever lands it takes, in their place, the steps project-management gives a merge made so.

### 12. What enters a kind's page, and who judges it

- **Admitted as every shipped page is:** an established practice as an advisory line on its standing, and a blocking line only on evidence, where its break is objective on a diff (DEC-008 point 5). A line with no evidence yet may enter as a trial line (DEC-007 point 1). So a kind's page holds no blocking line whose break takes a reading, save its Security lines.
- **Security lines are marked `[block]` with no evidence asked,** on a kind's page and on a language's page for a kind, as the general page's are ([software-engineering:DEC-009-structure-lines-block] point 2). The mark changes no threshold: the security-reviewer's definition decides which break blocks, and no block on such a line is a judged block.
- **Each Security line's defect class is in the security-reviewer's definition.** The change that ships a kind's first line on a class the definition lacks adds the class, which makes every project's security review stricter, whatever kinds it declares. A language's page for a kind ships Security lines only on classes the definition holds.
- **Each line has one reviewer,** as the general page's lines have (DEC-007 point 7), so one defect draws one block, and in a clash, the reviewer that blocks on the line left broken is the one whose line it is.

## Rationale

**Why a declaration, not a drop for each page that does not fit.** The kinds a project's code is are one fact. Under drops, it is restated in an override for every page of every kind it is not, from every capability, and a capability installed later brings pages that reach the agents until someone drops them. Declared once, the fact selects every page.

**Why patterns, with exclusions and their reasons.** A repository rarely holds one kind alone, and a kind's line, such as how a command reports its exit, means nothing on a build script. Without exclusions, a library's command-line entry point would meet both the library's "never exit the process" and the tool's "exit non-zero on failure". The floor meets the same case so (DEC-005, "Two languages in one repository"). One list of names, software-engineering's, makes a misspelt kind a validation error, not a page that reaches nobody in silence.

**Why no declaration is no kind, and a broken one stops the agents.** Were a missing declaration unresolved, every project installed ahead of it would stop on the day this ships. A declaration that cannot be read meant to select pages, so read as none, a misspelt kind would leave its pages unread in silence. [pkit:ADR-113] has the list of pages fail closed for the same reason.

**Why one answer, at the change's base.** Joined by each agent from its own definition, the join would drift. Taken at the head, a change could narrow a kind's patterns and take its own files out of a page's reach, or add an entry that cancels a page's line in the diff that breaks it: the self-serving edit DEC-091 point 1 keeps out by judging at the base. The base is the merge base, one commit for each head, for the reasons [project-management:DEC-097-step-back-and-base] gives. Answered at its head, the change that installs software-engineering would be the one change bound by its own diff, and would have to be told apart from a head from elsewhere ([project-management:DEC-067-heads-that-start-programs] point 1), which a query given only a commit cannot do.

**Why a repair is answered as though its file were empty.** Read at the base, a broken file stops every change once it lands, its repair among them. A change that edits nothing but that file carries no code for a page to bind on, so answering it without the file loses nothing.

**Why the software-engineer writes a departing entry apart from its code.** Its reviewers read the conventions at the base (point 4), so an entry binds nothing on the change that writes it, and code brought to it there breaks a line every reviewer still holds. [project-management:DEC-097-step-back-and-base] cuts the Tasks so for every builder, and gives the reasons for the order. This record has its own agent keep to it.

**Why a fixed order, not the later page nor the fewer files.** Under [pkit:ADR-113] point 3, a language's page read after a kind's page would override the kind's line on the kind's own code. Counting files fails too: a tool covering `**` beside Python in four scripts would put Python's page over the tool's, and moving a file would change which line holds. What a page is written for measures what it knows of a file. A blocking line's mark is its owner's choice on evidence, which a narrower page or a peer does not hold, so it may refine the line's form but not lift its mark or set the line aside. A line an accepted record marks stands outside the order by a rule, so no list of such lines needs widening as records come.

**Why two blocking lines that contradict go to the person, and the answer to a Task of its own.** The builder can follow only one, so a block on the other asks what no fix can give. A contest would settle one finding, and the fix that follows the upheld line breaks the other, so the clash would come back; a decision question settles the pair. Read at the base, an entry in the held change binds nothing there, and the block would stand. Landed first, it binds every change after it, so the clash is answered once for those files, in the person's words. The place is asked first, inside a location the agents read, so no work is given up for an entry no reader would see.

**Why the held Task steps back.** The answer binds only once its entry lands, and the held change's branch cannot take it in. So the Task waits as [project-management:DEC-097-step-back-and-base] has any Task wait on a change its branch cannot take in, for the reasons that record gives: its work rests on a base without the entry, and a branch kept would bring the clash back.

**What the route costs.** For each clash, the person answers a question, naming a place for the entry where the conventions offer none; schedules the entry's Task, and directs a seat to it where the held Task is in no Milestone and the project declares pools; confirms each act of the step back; accepts the entry and authorises its merge; and schedules the held Task again where it went to Todo. The held Task loses its work so far, waits for a second Task to land, and spends one question of its limit. On an integration branch, a change outside it meets the clash again.

**Why a line an accepted record marks has its own ways out.** No entry can set such a line aside, and where one line of the pair is such a line, the order of authority already answers, so asking the person would ask what is decided. That the two lines meet is still a reading that sets a blocking line aside, so the person sees it. Where both are, only the change or the pages can give: only a dropped page lasts, and the override is paid again at each later change to the file.

**Why a kind's page holds no blocking line that takes a reading, save its Security lines.** DEC-009, DEC-010 and DEC-011 each made a line blocking on its own evidence, naming for that line what it overturned. A rule letting a kind's page carry such lines in advance would overturn the same points for lines nobody has written. A Security line's mark only tells the builder where a reviewer blocks, and its class joins the definition with the first line on it, since a mark on a class the definition lacks has no reviewer behind it.

### Alternatives considered

- **Every kind's page listed by default, for a project to drop.** Rejected: the drops multiply with each capability, and nothing says which code a kind's page binds on.
- **A capability for each kind, installed as the declaration.** Rejected: a language's page for a kind would reach every project its language reaches.
- **Each kind as a section of one page.** Rejected: a page is dropped only whole (DEC-007 point 6).
- **The kinds stated in the project's conventions, in prose.** Rejected: every kind's page would still reach the agents, and nothing would check the names.
- **Everything read at the change's head, or at its merge onto the base.** Not taken. It saves a change, but an edit binding its own change could bind only once a person accepted its exact content, again after every fix round or merge of the base, and project-management's records on stale verdicts and judged blocks would be overturned in part.
- **The conventions at the head; a broken file left to stop its own repair.** Not taken (Rationale).
- **The held change waiting at review for the entry, or the answer counting at once in it, as a ruling does ([project-management:DEC-091-judged-blocks] point 4).** Not taken: the first meets the clash at every look, and the second needs review and landing built to carry the answer.
- **No route at all, the person overriding the block each time.** Not taken: it keeps no answer.
- **The later page holds; the page binding on fewer files holds; the lines outside the order listed by name.** Rejected (Rationale).

## Implications

- **What accepting this record authorises,** each named below:
  - [pkit:ADR-113] points 2 and 3 overturned by [pkit:ADR-114], with its refinements of ADR-113;
  - a kind's Security lines marked with no evidence asked, overturning DEC-007 point 1 and DEC-008 point 5 in part;
  - pages for kinds reaching the agents through a project's declaration, overturning DEC-007 point 6 in part;
  - everything read at the change's base, with the costs points 4 and 5 give;
  - a departing entry landing first, overturning DEC-004 points 3 and 5 in part;
  - DEC-004 points 4 and 6 widened, for a person's answer to a clash;
  - a clash's route (points 10 and 11) and its cost to the person;
  - the refinements below, and the Tasks.
- **Accepted together.** This record rests on [project-management:DEC-097-step-back-and-base] for the change's base, the step back and the overturn of [project-management:DEC-060-foundation-before-slices] points 2 and 5 in part. [pkit:ADR-114] overturns [pkit:ADR-113] points 2 and 3, which give each agent the list of pages alone and have the page read later hold, so neither gives what points 3, 6 and 8 here require. ADR-114 names them in its `overturns`; this record's front matter names none. A person accepts the three records in this change, ADR-114's and DEC-097's words shown with this one's, and nothing rests on any until all three are.
- **Overturned in part.** Each record below names DEC-013 in its *Partially superseded* line, opening one where it has none, with the passage and the case, and the passage stays as it stood:
  - [software-engineering:DEC-007-page-of-good-practice] point 1's "A blocking line enters only on evidence", and [software-engineering:DEC-008-senior-engineer-method] point 5's "A blocking line enters only on evidence, where its break is objective on a diff", for the Security lines of a kind's page and of a language's page for a kind, which point 12 marks with no evidence asked;
  - DEC-007 point 6's "with no line a project writes", for pages for kinds, which reach the agents only where the project declares the kind, through the one answer [pkit:ADR-114] decides (point 2). Point 6 is not rewritten;
  - [software-engineering:DEC-004-skeleton-conventions-in-corpus] point 3's "Where the new entry states a rule the skeleton's code does not follow, the agent brings the code to it in the same change, and the person accepts the new entry there", and its point 5's "Where the software-engineer builds that Task, it changes the convention's entry too, where the convention has one, and a person accepts the changed entry with that Task's change", for an entry whose code would break a blocking line the change's base holds (point 9).

  The two passages of DEC-004 make one choice, an entry and the code brought to it in one change, which [project-management:DEC-060-foundation-before-slices] points 2 and 5 state in project-management's terms, and which [project-management:DEC-097-step-back-and-base] overturns in part for the same entry. Each passage stays wrong for a departing entry, so each is overturned in part, and the rest of each record stands.
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown to that person first (COR-066 point 5). Each made in place carries the pointer *(refinement per [software-engineering:DEC-013-pages-by-kind-of-software] point N)*, N the point it rests on, or adds this record to a pointer its sentence already has. Each that changes what its record decides is a decision of its own, which accepting this record accepts (the decisions README, "Refining an accepted record"). The edits to DEC-008 point 2 and to the Implications of DEC-008 and DEC-009 only repoint a citation, and DEC-001's only widens a pointer.
  - **DEC-004 point 4,** widened: at its end it adds *Where a person answering a clash of two blocking lines names a place for the entry, and this point finds no location or place for it, the agent writes at the place the person named, where that place lies inside a location `<project-conventions>` names and passes both tests above; where it does not, the agent writes none and says so, and the Task filed for the entry waits for the project to name such a location.*
  - **DEC-004 point 6,** widened: its heading reads *Other work is left as DEC-001 has it, save a person's answer to a clash of blocking lines*; its first sentence reads *This record decides only the conventions a foundation settles, and a person's answer to a clash of two blocking lines.*; and after that sentence it adds *Where a person answers which of two blocking lines holds on some files, the software-engineer that builds the Task filed for that answer writes it, in the person's words, as an entry at the place point 4 finds or admits, in the form point 2 gives, and the person accepts it as point 3 says.*
  - **DEC-007,** refined:
    - its plain-terms paragraph's first sentence reads *software-engineering ships a general page of good practice and a page for each kind of software, such as a command-line tool, and a capability for a language may ship one for its language and one for each kind in it.*, and after its third sentence it adds *A kind's page reaches a project only where the project declares that kind, and binds only on that kind's files.*;
    - its Decision line's "software-engineering ships a page of good practice, and a language's capability may ship one" reads *software-engineering ships pages of good practice, and a language's capability may ship its own*;
    - point 5 adds, after its first sentence, *It holds only what holds for every kind of software in its language, and its practice for one kind goes in a page of its own for that kind.*, and its "It reaches the agents as ADR-113 decides" reads *It reaches the agents as ADR-113 and ADR-114 decide*;
    - point 7 adds at its end *A kind's page, and a language's page for a kind, give their lines to the `code-reviewer` and the `security-reviewer` as the general page gives its own. A kind's page ships a Security line on a defect class the security-reviewer's definition lacks only in the change that adds the class to it, and a language's page for a kind only on a class the definition holds.*
  - **DEC-002 point 4:** its "project-specific rules are read from the overlay-resolved `<project-conventions>` corpus (ADR-013)" reads *project-specific rules are read from the overlay-resolved `<project-conventions>` corpus (ADR-013), as it stands at the change's base, from the one answer ADR-114 decides*; its "Each reviewer reads the pages through the point of pages, beneath the project's own rules" reads *Each reviewer reads the pages through the point of pages, taking them, with the files each binds on, from that same answer, beneath the project's own rules*; and its pointer adds this record, points 3 and 4.
  - **DEC-008 point 2:** its citation for the project's conventions winning over a page points to point 8 here, in place of ADR-113 point 3.
  - **DEC-010 point 5:** the pages of good practice in an agent participant's brief are those the one answer gives for the paths the design's text names, and the conventions corpus in it is the one that answer gives, both at the commit the piece's work starts from.
  - **DEC-010 point 6:** its first bullet's "On a piece's first build," reads *On a piece's first build, a Task's first build after it stepped back ([project-management:DEC-097-step-back-and-base] point 2) counting as one,*.
  - **DEC-001 point 5:** its pointer reads *(refinement per [software-engineering:DEC-004-skeleton-conventions-in-corpus], for the conventions a walking skeleton sets and for a person's answer to a clash of blocking lines, and per [software-engineering:DEC-007-page-of-good-practice])*.
  - **DEC-008 and DEC-009:** the item of each one's Implications that leaves pages for kinds of software undecided points here.
- **"Through the point of pages" stays true.** The records of this capability that have an agent read the pages through the point of pages are not edited for this record: the one answer is built on the list of pages, so an agent that takes the answer reads the pages through it.
- **Tasks, filed under project-kit#3628,** each citing this record:
  - **The mechanism,** software-engineering's: the list of kinds, the declaration, a page's kind and the answer [pkit:ADR-114] decides, with the command-line tool's page and name and project-kit's own declaration, so the list is never empty. The builder's and each reviewer's definitions, and a design participant's brief, take the pages and the conventions from the answer. Its tests cover each point of [pkit:ADR-114]. Its changeset declares `requires_capabilities: {project-management: release}`, since its agents take the base from the briefs that [project-management:DEC-097-step-back-and-base]'s Task has project-management's commands name. Its edits make the definitions say:
    - the software-engineer's: on a clash, it asks the person as point 10 says, the place first, ends unfinished once a wait on the entry's Task is recorded, and builds as any other way out the person takes says; it follows a line an accepted record marks (point 11); it asks for the answer again once it takes in its base (point 4); it handles a departing entry as point 9 says; and its line that it writes entries only for a skeleton's conventions also admits a foundation's convention changed and a Task filed for a person's answer to a clash;
    - each reviewer's: it blocks on the line left broken, naming the other (point 10), and reports as a `[person]` finding a line it does not block on because a record's line outranks it (point 11).
  - **The other three kinds' pages** point 1 names, each with its kind's name and each Security line's class added to the security-reviewer's definition where it lacks it, its changeset saying the security review grows stricter for every project (point 12).
  - **software-engineering's README and user guide,** with the software analysis they touch, saying what points 2 to 12 give a project and what they cost it.
  - **A clash's route in project-management's pm skill,** with a project-management changeset, in the Task [project-management:DEC-097-step-back-and-base] names or beside it: where software-engineering is installed, the worker's loop and the review step ask the person for the entry's place first, file the entry's Task declaring its wait, and have the held Task step back as DEC-097 decides.
- **Not decided here,** and relied on by nothing: how the declaration is kept and read, and how the agents take the answer, which are [pkit:ADR-114]'s; checks of the floor for one kind in any language (DEC-005 point 4 stays a bundle for each language); and whether a walking skeleton proposes the project's declaration of kinds, which would bind from the change after the skeleton's (point 4).
- **A follow-up on blocking lines, not decided here** ([COR-007](../../../decisions/core/COR-007-pattern-extraction.md)). Several records overturn DEC-007 point 1 or DEC-008 point 5 for a few lines each, this one among them. One standing rule for how such a line becomes blocking, on evidence and by a record that names the line, may take the place of the next such overturn. Whether to write it is left to a record of its own.
- **Surface change:** each Task declares its changeset. **No migration:** no file a project owns changes, a project with no declaration reads the pages that carry no kind (point 2), and the declaration is a file the project adds when it chooses.
