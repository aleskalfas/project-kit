# Good practice

**The bar.** Code is written for the next reader, a person or an agent, who must change it without asking its author: each part does one job, under a name that says what it does, in the place that job belongs, behind a boundary that lets the rest of the code ignore how it does it. And it holds up in use: it fails where its caller can see why, gives back what it takes, and trusts nothing from outside that it has not checked.

What this page holds, and what each line's mark means, is [software-engineering:DEC-007-page-of-good-practice]'s, [software-engineering:DEC-008-senior-engineer-method]'s, [software-engineering:DEC-009-structure-lines-block]'s and [software-engineering:DEC-018-what-the-task-leaves-unsaid]'s. Each line ends with its name in brackets: the common name of the practice it states where it has one, and otherwise a short name for what it holds that no other line of this page uses. A language's page names a line of this page by that name.

**The codebase's own patterns** rank below this page's `[block]` lines and above its `[advisory]` lines, and the project's own conventions win over both. A pattern that breaks a `[block]` line is not copied: new code follows this page, and the builder names the pattern in its hand-off, for the project to restructure or to write into its conventions. Otherwise new code names things, lays out modules, reports errors and uses its framework as the code around it does, and the builder names in its hand-off where that departs from an `[advisory]` line.

## Modules and boundaries

- `[block]` A function, a module or a file does one job, with one reason to change, and a block names the second job it sees, or the "and" the thing's name would need (single responsibility).
- `[block]` No change adds work to a function, a module or a file already doing several jobs, even work inside one of them: the new work goes in a place of its own, a block names the jobs already there and the work added, and a change that only fixes or edits work already there passes (don't make it worse).
- `[advisory]` A module hides behind its interface what already varies or lies outside the project's control, such as a format, a store or a service it calls, and builds no seam, interface or parameter for a change nobody has planned: whether the change is known now selects between the two (information hiding, you aren't gonna need it).
- `[advisory]` Code that changes for the same reason lives together, and code that changes for different reasons lives apart (high cohesion, low coupling).
- `[advisory]` Code calls the objects it holds or is given, never one reached through another's parts, such as the city of the address of an order's customer (law of Demeter).
- `[advisory]` Dependencies point toward the more stable, inner code, and no two modules depend on each other, directly or through others (stable dependencies, acyclic dependencies).
- `[advisory]` Code that decides is kept apart from code that reads input, writes output or calls a service, which stays at the edges and hands it plain values (functional core, imperative shell).
- `[advisory]` State two parts share is owned by one module that both call, never held where either may change it unseen (no hidden shared state).
- `[block]` A function is never copied whole from one module into another: the second imports it from the first, or both from a module they share, and a block names both copies; where the language's floor holds a check for duplicated code, this case is the floor's (one home for a helper).
- `[block]` A module reaches another by its name, never by loading the other's file from its path (import by name).
- `[advisory]` A file is split by its jobs as it grows, not only once it reaches the floor's limit (split files by job).
- `[advisory]` A feature's files get a folder of their own once five source files, lying among others in one folder, share the first word of their names, in the singular or the plural, not counting a word a tool asks for, such as `test`: what only that feature uses, such as its styles, lies there too, and a file the language or a tool ties to its place, such as a command started by its path, stays where it is (package by feature).

## Abstraction and change

- `[advisory]` Code that must change together for the same reason is kept in one home, and code that only looks alike stays apart: the reason each would change selects, not how alike the text is, and a third copy is the time to ask (don't repeat yourself, avoid hasty abstractions, rule of three).
- `[advisory]` A value that means one thing, used in more than one place, is named once, in the module that owns it (no magic numbers).
- `[advisory]` Behaviour is shared by composing small parts, not by inheriting from a class built to be overridden (composition over inheritance).
- `[advisory]` A function that changes state returns at most its outcome, and one that answers a question changes nothing its caller can see, save where the two must be one step, such as taking the next item from a queue (command–query separation).
- `[advisory]` An algorithm is chosen for the size its input can reach, so no query or call runs once for each row of a result, and no list is searched inside a loop where a lookup would do; beyond that choice, code is made faster only where a measurement shows it slow, and the change names the measurement (no premature optimisation).
- `[advisory]` Code a change leaves unused, such as a function whose last caller it removes, is removed in that change (no dead code).

## Data and errors

- `[advisory]` Input is checked once, where it enters, and turned into a value that cannot be invalid, so the code past that point trusts it (parse, don't validate).
- `[advisory]` A state the program must never reach is one its types cannot express, where the language allows (make illegal states unrepresentable).
- `[advisory]` An error is raised where it is found, saying what went wrong and on what, and is caught only where something can be done about it (fail fast).
- `[advisory]` A handler that catches an error recovers from it, adds context and raises it again, or reports it, and never drops it (don't swallow errors).
- `[block]` For a case its task leaves out that a reasonable user or caller would meet, code gives no wrong result they cannot tell is wrong and loses, overwrites or damages nothing of theirs; a limit counts as told only where the wrong result appears; and a block shows the input, what comes out and the changed lines that cause it (silence is no permission).

## Resources, calls and concurrency

- `[advisory]` A resource the code acquires, such as a file, a connection or a lock, is released on every path out, an error's included, by the language's scoped form where it has one (release what you acquire).
- `[advisory]` A call across a network or to another process has a timeout, and the code decides what a timeout means for its own caller (use timeouts).
- `[advisory]` A failed call is retried only where repeating it is safe, the operation being idempotent or carrying a key that makes it so, a bounded number of times with a growing delay (idempotent retries, exponential backoff).
- `[advisory]` Work started to run at once, in threads, tasks or processes, is owned by the code that started it, which waits for it or cancels it and sees its errors (structured concurrency).
- `[advisory]` Where code holds two locks, it takes them in one order everywhere, and it holds none over a call that waits on something outside the program (lock ordering).

## Configuration and logging

- `[advisory]` What differs between the places the code runs, such as an address, a limit or a credential, is read from configuration, never written in the code, and checked once, when the program starts (configuration apart from code).
- `[advisory]` What an operator needs to tell what the code did and why it failed, such as an operation's outcome and the ids it acted on, is logged at a level that says how much it matters, in the form the project's other logs take (observability).

## Security

Every line here is marked `[block]`, so a builder sees which lines a reviewer blocks on. The mark changes no threshold: the security-reviewer's definition decides which breaks block, no block here rests on a judgement, and the `code-reviewer` leaves this section to that reviewer.

- `[block]` A secret, such as a token or a password, is never passed in a command's arguments: it reaches a process through its environment, a file only its user can read, or standard input (no secrets in arguments).
- `[block]` A secret is never written in the code, a log or an error message (no hard-coded secrets).
- `[block]` Input from outside the program never becomes part of a command a shell runs: the command is given as a list of arguments, with no shell (command injection).
- `[block]` Input from outside never becomes part of a query or of code that is run: a query takes it as parameters, and nothing from outside is evaluated, or read by a parser that builds objects of the input's choosing (SQL injection, code injection, unsafe deserialisation).
- `[block]` A path, or an address the code fetches, that comes from outside is checked against what is allowed, so a path stays inside its folder and a fetch reaches only the hosts meant (path traversal, server-side request forgery).
- `[block]` Each action checks that its caller may take it, from the caller's verified identity, never from data the caller sends (access control, never trust the client).
- `[block]` Cryptography comes from a maintained library, never written by hand, with certificate checks left on and no key in the code (don't roll your own crypto).

## Interfaces, compatibility and dependencies

- `[advisory]` A public interface does what its name says, and nothing its caller would not expect (least astonishment).
- `[advisory]` A function asks for no more than it uses, and no caller depends on an operation it does not use, so an interface serving callers with different needs is split (interface segregation).
- `[advisory]` A change to a public interface keeps its callers working; where it must break them, the old form is first marked deprecated, naming its replacement and the release it leaves in, and leaves only in a release the project marks as breaking, such as a major version (semantic versioning).
- `[advisory]` A change to how data is stored, or to a format or a configuration that others write, reads what the earlier version wrote or ships the migration that brings it over, and says which (backward compatibility).
- `[advisory]` A dependency is added only where the standard library and the project's existing dependencies do not do its job, and its job costs more to write and keep than the dependency does; it comes from a trusted source, pinned where the project pins (build versus buy, dependency pinning).

## Names

- `[advisory]` A name says what its thing is or does, in the words of the domain the code serves, one word for one thing throughout (intention-revealing names, ubiquitous language).

## Comments

- `[advisory]` A comment is written only for what the code cannot show: why something that looks wrong is right, a suppressed check's reason, a short docstring saying what a public interface is for, a licence or SPDX header, a generated file's marker, or a link to the specification the code implements (comment why, not what).
- `[advisory]` No comment restates what the code does or tells its history, which the commits hold (no redundant comments).
- `[block]` No code is left commented out, and no TODO is written without a link to its issue (no commented-out code, no untracked TODOs).
- `[advisory]` A docstring is allowed and never required, save where the language's floor enables rules on docstrings (docstrings optional).

## Explanations

- `[advisory]` A person who wants code explained has an agent explain it from the code as it stands (explanations on request).
- `[advisory]` Interface documentation is generated from types, signatures and docstrings, by the tool the language's page names (generated interface documentation).
- `[advisory]` No explanation that restates the code is stored, in comments or in a document each change must bring up to date, documentation of a behaviour and the architect's documents aside (no stored explanations).

## Tests

- `[advisory]` A test asserts a behaviour, never a document's wording, as [software-engineering:DEC-006-development-process] point 8 has it (no tests of wording).
- `[block]` A test runs on fixtures committed with it, never on live data (hermetic tests).
- `[advisory]` A test gives the same result on every run, alone or in any order: it fixes the clock, random seeds and anything else that varies, and changes no state another test reads (test isolation, deterministic tests).
- `[advisory]` A test calls the code through the interface its callers use, so the code behind it can be restructured without changing the test (test behaviour, not implementation).
- `[advisory]` The project's one test command runs every test (one test command).

## Building a piece of work

- `[advisory]` A piece's riskiest path is built first (riskiest path first).
- `[advisory]` A spike's code is thrown away, and the piece's code is written under its tests (throwaway spikes, test-first).
- `[advisory]` The code a piece touches is restructured within the piece, only under tests that pass: before the change where the code resists it, so the change becomes easy, and once the piece's tests pass (make the change easy, then make the easy change).
- `[advisory]` A fix's first test reproduces the reported fault (reproduce before fixing).
