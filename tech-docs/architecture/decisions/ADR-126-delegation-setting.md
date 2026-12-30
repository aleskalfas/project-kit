---
id: ADR-126
title: One block holds the delegation setting, and one backbone reading answers for a change
status: accepted
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** a person says in one block of the project's configuration, `delegation`, how much agents decide without asking, and how often a merge still stops for them. The backbone reads that block as the default branch holds it, and where it cannot read it, everything counts as *ask*. For a change, one command says whether it may merge without a person, and what in it still waits for one or loosens a guard. Nothing is decided in a person's place in a clone before a run there has shown the setting's words.

This first build gives ask, answer and land, with few and off. Nothing merges on land until the merging component's own record applies it. Until later records build them, full merges nothing without the person, and accept is refused.

**An example.** A person commits this:

```yaml
delegation:
  level: land                    # ask | answer | land; absent: ask
  stops: few                     # full | few | off; absent: few
  areas:
    payments:
      paths: ["src/payments/**"]
      level: ask
  tests: ["tests/**"]
  packages:
    - file: pyproject.toml
      keys: [project.dependencies, project.optional-dependencies, dependency-groups, build-system, tool.uv]
    - file: uv.lock
  declaration:
    delegate: project-manager
    merge-publishes: [VERSION, .github/workflows/release.yml]   # or false
    reviewers:
      merge: [pm-reviewer, code-reviewer]
```

- **A guide is reworded.** It merges once its checks pass and its reviewers approve it and find that it loosens nothing.
- **An agent gains the tool `WebFetch`.** At few the change waits. At off it merges, marked for the report.
- **A line of `uv.lock` changes,** the `VERSION` file whose change makes a release, or a file under `src/payments/`. The change waits at few and at off.

## Context

[COR-072](../../../.pkit/decisions/core/COR-072-delegation-levels.md) decides the levels and [COR-082](../../../.pkit/decisions/core/COR-082-stops-at-the-merge.md) the stops. They leave the setting's shape, and its one reading, to an architecture record.

**Terms.** *Land*, *the merging component*, *raise*, *lowering*, *stops* and *loosens* are those records'. The *tip* is the default branch's commit the backbone resolves. *Landing state* and *stand-in root* are [ADR-081](ADR-081-landing-check.md)'s: what git's merge of a change into the tip gives, and a temporary folder that holds a state's files. A *sign* is a fact a program reads in a change, without judging it.

## Decision

**The setting is one block, `delegation`, read at the default branch's tip, and as ask on any fault. One backbone module gives, for a change, what the setting hands on, each sign it finds, and each it cannot read, which keeps the merge with a person.**

### 1. One block holds the setting

The block `delegation` of the backbone configuration, owned by COR-072, holds:

- **`level`:** `ask`, `answer` or `land`. Absent, ask.
- **`stops`:** `full`, `few` or `off`. Absent, few. Full hands no merge on yet (COR-082 point 6).
- **`areas`:** a name for each area, with its `paths`, written as path anchors are, and its `level`, both required.
- **`tests`:** the patterns that match the project's test files. An empty list says it has none.
- **`packages`:** the files that name the packages the project takes from outside, lock files among them, each a path or a pattern in `file`. `keys` narrows an entry to the parts that name packages, each written as names joined by dots, with `*` for any name or list item. Without `keys`, the whole file counts. Two entries for one file add up. An empty list says the project has none.
- **`declaration`:** the person's roles, `delegate` and `reviewers.merge`, a list of agents, and their statement on publishing, `merge-publishes`. That is `false` where no merge releases or publishes, `true` where any may, or a list, not empty, of the files, as paths or patterns, that a merge must alter to do so (COR-082 point 2). `true`, or none, hands no merge on. It also holds `unguarded`: `true` lets a landing run merge with both the sandbox and the hook off, and absent it means `false` (refinement per ADR-130).

Any other key or value is a fault (point 2), `accept` and a review by a person as a merge reviewer among them for now.

### 2. It is read at the default branch's tip, and a fault reads ask

- **The tip.** With a remote, it comes from the strict mode of the default branch's resolution ([COR-054](../../../.pkit/decisions/core/COR-054-default-branch.md) point 5). Without one, it is the local branch, where the configuration there declares that branch or declares none and it is the default name. Then only answer is handed on, never a merge, since no host holds a tip to confirm. Where no tip resolves, everything reads ask.
- **A fault** makes the whole setting read ask, and the reading names it:
  - the configuration does not parse, or repeats a key;
  - the block holds a key or a value point 1 does not take;
  - a top-level key no record owns is near enough `delegation`: with case, `-`, `_` and spaces set aside, it lies within three edits of it, or holds `deleg`.
- **A lowering in a working tree** counts at once (COR-072 point 9):
  - **Only a block changed there counts:** one that differs from the block at the commit where the checkout's HEAD left the default branch. So a branch cut before a raise lowers nothing.
  - **Two checkouts are read:** the one the run was started in, which a component that judges elsewhere names, and the clone's main checkout. A clone around a bare repository has none, so there only the first is read.
  - **What it lowers:** each path takes the lower level, and the stops the step nearer full. What cannot be read there reads ask for that run.
- **A lowering by the person's word** (COR-072 point 9, COR-082 point 5) is `--lower`, with a level or a step, which counts only where it is lower than the setting.
- **The setting alone names the delegate.** Where `friction.delegate` still holds another name, no agent is the delegate.

### 3. What each level hands on

- **A path's level** is the lowest among the areas that match it, or the project's where none does.
- **Roles** are the tip's. A name fills a role where the agent picker finds that agent in a stand-in root of the tip ([ADR-087](ADR-087-agent-definition-picker.md)). A merge reviewer that is the delegate counts as none.
- **An answer** is handed on where its artefact's file takes answer or higher, and a delegate is named. This reading does not check its reviewer, which the project chose.
- **A small finding** is advice where its file takes answer or higher and point 5's reading finds that the file neither binds nor instructs agents. For a change, the command of point 4 says so for each altered file (refinement per [project-management:DEC-110-small-findings-and-checked-answers]).
- **A merge** is handed on only where all of these hold. The reading gives each that fails:
  - the project has a remote, and the change's base is the default branch;
  - the component names the commit the host now holds as that branch's tip, and it is the tip the answer names. It asks the host just before the merge, and again after any wait;
  - every file the change alters takes land, both paths of a move included, save the answer files it adds for its own answers;
  - a merge reviewer is declared, and `merge-publishes` is `false` or a list;
  - the stops are few or off;
  - `tests` and `packages` are both stated;
  - every sign of point 5 was read, and none found waits at this step.

### 4. One command answers for a change

- **One interface.** `pkit delegation levels` answers for named paths, or for a change by its base and head, with the tip the host holds, the checkout the run started in and `--lower`. A component reads its document ([ADR-097](ADR-097-machine-output-contract.md)) and computes none of it.
- **The caller chooses the code that judges,** since no reading can vouch for its own. For each run the merging component makes a clean checkout of the tip, and runs there the backbone the tip records or, in the methodology's own source, that checkout's own. The backbone makes that checkout (refinement per ADR-130).
- **For a change it gives:**
  - the tip, the head and the landing state;
  - whether the merge is handed on, or each reason it is not;
  - the stops, and each altered file with its level, its area, whether `tests` matches it, and where git finds it moved to;
  - *what holds*: each sign found that waits at this step, and each that could not be read;
  - *what is marked*: at off, each sign of loosening found.
- **In plain words.** Each sign comes with one sentence that a stop can show (COR-082 point 7).
- **What it leaves** to the merging component: the reviewers' verdicts and their two answers, its own signs (COR-082 point 3), the answers nobody asked for and a revalidation answered apart (COR-072 point 5), holding a refused diff, the merge and its record.
- **No answer,** as where the merge conflicts, has its own exit code and hands nothing on.

### 5. The signs the backbone reads

Each sign compares the tip with the landing state, from git. The places to look are read at both states, and what either names is looked at. A sign is unread where a file it opens does not parse, or a reading it calls gives no answer.

| Sign | What it reads |
|---|---|
| **Waits at every step** | |
| The setting was raised | The `delegation` block (point 6). A fault at the landing state is unread |
| The default branch changed | Its name in the backbone configuration |
| A merge that releases | Any difference in a file `merge-publishes` names |
| A consent, or another key a person sees | Each configuration key marked so, and each overlay category that holds an agent the project chose ([COR-079](../../../.pkit/decisions/core/COR-079-agent-grant-from-point.md) point 2) |
| A place to look lost | A key's mark, or a part of an adapter's description, removed or altered, so no change blinds a sign for the next |
| A version's target moved | The registry of components, each version and pin recorded for the backbone and a component, and the project's own version pin |
| A decision | Each record or rule the landing check finds proposed or made accepted, each edit to an accepted record the numbering check lists, each changed rule-set file, and each raised budget. A synced copy is left to its version's target |
| A package may have come in | The parts `packages` names, by any difference, and each submodule added or moved. Unread while `packages` is absent |
| **Loosens** | |
| An agent gained a tool | Each agent definition in every place that ships one, through the reader of tool access ([ADR-086](ADR-086-tool-access-reader.md)). A new definition gains every tool it has, and so does one a changed choice between capabilities makes the agent |
| An agent may write more | What each definition owns, once the overlay fills its categories |
| A permission was added | The permission model's grants, profiles, privileges, run rules and settings, the project's and each component's |
| The harness allows more | The files each installed adapter describes. Unread where one ships no description |

- **The files that bind or instruct agents** are one named reading of this module, beside the places to look, and point 3 only calls it (refinement per [project-management:DEC-110-small-findings-and-checked-answers]). They are:
  - the decision records, the rule sets and each loaded rules file;
  - each agent's definition, wherever one ships, the agents overlay, and the conventions corpus it names;
  - each skill;
  - each file an adapter's description names, and each instruction file its harness loads, in any folder, with what it includes ([ADR-076](ADR-076-capability-rules-index.md) point 4) and what a link there leads to;
  - the backbone's configuration.

  Each comes from the reading that knows it, at the tip and at the landing state, and a file either names is one. Where one of those readings gives no answer, every file counts as one.
- **The marks** are in the configuration's schema, on each key whose every change a person sees. Such are a consent, the cleanup's size limit, the delegate's name while the friction key holds it, and the refusal of proposals ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 4). A record that adds such a key marks it.
- **Parts of a file** are read by its format alone, JSON, TOML, YAML or a Markdown file's front matter. The backbone cannot tell a package added from one removed, so any difference counts, at the cost of a needless question.
- **Permissions, by what narrows.** In the permission files and the adapter's, every difference counts, a new skill's own entry among them, save a deny or an ask added, an allow without a scope removed, and a description's text. An allow with a scope also denies outside it, so removing one counts.
- **The adapter's description** is `harness-permissions.json` in the adapter's folder, whose schema is the backbone's. It names each committed file its harness takes permissions from, the deployed agents' among them, and which parts allow, ask, deny or otherwise count, or says that there is none.
- **Not seen by any sign:** a check, a reviewer or a rule loosened in code, words or an ordinary setting, a change to a plain rules file, vendored code, a package named where the project did not say, such as in a script's own header, and a consent in a component's own file. The reviewers' two answers cover these.

### 6. A raise is held, and a lowering passes

A change raises the setting where any of these holds from the tip to the landing state, whatever files exist:

- a `level` is higher, the project's or an area's, or the stops move towards off;
- an area is added above the level the project had, or removed below a level the project or another area now has;
- an area changes its `paths`, save where it only gains entries at a level no higher than the project's, or only loses entries at a level no lower than the project's and every other area's;
- any part of the declaration changes;
- `tests` or `packages` changes, save by entries added to a list the tip holds, since a narrower list blinds a sign.

Removing the whole block is a raise only where it held a role (COR-072 point 3). Any other change is no sign.

- **Validation of a change.** `pkit delegation check-diff`, in the check gate, names a raise and fails one that lacks what its level needs: for answer, a delegate; for land, a merge reviewer, `merge-publishes` as `false` or a list, `tests` and `packages`. It prints the words of point 7 for the raised setting, for whoever brings the change to show the person who authorises it.
- **Validation of the tree** fails every fault of point 2, an area that matches no file, a role that names no agent, and `friction.delegate` while it stands. For `accept` it says "not built yet, use land". It warns of a reviewer that is the delegate, a delegate whose definition does not declare that it reads COR-072, and an entry of `tests` or `packages`, a file or one of its `keys`, that finds nothing. It fails an entry of `merge-publishes` that matches no file.
- **Who writes it.** A person's change. `pkit config set` refuses the block, and says so.

### 7. Each clone shows the words once

- **The words** say what COR-072 point 11 and COR-082 point 5 ask, the files `merge-publishes` names among it. They say whether `unguarded` is `true` (refinement per ADR-130). Where answers are handed on, they say that these rest on the reviewer the project chose, and that one a reviewer checked stops no merge (refinement per [project-management:DEC-110-small-findings-and-checked-answers]). Where a path takes answer or higher, they say that small findings there are advice, that nobody reads one again, and where what is never small is listed (refinement per [project-management:DEC-110-small-findings-and-checked-answers]). At off, they say that undoing a change does not undo what ran meanwhile.
- **One command.** `pkit delegation words` shows the words, leaves the mark, and says that it did. Each agent and merging component runs it before it decides in a person's place. A run that meets no mark of the current version shows the words and stops, and a later run decides.
- **The mark** is `pkit-delegation.json` in the common git folder of the clone the run was started in, which every checkout of that clone shares. It holds the version of the words shown.
- **The version** is the values the words state, defaults written out, with a number raised by hand when the wording changes what it says. It is never the rendered text, nor a list the words do not state, such as `packages`, so neither a mended phrase nor a new package file stops anybody.
- **No mark, no decision.** Where a sandbox blocks the write, the command says so, and the person runs the same command. In continuous integration, where `CI` is set, it leaves no mark, and the run decides nothing.
- **A forged mark** skips a notice and raises nothing, since only what the default branch holds is handed on.

### 8. The upgrade moves the delegate's name

A backbone migration moves `friction.delegate` into the block, and acts only where that key holds a name:

- **No `delegation` block:** it writes the block with `level: answer` and the delegate, and removes the old key.
- **A block that names no delegate:** it moves the name in.
- **The same name in both:** it removes the old key.
- **Two names:** it changes nothing, and says that nobody decides until a person removes one.

It keeps every other byte, or writes nothing and says what to move by hand, and reports what COR-072 point 10 lists. No install writes the block.

## Rationale

**Why a raise is read by value.** An area that matches few files today may match many tomorrow, and nobody would be asked.

**Why the project and the adapter name the parts to read.** The backbone knows no language and no harness, and a whole `pyproject.toml` would stop changes to tools' settings too.

**What gets past it:** a merge sent past the merging component; a component that names a tip it did not ask the host for, or runs other code than point 4 says; and what point 5 says no sign sees.

**Why the mark lies in the clone's git folder.** COR-072 point 11 asks for it there (COR-084).

**Not taken:** asking each language's capability which packages moved, since the backbone would run a capability's code, which [COR-081](../../../.pkit/decisions/core/COR-081-libraries-handed-to-an-agent.md) rejects.

## Implications

- **An edit to COR-072 point 9,** made once this one is accepted, with no pointer, since a core record cites no project's: "Before then, a setting in a working tree, committed or not, counts where it lowers a level, for the runs that read that working tree, and nowhere where it raises one." reads: *"Before then, a setting changed in a working tree, committed or not, counts where it lowers a level, for the runs that read that working tree, and nowhere where it raises one. A setting the working tree holds as it stood where its branch left the default branch is no such change."*
- **Edits to architecture records,** made once this one is accepted, each ending *"(refinement per ADR-126)"*:
  - **[ADR-057](ADR-057-backbone-engines-and-command-limits.md) point 2,** at the end of "What the default branch is, and what a comparison compares with": *"Without a remote, this module gives the delegation reading the local branch, only where the configuration at that branch's tip declares it, or declares none and it is the default name."*
  - **ADR-057 point 2,** at the end of "A configuration key at a commit": *"The `delegation` block is read by its own home, never as a single key."*
  - **ADR-057 point 2,** a new home: *"**The delegation setting, and the signs in a change** — one module. It reads the `delegation` block at a state, and gives each path's level, what the setting hands on, whether a change raises it, each sign ADR-126 point 5 names, and the words with their version and mark. What another home computes, it takes from there. No other module reads the block."*
  - **[ADR-087](ADR-087-agent-definition-picker.md) point 2,** after "For the deploy and the command, that is the project's working tree.": *"For the delegation reading, it is a stand-in root that holds the registry, the components' manifests and the agents' definitions as the state it reads holds them."*
- **The build ships together:** the schema with its marks, the module, its commands, the Claude Code adapter's description and the migration. With them, each agent, skill and document that sends a delegate to `friction.delegate` takes the answer from `pkit delegation levels`, and runs `pkit delegation words` first. The delegate's definition says that it reads COR-072. project-kit runs no migration on itself, so the same change moves its own delegate's name by hand.
- **Rests on COR-084,** which moves the mark into each clone.
- **Left to later work:** a review by a person as a merge reviewer; merges on the setting, which wait for project-management's record; the floor, for full ([project-kit#3389](https://github.com/aleskalfas/project-kit/issues/3389)); accept; the chooser of libraries ([project-kit#4124](https://github.com/aleskalfas/project-kit/issues/4124)), until which every sign of a package waits; a command that writes the declaration, and the field by which a component offers its delegate; where the report of decisions lives, with project-management's record; and merges through a queue or into another branch.
