---
id: DEC-005
title: Code meets a floor of checks that tools hold, filled by a capability for each language
status: proposed
date: 2026-11-29
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** software-engineering ships a floor of checks that every change to a project's code meets: a formatter, a linter, a type checker where the language has one, and limits on the size and complexity of files and functions. One check runs them on what a change touches. It measures the code at the change and at the change's base, and fails only on what the change added: a finding the base did not have, or an item over its limit that grew. Nothing is stored between runs. The tools, their settings and their numbers for a language come in a capability of their own, which fills a slot of the floor's. The project owns every number. It may loosen any, and each loosening, each path left out and each line excepted carries its reason, which the check reports. No capability writes into the project's own configuration: the person adds one line to it for each tool.

## Context

[software-engineering:DEC-001-producer-agent-and-conventions-seam] has the software-engineer read the project's conventions corpus and conform to it. Its Context names the trouble the corpus answers: "The model does not lack the patterns; it applies them inconsistently". A corpus is prose, and an agent applies prose as inconsistently as it applies the patterns.

An adopting project showed what follows (project-kit#2658, its comment of 27 November 2026). It named no conventions, and over ten days 202 builder runs wrote about 13,500 lines of Python. Single functions were short, a median of 9 lines. Four files held 2,000 to 5,600 lines each and only ever grew. Three functions of about 200 lines held the hardest logic. The project had no linter, no type checker, no size limit and no gate. Each builder saw one issue, each review read one diff, and nothing looked at the whole. A second project, read apart, showed the same faults.

Some of those faults a tool can hold on every change, whoever wrote the code and whatever they read first. A formatter, a linter and a type checker do so for their rules, and a counter does so for a limit on size or complexity. The methodology has no place for such checks yet:

- **No rule set can hold code.** A rule binds on artefacts (COR-051 point 1), and an artefact is a document with front matter, or an entry of a collection file, in a declared place (COR-050 point 1). A source file is neither.
- **Validation answers about state.** A check that compares a change with a base is a command of its own, not a validator (COR-055 point 2). Failing validation on the debt a project already carries would fail it for what it did not cause (COR-055 point 1).
- **software-engineering knows no language.** The tools, their settings and their numbers differ for each.

## Decision

**software-engineering ships a floor of checks that tools hold on a project's code, and one check that runs it on what a change touches. A capability for each language fills it through a slot. The check measures the code at the change and at its base, under one environment, and fails only on what the change added. The project owns every number, and each loosening, exclusion and exception carries its reason, which the check reports. No capability writes into the project's configuration.**

### 1. The floor holds what a tool can hold

The *floor* is the set of checks a tool runs on code: a formatter, a linter, a type checker where the language has one, and limits on the size and complexity of files and functions.

- **What a tool holds, and nothing else.** A check is on the floor only where a tool decides it, and decides it the same way on every run over the same code in the same environment. Some tools decide from the code alone. A type checker also reads the packages the code imports, so its answer holds for the environment it runs in (point 7). A fault no tool holds stays with the corpus and with the reviewers.
- **No rule set, and no prose.** The floor is the tools and their settings. No rule set states it, since none could bind on code, and no record or corpus restates the settings.
- **The limits.** Each limit is a number a measure may not exceed: the lines of a file, the lines of a function, a function's complexity and the number of its parameters. A capability for a language says how its language counts each (point 4).

### 2. One check runs the floor on what a change touches

The *floor's check* is a command software-engineering registers. It compares a change with a base, so it is no validator (COR-055 point 2).

- **Its inputs.** A base and the state to check, the working tree or a commit, called the *head*. Without a base named, the base is the default branch (COR-054). What the head is compared with is where it left the base (point 7). A run on the default branch after a merge into it names the branch's previous tip as its base, a base named for one run (COR-054 point 3), since the default branch's head has left the default branch nowhere and would touch nothing.
- **What a change touches.** The files changed between that point and the head, renamed and deleted files among them. A change to a file of a bundle's environment touches every file the bundle covers (point 7).
- **Where each tool runs.** A tool that reads one file at a time runs on the touched files a bundle covers, at the head and at the base. A tool that reads the whole program, such as a type checker, runs over the program at both, and reports findings in any file, so a change answers for what it breaks in code it did not touch.
- **What it writes.** Nothing the project owns and tracks. To measure the base it writes a copy of the base's files under `.agent-workspace/software-engineering/`, the part of the agent workspace kept under the capability's name, and removes it when the run ends. Each run first removes the copies a run that no longer runs left there, such as one killed before its end. It may keep the base's results in a cache of its own there, read only where the base and the environment are the same, since the same input gives the same answer (point 5).
- **Read-only to the project, and a mechanism only.** It blocks no merge by itself. It exits non-zero where a finding fails it. A gate the project wires is the only boundary, and without one the check is detection only ([pkit:ADR-019] points 1 to 3).
- **Who runs it.** The software-engineer runs it while it builds, as RS-SWE-001 has a builder run the project's fast checks. A project may require it in its gate. How project-management warns at the merge where nothing requires it is project-management's to decide.

### 3. Every finding takes one form

Every bundle reports its findings in one form, which the slot's companion schema defines beside the entry (point 4), so the point's version covers it. A finding names its bundle, its tool, its rule, its file, its line where it has one, and its message. A finding on a limit also gives its measure, the limit, the measured value and the item it measures.

Each finding has a *standing*: **new**, which fails the check, **held**, which the base already had (point 7), or **reported**, a fact the check states and never fails on, such as an exclusion in force (point 8). The check prints them in a form for people and in one for programs.

### 4. A capability for each language fills the floor's slot

- **The slot.** software-engineering provides a role, and declares a data point under it, `<methodology>::code-checks:bundles` (COR-052, COR-053). Each entry is a *bundle*: what one capability brings for one language.
- **What a bundle's entry declares, and only what the floor's check reads.** The files it covers, by path pattern. Its tools, and for each whether it reads one file at a time or the whole program. The settings files it ships (point 9). The files of its environment (point 7). And a command it registers, with its time bound (point 5), which runs its tools on the files the floor's check gives it and prints, in the forms the point's companion schema gives, its findings (point 3), its measures of size and complexity among them, and each tool's effective settings for each file (point 10). What the check does not read stays out of the entry: the forms of suppression a bundle's tools honour, and where each reason goes, are its own record's to state (point 8).
- **The point's version covers the contract.** The point's companion schema versions the entry and the finding (point 3), and with them what the floor's check and a bundle's command rely on in each other: the arguments the command takes, what it prints and the obligations of point 5. A change that breaks any of them raises the point's version (COR-053 point 5).
- **Policy.** The same policies as [project-management:DEC-053-doc-check-slot]: `additive`, and an inert policy of `fail`. Additive, keyed by bundle, since each bundle's checks are requirements and none may drop silently. A project removes one only through a removal override with its reason. There is no default filler: software-engineering ships no language, so with no bundle installed the floor holds nothing. The inert policy is `fail`, since the check fails on what the slot holds.
- **One bundle for each tool.** A tool belongs to one bundle. Where two installed bundles name one tool, the check reports it, naming both, and runs each. A project that wants one removes the other with a removal override and its reason.
- **What a project's own entries may hold.** A project's file for the slot holds removal overrides, each with its reason (COR-052 point 2), and no bundle. A bundle's command is one a capability registers and declares the obligations of (point 5), which a project's file cannot do. A project that wants a bundle of its own writes it as a capability it keeps in its own repository (COR-031).
- **The check takes bundles from capabilities alone.** No core record yet lets a slot refuse entries from a project's file. Until one does, the floor's check reads each resolved entry's source, which the backbone's resolution of the slot gives, and runs only the entries a capability contributed. An entry from a project's file it never runs, and reports, naming the file.
- **A capability of its own, with a mandatory mark.** Each bundle comes in a capability for its language, named for software-engineering and the language, such as `software-engineering-python`, a name that awaits the person (Implications). Its contribution to the point carries a mandatory mark with its reason, a bundle doing nothing without the floor's check (COR-053 point 6). So the bundle is refused at install or upgrade where the point is missing or at an incompatible version, and software-engineering is warned at an upgrade or an uninstall past it. A project installs only the languages it writes.
- **The bundle measures its language.** Counting a function's lines, its complexity and its parameters needs the language's own parser, so each bundle's command measures the limits of its language. The floor's check compares the measures with the numbers, and the head's with the base's.

### 5. A bundle's command keeps the obligations of a command another runs

The floor's check runs a command another capability registers, so the command keeps these obligations, which its bundle declares on it:

- **A time bound, the floor's check's to enforce.** The bundle declares in its entry how long one call of its command may run. The floor's check stops a call that overruns it, and the overrun is a failing finding (point 6). A project whose code needs longer sets a longer bound for a bundle in the floor's project file (point 8).
- **No network.** The command reaches no network. Its tools are installed with what they run on, so none downloads anything while it runs.
- **The same answer on the same input.** The same files under the same environment give the same findings and the same measures, wherever and whenever the command runs.
- **What it may write.** Nothing the project owns and tracks. A tool may write its own cache where the tool keeps it, in a place the project's version control ignores or outside the repository. No finding depends on what the cache holds.
- **Declared, and trusted.** The bundle declares these on its command, as a capability declares a resolver's (COR-050 point 2). The floor's check enforces the time bound and trusts the rest. A project that needs a boundary confines the command where it runs it.

### 6. No file passes in silence

- **A touched file no bundle covers** is reported, with its path, as covered by no bundle. It never passes as if it had been checked. It fails nothing, since a change touches files no tool of the floor reads, such as its documentation.
- **A missing tool fails.** A bundle whose tool cannot be run in the project's environment gives a failing finding that names the tool and how to install it.
- **A tool that does not read the bundle's settings fails.** Where a tool reads a project's configuration and no configuration that reaches a touched file extends the bundle's settings, the check fails for that file and prints the line to add (point 9).
- **A bundle that gives no answer fails.** Its command failing, overrunning its time or printing anything but findings is a failing finding, never a clean pass, as for a validator (COR-055 point 6).

### 7. What is new is measured against the change's base

No baseline is stored. The check measures the code at the head and at the base, and judges only the difference.

- **The base is where the head left it.** The check reads it through the backbone's reading command, which gives a comparison's base and where the current branch left it (COR-054 point 5). Where that cannot be read, the check fails and says so, and never runs without it (COR-054 point 4).
- **One environment measures both.** The *environment* is everything a bundle's findings depend on except the code under check: the tools as installed, the packages they read, and the files of the bundle's environment (below). The base's code is measured under the head's environment: with the tools installed, and with the head's files of the bundle's environment in place of the base's in the base's copy. So what a change to the environment newly reports in code already there is reported at both, and held, while code the change writes meets the environment it brings. This holds for every kind of change to the environment: a tool's version, a package the tools read, the bundle's settings and the project's.
- **The base's code resolves to the base's copy.** The code under check is never part of the environment. Where a tool resolves the project's own modules, as a type checker does when it follows an import, each bundle makes the base's run resolve them to the base's copy, and never to the head's files, which the installed environment may point at, such as through a package of the project's own installed in place. A base's run that read the head's code would find what a change breaks at both sides, and hold it. Each bundle's record says how it does so for its language.
- **Each line's origin at the base.** For each line at the head, the check takes its *origin*: the file of the base and the line in it that the head's line came from, or none. A line the change left as it was has its origin, whether its file stayed, was renamed, or the change moved the line unchanged from one place to another. A file at the head has an origin too where the change renamed it: the file of the base it was. Every line with no origin the change added. How origins are found is the build's, whose tests hold it to the cases of point 11.
- **Findings: a count per bundle, tool, rule and file.** Each finding at the head counts under a file of the base: the file of its line's origin, where its line has one, and otherwise its own file, under its file's origin where the file has one. A finding is new where the count of its key at the head exceeds the count of that key at the base. So code moved into another file carries its findings with it, and code copied does not.
- **Sizes: a measured value per item.** An item is a file, or a function in a file. Its key is its bundle, its measure, its file and, for a function, the qualified name the bundle gives it. Each item at the head is matched to the base's item of the same key, the file taken at its origin. Where there is none, it is matched to the base item that held more than half its lines. The items at the head matched to one base item are new where the sum by which they exceed their limit is more than that base item exceeded it by. An item over its limit that matches nothing is new. For a single item, that is: an item over its limit may not grow.
- **Several definitions under one key.** Where a language lets one name hold several definitions in one scope, the bundle's record says how it tells them apart. Definitions it does not tell apart are one item, measured at the largest of their values.
- **The formatter judges a touched file whole.** A touched file that the bundle's formatter would change is a new finding, whatever the file was at the base. A touched file is formatted, and old debt has no standing here.
- **A change to the environment touches every file.** A change to a file of a bundle's environment counts as touching every file the bundle covers. Each must then be formatted, and the settings check reads each (point 10). Under one environment, code the change left as it was gives the same findings and measures at both, so only what the code changed is judged.
- **Each bundle declares its environment.** These are the files on which its findings depend beyond the code: its own settings, the project's settings for its tools, and the files that fix the tools' versions and the packages they read.
- **Held, and nothing to lower.** A finding or a size the base already had is held. A fix leaves nothing to record: the next change is measured against a base that has it.

### 8. Exclusions, exceptions and loosenings carry their reason, and the check reports them

- **The floor's project file.** The project keeps the floor's reasons in one file in software-engineering's project tier, the part of the capability's tree the project owns (COR-001). Its shape is a companion schema of software-engineering (COR-018). It holds the exclusions, the reasons for the loosenings made in the tools' own configuration (point 10), and any longer time bound (point 5).
- **An exclusion** leaves a path out of a bundle's reach, or out of one of its tools, such as generated or vendored code. The project declares it in the floor's project file with its reason. A path the project's settings leave out of a tool is an exclusion too, and needs its reason there like any other.
- **Files the project does not own are out of reach, with no exclusion.** A file the core or an installed capability owns (COR-001), such as one sync refreshes under `.pkit/`, is checked by no bundle, since no change of the project's may fix it, and a sync that grew it would otherwise fail the project's next change. The check states each run, as a reported finding, how many touched files it left out so and why.
- **An exception** excepts one line from the rules it names, or one item from the limits it names, in the tool's own form of suppression, with its reason beside it. The bundle's record states the forms its tools honour, and where the reason goes in each. Its command reports each exception. One that names no rule or gives no reason is a finding of the bundle's own, counted as any finding is (point 7), so an exception added without a reason, or one whose reason a change removes, is new.
- **A suppression wider than a line is a loosening.** A suppression for a whole file or a region, and a comment that lowers a checker's mode or a rule's severity for a file, loosen the floor for code no single line names. Each carries its reason as an exception does, is counted as one is, and is reported as a loosening.
- **Warnings count.** Every finding a tool reports counts, whatever severity the tool gives it, so lowering a rule to a warning hides nothing. Turning a rule off is a loosening (point 10).
- **When a missing reason fails.** An exclusion is known by its bundle, its tool and the paths it names, and a loosening by its bundle, its tool and the setting it changes. Either fails where it has no reason at the head, and at the base either had one or did not exist. What the base had, the check reads from the base's own settings and project file, the one reading of the base that is not under the head's environment. One the base already had without a reason is reported on every run.
- **Reported, every run.** The check states each exclusion, exception and loosening on the files it reads, with its reason, as a reported finding. A touched file under an exclusion is reported as excluded, never as checked.

### 9. Settings reach the project through one line, written in a change the project reviews

- **The bundle owns its settings.** Each bundle ships its tools' settings, and the numbers of its limits, as files in its own subtree, refreshed by sync like the rest of the capability.
- **The project extends them, in a change.** Where a tool reads a project's configuration, the floor's check prints, for each such tool, the one line that configuration takes to extend the bundle's file, and for a missing tool, how to install it (point 6). The software-engineer, building a change on which the check fails so, writes the line, and the project's configuration file and the tools' lock where the project has none, and commits them in that change, where the person reviews them as any other code. A person may write them in a change of their own instead. They are the project's files either way, and change only through a change the project reviews.
- **The path the line names is kept for good.** The project's tools read the bundle's file through that path, and fail to start where it is gone. So the bundle commits to the path. Where a bundle ever moves a settings file, it keeps at the old path a forwarding file that extends the new one, so a line that names the old path still reaches the bundle's settings, and moving it breaks nothing. The floor's check names a line that points where the bundle ships no file.
- **No capability writes into the project's configuration files.** Neither install nor sync nor the floor's check writes a line there, so no record on how the methodology writes a project's files changes.
- **A validator asks for attention.** software-engineering registers a validator that reports, at a severity that asks for attention and never fails, each tool's configuration whose text holds no line extending its bundle's file, and each entry of the floor's project file that gives no reason (COR-055 points 4 and 5). It reads only the text of the project's configuration and the floor's project file, in the working tree. The effective settings are the floor's check's alone (point 10), so the validator never runs a bundle's command, and a loosening only the effective settings show is the check's to report.

### 10. The project owns the numbers, and the check reads the settings in force

- **Any number may change.** The project sets a number in its own configuration, where the tool reads it, over the bundle's.
- **A tightening asks nothing.** A number stricter than the bundle's, or a rule the bundle does not select, the project adds as it likes. Code already there is held under it (point 7), and code a change writes meets it.
- **A loosening carries its reason.** A number looser than the bundle's, or a rule of the bundle's the project turns off, is a loosening. The project gives its reason in the floor's project file.
- **The check reads the effective settings, never the text.** The tools run under the project's effective settings: what each tool applies to a file once it has read every configuration that reaches that file. For each touched file a bundle covers, the bundle's command gives each tool's effective settings for that file, as the tool resolves them, and the check compares them with the bundle's.
- **Where they fall short, it fails.** It fails, naming each touched file, where the effective settings fall short of the bundle's by a loosening that fails under point 8. Two cases show why it compares what is in force rather than what a file says. A project's list of selected rules may replace the list it extends rather than add to it, as ruff's `select` does. And a configuration in a directory applies to the files under it, so those files may not extend the bundle's settings at all.
- **Reported, every run.** The check states each loosening with its reason, and holds the code to the project's number.

### 11. The cases the floor serves

- **A change that passes.** It adds no new finding, grows no item past what it was, formats each file it touches, and leaves no touched file unreported. The check passes.
- **A change that fails on new findings.** The check fails and lists them. The change fixes them, or excepts a line with its reason where the code is right on purpose.
- **A new function that must be long.** It is over its limit and matches nothing, so it is new. The change splits it, or excepts it from that limit with its reason.
- **A change that grows a file already over its limit.** Its measured value at the head exceeds its value at the base, and the check fails. The change splits the file first, or does not grow it.
- **A change to a file in a language no installed bundle covers.** The check reports the file as covered by no bundle, and passes on it. Installing a capability for that language brings it under the floor.
- **A signature change that breaks callers the change did not touch.** The type checker reads the whole program, so the callers' files count more findings at the head than at the base, and the check fails. The change fixes its callers.
- **A moved or renamed file.** Its origin at the base is its old path, so its findings and sizes are compared with those it had there, and nothing moved is new.
- **A file split in two.** Its moved lines carry their findings to the file they came from. Each part over its limit is matched to the file most of its lines came from, and the parts pass while together they exceed the limit by no more than the file did. A part made mostly of new lines is an item of its own, and new where it is over its limit.
- **A function renamed or moved.** Most of its lines came from the function it was, so it is matched to that one, and passes where it did not grow.
- **Code copied.** A copy's lines are added lines, so its findings and its size are new.
- **Generated, vendored or excluded code.** The project excludes the path with its reason. A touched file there is reported as excluded.
- **Two languages in one repository.** Each bundle checks the files it covers, and a touched file no bundle covers is reported. A file two bundles cover goes to both, and a project that wants it in one excludes it from the other with its reason.
- **Code that runs on another interpreter.** A bundle checks code in the environment it declares. Where findings depend on that environment, as a type checker's do, the bundle says how such code gets a configuration of its own, and until it has one the project excludes it from that tool with its reason.
- **Tests.** Test code is code. The floor holds it as it holds the rest, limits included. A bundle may ship other numbers for tests where its language's tests differ, and says so in its record.
- **A project that loosened a number.** The check holds its code to the project's number, and states the loosening with its reason on every run.
- **An upgrade, or a tightening the project makes.** The change alters a file of the environment, so the base is measured under the new settings too. What they newly report in code already there is held, every covered file is touched, and each must be formatted under the new settings. Code the change writes meets them.
- **A project adopting the floor.** It installs a bundle. On the next change, the check fails on the missing tools and settings, and the software-engineer adds them in that change, the project's configuration file and the tools' lock with them where the project has none. There is no first measurement to write: from its next change the check compares with that change's base. A file it has not formatted it formats when a change first touches it.

## Rationale

**Why tools, and not more prose.** The model knows the patterns and applies them inconsistently (DEC-001's Context). A tool applies its rule the same way on every change, whoever wrote the code and whatever they read first. What a tool can hold, a tool should hold, and prose is left for what no tool holds.

**Why no rule set.** A rule set binds on artefacts, and a source file is none (COR-050 point 1, COR-051 point 1). Bringing code under rules would make every source file a declared artefact, with front matter it does not have. The tools' own settings already say, in a form the tools read, what each check asks.

**Why a check of its own, and not a validator.** The floor judges a change against what came before it: what it added, and what it grew. That is a comparison with a base, which a validator never makes (COR-055 point 2). A validator that failed on the code's state would fail a project for debt it carried before it installed the floor. The validator the floor does register judges only the text of the project's configuration and of the floor's project file, which the project can mend in a line, and only asks for attention.

**Why on what a change touches.** Running every linter over the whole tree on every change costs time each builder pays, and reports debt that is not the change's. Tools that read one file at a time lose nothing by reading only the touched files. A type checker cannot judge a file without the program around it, and a change that breaks an untouched caller has broken it, so that tool reads the whole program.

**Why measure the base, and store nothing.** What a change added is the difference between its head and its base, and the base is there to be measured. A stored record of the code's findings is a second copy of a fact the base already holds, and every way it can differ from the base is a way to judge a change wrongly. Measured at the base, nothing is written before the floor starts, nothing is left to lower after a fix, and no file is edited by every change that improves the code. The same host and the same environment measure both sides, so whatever varies with the host cancels.

**Why one environment for both sides.** A tool's version and the packages it reads can be measured only as they are installed, since the check installs nothing and reaches no network. Measured under the base's own settings, a tightening would fail every change on the findings it newly reports in old code, and a project would never take an upgrade or add a rule. Measured under the head's, a tightening applies to the code each change writes, as point 10 says it should. What an environment change newly reports in old code is held, the price named under the costs.

**Why the base's code resolves to the base's copy.** An environment can hold the project's own code: a package of the project's installed in place resolves its modules to the files of the working tree, which are the head's. A base measured through it would read the head's code where it imports the project's own, so a signature changed at the head would break its callers at the base too, count the same at both sides, and pass. Keeping the code under check out of the environment is what makes the base the base.

**Why each line is traced to where it came from.** Splitting a large file is the change the floor most wants, and with files alone the part split off would be new, its findings and its size with it. The change would pay for every old finding it moved, and refactoring would cost more under the floor than without it. Traced line by line, moved code keeps its findings under the file it came from, and a copy, whose lines the change added, does not. The record states what an origin is, and leaves how it is found to the build: the contract is what the comparison relies on, and a way of finding origins can be replaced by a better one without changing what the floor decides.

**Why a count per file and rule.** A count per file and rule is fine enough that a fix under one rule cannot pay for a new finding under another, nor a fix in one file for a new finding in the next. It does not move with lines or messages, which change with edits that change no finding.

**Why the sum by which matched items exceed their limit.** A size is one number for one item, and the fault is growth. Where an item is split, its parts are measured against what it exceeded its limit by, so a split into parts that are over their limit still passes while it removes more excess than it adds, and a change that adds code across the parts fails. A count of items over their limit could not see a file of 3,000 lines grow to 4,000.

**Why the formatter has no standing for old debt.** Formatting a file is one command of the tool, and changes nothing the code does. A touched file costs its change that command, and a project is formatted file by file as it changes.

**Why a change to the environment touches every file.** It may change how every covered file is formatted and which settings reach it, so the files it reaches are the files it touches. Under one environment their findings do not change, so it adds no finding the change did not write.

**Why a slot, and a capability for each language.** software-engineering cannot know every language, and a project should install only the tools of the languages it writes. A slot lets any capability add a language without software-engineering naming it, and without a project file standing in for a capability (COR-052). project-management's slot of documentation duties takes the same policies, for the same reason: obligations from several sources, none dropped in silence, and no gate passing on what survived a broken filler ([project-management:DEC-053-doc-check-slot]).

**Why a mandatory mark, and no dependency.** A filler of a slot whose consumer is absent is inert (COR-052 point 2), so the slot alone would let a bundle install without the floor. The mark names what a bundle needs: the floor's point, at a version whose contract it keeps, from whatever provides the role. A dependency on software-engineering would name the implementation, which roles exist to avoid (COR-053), and would add nothing the point's version does not catch, since the version covers the command's contract (point 4).

**Why one form of finding.** The check, the comparison, the reports and whatever reads them later read one form, whatever the language. A form per bundle would make each reader learn every bundle.

**Why the bundle measures sizes and complexity.** A function's lines, branches and parameters are found only by parsing its language. A counter in software-engineering would be one more parser for each language, and the bundle already brings its language's tools.

**Why the command's obligations are stated here.** The check's answer is only as steady as the commands it runs. A command that reached the network, or answered differently on the same files, would make the base and the head differ for reasons no change made. The obligations are those the backbone asks of the commands it runs for a capability (COR-050 point 2), stated for a command one capability runs for another.

**Why reasons on exclusions, exceptions and loosenings.** An escape with no trace turns a gate into a suggestion. An override that leaves its reason where the reviewer reads it keeps the gate's intent and still lets a real exception through ([pkit:ADR-019] point 6). Reasons in a file of the project's own, rather than in comments in the tools' settings, are data the check can read and fail on. A suppression wider than a line hides code no line names, so it is a loosening, and warnings count so that a severity lowered hides nothing.

**Why a missing reason fails only where the change made it so.** A loosening the base already had without a reason is debt like any other, and failing every change for it would fail changes for what they did not do. A change that adds a loosening without a reason, or removes one's reason, made the gap, so it fails.

**Why the effective settings.** What a tool applies to a file is decided by every configuration that reaches it, and a file's text says only its own part. A project that sets its own list of rules can drop the bundle's in a line that reads as an addition, and a configuration in a subdirectory can leave its files outside the bundle's settings. Only what the tool resolves shows either.

**Why no capability writes the project's configuration.** The project's configuration files are its own, and tools read them in ways the methodology does not own. A capability that wrote lines there would share a file with the project, which the methodology never lets two owners do (COR-001). One line written in a change of the project's keeps the file the project's, and shows in the project's own diff what the floor asks of its tools.

**Why the software-engineer writes it.** The person asked that installing a language's capability be enough, with no file to edit by hand (project-kit#2658, the person's words of 29 November 2026). The builder already meets the check's failure on the change it builds, and the line, the configuration file and the lock are code like the rest of that change, reviewed with it. Install writing them would change the project's files with no review, and could clash with a configuration the project already keeps.

**Why the project owns the numbers.** No number suits every project, and the floor ships starting numbers, not a law. A project that may change none would turn the floor off whole. A loosening with its reason stays visible, so a project's floor is never weaker than it says.

**Why an uncovered file is reported, and a missing tool fails.** Silence must not read as health. A touched file no bundle covers passes nothing, and saying so tells the project which of its code the floor does not hold. A tool that did not run checked nothing, and a pass would claim a check that never ran (COR-055 point 6).

**The costs.**

- **The tools run twice.** Each run measures the head and the base, and a tool that reads the whole program, such as a type checker, reads it twice, with a copy of the base's files to read. A cache of the base's results saves the second run only where the base and the environment are the same.
- **An environment change admits what it newly reports.** A tool's or a package's upgrade, or a tightened setting, holds what it newly finds in code already there, without listing it. The change that brings it shows in its diff what it upgrades or tightens.
- **What origins do not see.** A line moved and edited in one change has no origin, so its findings are the change's. A file renamed and rewritten in one change, with too little of it left as it was to have an origin, is a new file. A part split off mostly of new lines is a new item.
- **A finding swapped in one file.** A fix and a new finding under one rule in one file keep the count, and pass.
- **Two changes can each pass and fail together,** where one changes what the other relies on, such as a signature the other calls. The run on the default branch after both merge reports it.
- **A formatted tree at the first change to the environment.** A change to any file of the environment touches every covered file, so a project that has not formatted its tree formats it whole in the first such change, a dependency's upgrade among them.
- **project-management comes with the floor.** software-engineering requires project-management for its review panel (COR-030, [software-engineering:DEC-002-code-review-panel]), so a project that wants a language's floor installs project-management too.
- **Detection only, unless wired.** The check blocks no merge by itself. A project that wires it nowhere has the builder's run and project-management's warning, and no boundary.

### Alternatives considered

- **Conventions in the corpus only.** Rejected: the corpus is prose an agent reads, and the trouble it answers is that agents apply what they read inconsistently.
- **An artefact rule set over code.** Rejected: rules bind on artefacts, and source files are none.
- **A validator over the code's whole state.** Rejected: it would fail a project for debt it already carried, and a check against a base is no validator.
- **The whole tree checked on every change.** Rejected: slow for every builder, and it reports what the change did not do. The type checker reads the whole program because its findings need it.
- **Tools and numbers in software-engineering itself.** Rejected: one capability would carry every language's tools, and a project would install languages it never writes.
- **A process point whose subject is the change, in place of a data point.** Not taken: what a bundle brings is a value the status report can show and a project can override, and the floor's check applies it to the change itself, as COR-052 point 6 allows a gate to do.
- **A stored baseline that only goes down.** A file the project keeps, with a count of findings per file and rule and a value for each item over its limit, which the check's tooling only lowers, raised by a hand edit for moved code or a changed environment, with a guard that fails a change raising a rule's total against the base. Rejected on its traces:
  - A split or a move needed a hand edit to the baseline in the change being judged, so the change wrote what it was judged by, and only review checked that the raise admitted moved code alone.
  - The guard saw totals, so a raise in one file paid for by a fix in another under the same rule passed it.
  - The guard admitted any raise in a change that touched a file of the environment, so a change that upgraded one unrelated package could admit any finding.
  - A fix not followed by its lowering left slack under the entry, which a later change spent unseen, and two changes could spend together.
  - Every change that lowered or moved entries edited the one file, so changes made side by side conflicted in it.
  - Its counts held only for the host and the environment that wrote them. A finding that came and went with either failed changes that did not cause it, or had to be kept out by hand.
  - The project had to write the first baseline before the floor did anything, and again for each bundle or tool it added later.

  A project may still keep such a ratchet for itself. A ratchet of this shape gates a type checker in practice, where a stored count per file and rule holds a package's existing findings while the package is typed module by module. The floor does not need one, since its base is there to measure.
- **The base measured under its own environment.** Rejected: a tool or a package can be measured only as installed, and a tightening would fail every change on old code (see "Why one environment for both sides").
- **Origins for whole files alone, with none for moved lines.** Rejected: a split would make every moved finding new, and the floor would fail the refactoring it exists to ask for.
- **A count per rule over the touched files, with no file in the key.** Rejected: a fix anywhere a change touches would pay for a new finding anywhere else it touches.
- **Findings keyed by the text of their line.** Rejected: an edit to a flagged line, or a reformat, would make an old finding new.
- **Each part of a split measured alone against what the whole was.** Rejected: two parts that each grew, past the whole's excess together, would pass.
- **A count of findings for sizes too.** Rejected: it cannot see a file that is over its limit grow.
- **A dependency of each bundle on software-engineering.** Not taken, as "Why a mandatory mark, and no dependency" says.
- **A project's own bundle in its file for the slot.** Rejected: a bundle's command must be registered and keep point 5's obligations, which a project file cannot declare; a capability the project keeps in its repository can.
- **A settings path that moves at a new major version, its release naming the line to change.** Rejected: a move that breaks a project's tools is a surface change that ships a migration (COR-010), and no migration may write the project's configuration. A forwarding file at the old path breaks nothing, so nothing needs writing.
- **Install writes the line into the project's configuration.** Rejected: two owners of one file, and a write the project did not make into a file its tools read.
- **Settings copied into the project once, at install.** Rejected: the copy is the project's from then, and no upgrade of the bundle reaches it.
- **Fixed numbers no project may change.** Rejected: a project for which a number is wrong would remove the floor whole.
- **Reasons in comments in the tools' settings.** Rejected: the check cannot read a comment as data.
- **Settings judged by the text of the project's configuration.** Rejected: a replaced list of rules and a configuration in a subdirectory both read as compliant text.
- **A touched file no bundle covers passes in silence.** Rejected: the project could not tell checked code from unchecked.
- **A touched file no bundle covers fails.** Rejected: every change that touches documentation would fail.

## Implications

- **Built by the Tasks of project-kit#2658.** The floor's check, its comparison with the base and the Python bundle running its linter end to end (project-kit#3631), the limits and their comparison (project-kit#3634), and the type checker (project-kit#3636). Until each is built, nothing of it runs.
- **software-engineering's package metadata** declares the role and its point, the point's companion schema with the entry and the finding in it, the floor's project file's schema, the floor's check and the validator, as each is built. The README describes them, and names the floor's project file.
- **The lifecycle reads the mandatory mark on a contribution** (COR-053 point 6). Where it reads the mark on process connections alone, reading it on a data contribution is a surface change of the backbone, built with the first bundle (project-kit#3631) and declared by a backbone changeset of its own. The bundle's `requires_backbone` floor follows that release. On a backbone older than it, which reads no mark on a contribution, a bundle whose range admits it installs, and validation reports the mark unmet: the intended degradation.
- **The uninstall's check scans the bundle's environment files.** Uninstall refuses while the project's tree refers to a capability's files (COR-017). For a bundle, the files of its environment it declares (point 7) are scanned for such references too, so the line a person added, still naming the bundle's settings, holds the uninstall until the person removes it.
- **The Python bundle** is decided in the first record of `software-engineering-python`: its tools, its starting numbers, the files of its environment, how it finds the project's environment, how its base's run resolves the project's modules to the base's copy, the forms of suppression its tools honour, and how it names functions. A bundle for another language answers the same questions in its own capability's record.
- **project-management's warning at the merge** where nothing requires the floor is project-management's record to decide (project-kit#3632), and its `land-work` shows the floor's findings (project-kit#3635).
- **Open, and awaiting the person.** Each stays as this record states it until the person decides:
  - **A command one capability runs for another.** The core records bound the commands the backbone runs for a capability: a resolver, a slot's filler and a validator (COR-050 point 2, COR-052 point 6, COR-055 point 3). None bounds a command that one capability runs for another through a slot's entry, as the floor's check runs a bundle's. Point 5 states that contract for the floor alone. Whether core states it once, for every slot whose entries name commands, awaits the person.
  - **The name of a bundle's capability.** Point 4 names it for software-engineering and the language, such as `software-engineering-python`. The name awaits the person.
- **The edits this record names,** made once a person accepts it. Each edit to an accepted record changes what that record decides, so the person decides each as a decision of its own (the decisions README, "Refining an accepted record"):
  - **[software-engineering:DEC-001-producer-agent-and-conventions-seam] point 3** says that what a tool holds lives in the floor's settings, which a capability for a language ships and the project's configuration extends, and not in the agent's body or in the corpus. The body still names no tool and no number. Its Rationale, "Why conventions-thin", says that the floor is the same with and without a corpus, so a comparison of the two still measures the corpus, and that what the floor adds is measured with the floor and without it. Each takes a pointer to this record.
  - **[software-engineering:DEC-002-code-review-panel] point 4** says that no reviewer of the panel repeats a finding the floor's check reports. The panel does judge the exceptions, exclusions and loosenings a change makes, and whether their reasons hold, and may still judge design the floor does not hold, such as a short function that does two things. It takes a pointer to this record.
  - **RS-SWE-001** has a builder run the floor's check while it builds, where a bundle fills the floor's slot, and asks nothing more where none does. Where the check fails on a missing tool or on settings no configuration extends, the builder adds them in its change (point 9). The edit lands with project-kit#3631, which builds the command it names, and not before. Its origin is written in the accepting person's words. The set `SWE` takes a new major version, since an accepted rule is tightened (COR-051 point 7). The rule's words take the set's file past its word budget, and raising a budget is a person's decision (COR-069), which the person makes with this edit.
  - **The software-engineering README** describes the floor, its check, its slot, the comparison with the base, the floor's project file and the line a change adds to each tool's configuration.
  - **UC-113** writes the floor's cases from its "Open for the design" as steps and variants, each marked not built yet with the Task that builds it.
- **Surface change:** each Task that builds part of the floor declares its own changeset. This record ships nothing.
- **No migration.** The floor adds a command, a slot and a validator, and changes nothing a project already has. A project with no bundle installed meets a floor that holds nothing.
