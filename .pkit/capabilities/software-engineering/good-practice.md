# Good practice

**The bar.** Code is written for the next reader, a person or an agent, who must change it without asking its author: each part does one job, under a name that says what it does, in the place that job belongs.

What this page holds, and what each line's mark means, is [software-engineering:DEC-007-page-of-good-practice]'s.

## Structure

- `[advisory]` A function or a module does one job, so a name that needs an "and" marks one to split.
- `[block]` A helper is kept in one module that every module needing it imports, and is never copied into another.
- `[block]` A module reaches another by its name, never by loading the other's file from its path.
- `[advisory]` A file is split by its jobs as it grows, not only once it reaches the floor's limit.

## Names

- `[advisory]` A name says what its thing is or does.

## Comments

- `[advisory]` A comment is written only for what the code cannot show: why something that looks wrong is right, a suppressed check's reason, a short docstring saying what a public interface is for, a licence or SPDX header, a generated file's marker, or a link to the specification the code implements.
- `[advisory]` No comment restates what the code does or tells its history, which the commits hold.
- `[block]` No code is left commented out, and no TODO is written without a link to its issue.
- `[advisory]` A docstring is allowed and never required, save where the language's floor enables rules on docstrings.

## Explanations

- `[advisory]` `[trial: project-kit#3633]` A person who wants code explained has an agent explain it from the code as it stands.
- `[advisory]` `[trial: project-kit#3633]` Interface documentation is generated from types, signatures and docstrings, by the tool the language's page names.
- `[advisory]` `[trial: project-kit#3633]` No explanation that restates the code is stored, in comments or in a document each change must bring up to date, documentation of a behaviour and the architect's documents aside.

## Tests

- `[advisory]` A test asserts a behaviour, never a document's wording ([software-engineering:DEC-006-development-process] point 8).
- `[block]` A test runs on fixtures committed with it, never on live data.
- `[block]` `[trial: project-kit#3633]` The project's one test command runs every test.

## Building a piece of work

- `[advisory]` `[trial: project-kit#3708]` A piece's riskiest path is built first.
- `[advisory]` `[trial: project-kit#3708]` A spike's code is thrown away, and the piece's code is written under its tests.
- `[advisory]` `[trial: project-kit#3708]` Once a piece's tests pass, the code it touched is restructured within the piece.
- `[advisory]` `[trial: project-kit#3708]` A fix's first test reproduces the reported fault.
