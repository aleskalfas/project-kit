---
id: DEC-005
title: Code meets a floor of checks that tools hold, filled by a capability for each language
status: proposed
date: 2026-11-29
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** software-engineering ships a floor of checks that every change to a project's code meets: a formatter, a linter, a type checker where the language has one, and limits on the size and complexity of files and functions. One check runs them on what a change touches. The tools, their settings and their numbers for a language come in a capability of their own, which fills a slot of the floor's. Code already there is held where it stands by a baseline that only goes down. The project owns every number. It may loosen any, and each loosening, each path left out and each line excepted carries its reason, which the check reports. No capability writes into the project's own configuration: the person adds one line to it for each tool.

## Context

[software-engineering:DEC-001-producer-agent-and-conventions-seam] has the software-engineer read the project's conventions corpus and conform to it. Its Context names the trouble the corpus answers: "The model does not lack the patterns; it applies them inconsistently". A corpus is prose, and an agent applies prose as inconsistently as it applies the patterns.

An adopting project showed what follows (project-kit#2658, its comment of 27 November 2026). It named no conventions, and over ten days 202 builder runs wrote about 13,500 lines of Python. Single functions were short, a median of 9 lines. Four files held 2,000 to 5,600 lines each and only ever grew. Three functions of about 200 lines held the hardest logic. The project had no linter, no type checker, no size limit and no gate. Each builder saw one issue, each review read one diff, and nothing looked at the whole. A second project, read apart, showed the same faults.

Some of those faults a tool can hold on every change, whoever wrote the code and whatever they read first. A formatter, a linter and a type checker do so for their rules, and a counter does so for a limit on size or complexity. The methodology has no place for such checks yet:

- **No rule set can hold code.** A rule binds on artefacts (COR-051 point 1), and an artefact is a document with front matter, or an entry of a collection file, in a declared place (COR-050 point 1). A source file is neither.
- **Validation answers about state.** A check that compares a change with a base is a command of its own, not a validator (COR-055 point 2). Failing validation on the debt a project already carries would fail it for what it did not cause (COR-055 point 1).
- **software-engineering knows no language.** The tools, their settings and their numbers differ for each.

## Decision

**software-engineering ships a floor of checks that tools hold on a project's code, and one check that runs it on what a change touches. A capability for each language fills it through a slot. A baseline holds code already there where it stands, and only goes down. The project owns every number, and each loosening, exclusion and exception carries its reason, which the check reports. No capability writes into the project's configuration.**

### 1. The floor holds what a tool can hold

The *floor* is the set of checks a tool runs on code: a formatter, a linter, a type checker where the language has one, and limits on the size and complexity of files and functions.

- **What a tool holds, and nothing else.** A check is on the floor only where a tool decides it from the code alone, the same on every run. A fault no tool holds stays with the corpus and with the reviewers.
- **No rule set, and no prose.** The floor is the tools and their settings. No rule set states it, since none could bind on code, and no record or corpus restates the settings.
- **The limits.** Each limit is a number a measure may not exceed: the lines of a file, the lines of a function, a function's complexity and the number of its parameters. A capability for a language says how its language counts each (point 4).

### 2. One check runs the floor on what a change touches

The *floor's check* is a command software-engineering registers. It compares a change with a base, so it is no validator (COR-055 point 2).

- **Its inputs.** A base and the state to check, the working tree or a commit. Without a base named, the base is the default branch (COR-054).
- **What a change touches.** The files changed between the base and the state checked. Each tool that reads one file at a time runs on the touched files a bundle covers. A tool that reads the whole program, such as a type checker, runs over the program and reports findings in any file, so a change answers for what it breaks in code it did not touch.
- **Read-only.** It changes nothing in the project, and blocks no merge by itself. It exits non-zero where a finding fails it. A gate the project wires is the only boundary, and without one the check is detection only ([pkit:ADR-019] points 1 to 3).
- **Who runs it.** The software-engineer runs it while it builds, as RS-SWE-001 has a builder run the project's fast checks. A project may require it in its gate. How project-management warns at the merge where nothing requires it is project-management's to decide.

### 3. Every finding takes one form

Every bundle reports its findings in one form, which software-engineering ships as a schema of its own. A finding names its bundle, its tool, its rule, its file, its line where it has one, and its message. A finding on a limit also gives its measure, the limit and the measured value.

Each finding has a *standing* against the baseline (point 6): **new**, which fails the check, **held**, which the baseline admits, or **reported**, a fact the check states and never fails on, such as an exclusion in force (point 7). The check prints them in a form for people and in one for programs.

### 4. A capability for each language fills the floor's slot

- **The slot.** software-engineering provides a role, and declares a data point under it, `<methodology>::code-checks:bundles` (COR-052, COR-053). Each entry is a *bundle*: what one capability brings for one language. The point takes the shape [project-management:DEC-053-doc-check-slot] gives the slot of a change's documentation duties.
- **What a bundle declares.** The files it covers, by path pattern. Its tools, and for each whether it reads one file at a time or the whole program. The settings files it ships (point 8). The files of its environment (point 6). And a command it registers, which runs its tools on the files the floor's check gives it and prints findings in point 3's form, its measures of size and complexity among them.
- **Policy.** `additive`, keyed by bundle, since each bundle's checks are requirements and none may drop silently. A project removes one only through a removal override with its reason. There is no default filler: software-engineering ships no language, so with no bundle installed the floor holds nothing. The inert policy is `fail`, since the check fails on what the slot holds.
- **A capability of its own.** Each bundle comes in a capability that requires software-engineering (COR-030), named for software-engineering and its language, such as `software-engineering-python`. A project installs only the languages it writes.
- **The bundle measures its language.** Counting a function's lines, its complexity and its parameters needs the language's own parser, so each bundle's command measures the limits of its language. The floor's check compares the measures with the numbers and the baseline.

### 5. No file passes in silence

- **A touched file no bundle covers** is reported, with its path, as covered by no bundle. It never passes as if it had been checked. It fails nothing, since a change touches files no tool of the floor reads, such as its documentation.
- **A missing tool fails.** A bundle whose tool cannot be run in the project's environment gives a failing finding that names the tool and how to install it.
- **A bundle that gives no answer fails.** Its command failing, overrunning its time or printing anything but findings is a failing finding, never a clean pass, as for a validator (COR-055 point 6).

### 6. A baseline holds the code already there, and only goes down

The *baseline* is a file the project owns, which the floor's check reads and its tooling writes. It holds the findings and the sizes the code already has, in one form for each kind of check:

- **Findings: a count per file and rule.** A count above its entry, or a finding under a file or rule with no entry, is new and fails the check. A count below its entry passes, and the check names the entry to lower.
- **Sizes: the measured value.** Each file or function over its limit has an entry with its measured value. A value above its entry, or an item over its limit with no entry, fails the check, so a file already over its limit may not grow. A value below its entry passes, and the check names the entry to lower. An item that comes back within its limit leaves the baseline.
- **The tooling only lowers it.** Once it exists, the command that writes it only lowers entries and removes them. Writing the first baseline is the project's own step, when it adopts the floor.
- **A raise is a hand edit, for moved or split code.** It is made in the change that needs it, with its reason in the change's description, and review reads it. It is legitimate only where nothing is added: code moved, renamed or split, or a change to a file of the bundle's environment.
- **A guard against the base.** The check fails where, against the base, a rule's total count over the project rises, or where the total by which a measure's entries exceed their limit rises. It does not fail so where the change alters a file of the bundle's environment. A move, a rename or a split keeps every total, so it passes.
- **Each bundle declares its environment.** These are the files on which its findings depend beyond the code: its own settings, the project's settings for its tools, and the files that fix the tools' versions and the packages they read. A change to one of them may change what is reported for code that did not change.

### 7. Exclusions and exceptions carry their reason, and the check reports them

- **An exclusion** leaves a path out of a bundle's reach, such as generated or vendored code. The project declares it, with its reason, in a file of its own that the floor's check reads.
- **An exception** excepts one line from one rule, in the tool's own form of suppression. It names its rules and gives its reason on the same line. Each bundle says the form for its tools. Its command reports each exception, and fails one that names no rule or gives no reason.
- **Reported, every run.** The check states each exclusion and each exception on the files it reads, with its reason, as a reported finding. A touched file under an exclusion is reported as excluded, never as checked.
- **A tool's own exclusion counts too.** A path the project's settings leave out of a tool is an exclusion, and needs its reason in the project's file like any other.

### 8. Settings reach the project through one line the person adds

- **The bundle owns its settings.** Each bundle ships its tools' settings, and the numbers of its limits, as files in its own subtree, refreshed by sync like the rest of the capability.
- **The person extends them.** Where a tool reads a project's configuration, the floor's check prints, for each such tool, the one line the person adds to that configuration to extend the bundle's file. The person adds it in a change of their own.
- **No capability writes into the project's configuration files.** Neither install nor sync nor the floor's check writes a line there, so no record on how the methodology writes a project's files changes.
- **A validator asks for attention.** software-engineering registers a validator that reports, at a severity that asks for attention and never fails, each bundle whose settings the project's configuration does not extend, and each exclusion or loosening the project's file gives no reason for (COR-055 points 4 and 5).

### 9. The project owns the numbers

- **Any number may change.** The project sets a number in its own configuration, where the tool reads it, over the bundle's.
- **A tightening asks nothing.** A number stricter than the bundle's, or a rule the bundle does not select, the project adds as it likes.
- **A loosening carries its reason.** A number looser than the bundle's, or a rule of the bundle's the project turns off, is a loosening. The project gives its reason in the same file as its exclusions.
- **Reported, every run.** The check states each loosening with its reason, and holds the code to the project's number. It fails the change that makes a loosening with no reason, that is, a change to the configuration where the loosening is made.

### 10. The cases the floor serves

- **A change that passes.** It adds no new finding, grows nothing past its entry, and leaves no touched file unreported. The check passes, and names any entry to lower.
- **A change that fails on new findings.** The check fails and lists them. The change fixes them, or excepts a line with its reason where the code is right on purpose.
- **A change that grows a file already over its limit.** The file's measured value exceeds its entry, and the check fails. The change splits the file first, or does not grow it.
- **A change to a file in a language no installed bundle covers.** The check reports the file as covered by no bundle, and passes on it. Installing a capability for that language brings it under the floor.
- **A signature change that breaks callers the change did not touch.** The type checker reads the whole program, so the callers' findings count against their files' entries, and the check fails. The change fixes its callers.
- **A moved file.** Its findings and sizes come under a path with no entry, and the check fails until the change's hand edit moves the entries. The guard passes, since every total stands.
- **Generated, vendored or excluded code.** The project excludes the path with its reason. A touched file there is reported as excluded.
- **Two languages in one repository.** Each bundle checks the files it covers, and a touched file no bundle covers is reported. A file two bundles cover goes to both, and a project that wants it in one excludes it from the other with its reason.
- **Code that runs on another interpreter.** A bundle checks code in the environment it declares. Where findings depend on that environment, as a type checker's do, the bundle says how such code gets a configuration of its own, and until it has one the project excludes it from that tool with its reason.
- **Tests.** Test code is code. The floor holds it as it holds the rest, limits included. A bundle may ship other numbers for tests where its language's tests differ, and says so in its record.
- **A project that loosened a number.** The check holds its code to the project's number, and states the loosening with its reason on every run.
- **A capability upgrade that tightens a number.** The bundle's settings are a file of its environment, so the change that takes the upgrade may raise the baseline by hand, and the guard admits it. Its description says what the upgrade newly reports.

## Rationale

**Why tools, and not more prose.** The model knows the patterns and applies them inconsistently (DEC-001's Context). A tool applies its rule the same way on every change, whoever wrote the code and whatever they read first. What a tool can hold, a tool should hold, and prose is left for what no tool holds.

**Why no rule set.** A rule set binds on artefacts, and a source file is none (COR-050 point 1, COR-051 point 1). Bringing code under rules would make every source file a declared artefact, with front matter it does not have. The tools' own settings already say, in a form the tools read, what each check asks.

**Why a check of its own, and not a validator.** The floor judges a change against what came before it: what it added, and what it grew. That is a comparison with a base, which a validator never makes (COR-055 point 2). A validator that failed on the code's state would fail a project for debt it carried before it installed the floor. The validator the floor does register judges only the project's settings, which the project can mend in a line, and only asks for attention.

**Why on what a change touches.** Running every tool over the whole tree on every change costs time each builder pays, and reports debt that is not the change's. Tools that read one file at a time lose nothing by reading only the touched files. A type checker cannot judge a file without the program around it, and a change that breaks an untouched caller has broken it. So that tool reads the whole program, and the baseline keeps old debt from failing the change.

**Why a slot, and a capability for each language.** software-engineering cannot know every language, and a project should install only the tools of the languages it writes. A slot lets any capability add a language without software-engineering naming it, and without a project file standing in for a capability (COR-052). project-management's slot of documentation duties has the same shape, for the same reason: obligations from several sources, none dropped in silence ([project-management:DEC-053-doc-check-slot]).

**Why a bundle requires software-engineering.** A filler of a slot whose consumer is absent is inert (COR-052 point 2), so the slot alone would let a bundle install without the floor. A bundle does nothing alone: the floor's check runs its command, with arguments and a finding form no slot's schema versions. A required dependency with its range catches a floor whose check has changed what it passes or reads (COR-030).

**Why one form of finding.** The check, the baseline, the reports and whatever reads them later read one form, whatever the language. A form per bundle would make each reader learn every bundle.

**Why the bundle measures sizes and complexity.** A function's lines, branches and parameters are found only by parsing its language. A counter in software-engineering would be one more parser for each language, and the bundle already brings its language's tools.

**Why a baseline, and why it only goes down.** A floor applied to a project that has code already would fail every change on debt nobody in the change wrote. Fixing it all first would hold the floor back until the cleanup ends. A baseline starts the floor at once and keeps the debt from growing. An improvement passes, so a working tree that fixes a finding is never asked for a baseline its commit does not meet. The tooling only lowers it, so each raise is a hand edit in a diff, read in review. The guard catches the plainest raise review misses: more debt over the whole project, with no file of the environment changed. The project where this capability is developed gates its type checker the same way ([PRJ-010] points 3 and 4), as a precedent, not as the reason.

**Why a count per file and rule, and a value for sizes.** A finding's line and message change with edits that change no finding, so a key on either would make the baseline churn. A count per file and rule is stable, and fine enough that a fix under one rule cannot pay for a new finding under another. A size is one number for one item, and the fault is growth, so its entry holds the value and the check refuses more. A count of items over their limit could not see a file of 3,000 lines grow to 4,000.

**Why a raise only for moved code and a changed environment.** In both, nothing is added: findings and sizes move to another path, or the same code is measured differently. Any other raise admits a finding the change wrote.

**Why reasons on exclusions, exceptions and loosenings.** An escape with no trace turns a gate into a suggestion. An override that leaves its reason where the reviewer reads it keeps the gate's intent and still lets a real exception through ([pkit:ADR-019] point 6). Reasons in a file of the project's own, rather than in comments in the tools' settings, are data the check can read and fail on.

**Why no capability writes the project's configuration.** The project's configuration files are its own, and tools read them in ways the methodology does not own. A capability that wrote lines there would share a file with the project, which the methodology never lets two owners do (COR-001). One line the person adds keeps the file the project's, and shows in the project's own diff what the floor asks of its tools.

**Why the project owns the numbers.** No number suits every project, and the floor ships starting numbers, not a law. A project that may change none would turn the floor off whole. A loosening with its reason stays visible, so a project's floor is never weaker than it says.

**Why an uncovered file is reported, and a missing tool fails.** Silence must not read as health. A touched file no bundle covers passes nothing, and saying so tells the project which of its code the floor does not hold. A tool that did not run checked nothing, and a pass would claim a check that never ran (COR-055 point 6).

**The costs.**

- **A line left after an uninstall.** The line the person added still points at a bundle's settings once the bundle is uninstalled, and the tool may refuse to start until the line is removed. The uninstall's refusal on references to a capability's files catches it only where it reads that configuration file (COR-017).
- **A number an upgrade tightens.** A bundle's upgrade can report findings in code that passed before. The change that takes the upgrade answers for it, by fixing them or by a raise of the baseline, which the guard admits for a changed environment.
- **The guard sees totals.** A raise in one file paid for by a lowering in another under the same rule passes the guard, and review is the check there.
- **Two changes can each pass and fail together,** where both spend the slack under one entry, or one changes a signature the other calls. The run on the default branch after both merge reports it.
- **Detection only, unless wired.** The check blocks no merge by itself. A project that wires it nowhere has the builder's run and project-management's warning, and no boundary.

### Alternatives considered

- **Conventions in the corpus only.** Rejected: the corpus is prose an agent reads, and the trouble it answers is that agents apply what they read inconsistently.
- **An artefact rule set over code.** Rejected: rules bind on artefacts, and source files are none.
- **A validator over the code's whole state.** Rejected: it would fail a project for debt it already carried, and a check against a base is no validator.
- **The whole tree checked on every change.** Rejected: slow for every builder, and it reports what the change did not do. The type checker reads the whole program because its findings need it.
- **Tools and numbers in software-engineering itself.** Rejected: one capability would carry every language's tools, and a project would install languages it never writes.
- **A process point whose subject is the change, in place of a data point.** Not taken: what a bundle brings is a value the status report can show and a project can override, and the floor's check applies it to the change itself, as COR-052 point 6 allows a gate to do.
- **No dependency of a bundle on software-engineering,** as a slot allows. Not taken, as "Why a bundle requires software-engineering" says.
- **A count of findings for sizes too.** Rejected: it cannot see a file that is over its limit grow.
- **Baselines keyed by line or by message.** Rejected: they churn on edits that change no finding.
- **The tooling raises the baseline for moved code it detects.** Not taken: every raise admits a finding, and a hand edit puts each before review.
- **Install writes the line into the project's configuration.** Rejected: two owners of one file, and a write the project did not make into a file its tools read.
- **Settings copied into the project once, at install.** Rejected: the copy is the project's from then, and no upgrade of the bundle reaches it.
- **Fixed numbers no project may change.** Rejected: a project for which a number is wrong would remove the floor whole.
- **Reasons in comments in the tools' settings.** Rejected: the check cannot read a comment as data.
- **A touched file no bundle covers passes in silence.** Rejected: the project could not tell checked code from unchecked.
- **A touched file no bundle covers fails.** Rejected: every change that touches documentation would fail.

## Implications

- **Built by the Tasks of project-kit#2658.** The floor's check and the Python bundle running its linter end to end (project-kit#3631), the limits and the baseline (project-kit#3634), and the type checker (project-kit#3636). Until each is built, nothing of it runs.
- **software-engineering's package metadata** declares the role and its point, the finding's schema and the point's, the floor's check and the validator, as each is built. The README describes them. The README says where the baseline and the project's file of reasons live.
- **The Python bundle** is decided in the first record of `software-engineering-python`: its tools, its starting numbers and the files of its environment. A bundle for another language answers the same questions in its own capability's record.
- **project-management's warning at the merge** where nothing requires the floor is project-management's record to decide (project-kit#3632), and its `land-work` shows the floor's findings (project-kit#3635).
- **The change that accepts this record makes these edits, each named here,** once a person accepts this record. Each edit to an accepted record changes what that record decides, so the person decides each as a decision of its own (the decisions README, "Refining an accepted record"):
  - **[software-engineering:DEC-001-producer-agent-and-conventions-seam] point 3** says that what a tool holds lives in the floor's settings, which a capability for a language ships and the project's configuration extends, and not in the agent's body or in the corpus. The body still names no tool and no number. Its Rationale, "Why conventions-thin", says that the floor is the same with and without a corpus, so a comparison of the two still measures the corpus, and that what the floor adds is measured with the floor and without it. Each takes a pointer to this record.
  - **[software-engineering:DEC-002-code-review-panel] point 4** says that no reviewer of the panel judges what the installed floor holds for a file a bundle covers, neither blocking nor advising on it, and that a file no bundle covers is judged as the rest of the point says. It takes a pointer to this record.
  - **RS-SWE-001** has a builder run the floor's check while it builds, where a capability for a language is installed, and asks nothing more where none is. Its origin is written in the accepting person's words. The set `SWE` takes a new major version, since an accepted rule is tightened (COR-051 point 7). The rule's words take the set's file past its word budget, and raising a budget is a person's decision (COR-069), which the person makes with this edit.
  - **The software-engineering README** describes the floor, its check, its slot, the baseline, the reasons and the line a person adds.
  - **UC-113** writes the floor's cases from its "Open for the design" as steps and variants, each marked not built yet with the Task that builds it.
- **Surface change** (PRJ-002): each Task that builds part of the floor declares its own changeset. This record ships nothing.
- **No migration.** The floor adds a command, a slot and a validator, and changes nothing a project already has. A project with no bundle installed meets a floor that holds nothing.
- **Named, and not decided here:** whether the pattern of language capabilities filling a slot of a contract capability is an architecture record of its own, which the architect may propose where the person takes it.
