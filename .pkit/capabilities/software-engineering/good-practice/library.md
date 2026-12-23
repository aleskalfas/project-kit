# Good practice for a library

**The bar.** A library does what the code that imports it asks, through an interface that code can use without reading the library's own, and leaves the rest of the program to it: it hands every outcome back to its caller, holds nothing its caller cannot release, changes nothing in the program it is imported into, and changes its interface only in ways its callers can plan for.

This page holds only what a library adds to software-engineering's general page: what the code that imports a library relies on in it. It binds on the files the project declares a library's, whatever language they are written in. What it holds, and what each line's mark means, is [software-engineering:DEC-007-page-of-good-practice]'s, [software-engineering:DEC-008-senior-engineer-method]'s and [software-engineering:DEC-013-pages-by-kind-of-software]'s. Each line ends with its name in brackets, which no other line of this page uses.

## The public interface

- `[advisory]` A library declares which of its names its callers may use, by the means its language gives, such as a list of exports or a mark on internal names; those names, with their parameters, their types, the errors they raise and the behaviour their documentation states, are its public interface, and its internal names and the wording of its messages are not (declared public interface).
- `[advisory]` The public interface takes and returns the language's own types and the library's, never a type of a library it depends on, so that dependency can change without its callers changing, save where the library exists to extend that dependency, such as a plugin for it (no dependency types in the interface).

## Outcomes and errors

- `[advisory]` A library reports each failure by an error of a type it declares, all of them sharing one type of the library's own where the language has such types, so a caller can handle each failure apart or all of them at once, and an error from a dependency reaches the caller inside one of the library's, the original kept as its cause (library error types).
- `[advisory]` A library never ends the process, never writes to standard output or standard error, and never asks a person anything: it hands each outcome to its caller, which decides how the process ends and what a person sees (outcomes to the caller).

## The program it is imported into

- `[advisory]` Importing a library does nothing but define what it offers: it reads no file, opens no connection and starts no thread until its caller calls it (no work on import).
- `[advisory]` A library changes no setting of the whole process, such as the working directory, the locale, a signal handler, a shared random seed, a filter on warnings or how logging is handled, and it logs only through the language's standard means, under a name of its own, so the program decides what is shown (process settings are the program's).
- `[advisory]` A library takes what varies, such as an address, a limit, a credential or a clock, from its caller, as arguments or in an object its caller makes, and reads an environment variable or a file of settings only as a default its documentation names, which an argument overrides (configuration from the caller).
- `[advisory]` A resource a library holds across calls, such as a connection, a pool or a thread, belongs to an object its caller makes and can close, and the library starts no thread or process its caller cannot stop and wait for (caller-owned resources).

## Dependencies

- `[advisory]` A library declares each dependency by the widest range of versions it is tested with, never one pinned version, which the program that installs it chooses, and pins exact versions only for its own development and tests (version ranges, not pins).
- `[advisory]` Each dependency a library declares is one every program that uses it must install, so the library adds one only where its job is central to the library, and makes one that serves a single feature optional, installed only by a caller that uses that feature (minimal dependencies).

## Compatibility

- `[advisory]` Each release lists what changed in the public interface, each breaking change first, with what a caller does to move over (keep a changelog).
- `[advisory]` A library states which versions of its language, and of the platforms it runs on, it supports, and drops one only in a release it marks as breaking (supported versions).

## Security

Every line here is marked `[block]`, so a builder sees which lines a reviewer blocks on. The mark changes no threshold: the security-reviewer's definition decides which breaks block, no block here rests on a judgement, and the `code-reviewer` leaves this section to that reviewer.

- `[block]` An option that weakens a protection, such as one that turns certificate checks off, lets a parser fetch external entities or lifts a limit on size, is off unless the caller turns it on, is named for what it gives up, and holds for that call or object alone, never for the whole process (secure by default).
- `[block]` A function that reads input its caller may have taken from outside, such as a parser, a decoder or a reader of archives, bounds what that input can make it use, its size, how deeply it nests and what it expands to, each by a limit the caller can change, and matches it only with patterns whose time grows in step with its length (bounded input).
- `[block]` An object that holds a secret its caller gave it, such as a client holding a token, never shows the secret in its printed or logged form, nor in an error it raises (secrets kept out of printed forms).
