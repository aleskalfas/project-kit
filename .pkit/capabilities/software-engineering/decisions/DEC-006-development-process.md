---
id: DEC-006
title: The software grows in small pieces of work, each framed, built, tested on its real paths and landed whole
status: proposed
date: 2026-12-02
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the software grows one small piece of work at a time. Each piece is a thin slice that works end to end. It goes through all its steps, framed, built and landed, and lands before the next piece that builds on it starts. The steps happen inside one piece, never as phases of the project. Each landed piece is working software, and what it taught is written in its description, where it may reshape the pieces still to come. Nothing is designed up front beyond a foundation: the choices the pieces would share, and a walking skeleton. Each behaviour a piece promises has a test that runs its real path through the project's own code, and each test the piece adds for a behaviour it adds or changes fails against the code as it stood before the piece. A change with no such test says why. The code reviewer blocks where a promised behaviour has no test, where a test stands in for the project's own code, or where code changes with neither a test nor a reason. Phases, timeboxes and ceremonies are planning's, and this record holds under each.

## Context

software-engineering makes an agent write a project's code to the project's conventions ([software-engineering:DEC-001-producer-agent-and-conventions-seam]), reviews it before it merges ([software-engineering:DEC-002-code-review-panel]), and holds it to a floor of checks that tools run ([software-engineering:DEC-005-floor-of-checks]). Nothing says how a piece of work goes from its first idea to its merge: how big it is, what its tests must show, and when it counts as done. An adopting project that wrote about 13,500 lines through 202 builder runs, with no conventions named, showed what follows: each builder saw one issue, each review read one diff, and nothing looked past either (project-kit#2658).

One adopting project, a trip planner, decided such a process for itself, in three records of its own copy of software-engineering, and built them on 7 and 8 July 2026:

- **A verification harness:** each unit of functionality ships an automated end-to-end test of its real production paths. It is done once a run receipt, fingerprinted against the code, is fresh, and a reviewer other than its builder has recorded that the test is substantive.
- **A ladder per unit,** `frame → harness → implement → verified`, as a keyed process on the core process substrate, with the harness before the implementation as its one strict order, discipline presets, and the development foundation as its entry floor, with no person's sign-off.
- **A design gate:** a unit with screens waits, at `implement`, for its screens' design.

Its use from then until 19 August 2026, its last commit, shows what held:

- **Testing the real paths held as practice.** Each of the four pieces of work built on 8 to 11 July came with a test that drove its real code, and so did the exporters and the transport model built after them, which kept no unit's files. The rule reached the builder through its agent's definition, which the project rewrote to carry it. Whether each test was written before its code, the squashed history does not show.
- **The reviews of the harness were substantive.** Three verdicts read the tests against the production code. They told a double at the edge of the system from a double of the code under test, confirmed that negative cases fail for real defects, and named gaps. Each approved, and none asked for a change.

And what did not:

- **The process on the substrate was given up within four days.** One unit of the four had a descriptor and a receipt, three had verdicts and no descriptor, and none had all three, so no unit ever reached `verified`. The work after 11 July wrote no descriptor, receipt or verdict at all, and the project's main application never started a unit. One reading is that the ladder asked more on disk of each unit than the unit was worth. The project's own note of 31 July reads it otherwise: the connectors that were to start the application's units were missing, one designed and never built, the other built and never fired.
- **The stored receipt went stale the day it was written.** The next change to its files, the same day, left it describing code that no longer existed, and nothing refreshed it.
- **The parts that answered no use went unused:** the discipline presets stayed at their default, the design gate's kickoff never fired for the application, and the conventions corpus the foundation was to establish was put off and never written.
- **A test can pass and check nothing.** The project found self-tests whose failures never failed the test runner, so a broken test passed.

The records of this project also bear on the process. [project-management:DEC-060-foundation-before-slices] has a person accept the records of a foundation's architectural choices before its walking skeleton, and [software-engineering:DEC-004-skeleton-conventions-in-corpus] has a person accept the conventions the skeleton writes into the corpus. The trip planner's foundation needed no person's sign-off, so it is not taken up. project-management already tracks the work, opens a change's pull request, runs its reviewers' gate and lands it. And pull requests are to leave project-management for a capability of their own (project-kit#3719), so a process written in project-management's terms would have to be rewritten then.

## Decision

**The software grows in small pieces of work. Each piece is a thin slice that works end to end, goes through all its steps, and lands before the next piece that builds on it starts. The steps happen inside one piece, never as phases of the project. Each landed piece is a working increment, and what it taught, written in its description, may reshape the pieces still to come. Nothing is designed up front beyond a foundation's shared choices and walking skeleton. Each criterion of a piece that names a behaviour has a test of its real path, and each test a change adds for a behaviour it adds or changes fails at the change's base, or the change says why it has none. A choice that binds beyond the piece is decided only in the records and the conventions corpus.**

### 1. A piece of work, and the roles it meets

- **A piece of work** is the smallest work that lands as one change and that a person can take as done: it adds, changes or removes one behaviour, or tidies code without changing any. The *builder* is whoever builds it: the software-engineer, or a person.
- **Its criteria** say what it promises, each something a person can check. A criterion *names a behaviour* where it says what the software does for a user or a caller.
- **Its change** is the set of commits that carries it to the default branch, with a *description* that says why and how. The *base* is the commit the change starts from, and the *head* its last commit.
- **The project's test command** is the command the project's gate runs its tests with, or, where it has no gate, the command the project names for its tests, as RS-SWE-001 reads them.
- **Two roles hold the rest,** and this record names their holder only here:
  - **What tracks the work.** Today project-management does: a piece of work is a Task ([project-management:DEC-004-six-level-hierarchy]), and its criteria are the Task's acceptance criteria. The build brief its build command writes holds them word for word ([project-management:DEC-063-task-builder] point 3). Whether a change meets its criteria is that role's question, asked as [project-management:DEC-007-checkbox-validation] decides, and never the code reviewer's.
  - **What lands a change.** Today project-management does: a change is the one pull request that closes its Task ([project-management:DEC-040-multi-pr-work-decline-partial-increment]), and its description is that pull request's body ([project-management:DEC-013-branch-and-pr-conventions], its "PR body"). A pull request that closes several Tasks carries several pieces of work. The code reviewer finds a change's criteria in the Tasks its closing keywords name (DEC-013, RS-PM-001). The change is reviewed by the reviewers project-management's merge gate requires, and merged by its landing command ([project-management:DEC-028-agent-as-approver-paths], [project-management:DEC-032-conditional-reviewer-requirements]). software-engineering adds no command, gate or verdict to them, and the process adds no issue state or label. A project may add a reviewer of its own through the socket DEC-032 decides. Where pull requests leave project-management (project-kit#3719), only this bullet's holder changes.
- **The builder's report fills fields its result already has.** Under the build command, the builder's result names "the checks it ran and how each ended" and "the criteria it meets" ([project-management:DEC-063-task-builder] point 5). The builder gives there each test's run at the base and at the head, and with each criterion the test of its path, or the reason a change has none (point 6). The build contract needs no new field.
- **Where a test cannot run where the build runs,** the builder asks an environment question ([project-management:DEC-063-task-builder] point 6).
- **Under the build command, the reviewers run unconfined in the seat's clone** ([project-management:DEC-063-task-builder] point 4). A reviewer there does not run a build's code to see a test fail at the base, and judges from the builder's report.

### 2. The software grows piece by piece

- **A thin slice, end to end.** Each piece runs through every part of the code its behaviour needs, from the entry point a user or caller uses to the effect it promises, so that once it lands it works. A piece is never one layer of a feature that only later pieces make work.
- **Each piece lands whole, before the next that builds on it starts.** A piece goes through all its steps (point 3) to its landing. The next piece that builds on it starts from the default branch with that piece in it, never from a piece half done. Pieces that do not build on one another may be built side by side, as planning sets them.
- **Each landed piece is a working increment.** The default branch holds working software after every landing, and every piece's tests pass at its head.
- **What a piece taught reshapes what follows.** The builder writes in the change's description what building the piece showed that the plan did not know, such as a path harder than expected or a criterion that proved wrong. It may reshape the pieces still to come: their design, their order, or, for a choice that binds beyond them, a record a person accepts. The builder names it in its hand-off, and changes no later piece itself.
- **No big design up front.** Only a foundation comes before the pieces: the accepted records of the choices they would share, and a walking skeleton (point 9). Everything else is designed piece by piece, in each piece's short design (point 4).
- **Phases, timeboxes and ceremonies are planning's.** How pieces are grouped into phases or iterations, how long an iteration runs, which meetings or reviews mark it, and the order in which pieces are taken, as a methodology such as the Rational Unified Process, Scrum or Kanban sets them, are for planning and for a later methodology profile. This record holds under each.

### 3. The steps of one piece

- **The steps** are **frame**, **build** and **land**. Building writes the code and its tests.
- **A step may be gone back to.** Building may change the design or widen the tests, and the description is brought up to date before the change is reviewed.
- **The riskiest path first.** Within a piece, the builder frames and builds first the path it is least sure it can build, so that what could sink the piece shows early.
- **A spike, where the behaviour is not yet known.** Where the builder cannot yet say what a path must do, or whether it can be built, such as whether a library does what the piece needs, it may first write a spike: code that answers that one question. The spike produces the answer, written into the short design, or into a record where it settles a choice beyond the piece (point 4). Its code is not kept: no commit of the change carries it.

### 4. Frame: a short design, and one home for each choice

- **What the short design holds:**
  - **What the piece adds or changes,** and for whom.
  - **Its tests.** For each criterion that names a behaviour, the test of its real path (point 5), and the path it runs.
  - **Its structure:** where the new behaviour goes, among the parts the project's architecture records divide the code into; the existing code it extends; and any new shared building block it adds for other code to use, with why. The records of project-kit#3711 and project-kit#3712, under project-kit#3629, build on this part.
- **Where it is written:** in the change's description, the design where the description says why and how, and the tests where it says how the change is tested. So the reviewers read it beside the diff, and it lands with the change.
- **One home for each choice.** The short design holds only what binds nothing beyond its piece of work. A choice that later work builds on starts with its record, and no work rests on it until a person accepts the record (COR-065 point 3):
  - **An architectural choice** goes to an architecture record (COR-025).
  - **A convention** goes to the conventions corpus. The software-engineer writes an entry there only for a walking skeleton (DEC-004). Elsewhere it never invents one, and names the missing convention in its hand-off for the person (DEC-001 point 5).
  - **Nothing else decides such a choice:** no design document of the piece's own, no file beside the code, and no comment in it. A document that describes or explores choices, such as an architecture document, a scratchpad note or an analysis, may describe one, and decides none.

### 5. Tests: one for each promised behaviour, of its real path, seen failing at the base

- **One test for each promised behaviour.** Each criterion that names a behaviour maps to a test of its real path. These are the tests the process asks for. A piece may hold more, and the process asks nothing of them.
- **A real path** runs from the entry point a user or a caller uses, such as a command, an endpoint, a public function or a screen, through the project's own code to the effect the criterion promises. A test of it may put a stand-in for what lies outside the project's own code, and never for the project's own code on the path.
- **Seen failing at the base.** Each test the change adds for a behaviour it adds or changes fails at the change's base, run under the project's test command. A test that fails only when run some other way, alone or by another runner, does not count, since the project's own run would never see it fail. For a fix, the failure reproduces the fault.
- **How the builder runs the base.** By default, it runs the head with the implementation reverted, in the change's own tree, so that the change's tests meet the code as the base had it. Or it runs the base itself with the change's tests added, where that run resolves the project's own modules to the base's copy and never to the head's, as [software-engineering:DEC-005-floor-of-checks] point 7 has the floor's check do. It reports how each test ended at the base and at the head (point 1).
- **The order is the builder's.** Writing the test before its code is good practice, and the builder may follow it. The process asks only the property above, which a reviewer can check.
- **Where a test cannot run where the build runs,** such as one that needs a device or a service the build cannot reach, the builder stops and asks (point 1). It never weakens the test to fit where it runs.

### 6. A change with no such test says why

A change to the project's code that ships no test seen failing at its base gives the reason in its description. A reason may be short, such as:

- it changes no behaviour, such as a tidying of code, a document, or a setting that changes nothing a user or a caller sees; the tests that already cover the code it touches pass at its head;
- the behaviour is covered by an existing test, which it names;
- it only restructures tests;
- it adds a test of a behaviour the base already has, to pin it before a later change, which passes at the base by design.

### 7. Build: to the project's standard, then restructured

- **Against its tests.** The builder builds until the piece's tests pass, running them as it goes, with the tests of what it changed and the floor's check (RS-SWE-001, DEC-005).
- **Then restructured.** Once they pass, the builder restructures the code the piece touches, with the tests passing after each step, and leaves that code in order. This is within the piece of work: the work's budget includes it.
- **To the project's standard.** The code follows the project's conventions corpus (DEC-001). Where the project's own conventions are silent, the standard is the page of good practice that software-engineering ships, which says what leaving code in order means; its content, and how it reaches the builder and the reviewers, are for the record of project-kit#3628 to decide. Until that page ships, DEC-001 point 5 stands. The reviewers judge against the same text the builder followed.

### 8. Land: passing at the head, and reviewed

- **Done** means three things: the piece's tests pass at the head that lands, the change's reviewers have approved that head, and the change has landed.
- **Passing at the head.** The builder runs the tests at its last commit, and again in each fix round. Where the project's gate runs the tests on each change, its run at the head counts too. Nothing about a run is stored: a run says only what it ran on, and the next commit asks again.
- **The tests are reviewed with the code.** The `code-reviewer` reads the change's tests against its criteria, found as point 1 says, and its short design. Each of these is a failure of the change, and blocks, as DEC-002 point 3 has it:
  - a criterion that names a behaviour, with no test of its real path;
  - such a test that puts a stand-in for the project's own code on its path;
  - a run, the builder's reported or the reviewer's own, that shows a test the change adds for a behaviour it adds or changes passing at the base;
  - a change to the project's code that ships no test seen failing at its base and gives no reason (point 6).

  A change whose tests pass at the base for a reason point 6 gives, such as one that only restructures tests or pins a behaviour the base already has, is not blocked.
- **Advisory:** a test outside the tests asked for that pins wording or internals rather than a behaviour; how well the tests cover what lies beyond their paths; a reason that reads thin; a description that reports no run at the base where the reviewer cannot run one; and the order of the commits.
- **No reviewer apart from the change's own reviewers** records a verdict on the tests.

### 9. A new project or component starts from a foundation

A new project or component, or work whose pieces would share a choice nothing settles, starts from a foundation ([project-management:DEC-060-foundation-before-slices]): accepted records of the shared architectural choices, then a walking skeleton. The architect writes those records where the project deploys it, and the builder otherwise (DEC-060 point 2). This process adds no second foundation. The walking skeleton is a piece of work like any other, and its tests are the first of the project or component. A person accepts the foundation's records, and the conventions the skeleton writes into the corpus, as DEC-004 point 3 decides. Where the corpus offers no location the project owns, the skeleton writes no entry, and its merged code settles the conventions (DEC-004 point 4, DEC-060 point 2).

### 10. How the process reaches the builder and the reviewers

- **This record is its one source.** Each text below cites it, and none restates it.
- **The builder** follows it through the software-engineer's definition, which cites this record and says what the builder's hand-off reports. Once accepted, the rule RS-SWE-002 of software-engineering's loaded rule set also has every agent that changes the behaviour of a project's code, in a project where the capability is installed, ship a test of its real path that fails without the change, or say why it has none.
- **The reviewers** judge it through their own definitions: the `code-reviewer`'s cites point 8.
- **A person who builds** reads it in the capability's user guide, which walks one piece of work through it and cites this record.
- **Nothing else carries it:** no process definition on the process substrate, no skill and no command.

## Rationale

**Why small pieces, each landed whole.** A piece that works end to end and lands is a fact the next piece can stand on: its tests pass, its reviewers read it, and the default branch works. A piece left half done, or a layer that only later pieces make work, is a promise nobody can check. Each landing is also when the work teaches something, a path harder than planned or a criterion that proved wrong, and a plan that takes that in shapes the pieces still to come better than one written before any was built. So nothing is designed up front but what the pieces would otherwise each decide for themselves, and differently: the shared choices and the walking skeleton of a foundation (DEC-060).

**Why the steps live inside a piece.** Steps run as phases of the project, all design and then all code, decide the most when the least is known, and correct it only after everything is built. Inside one piece, a design that building corrects costs one piece. So a step may be gone back to, and none is a gate the project passes once.

**Why no methodology here.** Phases, timeboxes and ceremonies differ between the Rational Unified Process, Scrum and Kanban, and a project may follow any of them, or none. What this record decides is what each of them asks of one piece of work: that it is small, works end to end, is tested and reviewed, and lands. Kept to that, the record holds under each, and a methodology profile can add its planning on top without changing it.

**Why the test is judged at the base, and the order left to the builder.** Writing the test before the code is long-standing practice, known as test-driven development, and it tests the intent rather than what the code happens to do. But no reviewer can see the order: a squashed history hides it, as the trip planner's did, and commits can be arranged after the fact. Whether a test fails at the base is a fact anyone can check by running it. A test that has failed has shown it can fail. The trip planner's self-tests failed when read, and the runner passed them anyway, so only a failure under the project's own test command counts. So the record asks the property, and leaves test-first to the builder as practice.

**Why only for a behaviour the change adds or changes.** A test of a behaviour the base already has passes at the base, and must: a test that pins a behaviour before a change, or a test only moved or renamed, is right to pass there. Blocking it would push a builder to write no such test. So the condition covers the tests the change adds for what it adds or changes, and the other tests give a reason (point 6).

**Why the criteria anchor the tests.** The paths alone are the builder's own choice, so the tests could run every path the builder named and miss what the piece was for. The criteria are written when the work is filed, by whoever filed it, and travel with the build. Anchored on them, the review checks the work that was asked for, and each criterion either has a test or it does not, which the reviewer can check by reading. Whether the change meets them is a different question, the tracker's, and stays with it.

**Why one test for each promised behaviour.** A process that asks for tests invites more of them than serve: tests that repeat one another, or pin a message's wording or a function's insides, and fail on every harmless change. Asking one for each promised behaviour sets a floor that each criterion checks, and no ceiling. A test beyond that set which pins wording or internals is named in the review, as advice, since whether it earns its keep is a judgment.

**Why the real path, with a stand-in only outside the project's own code.** A test that replaces the code under test with a stand-in tests the stand-in. The trip planner's reviews drew this same line, between a double at the edge of the system and a double of the system itself, and drew it from the code alone, so a reviewer can check it. Where exactly a project draws the edge, and how it writes its tests, are test design, left to its corpus.

**Why every change to code gives a test or a reason.** A change that gives neither leaves the reviewer no claim to check. A reason costs one line, such as the name of the test that already covers it, so a person's one-line fix pays one line, while a change of behaviour with no test can no longer pass unremarked.

**Why the short design goes in the change's description.** It frames the work for the builder, and lets the reviewers judge the tests against the criteria it maps. The description already says why and how, is read beside the diff, and lands with the change, so the design needs no place of its own. Its structure puts where the code goes before the reviewers, at the scale of one piece, in the parts the architecture records already name. A design document of its own would be another place where choices that bind beyond the piece could be decided, out of the records' and the corpus's sight.

**Why nothing about a run is stored.** The trip planner's receipt went stale the day it was written, and no later work refreshed one. A stored run states a fact the head can be asked for, and every way the two differ is a way to judge a change wrongly, as the floor of checks found for its base (DEC-005). The builder's run, the gate's run and the review all come at the head that lands.

**Why the `code-reviewer`, and no reviewer of its own for the tests.** The cost decides it. The `code-reviewer` already reads every change that touches code, and the tests and the code they run are in the same diff. Reading the tests against the criteria adds a lens to a reading that happens anyway. A reviewer of its own would add a run to every such change, and read the same diff a second time, for checks one reading can make. The trip planner's separate verdict was substantive, but each of its three verdicts approved, and none asked for a change.

**Why the process in its own words.** project-management already tracks the work, and opens, gates and lands a change, so a second mechanism would duplicate it and could disagree with it. Written in terms of a piece of work and its change, the process names its roles' holder in one place, point 1, so it holds when pull requests move (project-kit#3719).

**Why the agent's definition and a loaded rule, and not the process substrate.** The trip planner carried the same process in both its agent's definition and the substrate. The ladder on the substrate asked for a descriptor, a receipt and a verdict on disk for each unit, and was given up within four days, whether for that cost or for the missing connectors its own note names. The rule in its agent's definition went on being followed on every later piece of work. A process on the substrate would also track a second position for a subject whose state the tracker already tracks.

**Why a loaded rule, and so narrow.** The agent's definition reaches only the software-engineer. A session that writes code itself, a coordinator fixing a defect among them, never reads it, while a loaded rule reaches every session where the capability is installed. The rule binds only where an agent changes the behaviour of the project's code, so a document, a tidying or a review asks nothing of it, and it holds one sentence, since every session pays for each word it loads (COR-069). A skill is read only when it is invoked, so it reaches none of these.

**Why this is no coding opinion.** DEC-001 point 3 keeps the agent's definition free of coding opinions, so that the conventions corpus stays the one authority on how code is shaped, and so that a build with the corpus can be compared with one without it. This process says how work is cut and landed and what its tests must show. It holds the same under any corpus, and asks nothing of names, modules, layout, comments or how tests are written, so it leaves both reasons whole.

**The cost.** Each piece of work ships a test that fails at its base, and reports a run there, which some pieces take longer for. The failure at the base is reported by the builder, and checked again only where a reviewer may run the change's code. A description that reports no such run passes with an advisory finding where the reviewer cannot run one. A review blocks only on what the tests and the criteria show, so a thin test that runs every path its criteria call for passes. And a person who builds follows the process only by reading the user guide.

### Alternatives considered

- **The trip planner's ladder on the process substrate.** Rejected, as "Why the agent's definition and a loaded rule" says.
- **A stored run receipt, fingerprinted against the code.** Rejected, as "Why nothing about a run is stored" says.
- **The test before the code as a strict order,** shown by the change's commits, the test committed first. Rejected: nothing can check it, and a squashed history hides it. The property at the base is what a reviewer can check.
- **Steps as phases of the project,** a design of the whole before any code. Rejected, as "Why the steps live inside a piece" says.
- **A cross-authority verdict on each change's tests, by a reviewer of its own.** Not taken, as "Why the `code-reviewer`" says. A project may still add one through the gate's socket (point 1), and it can be taken up where a measure shows the panel misses tests that check nothing.
- **The test's layer, its stand-ins and a rule for each kind of change decided here,** such as end to end by default, or how a removal or a change of performance is tested. Not taken: that is test design, left to the conventions corpus, the page of good practice and a later testing discipline. This record keeps only what a reviewer can check on any change.
- **A missing test blocks, whatever the reason.** Not taken: a tidying or a document has no behaviour to test, and a reason costs a line and leaves the reviewer a claim to check.
- **Discipline presets, such as RUP and TDD, a project composes.** Not taken: the trip planner's stayed at their default, phases are planning's, and the core this record decides holds under each.
- **A gate that waits for a screen's design.** Not taken: it fired for none of the application's screens, and this project ships no capability for screen design.
- **A foundation with no person's sign-off,** established by the builder as the first piece's entry floor. Rejected: DEC-060 and DEC-004 keep acceptance with a person, and this record adds no second foundation.
- **The short design in a file of its own, or in the Task's body.** Rejected: a file of its own is another place where choices could be decided, and the Task's body says what the work is, written by whoever filed it, before the builder frames it.

## Implications

- **The edits this record names,** made in its change once it is accepted. Accepting this record accepts them (COR-066 point 5):
  - **[software-engineering:DEC-001-producer-agent-and-conventions-seam] point 3** says the agent's body also holds the development process this record decides, which is no coding opinion. Its rationale, "Why conventions-thin", says the process is the same with and without the corpus, so a comparison of the two still measures the corpus. Its Context needs no change, since its fourth fact concerns coding opinions alone.
  - **[software-engineering:DEC-002-code-review-panel]:**
    - **Point 1** says that the `code-reviewer`'s remit includes reading a change's tests against its criteria and short design, as this record's point 8 has it.
    - **Point 3** says that, for that reading alone, the criteria of the work the change closes, found by its closing keywords, are a source the `code-reviewer` reads, and that whether the change meets them is the work tracker's question, not the reviewer's.
    - **Point 4** says that this reading is universal review knowledge, since it holds in any project, while the criteria, the paths and the project's test command are the change's and the project's own.
    - **Its Implications,** where they defer a `testing` reviewer, point here: the `code-reviewer` reads a change's tests meanwhile, and a reviewer of testing is left to a later testing discipline.
  - **[software-engineering:DEC-003-purpose]** is retitled for three aims, and states the third in its bold purpose: a change of behaviour that agents build ships a test of its real path, seen failing at the change's base, or says why it has none. Its list of how each part works gains the development process this record decides, and its rationale "Why the two aims share a capability" becomes "Why the aims share a capability".
- **A rule a person accepts:** RS-SWE-002 of software-engineering's loaded rule set, proposed in this record's change and accepted with it. Its origin cites this record. On its acceptance, in the same change, the set takes version 3.0.0, since a new accepted rule needs a new major (COR-051 point 7), and the budget of its loaded file rises from 241 words to 286, a raise the person authorises (COR-069). The loaded file then changes what every session in a project with the capability loads, so that change declares a changeset for software-engineering.
- **Texts changed in the Tasks that build this record,** none of them a record. Each cites this record and restates none of it (point 10):
  - **The software-engineer's definition** follows the process, and says what its hand-off reports: the short design, what the piece taught, and how each test ended at the base and at the head, or the reason for having none.
  - **The `code-reviewer`'s definition** reads the tests as point 8 has it, and says that whether a change meets its criteria is the work tracker's question.
  - **The software-engineering README** describes the process in brief and where it meets project-management, and **the capability's user guide** gives it as a person's task, with an example.
  - **The capability's package metadata** says in its description that it carries the development process.
  - **software-engineering's analysis** gains the use case this process calls for, to be written: building a piece of work, from its short design to its landing. Its glossary defines a piece of work, its criteria, its short design and a real path. UC-001 stays as it is.
- **Not decided here:**
  - **Test design:** the layer of each test, which stand-ins a project uses and where it draws the edge of its own code, how tests are laid out and named, and how a removal, a change of performance, an upgrade or a skeleton's test rig is tested. These are for the conventions corpus, the page of good practice (project-kit#3628) and a later testing discipline.
  - **A check that the added tests fail at the base,** read-only, run among the build's checks in its sandbox ([project-management:DEC-063-task-builder] point 7) and at the landing checks' point ([project-management:DEC-089-landing-checks-slot]), resolving the base as DEC-005 point 7 does. Until one exists, the builder's report and the reviewer's own run carry it.
  - **How the code is explained to a person, and how interface documentation is built,** are for the page of good practice and its record, project-kit#3628.
  - **When a design is judged before code, and how often whole modules are read,** are for the records of project-kit#3629, project-kit#3711 and project-kit#3712, which use this record's vocabulary.
  - **Phases, timeboxes, ceremonies, and the order in which pieces are taken,** riskiest first among them, are planning's and a later methodology profile's.
- **No measure yet.** Whether the process pays is for the measure project-kit#3708 asks for, which compares builds that follow it with builds that do not.
- **Surface change:** each Task that changes an agent's definition declares its own changeset for software-engineering, as does the change that accepts RS-SWE-002. This record ships nothing else.
- **No migration.** The process adds no file, command or state to a project.
