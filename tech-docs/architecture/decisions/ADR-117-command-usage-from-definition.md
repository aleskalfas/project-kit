---
id: ADR-117
title: A backbone command's usage is held by its definition, and the reference shows a generated copy in a folder of its own
status: accepted
date: 2026-12-05
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** each backbone command's usage is held by its definition in the code. Usage means its usage line, its arguments, its options with their defaults and fixed choices, and each option's help. Once the generated copy lands, no page restates it by hand, save the headings, which keep their option signatures until the page is split.

One script of project-kit's own does three things:
- it writes a generated copy of that usage into one file in a folder of its own, `.pkit/cli/usage/`;
- it writes a lean index of every command into the command reference;
- it fails either one when it no longer matches the code.

The pages stay hand-written. They hold what the code cannot: what each command reads, writes and refuses, its exit codes, the rules it keeps, examples and concepts. Each command's section links its usage entry.

Four things are not decided here: the capabilities' commands, how the command reference splits into topic pages, the form of its headings, and where the Surface table's "Mutates?" and "Idempotent?" facts live once the table goes.

## Context

**The command reference** is the hand-written page `.pkit/cli/README.md`, of about 106,000 words. Every backbone command is defined with click in the code, and each definition already holds the command's usage. The command reference restates that usage by hand in three ways:
- headings that carry option signatures;
- option bullets, about 4,700 words;
- sentences that name options, about 6,600 words.

Since 1 July, about 85 of the 205 commits that changed the commands' definitions also restated a usage change on the page. So each of those reviews would have had to check the restatement. The reference's coverage test (#2029) holds the page and the code to the same command and option names, and to nothing else.

The design note `.pkit/scratchpad/active/2026-10-30-command-reference-generation.md` measured the page and the code, and weighed where a generated copy could sit. The critic and the architect reviewed it. It asked the maintainer one question: is a command's usage held by its definition alone, with the reference showing a generated copy? On 5 December 2026 the maintainer answered yes, with the note's option C, a folder of its own, recorded as project-kit's own architecture (#2024).

The note also lists the build's shape: the heading form, splitting `cli.py`, and the index's contract with living-docs. It says each comes back to the maintainer on its own. This record takes that reading. It decides where usage lives and how the copy is made and checked, and leaves the split's questions to the split's record.

Only project-kit's own source authors the backbone's commands, and no adopter acts on this rule. So it is an architecture record, not a core one (COR-014).

Four accepted records and settings bear on it:
- **COR-004** says the list of commands and their flags belongs to the specification, not to a record, and places that specification in `.pkit/cli/README.md`. COR-012 and PRJ-008's "Surface — the split" place a command's flags or spec there too.
- **ADR-069 point 5** says a generated file kept fresh by a test is no page, and sits in a folder of its own.
- **The rework rule set** has the contents generator write a page's contents list between markers, and names the generator as the check of that part of the rule (RS-REWORK-005).
- **The friction surface** (COR-050 point 8) in `.pkit/project/config.yaml` holds `.pkit/cli/**`: code a page should describe. `tests/test_self_host_documentation.py` holds every file under that tree either to the surface or to a reason in its `NOT_SURFACE` list, never both. The command reference anchors `.pkit/cli/**` too.

## Decision

**A backbone command's usage is held by its definition alone. One script writes a generated copy of it into one file in `.pkit/cli/usage/`, and a lean command index into the command reference, and fails either when stale or when the text it projects cites project-kit's own records or an issue. Every page stays hand-written and holds the behaviour the code cannot. Each command keeps a section that links its usage entry.**

### 1. The definition holds a command's usage

A backbone command's **usage** is:
- its usage line;
- its arguments;
- its options, with each option's default where the definition gives one and its fixed choices;
- each option's help.

Its definition in the code holds it, and once the usage file lands (point 2), no page restates it by hand.
- **When the rule binds.** From the usage file's change, no change adds a restatement; those already there stand until the Task that removes them lands. The usage file's change lands no earlier than the location refinement (Implications). Until it lands, a change that adds an option documents it where the coverage test asks.
- **What usage is not:** a command's own help text, the paragraphs under its name. That text may say what the command does, and a page may say the same in more depth.
- **What stays by hand:**
  - what the command reads, writes and refuses, and why;
  - what it prints, its exit codes, the rules it keeps and the records they rest on;
  - its examples, as console fences the doc-examples run checks;
  - the concepts across commands.

  A page names an option only where the option's behaviour goes past its help.
- **Headings keep their option signatures until the split,** a longer stretch of the same interim. A heading's form is the split's to decide, and a heading is also the address that pages and the index link. So until the split's record decides a heading form, a heading of the command reference may keep the option signature it carries.
- **What the build removes, and what waits:**
  - The build removes the option bullets and the sentences that only restate an option's help, a default or a choice, landing with the coverage test's change or after it, never before.
  - Headings wait on the split.
- **The backbone's commands only:** the click commands under `pkit`, never a capability's. A capability's commands are defined by its scripts' parsers, which a generator cannot reach today. How their usage is held is not decided here.

### 2. The generated copy sits in one file of its own

The usage of every backbone command is written into one file, `.pkit/cli/usage/commands.md`.
- **A usage entry** is one command's part of that file: its usage line, the first paragraph of its help, its arguments, and its options. Each option is an item that gives what it takes, its default where the code has one, and its help. Hidden commands and hidden options are left out.
- **Addresses.** The script writes each entry's address, and each option item's address, from the command's full path, such as `friction-check` and `friction-check--base`. So an option name that recurs across commands, such as `--json`, still has one address for each command.
- **No artefact and no page:**
  - The file opens with a line saying it is generated, by what and from what.
  - It has no front matter, so it is no artefact (COR-050 point 1) and no page (ADR-069 point 5, living-docs DEC-001 point 4).
  - **It is not friction surface, and no anchor reads it.** No page anchors a generated copy: it anchors the definition the copy comes from, or every help edit would ask the page for an answer twice. The change that lands the file makes three settings say so, in the same change, since the documentation test fails on a file under `.pkit/cli/` that is sorted nowhere:
    - `friction.exclude` gains `.pkit/cli/usage/`, beside the generated files it already leaves out, such as the capabilities' rules index. Exclusion is what enforces it: an excluded file is in no anchor's file set (COR-050 point 7), so the command reference's own `.pkit/cli/**` anchor never reads the copy, and neither measure counts it.
    - `friction.surface`'s `.pkit/cli/**` narrows to `.pkit/cli/*`: the files directly in the folder, today the command reference, the `pkit` launcher and `install-pkit.sh`, and not the usage folder, since a `*` crosses no `/`. The surface cannot subtract a folder, and the documentation test refuses a file that is both surface and left out.
    - The test's `NOT_SURFACE` list gains `.pkit/cli/usage/**`, "generated from the commands' definitions", and the surface's comment in the configuration gives the same reason, as both do for a capability's generated `rules.md`. The test reads the working tree's files, not `friction.exclude`, so the exclusion alone would leave the file sorted as surface.
- **One file, not one for each command:**
  - A reader of a command's usage follows one link to one entry, and needs no list of files to find it.
  - Moving or hiding a command changes the file's content, never its set of files. So the folder ships one stable path, which a project's sync replaces whole.
  - The cost is one file of about 12,000 words for whoever reads it whole, which no reader needs to do: the index links each entry.
  - The migration check would also flag each file a regrouping removes. An exemption could lift that, but the stable path makes it unneeded.

### 3. One script writes it and checks it

One script of project-kit's own, under `scripts/`, writes the usage file and the command index (point 5). It has a check mode, which `scripts/check.sh` runs, as it runs the contents generator. The check mode fails, naming the script to run:
- on any difference between what it would write and what is there;
- where the text it projects cites a project-kit ADR, a PRJ record or an issue, or links a path under `tech-docs/` (point 4).

The script and its check have these properties:
- **One walk of the command tree, and one heading parse.** The script, its check and the coverage test read the commands through one function. It reads each group's `commands`, never `list_commands`, as the coverage test does today, so installed capabilities never leak into the output. They read the command reference's headings through one parse of their signatures too, since the index links the headings (point 5). The script holds both, and the test imports them: one decision, one place (ADR-057 point 2).
- **Deterministic.** The script projects click's objects, never rendered `--help` text, so its output depends on no terminal width.
  - The usage line and each option's form are click's rendering.
  - So the check is judged under the click that `uv.lock` resolves, and a change that moves that version runs the script and commits what changed.
- **Not a `pkit` command.** No adopter authors the backbone's commands. So a command, a member of `pkit validate` or a module under `src/` would ship code that only project-kit's source uses (COR-014).
- **Documented where the checks are.** `CONTRIBUTING.md`'s section on running checks names the script beside the contents generator.

### 4. The help the copy shows cites no record of project-kit's own, and no issue

The help text the usage file shows cites no project-kit ADR, PRJ record or issue, and links nothing under `tech-docs/`. An adopter's agent reading the shipped file cannot follow such a citation, the same reason the rework rule set gives for the pages (RS-REWORK-003). The script's check mode fails on one.
- **Mended at the source.** The help is mended in the definition, never cleaned by the script. So, under the click version `uv.lock` pins (point 3), what the usage file shows is what `--help` shows for the same parts. An install that resolves another click may render a usage line differently.
- **The rest of `--help` is not checked.** A command's help beyond its first paragraph reaches no page and no check. Whether it sheds its citations, or shrinks to a summary, is not decided here.

### 5. The command reference carries a lean command index

The command reference holds an index of every backbone command that runs. The same script writes it, between two markers.
- **Its form:** one row for each command. The row holds the command in code, a link to the command's hand-written section and a link to its usage entry, and no help text. So no help edit changes the index, and no citation the help carries reaches it.
- **Each row has an address of its own.** The script writes an HTML id into each row, built from the command's full path as the usage entries' addresses are, such as `cmd-friction-check`. A page that links a backbone command has, in the row, an address that carries no option signature, so it holds when a heading's options change, and it is the command-only address the split will need. No check resolves a link's fragment to a row today, so the script that writes the ids alone keeps them stable.
- **It follows the headings.** A row's link to the command's section is the address of its heading. Until the split settles a heading form (point 1), a change to a heading's options changes that link, and so the index. The script reads the headings through the parse point 3 shares with the coverage test.
- **The Surface table stays.** The command reference's Surface table lists every command with two facts the code does not state, "Mutates?" and "Idempotent?". It stays beside the index until a record decides where those two facts live.

### 6. Every command keeps a hand-written section

Each backbone command that runs has a hand-written section, which links its usage entry. That includes the commands whose only home today is a row of the Surface table: each gets a section holding what the row says beyond the help.

The coverage test changes in three ways:
- It **now asks for a heading section** for each command, where a row of the Surface table was enough before.
- It **keeps** failing on an option a page names that the code does not have, since pages still name options where behaviour goes past the help.
- It **stops** asking for each option to be named, since the usage file names them all.

It also asks that each command's section link the command's own usage entry.

### 7. An area's reference may include a generated copy

This refines ADR-069 point 5. A generated file kept fresh by a check is no page, and sits in a folder of its own. Such a file may still be part of an area's reference, which the area's README links. The command line's usage file is the first.

## Rationale

- **The cost is review, not broken facts.** Names already agree, held by the coverage test. But about 40% of the changes to the commands' definitions restate usage by hand. A review that reads the restatement has to check it again, so it is reasonable to infer this cost recurs on each one. Once the definition holds the usage, a change to an option is written once.
- **C over a block under each heading.** A block of generated text under each command would read better for one command. But it would put text the code wrote into every page a person reviews, at about 160 places. C keeps the reviewed pages hand-written and anchored, and fits ADR-069 point 5 as written. The one generated part of a page is the index, which holds only commands and links.
- **A lean index.** An index that carried each command's help line would change on each help edit, and carry the help's citations into the command reference. Commands and links alone change only when a command, or until the split a heading, changes.
- **Failing on citations, mending at the source.** A citation of project-kit's own records or an issue is one an adopter's agent cannot follow, and the reason applies as much to `--help` as to a page. So the help is mended where it is written, and the script's check keeps the projected part from carrying a new one. Cleaning in the script would leave `--help` and the usage file saying different things.
- **A script, not a command.** The rule-set generator is a `pkit` command because a project may author a loaded set of its own (ADR-075 point 6). No project authors the backbone's commands, so the contents generator's shape fits instead.
- **The index's rows give a link a stable address.** An address in the usage file changes when a command is regrouped, while a row of the index keeps its command-only id. So a page that links a backbone command has a stable address in the row. The index sits in the CLI area's README, so a capability's page that links a row keeps RS-REWORK-004, which has a page another component ships link a backbone page only through its area's README. No rule says "never the usage file": the usage file is no page, so the rule-set reviewer could not judge such a rule page by page (ADR-069 point 4). The row's stable id makes it the address a page reaches for.
- **No rule for the index.** No rule asks for a command index, and the command reference is not in the rework rule set's scope. So there is no rule part to name the script as the check of. The script's check in `scripts/check.sh` keeps the index fresh without one.

### Alternatives considered

- **Keep restating usage by hand, held by a wider coverage test.** Rejected by the maintainer. It is the smallest change, but the hand restatement goes on, and a default stated in prose stays unchecked.
- **Split the page now, and generate once drift shows.** Rejected by the maintainer. It stakes the choice on a measurement not yet made: whether stated values drift.
- **Fully generated pages, the help holding all behaviour.** Rejected: about 58,000 words of behaviour would move into the code. Generated text anchors nothing, and no change to a record would ask the page for an answer.
- **A console fence of `--help` under each command.** Rejected: the whole help lands on each page, about 27,000 words, beside the page's own account of the same behaviour.
- **Nothing but `--help`.** Rejected: an agent would have to run the binary to see a command's options, and nothing could link one.
- **One usage file for each top-level command.** Rejected for the reasons in point 2: a reader needs no list of files, and the shipped path stays stable when a command moves.
- **A rule in the core.** Rejected: no adopter authors the backbone's commands, so the rule fails universal applicability (COR-014). A core rule would have to cover every command, the capabilities' included, which no generator reaches today.
- **Bring the location refinements into this record's change.** Rejected: they refine shipped core records, whose words the maintainer accepts word for word on their own, apart from an architecture record of project-kit's own.

## Implications

- **An edit to an accepted record this change makes, after this record is accepted:**
  - **ADR-069 point 5** gains, after its last bullet: "**A generated copy in an area's reference:** such a file may still be part of an area's reference, which the area's README links (refinement per [ADR-117](ADR-117-command-usage-from-definition.md))."
- **Where a command's flags live, owed before the usage file lands.**
  - **This departs from the design note,** which said the "yes" answer changes no core record.
  - **Three records place a command's flags in the command reference:**
    - COR-004: "their flags … live in `.pkit/cli/README.md`";
    - COR-012: "flag set … specified in … 'Authoring commands'";
    - PRJ-008, "Surface — the split": "spec'd once in `.pkit/cli/README.md`".
  - Once the options live in `.pkit/cli/usage/`, that place is wrong. So each is refined to place a command's flags in "the CLI area's reference, led by its README".
  - The refinements cite no ADR: a core record shipped to an adopter cannot follow a citation of project-kit's own records.
  - They are core and project records, shown to the maintainer word for word in a change of their own. This record does not make them, and the usage file (point 2), with point 1's rule against restating, lands no earlier than that change.
  - Their wording names the area's reference, not one file, so it holds after the split too.
  - COR-005, COR-021, the decisions README, PRJ-003 and PRJ-004 name the command reference in passing, or cover what no generator projects. They stay the split's to mend.
- **The build, as Tasks under the documentation rework (#1928), in this order:**
  1. **Two Tasks that depend on nothing, and may run side by side:**
     - mending the help texts that cite project-kit's own records or an issue, or link under `tech-docs/` (point 4), with the hand-written sections for the commands whose only home is a Surface row (point 6);
     - the location refinement of COR-004, COR-012 and PRJ-008 above.
  2. **The usage file, its script and its check** (points 2 to 4), once both land:
     - the three settings of point 2, in the same change as the file;
     - the coverage test's change, and each section's link to its usage entry (point 6);
     - the script's section in `CONTRIBUTING.md`.
  3. **Removing the option bullets and the restating sentences** (point 1), about 11,000 words judged by hand, in a Task of its own. It lands with the coverage test's change or after it, never before.
  4. **The command index** (point 5), after the usage file.
- **A decision of its own:** where a command's "Mutates?" and "Idempotent?" live once the Surface table goes. The note suggested declaring both in each command's definition. That is a choice later work builds on, so it starts with its own record (core rule 23). Until then, the command reference carries the index and the Surface table both.
- **Not decided here, and left to the page's split, under #1928:**
  - the topic pages;
  - a heading form that names the command alone, which ends point 1's interim rule for headings and lets the index change only when a command comes or goes;
  - splitting `cli.py` by command group;
  - whether living-docs' mention check reads the index or the topic pages, which makes the index's form an interface across backbone versions.

  The split's record decides these, and this record's index form is its starting point. Where the split brings the command reference into the rework rule set's scope, that change also has the set's header name the script as the writer of the index between its markers, as it names the contents generator, so no reviewer judges the index as hand-written text.
- **The capabilities' commands** keep their hand-written usage; how their usage is held is not decided here.
- **The design note is retired** as having produced this record, once it is accepted. The retiring change also mends the note's stale pointer to its old section "What the maintainer must decide".
- **Changesets.** The usage file is a new shipped file under a propagated area, so the change that first writes it declares a backbone changeset. A change to a help text alone is no surface change under PRJ-002, since `--help` already shows it. (The friction surface of point 2 is another thing: code a page should describe.)
