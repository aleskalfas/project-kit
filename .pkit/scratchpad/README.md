---
variant: specialized
reader: act-ai-agent
kind: reference
pkit:
  friction:
    anchors:
      path:
        - src/project_kit/scratchpads.py
        - src/project_kit/scratchpad_commands.py
        - src/project_kit/scratchpad_moves.py
        - src/project_kit/scratchpad_progress.py
      record:
        - COR-004
        - COR-005
        - COR-006
        - COR-007
        - COR-012
        - COR-043
        - COR-086
      artefact:
        - .pkit/cli/README.md#new-scratchpad-slug
        - .pkit/cli/README.md#scratchpad-commands
        - .pkit/cli/README.md#scratchpad-go-slug
        - .pkit/cli/README.md#scratchpad-next-slug
        - .pkit/cli/README.md#scratchpad-produced-slug-ref
        - .pkit/cli/README.md#scratchpad-done-slug---produced-ref
        - .pkit/cli/README.md#scratchpad-drop-slug
        - .pkit/cli/README.md#scratchpad-reported-slug-ref
        - .pkit/cli/README.md#scratchpad-list
        - .pkit/cli/README.md#validate
        - .pkit/cli/README.md#report-bug--report-feedback--report-change-request
        - .pkit/cli/README.md#report-submit-id
        - .pkit/lifecycle/upgrade-flow.md#seed-paths
---

# Scratchpad notes

<a id="authoring-workflow"></a><a id="why-scratchpad-and-not-draft-or-notes"></a>

A scratchpad note is a working draft that explores a question too large for a decision record yet ([COR-012](../decisions/core/COR-012-scratchpad-notes.md)). It binds nothing, and it retires once other documents hold what it found, or once its line of thought fails. While it is open, nothing of it is tried or built before a person's go ([COR-086](../decisions/core/COR-086-scratchpad-go.md)). Why notes exist, and how people start, send upstream and retire one, is in [the scratchpad guide](https://github.com/aleskalfas/project-kit/blob/latest/docs/scratchpad/README.md).

## Contents

<!-- pkit:contents -->
- [Layout](#layout)
- [States](#states)
- [File name](#file-name)
- [Body](#body)
- [Front matter](#front-matter)
- [Commands](#commands)
<!-- /pkit:contents -->

## Layout

The area holds this README and a folder for each state of a note:

```
.pkit/scratchpad/
├── README.md         # this page, which sync updates
├── active/           # open notes
├── reported/         # open notes sent upstream as a report, while one lies here
├── done/             # notes whose content other documents hold
├── dropped/          # notes whose line of thought failed
└── .report-drafts/   # reports staged for `pkit report submit`, never a note
```

Each note is the file `<state>/<YYYY-MM-DD>-<slug>.md` ("File name" below). It may have a folder beside it, `<state>/<YYYY-MM-DD>-<slug>/`.

- <a id="adopter-relevance"></a>**The notes are the project's.** Sync updates this README, and never reads or writes a note (COR-012).
- **Only `.md` files are notes,** and `pkit scratchpad list` lists no other file.
- **A note's folder** bears the note's file name without `.md`, and is part of the note (COR-086 point 5). It holds what would make the note long, such as evidence, trials, pictures and plans. The note says what each shows. Create the folder by hand where the note needs one.
- **Anything else in a state folder** stays where it is when a note moves.
- **`active/`, `done/` and `dropped/`** are seed paths. The first install and each transition of the backbone create each one that is missing, with an empty `.gitkeep` ([the lifecycle reference, "Seed paths"](../lifecycle/upgrade-flow.md#seed-paths)).
- **`reported/` is lazy.** It is created when the first note enters it, and removed when a retirement empties it (COR-043 point 2).
- **`.report-drafts/`** holds each report that `pkit report feedback --yes`, or the `bug` or `change-request` verb, stages until `pkit report submit` posts it. The folder keeps itself out of git ([the CLI reference, "report submit"](../cli/README.md#report-submit-id)).

<a id="lifecycle"></a>

## States

The folder a note lies in is its state, and no field of its front matter holds one (COR-012). `reported` refines `active`, and is no fourth stage (COR-043 point 1).

| State (folder) | Meaning |
|---|---|
| **`active/`** | The question is open, and the note is being filled or referenced. |
| **`reported/`** | The note is still open, and was sent upstream as a report. Only a send enters this state: a successful post, or `pkit scratchpad reported` for a send made outside the tooling (COR-043 point 3). |
| **`done/`** | Other documents, such as records, guides, skills or agents, hold the note's content. The note is kept. |
| **`dropped/`** | The line of thought failed. The note is kept, ending with why it stopped. |

- **A move between states** is a move of the file, with the note's folder where it has one. A command makes it ("Commands" below). It writes the file in its new folder, deletes the old one and stages nothing in git ([the CLI reference, "Scratchpad commands"](../cli/README.md#scratchpad-commands)). Once both paths are staged, git shows the move as a rename where the note changed little.
- **A move that fails** puts back what it moved, and says so. A run cut off half-way may leave the note's folder moved and the note not. Run the same command again, and it finishes the move.
- **A note lies in one state folder.** `pkit validate` reports a slug whose notes lie in more than one as an error, and names each file. It reports a folder that lies in another state than its note too, and leaves a folder with no note alone ([the CLI reference, "validate"](../cli/README.md#validate)).
- **A reported note is frozen by convention.** Do not edit it, since the issue holds the text as sent. Put further thinking in a new note that links the reported note (COR-043 point 4). A go, a next question and a place it produced go into the new note too (COR-086 point 2).
- **A reported note's folder** moves with the note. It is neither sent nor covered by the recorded hash, so an edit in it is not detected (COR-086 point 5).
- **An edit to a reported note is detected, never prevented.** `pkit scratchpad list` marks a reported note `[modified since reported]` when it differs from the hash recorded at the send. Composing a report warns of such a note too ([the CLI reference, "report"](../cli/README.md#report-bug--report-feedback--report-change-request)).
- **Its issues' states are read live.** `pkit scratchpad list` reads each through `gh` at each run, and stores none. A state it cannot read shows as `state unknown` (COR-043 point 5).
- **Retiring a note is a person's decision.** The listing shows an active note as ready to retire once it names what it produced and asks nothing more (COR-086 point 4). Once every issue of a reported note is closed, the listing prints the command for that note too. It never runs the command (COR-043 point 5).

<a id="filename"></a>

## File name

A note's file is `<YYYY-MM-DD>-<slug>.md` (COR-012):

- **`<YYYY-MM-DD>`** is the day the note was stamped. It never changes when the note moves.
- **`<slug>`** names the question in two to four words of kebab-case: lower-case letters and digits, joined by single hyphens.
- **A slug finds each note whose file name after the date is that whole slug.** So `layer` finds `2026-06-03-layer.md`, and never `2026-06-03-cache-layer.md`. Where a command takes a slug, a note's whole file name finds that note alone ([the CLI reference, `scratchpad done`](../cli/README.md#scratchpad-done-slug---produced-ref)).
- **`pkit new scratchpad` refuses a slug** that a note in a state folder holds already ([the CLI reference, `new scratchpad`](../cli/README.md#new-scratchpad-slug)).

Examples: `2026-05-12-agent-architecture.md`, `2026-06-03-cache-layer.md`.

## Body

The body opens with a level-1 heading, the note's title. The title is in the body, never a field of the front matter (COR-012):

```markdown
# Agent architecture — meta-agents vs role-shaped specialists

…body content…
```

- **The stamp's title** is the slug, with its hyphens turned into spaces and its first letter capital, such as `# Cache layer`. Edit it to the question.
- **The headings.** The stamp writes six, in this order, each empty but for a comment that says what belongs there:
  - *What is settled*
  - *What we want, and why now*
  - *What we know*
  - *The possibilities*
  - *What we believe, and what would show it wrong*
  - *What may be tried or built*
- **They are the usual order of thinking, and no check.** No command refuses a note that lacks one, as a note stamped before them does.
- **What is settled** holds each answer with its date, so the first page says where the note stands (COR-086 point 3).
- **The possibilities** names every idea side by side. A person reads it before they give a go (COR-086 point 2).
- **What may be tried or built** holds each go, as "A person's go" below shows.
- **Its length.** A note is written to be read in one sitting. The listing shows its length in words, and nothing refuses a long one (COR-086 point 5).
- **A dropped note** ends with a paragraph or a section that says why its line of thought stopped, written before the drop.

### A person's go

Nothing of an open note is tried or built before a person has read its ideas and says go (COR-086 points 1 and 2). `pkit scratchpad go` keeps their words, last under *What may be tried or built*:

```markdown
**2026-12-31, entered by an agent.** Covers: the digest key

> yes, try that one
```

- **What it covers:** the ideas `--covers` names, and nothing else in the note.
- **Who entered it:** `the person at a terminal`, or `an agent`. It is the person's only where the command runs at a terminal and in no session of the [harness](../adapters/README.md). No option claims otherwise, and no command proves who spoke.
- **An entry stays.** The command only adds entries. A person who changes their mind says so in a new one.
- **A note without the heading** gets it at its end, with the first go.

<a id="frontmatter"></a>

## Front matter

The front matter holds who writes in a note and when it moved. An open note's may also hold what comes next and what it produced so far. Its fields depend on the note's state (COR-012, COR-086).

### `active/`

The stamp writes two fields:

```yaml
---
authors:
  - Name <email>
started: 2026-05-12
---
```

- **`authors`:** each person who writes in the note, as `Name <email>`. Add each later writer. The stamp writes one author from git's configuration:
  - `Name <email>`, from `user.name` and `user.email`
  - the name alone, where git has no e-mail
  - `<unknown>`, where git has no name
- **`started`:** the day the note was stamped, the date its file name holds.

As the note goes on, two commands add these fields:

```yaml
next:
  question: Is a way missing from the possibilities?
  for: person
  since: 2026-05-13
produced:
  - PRJ-012
```

- **`next`:** the one question that comes next, which `pkit scratchpad next` sets. It describes the thinking, and is no state of the note (COR-086 point 3).
  - `for` is `person` or `agent`.
  - `since` is the day the question was first asked. The same question set again keeps it.
- **`produced`:** each place that now holds an answer of the note, which `pkit scratchpad produced` adds. Whoever carries an answer out of the note names the place in the same turn (COR-086 point 4).

<a id="reported-side-state-of-active-cor-043"></a>

### `reported/`

Recording a send adds these fields to the note's own (COR-043 point 3):

```yaml
---
authors:
  - Name <email>
started: 2026-05-12
reported: 2026-08-10
reported_to:
  - owner/repo#631
reported_hash: sha256:<hex>
---
```

- **`reported`:** the day the note was first sent.
- **`reported_to`:** each issue the note became, as `owner/repo#N`. A GitHub issue's web address given in its place is written in that form. One note may become several issues.
- **`reported_hash`:** `sha256:` and the SHA-256 of the note as sent, without the fields that recording a send writes ([the CLI reference, `scratchpad reported`](../cli/README.md#scratchpad-reported-slug-ref)). The listing compares it with the note as it is now.
- **`project` and `workstream`:** the report's context, where the report named it. Only a report's post writes them.
- **Who writes these fields:** the successful post of a report composed with `--scratchpad <slug>`, or `pkit scratchpad reported <slug> <ref>...`. A report staged or filed in a browser writes nothing until one of the two runs.
- **A field the note holds already:** recording a send never leaves a key twice in the front matter. A first send is refused where the note holds one of these fields, and `project` and `workstream` count only where the send writes them. Any send is refused where the front matter holds a key twice already. The refusal names the key, and comes before the report posts, stages or prints a link, or before `pkit scratchpad reported` writes ([the CLI reference, "report"](../cli/README.md#report-bug--report-feedback--report-change-request)).
- **A later send** of a reported note adds each new issue to `reported_to`, and records the hash again. It changes only the `reported_to` and `reported_hash` its first send wrote, and leaves every other line as it was. So the listing no longer marks an edit made before that send. Where every issue given is recorded already, nothing changes.

### `done/`

Retiring a note as done adds `retired`, and `produced` where any value is given. It removes `next`:

```yaml
---
authors:
  - Name <email>
started: 2026-05-12
retired: 2026-05-15
produced:
  - PRJ-012
  - docs/cache.md
---
```

- **`retired`:** the day the note was retired.
- **`produced`:** each document the note's content went into: a record's id, a file's path or a web address. A reported note names its issues among them (COR-043 point 1).
- **What `pkit scratchpad done` writes:** each `--produced` value the note does not name yet, after those it names. Given none, it leaves `produced` as it is, or absent. Add a later value by hand.
- **A reported note retired** keeps its reported fields.

### `dropped/`

Dropping a note adds `retired`, and removes `next`:

```yaml
---
authors:
  - Name <email>
started: 2026-05-12
retired: 2026-05-15
---
```

- **`retired`:** the day the note was dropped.
- **`produced`** stands only where the note named a place while it was open.

<a id="cli-commands"></a>

## Commands

Each command has its full entry in the CLI reference, which each name below links. Each command under `pkit scratchpad` but `list` takes `--dry-run`, as `pkit new scratchpad` does, which prints what the command would do and writes nothing.

| Command | What it does |
|---|---|
| [`pkit new scratchpad <slug>`](../cli/README.md#new-scratchpad-slug) | Stamps `active/<today>-<slug>.md` with `authors`, `started`, a title drawn from the slug and the headings. Run it through the `scratchpad-author` skill, which it is paired with (COR-005). |
| [`pkit scratchpad go <slug> --covers "<ideas>" --said "<words>"`](../cli/README.md#scratchpad-go-slug) | Adds a person's go to an active note, dated, with what it covers and who entered it. |
| [`pkit scratchpad next <slug> "<question>" --for person\|agent`](../cli/README.md#scratchpad-next-slug) | Sets the one question that comes next in an active note. `--none`, in place of the question, removes it. |
| [`pkit scratchpad produced <slug> <ref>...`](../cli/README.md#scratchpad-produced-slug-ref) | Names in an active note each place that now holds an answer. |
| [`pkit scratchpad done <slug> [--produced <ref>...]`](../cli/README.md#scratchpad-done-slug---produced-ref) | Moves the note and its folder from `active/` or `reported/` to `done/`. Adds `retired` and any `produced`, and removes `next`. |
| [`pkit scratchpad drop <slug>`](../cli/README.md#scratchpad-drop-slug) | Moves the note and its folder from `active/` or `reported/` to `dropped/`. Adds `retired`, and removes `next`. |
| [`pkit scratchpad reported <slug> <ref>...`](../cli/README.md#scratchpad-reported-slug-ref) | Records a send made outside the tooling. Moves the note and its folder from `active/` to `reported/` and adds the reported fields, or adds new issues to a reported note. |
| [`pkit scratchpad list`](../cli/README.md#scratchpad-list) | Lists the notes by folder. Shows each open note's length, how many files its folder holds, and its next question, for whom and for how many days. Names the retiring command for an active note that is ready. Shows each reported note with its issues' live states. Marks an edited reported note, and names the retiring command once all of a reported note's issues are closed. Writes nothing. |
| [`pkit report feedback … --scratchpad <slug>`](../cli/README.md#report-bug--report-feedback--report-change-request), and the `bug` and `change-request` verbs alike | Attaches the whole note, front matter included, to a public issue. On a successful post only, moves the note and its folder to `reported/`, or records the new issue on a note already there. |

- **No skill pairs the commands under `pkit scratchpad`,** since each is mechanical (COR-006).
- **A report run by an agent** goes through the `report-author` skill. Run with `--yes`, the verb only stages the report. A person posts it at a terminal with `pkit report submit <id>`, and only that post records the send on the note.
- **`<slug>`** of each command under `pkit scratchpad`, and of `--scratchpad`, is a slug or a note's whole file name ("File name" above). Give the whole file name where two notes of one folder hold the slug.
- **The refusals** write nothing:
  - `new scratchpad`:
    - a slug that is not kebab-case
    - a slug that a note in a state folder holds already ("File name" above)
    - a project with no `active/`
  - `go`, `next` and `produced`:
    - a slug that finds no note, or that finds two in one folder
    - a note outside `active/`, the refusal naming the way: a new note that links a reported one, or a move back for a retired one
    - an empty question, word, idea or ref
    - `next` without a question and `--for`, unless `--none` stands alone
    - `next` and `produced`: a note whose front matter is missing, holds a key twice or does not read as a mapping
  - `done` and `drop`:
    - no `active/`
    - a slug that finds no note in `active/` or `reported/`, or that finds two in one folder
    - a note with no front matter, or with front matter that is no mapping
    - a note whose front matter holds a key twice, the refusal naming the key, or does not read as YAML
    - a file of the same name in the target folder already
    - a note's folder on both sides of the move
  - `reported`:
    - a ref that is neither `owner/repo#N` nor a GitHub issue's web address
    - a note that lies in neither `active/` nor `reported/`
    - a slug that finds two notes in one folder
    - a note with no front matter
    - a note whose front matter holds a key twice
    - a note in `active/` that holds a field the send writes ("Front matter" above)
    - a note in `reported/`, when the send adds an issue, whose fields of the first send no longer lie in the order it wrote them
    - a file of the same name in `reported/` already
    - a note's folder on both sides of the move
- **Not built yet:** a command that reopens a note (COR-007). Move its file, and its folder where it has one, from `done/` or `dropped/` back to `active/` by hand, with `git mv`. Then remove each front-matter field `active/` does not hold, and a dropped note's closing paragraph on why it stopped.
