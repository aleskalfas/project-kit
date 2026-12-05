---
id: ADR-115
title: A backbone command's usage is held by its definition, and the reference shows a generated copy in a folder of its own
status: proposed
date: 2026-12-05
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** each backbone command's usage is held by its definition in the code: its arguments, options, defaults and fixed choices. No page restates it by hand. One script of project-kit's own writes a generated copy of that usage into a folder of its own, `.pkit/cli/usage/`. It also writes a lean index of every command into the command line's README, and a check fails either one when it no longer matches the code. The pages stay hand-written. They hold what the code cannot: what each command reads, writes and refuses, its exit codes, the rules it keeps, examples and concepts. Each command's section links the command's usage entry. The capabilities' commands, splitting the README into topic pages and the records that name where a command's detail lives are not decided here.

## Context

The command reference, `.pkit/cli/README.md`, is one hand-written page of about 106,000 words. Every backbone command is defined with click in the code, and each definition already holds the command's usage and a help text for each option. The page restates that usage by hand. Since 1 July, about 85 of the 205 commits that changed the commands' definitions also restated a usage change on the page. Each review re-checked the restatement. The reference's coverage test (#2029) holds the page and the code to the same command and option names, but not to anything else.

The design note `.pkit/scratchpad/active/2026-10-30-command-reference-generation.md` measured the page and the code, and weighed where a generated copy could sit. The critic and the architect reviewed it. It asked the maintainer one question: is a command's usage held by its definition alone, with the reference showing a generated copy? On 5 December 2026 the maintainer answered yes, with the note's option C, a folder of its own, recorded as project-kit's own architecture (#2024).

Only project-kit's own source authors the backbone's commands, and no adopter acts on this rule. So it is an architecture record, not a core one (COR-014).

Three accepted records bear on it:
- **COR-004** says the list of commands and their flags is the specification's, not a record's, and places that specification in `.pkit/cli/README.md`. COR-005, COR-012, COR-021 and PRJ-008 place parts of it there too.
- **ADR-069 point 5** says a generated file kept fresh by a test is no page, and sits in a folder of its own.
- **The rework rule set** has the contents generator write a page's contents list between markers, and names the generator as the check of that part of the rule (RS-REWORK-005).

## Decision

**A backbone command's usage is held by its definition alone. One script writes a generated copy of it into one file in `.pkit/cli/usage/`, and a lean command index into the command line's README, and fails either when stale. Every page stays hand-written and holds the behaviour the code cannot. Each command keeps a section that links its usage entry.**

### 1. The definition holds a command's usage

A backbone command's **usage** is its usage line, its arguments, its options, each option's default where the definition gives one, its fixed choices, and its help text. Its definition in the code holds it, and no page restates it by hand.
- **What stays by hand:** what the command reads, writes and refuses, and why. What it prints, its exit codes, the rules it keeps and the records they rest on. Its examples, as console fences the doc-examples run checks. The concepts across commands. A page names an option only where the option's behaviour goes past its help text.
- **The backbone's commands only:** the click commands under `pkit`, never a capability's. A capability's commands are defined by its scripts' parsers, which a generator cannot reach today. Their usage is projected once a record decides how.

### 2. The generated copy sits in one file of its own

The usage of every backbone command is written into one file, `.pkit/cli/usage/commands.md`.
- **What each entry holds:** the command's usage line, the first paragraph of its help, its arguments, and its options. Each option is an item with an address of its own, giving what it takes, its default where the code has one, and its help. Hidden commands and hidden options are left out.
- **No page:** the file opens with a line saying it is generated, by what and from what. It has no front matter, so it is no artefact and no page (ADR-069 point 5, living-docs DEC-001 point 4).
- **One file, not one for each command.** A file for each top-level command would fail the migration check whenever a command is hidden or regrouped, since a removal in a shipped tree owes a migration (core rule 7). One file is also one place to search.

### 3. One script writes it and checks it

One script of project-kit's own, under `scripts/`, writes the usage file and the command index (point 5). It has a check mode that fails on any difference and names the script to run, and `scripts/check.sh` runs it, as it runs the contents generator.
- **One walk of the command tree.** The script, its check and the coverage test read the commands through one function, which reads each group's `commands`, never `list_commands`, as the coverage test does today. The script holds that function, and the test imports it.
- **Deterministic.** The script projects click's objects, never rendered `--help` text, so its output depends on no terminal width and no Python release's layout.
- **Not a `pkit` command.** No adopter authors the backbone's commands, so a command, a member of `pkit validate` or a module under `src/` would ship code only project-kit's source uses (COR-014).

### 4. The help the copy shows carries no record of project-kit's own

The usage file ships, so the help it shows carries no citation of project-kit's own records, the ADRs and PRJ records. A shipped text cites only the core's and the capabilities' records. The help is mended at its source, the definition, and never cleaned by the script, so the terminal's `--help` and the usage file say the same.
- **The help keeps its length.** The usage file takes only the first paragraph of a command's help and each option's help, so the rest of the help reaches no page. Whether the help shrinks to a summary is not decided here.

### 5. The README carries a lean command index

The command line's README holds an index of every backbone command that runs. The same script writes it, between two markers.
- **Its form:** one row for each command. The row holds the command in code, a link to the command's hand-written section and a link to its usage entry, and no help text. So no help edit changes the README, and no citation the help carries reaches it.
- **Every command gets an address in the README,** which a capability's page may link (RS-REWORK-004).
- **The rule set names the script as the check of the index,** as RS-REWORK-005 names the contents generator, so a reviewer leaves that part to the script.
- **It replaces the Surface table** once the table's "Mutates?" and "Idempotent?" columns have a home. No code states those facts today. Until they have a home, the table stays.

### 6. Every command keeps a hand-written section

Each backbone command that runs has a hand-written section, which links its usage entry. That includes the commands whose only home today is a row of the Surface table, holding what the row says beyond the help. The coverage test keeps asking for a section for each command, and stops asking for each option to be named, since the usage file names them all.

### 7. An area's reference may include a generated copy

This refines ADR-069 point 5. A generated file kept fresh by a test is no page, and sits in a folder of its own. Such a file may still be part of an area's reference, which its README links. The command line's usage file is the first.

## Rationale

- **The cost is review, not broken facts.** Names already agree, held by the coverage test. But about 40% of the changes to the commands' definitions restate usage by hand, and each review re-checks it. Once the definition holds the usage, a change to an option is written once.
- **C over a block under each heading.** A block of generated text under each command would read better for one command. But it would put text the code wrote into every page a person reviews, at about 160 places. C keeps the reviewed pages hand-written and anchored, and fits ADR-069 point 5 as written. The one generated part of a page is the index, which holds only commands and links.
- **A lean index.** An index that carried each command's help line would change on each help edit, and carry the help's citations into the README. Commands and links alone change only when a command comes or goes.
- **Mending the help at its source.** Cleaning citations in the script would leave `--help` and the usage file saying different things. A help text that cites a project-kit record already ships, in the binary.
- **A script, not a command.** The rule-set generator is a `pkit` command because a project may author a loaded set of its own (ADR-075 point 6). No project authors the backbone's commands, so the contents generator's shape fits instead.

### Alternatives considered

- **Keep restating usage by hand, held by a wider coverage test.** Rejected by the maintainer. It is the smallest change, but the hand restatement goes on, and a default stated in prose stays unchecked.
- **Split the page now, and generate once drift shows.** Rejected by the maintainer. It stakes the choice on a measurement not yet made: whether stated values drift.
- **Fully generated pages, the help holding all behaviour.** Rejected: about 58,000 words of behaviour would move into the code, generated text anchors nothing, and no change to a record would ask the page for an answer.
- **A console fence of `--help` under each command.** Rejected: the whole help lands on each page, about 27,000 words, beside the page's own account of the same behaviour.
- **Nothing but `--help`.** Rejected: an agent would have to run the binary to see a command's options, and nothing could link one.
- **One usage file for each top-level command.** Rejected: each hidden or regrouped command would owe a migration (point 2).
- **A rule in the core.** Rejected: no adopter authors the backbone's commands, so the rule fails universal applicability (COR-014). A core rule would have to cover every command, the capabilities' included, which no generator reaches today.

## Implications

- **An edit to an accepted record this change makes, after this record is accepted:**
  - **ADR-069 point 5** gains, after its last bullet: "**A generated copy in an area's reference:** such a file may still be part of an area's reference, which the area's README links (refinement per [ADR-115](ADR-115-command-usage-from-definition.md))."
- **Where a command's detail lives, owed before the usage file lands.** COR-004, COR-005, COR-012, COR-021 and PRJ-008 place a command's detail in `.pkit/cli/README.md` or one of its sections. Once the options live in `.pkit/cli/usage/`, that place is wrong. Each record is refined to place it in "the CLI area's reference, led by its README", which is also the refinement splitting the page owes. The decisions README, PRJ-003 and PRJ-004 name the file in passing, and are mended the same way. These are core and project records, shown to the maintainer word for word in their own change. This record does not make them, and points 2 to 6 land no earlier than that change.
- **The build, as Tasks under the documentation rework (#1928):**
  - **The location refinement** above.
  - **The usage file, its script, its check and the coverage test** (points 1 to 4 and 6). This includes mending the help texts that cite project-kit's own records, and the hand-written sections for the commands whose only home is a Surface row.
  - **The command index** (point 5), with the rework rule set's edit that names the script as the index's check, and a home for the Surface table's two columns.
- **Not decided here, and left to the page's split, under #1928:**
  - the topic pages;
  - a heading form that names the command alone;
  - splitting `cli.py` by command group;
  - whether living-docs' mention check reads the index or the topic pages, which makes the index's form an interface across backbone versions.
  The split's record decides these, and this record's index form is its starting point.
- **The capabilities' commands** keep their hand-written usage until a record decides how their usage is projected.
- **The design note is retired** as having produced this record, once it is accepted. The retiring change also mends the note's stale pointer to its old section "What the maintainer must decide".
- **Changesets.** The usage file is a new shipped file under a propagated area, so the change that first writes it declares a backbone changeset. A change to a help text alone adds no surface, since `--help` already shows it.
