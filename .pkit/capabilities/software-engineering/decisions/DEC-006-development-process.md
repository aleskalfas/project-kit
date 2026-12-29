---
id: DEC-006
title: The software grows in pieces of work, each framed, built, tested on its real paths and landed working
status: accepted
date: 2026-12-02
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

*Partially superseded by [software-engineering:DEC-010-design-before-code], [software-engineering:DEC-016-technology-choices] and [software-engineering:DEC-021-focus-of-the-code-reviewers-readings].* DEC-010 overturns point 10's "no process definition on the process substrate" and its "no command", for the design steps, which a process definition, the command that starts a participant and posts its verdict, and the build command's design run carry, its "no skill" standing; point 2's "All else is designed piece by piece (point 4)" and the bold decision's "nothing is designed up front beyond a foundation", for a parent's sketch; the Rationale's "a process on the substrate would track a second position for work the tracker already tracks", for the design steps; and the Alternatives' "a gate that waits for a screen's design", not taken there, for the design step. A library in a chooser's scope (DEC-016) starts with the chooser's approval in the design, before any code, and needs no record. Overturned, for a library so approved: the Decision's "A choice that binds beyond the piece is decided only in the records and the conventions corpus"; point 4's "It holds only what binds nothing beyond its piece", "A choice that later work builds on starts with its record, and no work rests on it until a person accepts the record", "An architectural choice goes to an architecture record" and "No design document of the piece's own, file beside the code or comment decides such a choice"; and point 9's "accepted records of the shared architectural choices", read as holding one for each library. DEC-021 overturns point 1's "never the reviewer's", for the check that a change does what its task says, which the `code-reviewer` makes too.

## Context

software-engineering makes an agent write a project's code to the project's conventions ([software-engineering:DEC-001-producer-agent-and-conventions-seam]), reviews it before it merges ([software-engineering:DEC-002-code-review-panel]), and holds it to a floor of checks ([software-engineering:DEC-005-floor-of-checks]). Nothing says how a piece of work goes from its first idea to its merge: how big it is, what its tests must show, and when it is done. An adopting project that wrote about 13,500 lines through 202 builder runs showed the cost: each builder saw one issue, each review read one diff, and nothing looked past either (project-kit#2658).

Another adopting project, a trip planner, ran such a process from July to August 2026. Its rule that each unit ships a test of its real paths, carried in its agent's definition, held on every later piece of work, and its reviews told a stand-in at the system's edge from one of the code under test. Its ladder of steps on the process substrate, with a stored run receipt, was given up within four days, the receipt went stale the day it was written, its discipline presets stayed at their default, and its gate for screen designs never fired. It also found tests whose failures never failed the test runner.

project-management tracks the work, opens, gates and lands a change, and has a person accept a foundation's records before its walking skeleton ([project-management:DEC-060-foundation-before-slices]), as [software-engineering:DEC-004-skeleton-conventions-in-corpus] has a person accept the conventions the skeleton writes. Pull requests are to leave project-management for a capability of their own (project-kit#3719).

## Decision

**The software grows in pieces of work. Each piece lands working: everything it adds works end to end and is tested when it lands. A piece may carry one behaviour or several related ones built together, sized by what a review can judge as a whole, and is never a layer of many behaviours that works only once later pieces land. It lands before the next piece that builds on it starts; its steps happen inside it, never as phases of the project. What a piece taught, written in its description, may reshape the pieces still to come, and nothing is designed up front beyond a foundation. Each criterion of a piece that names a behaviour has a test of its real path, and each test a change adds for a behaviour it adds or changes is seen failing at the change's base, on an assertion of the promised effect. A change to code with no such test gives a reason that holds. A choice that binds beyond the piece is decided only in the records and the conventions corpus.**

### 1. A piece of work, and the roles it meets

- **A piece of work** is work that lands as one change and that a person can take as done: it adds, changes or removes one behaviour, or several related ones built together, or tidies code. Its *builder* is the software-engineer or a person.
- **Its criteria** say what it promises. A criterion *names a behaviour* where it says what a user or a caller sees the software do. Each names one such behaviour, so the tests stay one for each.
- **Its change** carries it to the default branch, from the change's *base* commit to its *head*, with a *description* that says why and how. A change carries several pieces only where none builds on another.
- **The project's test command** is the one its gate runs the tests with, or else the one the project names for them.
- **Two roles, whose holder this record names only here.** Today project-management holds both:
  - **Tracking the work.** A piece is a Task ([project-management:DEC-004-six-level-hierarchy]), and its criteria are the Task's acceptance criteria, held word for word in the build brief ([project-management:DEC-063-task-builder] point 3) and found from the change's closing keywords ([project-management:DEC-013-branch-and-pr-conventions], RS-PM-001). A change that closes none takes as its criteria the behaviours its title and description claim, the claim sources of DEC-002 point 3. Whether a change meets its criteria is this role's question ([project-management:DEC-007-checkbox-validation]), never the reviewer's. The reviewer reads the task for one more thing, whether it names a case (refinement per [software-engineering:DEC-018-what-the-task-leaves-unsaid] point 2).
  - **Landing a change.** A change is the pull request that closes its Task ([project-management:DEC-040-multi-pr-work-decline-partial-increment]), its description that request's body, gated and merged as [project-management:DEC-028-agent-as-approver-paths] and [project-management:DEC-032-conditional-reviewer-requirements] decide. This record adds no command, gate, verdict, state or label.
- **Under the build command** ([project-management:DEC-063-task-builder]), the builder gives each test's runs, and each criterion's test or the reason for none, in its result's existing fields (point 5 there), and asks an environment question where a test cannot run (point 6 there). The reviewers there run no build's code (point 4 there), and judge the base run from the builder's report.

### 2. The software grows piece by piece

- **Working end to end when it lands.** Each behaviour a piece adds runs through every part of the code it needs, from the entry point a user or caller uses to the effect it promises, so that it works once the piece lands. A piece is never one layer of many behaviours that only later pieces make work.
- **Its size is what a review can judge as a whole.** A piece may carry one behaviour, or several related ones that share a design and are built more consistently together, such as one export in three formats. It is not made as small as it can be: each landing costs a review and a merge, and an agent builds related behaviours more consistently in one change.
- **Each piece lands whole before the next that builds on it starts,** and that next piece starts from the default branch with it in. Pieces that build on one another never share a change. Pieces that do not may be built side by side, as planning sets them.
- **The default branch works after every landing,** and every piece's tests pass at its head.
- **What a piece taught reshapes what follows.** The builder writes in the description what building showed that the plan did not know, such as a criterion that proved wrong, and names it in its hand-off. It may reshape the pieces still to come, or call for a record where it bears on a choice beyond them. The builder changes no later piece itself.
- **No big design up front.** Only a foundation comes first (point 9). All else is designed piece by piece (point 4).
- **Phases, timeboxes, ceremonies and the order in which pieces are taken are planning's,** as a methodology such as the Rational Unified Process, Scrum or Kanban sets them, and a later methodology profile's. This record holds under each.

### 3. The steps of one piece

- **Frame, build, land.** Building writes the code and its tests.
- **A step may be gone back to.** Building may change the design or widen the tests, and the description is brought up to date before the change is reviewed.
- **A spike lands no code as a piece.** Where the builder cannot yet say what a path must do, or whether it can be built, it may first write code that answers that one question. The answer goes into the short design, or into a record where it settles a choice beyond the piece.

### 4. Frame: a short design, and one home for each choice

- **The short design** holds what the piece adds or changes, and for whom; for each criterion that names a behaviour, its test and the path it runs; and its structure: where the new behaviour goes among the parts the architecture records name, the code it extends and the existing code it reuses, any new shared building block, the modules it adds or changes, the boundary each sits behind, which way the dependencies between them point, each pattern the code uses and why, "none" being a full answer, and the trade-offs weighed, each with why (refinement per [software-engineering:DEC-008-senior-engineer-method]). The records of project-kit#3711 and project-kit#3712 build on this structure. The short design also answers each question that a page of good practice binding on the piece's files asks (refinement per [software-engineering:DEC-022-page-looked-at-in-browser]).
- **It is written in the change's description,** so the reviewers read it beside the diff and it lands with the change. Where a piece triggers the design step, the structure part of its short design is approved before code, and the description carries the approved text (refinement per [software-engineering:DEC-010-design-before-code]).
- **It holds only what binds nothing beyond its piece.** A choice that later work builds on starts with its record, and no work rests on it until a person accepts the record (COR-065 point 3). An architectural choice goes to an architecture record (COR-025). A convention goes to the conventions corpus, which the software-engineer writes to only for a walking skeleton (DEC-004), and otherwise names as missing in its hand-off (DEC-001 point 5). No design document of the piece's own, file beside the code or comment decides such a choice.

### 5. Tests: one for each promised behaviour, of its real path, seen failing at the base

- **One test for each promised behaviour.** Each criterion that names a behaviour maps to a test of its real path. A piece may hold more tests, and the process asks nothing of them.
- **A real path** runs from the entry point a user or caller uses, such as a command, an endpoint, a public function or a screen, through the project's own code to the promised effect. A stand-in may replace what lies beyond the project's own code, and never what lies on the path within it. Where the project's own code ends, for a test, is the conventions corpus's to say: a project whose conventions replace a unit's collaborators in its tests draws the edge there. Where the corpus is silent, the project's own code is all the code the project keeps.
- **Seen failing at the base.** Each test the change adds for a behaviour it adds or changes fails at the change's base, under the project's test command, on an assertion of the promised effect. A failure because what the test calls does not exist yet, such as a missing symbol or an import, compile or collection error, does not count, nor does one that only another way of running the test shows.
- **How the builder shows it.** It runs the change's tests against the code as the base had it: in the change's own tree with the implementation reverted, or at the base with the tests added and the project's modules resolving to the base's copy, as DEC-005 point 7 has the floor's check resolve them. Where what a test calls is new, the builder adds only a stub of it that lets the test run and does none of the behaviour, so that the assertion fails. It reports how it ran the base, and how each test ended there and at the head.
- **The order is the builder's.** Writing the test first is good practice, and the builder may follow it. The process asks only the property above, which a reviewer can check.
- **Where a test cannot run where the build runs,** the builder asks (point 1), and never weakens the test to fit.

### 6. A change to code with no such test says why

A change to the project's code that ships no test seen failing at its base gives the reason in its description, in a line, such as:

- it changes no behaviour, such as a tidying of code, or a setting that changes nothing a user or caller sees;
- an existing test, which it names, runs the behaviour's path;
- it only restructures tests;
- it adds a test that pins a behaviour the base already has, which passes there by design.

A change that touches no code, such as one to documents alone, gives no reason.

### 7. Build: to the project's standard

- **Against its tests.** The builder builds until the piece's tests pass, running them, the tests of what it changed and the floor's check as it goes (RS-SWE-001, DEC-005).
- **To the project's standard.** The code follows the conventions corpus (DEC-001). Where the corpus is silent, the standard is the pages of good practice the builder and the reviewers read through the point of pages, and where none settles a choice, the builder works by ordinary judgement (refinement per [software-engineering:DEC-007-page-of-good-practice]). The reviewers judge against the text the builder followed.

### 8. Land: passing at the head, and reviewed

- **Done** means the piece's tests pass at the head that lands, the change's reviewers approved that head, and the change landed.
- **Passing at the head.** The builder runs the tests at its last commit and in each fix round, and the gate's run at the head counts too. Nothing about a run is stored: the next commit asks again.
- **The `code-reviewer` reads the tests** against the change's criteria, found as point 1 says, and its short design. Each of these fails the change, and blocks, as DEC-002 point 3 has it:
  - a criterion that names a behaviour, with no test of its real path;
  - such a test with a stand-in on its path within the project's own code, as point 5 draws it;
  - for a change with such a criterion, a description that reports no run of its tests at the base;
  - a run, reported or the reviewer's own, where a test the change adds for a behaviour it adds or changes passes at the base, or fails there other than on an assertion of the promised effect;
  - a change to the project's code with neither such a test nor a reason (point 6);
  - a reason that does not hold: the test it names does not exist or does not run the path, or the diff changes a behaviour the reason says it does not, as DEC-002 point 1 blocks an `unchanged` reason that does not hold;
  - a change to what a person sees on a web page, whose description says none of these, the last two with why: looked at in a real browser; pictures only, nothing pressed; not looked at (refinement per [software-engineering:DEC-022-page-looked-at-in-browser]).
- **A judgement resolves to advisory.** Whether a criterion names a behaviour, and whether a diff changes one or changes what a person sees on a web page, are judgements (refinement per [software-engineering:DEC-022-page-looked-at-in-browser]). A clear case blocks as above, and an unclear one is advisory, as DEC-002 point 3 resolves an ambiguous assertion.
- **Advisory too:** a test beyond those asked for that pins wording or internals rather than a behaviour, a reason that holds yet reads thin, and the order of the commits.
- **No reviewer apart from the change's own** records a verdict on the tests.

### 9. A new project or component starts from a foundation

A new project or component, or work whose pieces would share a choice nothing settles, starts from a foundation ([project-management:DEC-060-foundation-before-slices]): accepted records of the shared architectural choices, then a walking skeleton, which is a piece of work like any other, with the first tests. A choice the work sets out to replace counts as open where its pieces would share the new one ([project-management:DEC-060] point 1), and one design brief holds the main choices, a point for each (refinement per [software-engineering:DEC-020-design-brief]). A person accepts the records, and the conventions the skeleton writes into the corpus, as DEC-004 decides. This process adds no second foundation.

### 10. How the process reaches the builder and the reviewers

- **This record is its one source.** Each text below cites it, and none restates it.
- **The software-engineer** follows it through its definition, which cites it and says what the hand-off reports. Once accepted, RS-SWE-002 of software-engineering's loaded rule set also has every agent that changes the behaviour of a project's code ship a test of its real path that fails without the change, or say why it has none.
- **The `code-reviewer`** judges it through its definition, which cites point 8.
- **A person who builds** reads it in the capability's user guide, which walks one piece of work through it.
- **Nothing else carries it:** no process definition on the process substrate, no skill and no command.

## Rationale

**Why pieces that land working, sized for one review.** A piece that works end to end and lands is a fact the next can stand on, and a half-done piece or a lone layer is a promise nobody can check. Made as small as possible, pieces multiply reviews and merges, and an agent that builds related behaviours apart builds them less alike; so a piece is as large as a review can judge as a whole, and never a layer. Each landing teaches something, and a plan that takes it in shapes the remaining pieces better than one written before any was built. Steps run as phases of the project decide the most when the least is known; inside a piece, a correction costs one piece. So only what the pieces would each decide differently, a foundation's shared choices, comes first (DEC-060).

**Why no methodology here.** The Rational Unified Process, Scrum and Kanban differ in phases, timeboxes and ceremonies, and a project may follow any or none. Each asks the same of one piece of work: that it works end to end, is tested and reviewed, and lands. Kept to that, this record holds under each.

**Why a failure at the base, and not test-first.** Writing the test first tests the intent rather than what the code happens to do, but no reviewer can see the order: a squashed history hides it, as the trip planner's did. Whether a test fails at the base is a fact anyone can check. Only a failed assertion of the promised effect counts, since a test that fails on a missing name shows nothing of the behaviour, and only under the project's own test command, since the trip planner's tests failed without failing its runner. The condition covers only tests for what the change adds or changes: a test that pins a behaviour already there, or is only moved, is right to pass at the base.

**Why the criteria anchor the tests, one for each.** The paths alone are the builder's choice, so tests could run each of them and miss what the piece was for. The criteria are written when the work is filed and travel with it, so each either has a test or does not, which a reviewer checks by reading. One test for each criterion, each a behaviour a user or caller sees, sets a floor without inviting tests that repeat one another.

**Why the real path, with its edge the corpus's.** A test that replaces the code under test with a stand-in tests the stand-in, a line the trip planner's reviewers drew from the code alone. Where a project's own code ends for a test differs between projects, and is test design, so the corpus draws it.

**Why a test or a reason that holds.** A change that gives neither leaves the reviewer no claim to check. A reason costs a line, and is a claim the reviewer checks against the diff, as it checks an `unchanged` answer (DEC-002 point 1). A change to no code has no behaviour, so it owes nothing.

**Why the short design in the description, and no run stored.** The description is already read beside the diff and lands with the change, and a design document of its own would be another place to decide choices out of the records' sight. A stored run states what the head can be asked, and the trip planner's went stale the day it was written.

**Why the `code-reviewer`.** It already reads every change to code, with the tests in the same diff, and a reviewer of its own would read that diff again. The trip planner's separate verdicts each approved, and none asked for a change. A project may still add one through DEC-032's socket.

**Why the agent's definition and a loaded rule, in the process's own words.** The trip planner's ladder on the process substrate was given up within four days, while the rule in its agent's definition went on being followed, and a process on the substrate would track a second position for work the tracker already tracks. The definition reaches only the software-engineer, while a loaded rule reaches every session that writes code, so the rule is one sentence and binds only on a change of behaviour (COR-069). Naming the roles' holder in one place keeps the process whole when pull requests move (project-kit#3719).

**Why this is no coding opinion.** DEC-001 point 3 keeps the agent's definition free of coding opinions, so that the corpus stays the one authority on how code is shaped, and a build with the corpus can be compared with one without. This process says how work is cut and landed, and asks of tests only what a reviewer can check on any change. Where a test's edge lies, its layer and its form stay the corpus's. The process is the same with and without a corpus, so the comparison still measures the corpus.

**The cost.** Each change of behaviour ships a test seen failing at its base, which takes some pieces longer, a few with a stub. A thin test that runs every path its criteria call for passes. Under the build command, the reviewer judges the base run from the builder's report, and checks it only where it may run the change's code. A person who builds follows the process only by reading the user guide.

### Alternatives considered

- **The trip planner's ladder on the process substrate, with a stored, fingerprinted run receipt.** Rejected, as "Why the agent's definition" and "no run stored" say.
- **Test-first as a strict order, shown by the commits.** Rejected: nothing can check it.
- **Steps as phases of the project.** Rejected, as "Why pieces that land working, sized for one review" says.
- **A reviewer of its own for the tests.** Not taken, as "Why the `code-reviewer`" says.
- **The test's layer, its stand-ins and a rule for each kind of change decided here.** Not taken: that is test design, left to the corpus, the page of good practice and a later testing discipline.
- **A missing test blocks, whatever the reason.** Not taken: a tidying has no behaviour to test.
- **Discipline presets a project composes, or a gate that waits for a screen's design.** Not taken: the trip planner's presets stayed at their default and its gate never fired, and phases are planning's.
- **A foundation with no person's sign-off.** Rejected: DEC-060 and DEC-004 keep acceptance with a person.
- **The short design in a file of its own, or in the Task's body.** Rejected: a file of its own is another place to decide choices, and the Task's body is written before the builder frames the work.

## Implications

- **The edits this record names,** made in its change once it is accepted. Accepting this record accepts them (COR-066 point 5):
  - **[software-engineering:DEC-001-producer-agent-and-conventions-seam] point 3** says the agent's body follows and cites the development process, which is no coding opinion. Its rationale, "Why conventions-thin", says the process is the same with and without a corpus and leaves to the corpus where a test's edge lies and how code and tests are shaped, so a comparison of the two still measures the corpus.
  - **[software-engineering:DEC-002-code-review-panel]:** point 1 puts reading a change's tests, as point 8 here has it, in the `code-reviewer`'s remit. Point 3 makes the criteria of the work the change closes, as point 1 here finds them, a source for that reading alone, and leaves whether the change meets them to the work tracker. Point 4 counts that reading as universal review knowledge. Its Implications, where they defer a `testing` reviewer, point here.
  - **[software-engineering:DEC-003-purpose]** is retitled for three aims, its bold purpose states the third, the development process, and its list of how each part works gains this record.
- **A rule a person accepts:** RS-SWE-002 of software-engineering's loaded rule set, proposed in this record's change and accepted with it, its origin citing this record. On its acceptance the set takes version 3.0.0, since a new accepted rule needs a new major (COR-051 point 7), and the budget of its loaded file rises from 241 words to 286, a raise the person authorises (COR-069). That change declares a changeset for software-engineering.
- **Texts changed in the Tasks that build this record,** none of them a record, each citing it and restating none of it (point 10): the software-engineer's definition, which says what its hand-off reports; the `code-reviewer`'s definition; the software-engineering README and the capability's user guide; the capability's package metadata; and software-engineering's analysis, which gains a use case for building a piece of work and glossary terms for a piece of work, its criteria, its short design and a real path.
- **Not decided here:**
  - **Test design:** the layer of each test, which stand-ins a project uses, how tests are laid out and named, and how a removal, a change of performance, an upgrade or a skeleton's test rig is tested. These are for the conventions corpus, the page of good practice, which gives a few defaults ([software-engineering:DEC-007-page-of-good-practice] point 2), and a later testing discipline.
  - **Practice, which the page of good practice holds** ([software-engineering:DEC-007-page-of-good-practice] points 2 and 4): framing and building a piece's riskiest path first; how a spike is written, and what becomes of its code; restructuring the code a piece touches, only under tests that pass, before the change where the code resists it and once the piece's tests pass (refinement per [software-engineering:DEC-008-senior-engineer-method]); a fix's test reproducing the fault; how code is explained to a person; and how interface documentation is built.
  - **A check that the added tests fail at the base,** run among the build's checks ([project-management:DEC-063-task-builder] point 7) and at the landing checks' point ([project-management:DEC-089-landing-checks-slot]), resolving the base as DEC-005 point 7 does. Until one exists, the builder's report and the reviewer's own run carry it.
  - **When a design is judged before code, and how often whole modules are read,** are for the records of project-kit#3629, project-kit#3711 and project-kit#3712.
- **No measure yet.** Whether the process pays is for the measure project-kit#3708 asks for.
- **Surface change:** each Task that changes an agent's definition declares its own changeset for software-engineering, as does the change that accepts RS-SWE-002.
- **No migration.** The process adds no file, command or state to a project.
