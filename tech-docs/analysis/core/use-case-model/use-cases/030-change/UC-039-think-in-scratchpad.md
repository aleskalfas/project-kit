---
id: UC-039
title: Think a question through in a scratchpad note, and retire it
status: active
actor: ACT-developer
other-actors:
  - ACT-ai-agent
  - ACT-operator
requirements:
  - REQ-002
  - REQ-005
  - REQ-012
after:
  - [UC-014, UC-049]
shortfalls:
  - at: 2
    issue: "#1765"
    record: ADR-034#1
  - at: 7
    issue: "#1765"
    record: ADR-034#1
  - at: "5b"
    issue: "#1765"
    record: ADR-034#1
  - at: "5g"
    issue: "#1765"
    record: ADR-034#1
  - at: "6a"
    issue: "#1765"
    record: ADR-034#1
pkit:
  friction:
    anchors:
      path:
        - src/project_kit/scratchpads.py
        - src/project_kit/scratchpad_commands.py
        - src/project_kit/scratchpad_moves.py
        - src/project_kit/scratchpad_progress.py
        - src/project_kit/cli.py
        - .pkit/scratchpad/README.md
        - .pkit/skills/core/scratchpad-author.md
      record:
        - COR-012
        - COR-043#1
        - COR-043#2
        - COR-043#3
        - COR-043#4
        - COR-043#5
        - COR-086#1
        - COR-086#2
        - COR-086#3
        - COR-086#4
        - COR-086#5
        - ADR-034#1
      artefact:
        - ACT-developer
        - ACT-ai-agent
        - ACT-operator
        - REQ-002
        - REQ-005
        - REQ-012
---

# UC-039 — Think a question through in a scratchpad note, and retire it

**Goal:** Think a question too big for a decision through in a scratchpad note, and retire the note once it has produced something.

**Other actors:**

- **AI agent** (`ACT-ai-agent`): starts the note through the `scratchpad-author` [skill](../../../glossary.md#term-skill--skill), which pairs with the [stamp](../../../glossary.md#term-stamp--stamp).
- **Operator** (`ACT-operator`): is asked before a command of this use case writes in another repository than the session's own. So no such write happens silently ([REQ-012](../../../requirements/functional/REQ-012-ask-before-another-repository.md)).

**Preconditions:** **From [UC-014](../010-develop/UC-014-develop-methodology.md) or [UC-049](../050-adopt/UC-049-install-system.md):** The [project](../../../glossary.md#term-project--project) runs the [system](../../../glossary.md#term-system--system): it is the [methodology](../../../glossary.md#term-methodology--methodology)'s [source repository](../../../glossary.md#term-source-repository--source-repository), or the system is installed in it.

**Assumptions:**

- A note sent upstream as a [report](../../../glossary.md#term-report--report) is not edited afterwards, and further thinking goes in a new note. Nothing stops an edit, and a listing only warns of one ([COR-043 point 4](../../../../../../.pkit/decisions/core/COR-043-scratchpad-reported-state.md#4-reported-notes-are-frozen-by-convention-and-guarded-by-detection)).

**Trigger:** A question is too large for a [decision record](../../../glossary.md#term-decision-record--decision-record) yet, and its design space needs mapping first ([COR-012](../../../../../../.pkit/decisions/core/COR-012-scratchpad-notes.md)).

**Main path:**

1. The developer runs `pkit new scratchpad <slug>`, or an AI agent runs it through the `scratchpad-author` [skill](../../../glossary.md#term-skill--skill).
2. At its entry, before it reads anything, the [system](../../../glossary.md#term-system--system) checks that the repository it would write in is the session's own. Where it is another, the system asks the operator, and with nobody to ask it refuses ([REQ-012](../../../requirements/functional/REQ-012-ask-before-another-repository.md)).

> [!WARNING]
> **Not built yet:** `pkit new scratchpad` runs no such check, and writes in whatever repository holds its working directory. [ADR-034 point 1](../../../../../architecture/decisions/ADR-034-foreign-repo-mutation-guard.md#1-the-pkit-self-guard-is-the-honest-reliable-lever) decides that every `pkit` command that writes runs it, and #1765 tracks it.

3. The system checks that the slug is kebab-case, and that no note in any state folder holds it. It stamps `.pkit/scratchpad/active/<YYYY-MM-DD>-<slug>.md`, dated today, and prints `Stamped: <path>`.
4. The note's front matter names its author, as git gives it, and the day it started. Its body opens with a title drawn from the slug, and holds six headings, each with a comment that says what belongs there. It has no status field, since the folder it lies in is its state ([COR-012](../../../../../../.pkit/decisions/core/COR-012-scratchpad-notes.md)).
5. The developer writes the note's title, explores the question in its body, and commits the note. No AI agent tries or builds an idea of the note before the developer has read the ideas and agreed ([COR-086 point 1](../../../../../../.pkit/decisions/core/COR-086-scratchpad-go.md#1-an-idea-of-an-open-note-is-tried-or-built-only-on-a-persons-go)).
6. Once the note's content lives in other [artefacts](../../../glossary.md#term-artefact--artefact), such as a [decision record](../../../glossary.md#term-decision-record--decision-record), the developer runs `pkit scratchpad done <slug> --produced <ref>`. Each `--produced` names one artefact the note fed.
7. At its entry, `pkit scratchpad done` checks the repository as step 2 does (REQ-012).

> [!WARNING]
> **Not built yet:** `pkit scratchpad done` runs no such check, and writes in whatever repository holds its working directory. ADR-034 point 1 decides that every `pkit` command that writes runs it, and #1765 tracks it.

8. The system moves the note to `done/`, and adds `retired`, with today's date, and `produced`, with each reference, to its front matter. A reference the note named already stays once. It prints `Moved: <from> -> <to>`.

**Variants:**

- **1a.** The developer passes `--dry-run`. The [system](../../../glossary.md#term-system--system) prints `Would stamp: <path>`, and writes nothing. `pkit scratchpad done` and `drop` take the flag too, and print `Would move: <from> -> <to>`.
- **3a.** The slug is not kebab-case, or a note in any state folder holds it. The system refuses and writes nothing, and the path rejoins at step 1.
- **3b.** `.pkit/scratchpad/active/` does not exist. The system refuses, naming `pkit init`, and writes nothing. The use case ends.
- **5a.** The note is sent upstream as a [report](../../../glossary.md#term-report--report). The report's command moves the note to `reported/` only on a successful post. It records the issue, the date and a hash of the file as sent (COR-043 points [2](../../../../../../.pkit/decisions/core/COR-043-scratchpad-reported-state.md#2-the-reported-directory-is-lazy) and [3](../../../../../../.pkit/decisions/core/COR-043-scratchpad-reported-state.md#3-entering-the-state-is-produced-by-an-actual-send-never-by-intent)).
- **5b.** The developer posted the report outside the tooling, such as in a browser. The developer runs `pkit scratchpad reported <slug> <ref>`, which checks the repository as step 2 does. The system moves the note to `reported/` with the same record ([COR-043 point 3](../../../../../../.pkit/decisions/core/COR-043-scratchpad-reported-state.md#3-entering-the-state-is-produced-by-an-actual-send-never-by-intent)).

> [!WARNING]
> **Not built yet:** `pkit scratchpad reported` runs no such check. [ADR-034 point 1](../../../../../architecture/decisions/ADR-034-foreign-repo-mutation-guard.md#1-the-pkit-self-guard-is-the-honest-reliable-lever) decides that every `pkit` command that writes runs it, and #1765 tracks it.

- **5c.** The developer runs `pkit scratchpad list`. The system lists the notes by state, and writes nothing ([REQ-005](../../../requirements/quality/REQ-005-reading-writes-nothing.md)). For each open note, it shows the length, the next question and for how many days it has stood ([COR-086 point 3](../../../../../../.pkit/decisions/core/COR-086-scratchpad-go.md#3-a-note-says-at-its-top-what-is-settled-and-what-comes-next)). For each reported note, it reads each issue's state live, and shows a state it cannot read as unknown ([COR-043 point 5](../../../../../../.pkit/decisions/core/COR-043-scratchpad-reported-state.md#5-read-back-is-live-and-pull-only)).
- **5d.** On the path of 5c, a reported note's file differs from the hash recorded when it was sent. The listing marks it `[modified since reported]`, and stops nothing ([COR-043 point 4](../../../../../../.pkit/decisions/core/COR-043-scratchpad-reported-state.md#4-reported-notes-are-frozen-by-convention-and-guarded-by-detection)).
- **5e.** On the path of 5c, every issue of a reported note is closed. The listing names the `pkit scratchpad done` command that retires the note, and never retires it itself ([COR-043 point 5](../../../../../../.pkit/decisions/core/COR-043-scratchpad-reported-state.md#5-read-back-is-live-and-pull-only)).
- **5f.** On the path of 5b, the note lies in `reported/` already, and the run names an issue not yet recorded. The system adds that issue, and records the file's hash again. So the listing no longer marks an edit made before that run (`scratchpads.py`).
- **5g.** The developer or an AI agent writes into the open note where its thinking stands, with one of three commands. Each checks the repository as step 2 does, and refuses a note outside `active/`:
  - `pkit scratchpad go` adds the developer's own words that agree to an idea, dated, with the ideas they cover. The entry says an AI agent wrote it, unless the command runs at a terminal and in no session of the [harness](../../../glossary.md#term-harness--harness) ([COR-086 point 2](../../../../../../.pkit/decisions/core/COR-086-scratchpad-go.md#2-a-go-is-a-persons-own-words-about-a-text-they-have-read-and-covers-what-it-names)).
  - `pkit scratchpad next` sets the one question that comes next, with whom it is for and the day it was first asked, or removes it.
  - `pkit scratchpad produced` names each document or issue that now holds what the note found ([COR-086 point 4](../../../../../../.pkit/decisions/core/COR-086-scratchpad-go.md#4-whoever-carries-an-answer-out-of-a-note-writes-into-it-where-it-went)).

> [!WARNING]
> **Not built yet:** none of the three commands runs such a check. [ADR-034 point 1](../../../../../architecture/decisions/ADR-034-foreign-repo-mutation-guard.md#1-the-pkit-self-guard-is-the-honest-reliable-lever) decides that every `pkit` command that writes runs it, and #1765 tracks it.

- **5h.** On the path of 5c, an active note names what it produced and asks nothing more. The listing names the `pkit scratchpad done` command that retires the note, and never retires it itself ([COR-086 point 4](../../../../../../.pkit/decisions/core/COR-086-scratchpad-go.md#4-whoever-carries-an-answer-out-of-a-note-writes-into-it-where-it-went)).
- **5i.** The note would grow too long to read in one sitting. The developer puts what makes it long in a folder beside it that carries its name. The folder moves with the note in step 8 and in variants 5a, 5b and 6a ([COR-086 point 5](../../../../../../.pkit/decisions/core/COR-086-scratchpad-go.md#5-the-first-page-is-short-and-what-is-long-lies-in-a-folder-beside-it)).
- **6a.** The line of thought did not pan out. The developer says why at the end of the note's body, and runs `pkit scratchpad drop <slug>`, which checks the repository as step 2 does. The system moves the note to `dropped/`, adding `retired` and no `produced`.

> [!WARNING]
> **Not built yet:** `pkit scratchpad drop` runs no such check. [ADR-034 point 1](../../../../../architecture/decisions/ADR-034-foreign-repo-mutation-guard.md#1-the-pkit-self-guard-is-the-honest-reliable-lever) decides that every `pkit` command that writes runs it, and #1765 tracks it.

- **6b.** The note lies in `reported/`, as 5a or 5b left it. The system retires it from there the same way, and removes `reported/` once it is empty (COR-043 points [1](../../../../../../.pkit/decisions/core/COR-043-scratchpad-reported-state.md#1-reported-is-an-optional-side-state-of-active-not-a-fourth-lifecycle-stage) and [2](../../../../../../.pkit/decisions/core/COR-043-scratchpad-reported-state.md#2-the-reported-directory-is-lazy)).
- **8a.** No active or reported note matches the slug, or a note of that name lies in the target folder already. The system refuses and writes nothing, and the path rejoins at step 6.
- **8b.** A folder that carries the note's name lies beside the note and in the target folder. The system refuses, naming both, and writes nothing. The developer brings the two into one, and the path rejoins at step 6.
- **8c.** The system cannot write the note in the target folder. It moves the note's folder back, says so, and the note stays where it was. The path rejoins at step 6.
- **8d.** A crash stopped an earlier run after it moved the folder and before it wrote the note. The developer runs the same command again, and the system finds the folder moved and finishes the move.

**Postconditions:** The note lies in `done/`, naming the [artefacts](../../../glossary.md#term-artefact--artefact) it produced, or in `dropped/`, saying why the line of thought stopped. It stays in the [project](../../../glossary.md#term-project--project) as the record of how the question was explored.

**Minimal guarantees:**

- [Sync](../../../glossary.md#term-sync--sync) never writes a [scratchpad note](../../../glossary.md#term-scratchpad-note--scratchpad-note), which is the [project](../../../glossary.md#term-project--project)'s own (`.pkit/scratchpad/README.md` and [REQ-002](../../../requirements/functional/REQ-002-project-owned-writers.md)).
- No tool retires a note on its own: a listing only names the command that retires it ([COR-043 point 5](../../../../../../.pkit/decisions/core/COR-043-scratchpad-reported-state.md#5-read-back-is-live-and-pull-only)).
- A refused [stamp](../../../glossary.md#term-stamp--stamp) or move leaves every note, and the folder beside it, as it was (`scratchpads.py` and `scratchpad_moves.py`).
- `pkit scratchpad list` writes nothing, and never shows an issue it could not read as closed (COR-043 point 5 and [REQ-005](../../../requirements/quality/REQ-005-reading-writes-nothing.md)).
