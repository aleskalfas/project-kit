---
reader: user
kind: guide
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/software-engineering/agents/software-engineer.md
        - .pkit/capabilities/software-engineering/agents/code-reviewer.md
        - .pkit/capabilities/software-engineering/agents/security-reviewer.md
        - .pkit/capabilities/software-engineering/agents/docs-reviewer.md
        - .pkit/capabilities/software-engineering/review-contributions.yaml
        - .pkit/capabilities/software-engineering/package.yaml
        - .pkit/capabilities/software-engineering/scripts/_lib/look_run.py
        - .pkit/capabilities/software-engineering/scripts/_lib/look_page.py
        - .pkit/capabilities/software-engineering/scripts/_lib/look_press.py
      record:
        - "software-engineering:DEC-001"
        - "software-engineering:DEC-002"
        - "software-engineering:DEC-003"
        - "software-engineering:DEC-004"
        - "software-engineering:DEC-005"
        - "software-engineering:DEC-006"
        - "software-engineering:DEC-007"
        - "software-engineering:DEC-008"
        - "software-engineering:DEC-009"
        - "software-engineering:DEC-015"
        - "software-engineering:DEC-018"
        - "software-engineering:DEC-019"
        - "software-engineering:DEC-020"
        - "software-engineering:DEC-021"
        - "software-engineering:DEC-022"
        - "software-engineering-python:DEC-001"
        - "software-engineering-javascript:DEC-001"
        - "project-management:DEC-027"
        - "project-management:DEC-028"
        - "project-management:DEC-032"
        - "project-management:DEC-050"
        - "project-management:DEC-055"
        - "project-management:DEC-060"
        - "project-management:DEC-065"
        - "project-management:DEC-091"
        - "project-management:DEC-106"
        - "project-management:DEC-107"
        - "project-management:DEC-108"
        - COR-024
        - COR-050
        - COR-064
        - COR-070
        - COR-072
        - ADR-052
      artefact:
        - ACT-developer
        - ACT-merge-authoriser
        - UC-001
        - UC-080
        - UC-081
        - UC-112
        - REQ-060
        - RS-SWE-001
        - RS-SWE-002
        - .pkit/agents/README.md#deploy-mechanics
        - .pkit/capabilities/software-engineering/README.md#installing-it
        - .pkit/capabilities/software-engineering/README.md#the-producer-software-engineer
        - .pkit/capabilities/software-engineering/README.md#the-development-process
        - .pkit/capabilities/software-engineering/README.md#the-design-brief
        - .pkit/capabilities/software-engineering/README.md#pkit-software-engineering-check-briefs
        - .pkit/capabilities/software-engineering/README.md#the-conventions-corpus
        - .pkit/capabilities/software-engineering/README.md#the-point-of-pages
        - .pkit/capabilities/software-engineering/README.md#the-kinds-a-project-declares
        - .pkit/capabilities/software-engineering/README.md#the-answer-the-agents-take
        - .pkit/capabilities/software-engineering/README.md#the-answers-it-writes
        - .pkit/capabilities/software-engineering/README.md#a-foundation-fills-the-corpus
        - .pkit/capabilities/software-engineering/README.md#the-code-review-panel
        - .pkit/capabilities/software-engineering/README.md#when-each-reviewer-is-required
        - .pkit/capabilities/software-engineering/README.md#how-a-finding-is-tagged
        - .pkit/capabilities/software-engineering/README.md#the-reviewer-of-a-changes-answers
        - .pkit/capabilities/software-engineering/README.md#the-floor-of-checks
        - .pkit/capabilities/software-engineering/README.md#pkit-software-engineering-check
        - .pkit/capabilities/software-engineering-python/README.md#what-a-project-needs
        - .pkit/capabilities/software-engineering-javascript/README.md#
        - .pkit/capabilities/software-engineering-javascript/README.md#what-it-checks
        - .pkit/cli/README.md#validate
        - .pkit/capabilities/project-management/README.md#choosing-what-each-reading-looks-for--reviewagentsfocuses-per-project-managementdec-108-project-sets-the-focuses
        - .pkit/capabilities/project-management/README.md#opting-out-of-a-contributed-reviewer-per-project-managementdec-032-conditional-reviewer-requirements
        - .pkit/capabilities/project-management/README.md#the-answers-a-change-wrote-in-its-pull-request-project-managementdec-055-pr-lists-answers
        - .pkit/capabilities/project-management/README.md#landing-a-pull-request-in-one-command--land-work-1203
        - .pkit/agents/README.md#adopter-overlay
        - .pkit/agents/README.md#diagnosing--repairing-the-overlay
        - .pkit/agents/README.md#pkit-agents
        - .pkit/cli/README.md#sync
        - .pkit/cli/README.md#friction-revalidate-artefact---outcome-updatedunchanged---because-text---keep-anchor---settled-anchor---yes----dry-run
        - .pkit/cli/README.md#friction-defer-artefact---anchor-anchor---reason-text---yes----dry-run
        - .pkit/cli/README.md#friction-revisit-artefact---target-anchor---outcome-unchangeddeferred---reason-text---yes----dry-run
        - .pkit/capabilities/project-management/README.md#opening-and-editing-a-pr--open-pr--edit-pr
---

# software-engineering

software-engineering has an agent write your project's code to your project's own conventions, one piece of work at a time, each landed working and tested. A panel of reviewer agents then judges each pull request's code, its security and its documentation before it merges. This guide says why the capability exists and how it works, and then gives its tasks. What an agent needs to use it, such as what each reviewer blocks on, is in [the capability's reference](../../../.pkit/capabilities/software-engineering/README.md#the-code-review-panel).

## Contents

<!-- pkit:contents -->
- [Why it exists](#why-it-exists)
- [How it works](#how-it-works)
- [Turning it on](#turning-it-on)
- [Decide a new work's design from a brief](#decide-a-new-works-design-from-a-brief)
- [Build a change under your conventions](#build-a-change-under-your-conventions)
- [Build a piece of work](#build-a-piece-of-work)
- [Decide the answers your change was not asked for](#decide-the-answers-your-change-was-not-asked-for)
- [Have the change reviewed, and land it](#have-the-change-reviewed-and-land-it)
<!-- /pkit:contents -->

## Why it exists

Code that agents write goes wrong in these ways when nothing holds it to your project's standards:

- **Each session writes code its own way.** An agent names things, lays out files and handles errors by its own habits, unless you explain your conventions again. Two sessions then solve one problem two ways. Even the conventions a first slice settles stay in its code, and each later slice settles them again.
- **Nothing reviews the code before it merges.** A merge gate that checks a pull request's labels and conventions lets one through that puts a token on a subprocess's command line. Every user of the machine can then read the token, such as through `ps`.
- **An agent answers what nobody asked.** It marks a document as still accurate, though the change never touched what the document rests on, and no person decided that answer.
- **Only the writer of an answer checks it.** A change says that a document it affects still holds, or leaves the document out of date until a follow-up. You then authorise the merge on the word of the agent that wrote the reason.

### What software-engineering does instead

software-engineering answers each of these problems with a claim, in the same order, and the commands after the list prove each one:

- **Each of its four agents is deployed to read your conventions from where you keep them, and deploys before you have any.**
- **In agent review mode, the default, it declares its three reviewers required on each pull request that changes code, whatever the issue it closes says.** project-management's merge gate reads the declaration ([the reference, "When each reviewer is required"](../../../.pkit/capabilities/software-engineering/README.md#when-each-reviewer-is-required)).
- **The software-engineer's definition leaves to you each answer your change was not asked for, and the change's own check flags each one.**
- **The `docs-reviewer`'s definition makes each answer the change wrote that does not hold a `[block]` finding, whatever your conventions say.**

Below, a fresh project installs project-management, which the capability needs, and then software-engineering. It names where its conventions live, and redeploys the agents:

```console
$ pkit capabilities install project-management >/dev/null 2>&1
$ pkit capabilities install software-engineering >/dev/null 2>&1
$ pkit agents | grep -e capability:software-engineering -e Optional
  code-reviewer                   capability:software-engineering  deployable  model inherit  effort inherit  project-conventions
  docs-reviewer                   capability:software-engineering  deployable  model inherit  effort inherit  project-conventions
  security-reviewer               capability:software-engineering  deployable  model inherit  effort inherit  project-conventions
  software-engineer               capability:software-engineering  deployable  model inherit  effort inherit  project-conventions
Optional: 1 categor(ies) undefined   (agents deploy without them)
  ⚠ Optional categor(ies) undefined, each with the agents that deploy without it: project-conventions (code-reviewer, docs-reviewer, security-reviewer, software-engineer); `pkit agents reconcile` to define and enrich.
$ printf 'project-conventions:\n  - docs/conventions.md\n' >> .pkit/agents/project/overlay.yaml
$ pkit sync | tail -n 1
Sync complete.
$ grep -A1 '^  "project-conventions"' .claude/agents/code-reviewer.md .claude/agents/docs-reviewer.md .claude/agents/security-reviewer.md .claude/agents/software-engineer.md
.claude/agents/code-reviewer.md:  "project-conventions": [
.claude/agents/code-reviewer.md-    "docs/conventions.md"
--
.claude/agents/docs-reviewer.md:  "project-conventions": [
.claude/agents/docs-reviewer.md-    "docs/conventions.md"
--
.claude/agents/security-reviewer.md:  "project-conventions": [
.claude/agents/security-reviewer.md-    "docs/conventions.md"
--
.claude/agents/software-engineer.md:  "project-conventions": [
.claude/agents/software-engineer.md-    "docs/conventions.md"
$ grep -B1 reviewer: .pkit/capabilities/software-engineering/review-contributions.yaml | grep -v "#"
  - floor: touches-code
    reviewer: code-reviewer
--
  - floor: touches-code
    reviewer: security-reviewer
--
  - floor: touches-code
    reviewer: docs-reviewer
--
      type: "*"
    reviewer: docs-reviewer
```

Below, again from a fresh project, `grep` prints the lines of two agents' definitions that bear on answers. A document then rests on `app.py`, and a branch that never touches `app.py` answers for it anyway. The branch also adds a document that gives a reason for having no anchors:

```console
$ pkit capabilities install project-management >/dev/null 2>&1
$ pkit capabilities install software-engineering >/dev/null 2>&1
$ grep -o "Any other answer — [^:]*: name it in your hand-off[^,]*" .claude/agents/software-engineer.md
Any other answer — on an artefact your change did not flag, on a target your change asks no revisit of, or for a debt the whole-repository check reports — and any reason for having no anchors are not yours to write: name it in your hand-off for the person to decide
$ grep -o "An answer the change wrote that does not hold is always a block[^.]*" .claude/agents/docs-reviewer.md
An answer the change wrote that does not hold is always a block** — whatever the corpus state, on the failures "The answers a change wrote" below names, a revisit's included
$ mkdir -p .pkit/project && printf 'friction:\n  places: [docs/**]\n' >> .pkit/project/config.yaml
$ mkdir docs && printf -- '---\npkit:\n  friction:\n    anchors:\n      path: [app.py]\n---\n# Starting the app\n' > docs/start.md
$ echo 'print("hello")' > app.py && git add -A && git commit -qm "Add the app and its document"
$ git checkout -qb tidy && echo 'print("bye")' > other.py && git add other.py && git commit -qm "Add another script"
$ pkit friction revalidate docs/start.md --outcome unchanged --because "It starts the same way." --yes | tail -n 1
Wrote answers[docs/start.md].revalidated in .pkit/project/friction/answers/<any>.yaml.
$ printf -- '---\npkit:\n  friction:\n    unanchored-because: "It records one meeting."\n---\n# Notes\n' > docs/notes.md
$ pkit friction check 2>/dev/null | tail -n 3
Answers written in this change — these documents rely on something this change modifies, and each answer says whether the document is still true
  docs/notes.md — not tied to anything (new document) (not asked for by this change): "It records one meeting."
  docs/start.md — still accurate (not asked for by this change): "It starts the same way."
```

What the output proves, claim by claim:

- **Deployed to read your conventions.** Before the project names any conventions, `pkit agents` lists each of the four agents as deployable, and their conventions as optional. Once the overlay names `docs/conventions.md`, `pkit sync` opens each agent's instructions with that path ([the agents reference, "Deploy mechanics"](../../../.pkit/agents/README.md#deploy-mechanics)). For a change, the agent reads the file as the commit the change started from holds it ([the reference, "The conventions corpus"](../../../.pkit/capabilities/software-engineering/README.md#the-conventions-corpus)).
- **Required on each pull request that changes code.** The capability's declaration requires `code-reviewer`, `security-reviewer` and `docs-reviewer` on the floor `touches-code`, which reads the diff alone. It also requires `docs-reviewer` for each issue `type`.
- **Left to you, and flagged.** The software-engineer's definition gives each answer the change was not asked for to the person it works for. The change check flags the branch's answer on `docs/start.md`, since the branch never touched `app.py`. It flags the reason `docs/notes.md` gives too.
- **A block, for an answer that does not hold.** The `docs-reviewer`'s definition holds that line, for each answer and revisit its section on answers names.

> [!WARNING]
> Only their definitions hold the agents to these rules. Nothing at run time stops the software-engineer from writing an answer it was not asked for, or from passing over your conventions. So before you authorise a merge, read the answers the change check flags "not asked for by this change", and the `docs-reviewer`'s findings.

### Compared with the alternatives

Without software-engineering, an agent you choose writes the code and people review it. Checks in your CI catch what they cover, and project-management's merge gate checks the pull requests alone. **software-engineering adds your conventions to each run of its agents, and two reviewers of the code, as [the commands above](#what-software-engineering-does-instead) prove.** It costs a second capability, and reviewer runs that take minutes:

| What you need | Your own agent, reviewed by hand | Linters and scanners in CI | project-management alone | software-engineering |
| --- | --- | --- | --- | --- |
| Your conventions in each run of an agent | ❌ You explain them again, or paste them into each prompt | ❌ They catch only what a rule encodes, after the code is written | ❌ Its reviewer judges project-management's conventions, never yours | ✅ Each agent reads your corpus |
| A skeleton's conventions written down | ❌ They stay in its code, unless you write them | ❌ No tool writes them | ❌ The same | ✅ The agent writes them, for you to accept |
| Code reviewed for correctness and security | ✅ Where a person reviews each pull request | ✅ The same answer on each run, for what they cover, such as a token a secret scanner finds | ❌ Nothing reviews the code | ✅ Two reviewers, required on each pull request that changes code |
| Answers checked by someone other than their writer | ✅ Where a person reads each reason | ❌ No tool reads them | ❌ Only their writer checks them | ✅ The `docs-reviewer` checks each one |
| Setup | ✅ None | ❌ A tool for each check | ✅ One capability | ❌ A second capability, and where your conventions live |
| Cost of each pull request | ✅ Nothing more | ✅ Seconds of CI | ✅ Its own reviewers alone | ❌ Up to four more reviewer runs each round, each of several minutes |

### When you do not need it

software-engineering is meant for projects where agents write code that reaches a pull request. You do not need it in these cases:

- **Agents write none of your code, and a person reviews each pull request.** Your reviewers already read the code with your conventions in mind.
- **Your pull requests are not on GitHub.** project-management runs the panel on GitHub pull requests, so elsewhere no reviewer of the panel runs.
- **You merge without pull requests.** The panel then never runs, though the software-engineer still writes to your conventions.
- **You want your existing code reviewed.** The panel judges what a change owns. A defect already in the code blocks nothing, unless the change claims to fix it.
- **You want a check that answers the same way each time.** The reviewers are model agents, and a verdict is a judgement that can miss. A linter, a type checker or a secret scanner in your CI catches what it covers on each run, so keep them beside the panel.

## How it works

You ask the software-engineer for a change, and project-management's merge gate requires the panel's reviewers on the pull request that carries it. Each reviewer posts a verdict, and the change merges once every required reviewer approves and you authorise it.

```mermaid
flowchart TD
  accTitle: How a change is built and reviewed
  accDescr: You ask the software-engineer agent for a change. It reads your conventions corpus, builds the code and its tests and checks its diff against the corpus. The change goes up as a pull request. project-management's merge gate requires the code-reviewer, the security-reviewer and the docs-reviewer when the diff changes code, and the docs-reviewer when the closing issue has a type. Each reviewer posts a verdict. A block finding sends the change back to be fixed and reviewed again. Once every required reviewer approves, you authorise the merge.
  ask["You ask for a change"] --> reads["The software-engineer reads your conventions corpus"]
  reads --> writes["It builds the code and its tests, and checks its diff against the corpus"]
  writes --> pr["The change goes up as a pull request"]
  pr --> gate["project-management's merge gate"]
  gate -->|"the diff changes code"| panel["code-reviewer, security-reviewer, docs-reviewer"]
  gate -->|"the closing issue has a type"| docs["docs-reviewer"]
  panel --> verdicts["Each reviewer posts a verdict"]
  docs --> verdicts
  verdicts -->|"a block finding"| fix["The change is fixed, and reviewed again"]
  fix --> gate
  verdicts -->|"every required reviewer approves"| merge["You authorise the merge"]
```

- **The conventions corpus.** Your project's coding standards, in files you keep where you choose. One setting names them for every agent of the capability: the `project-conventions` category of the agent overlay ([the reference, "The conventions corpus"](../../../.pkit/capabilities/software-engineering/README.md#the-conventions-corpus)).
- **The software-engineer.** It writes and edits code, and works as a senior engineer would (software-engineering DEC-008):
  - It reads the corpus and the code it changes before it writes, and looks for code it can reuse.
  - It frames each piece's structure before it writes the code, and weighs what the change can break.
  - It names each judgement call that nothing settles, and reads its diff again against the corpus.
  - It carries no opinion of its own on how code is shaped. Where your corpus speaks, the corpus decides. Where the corpus is silent, its definition sends it to the pages of good practice that software-engineering DEC-007 decides.
  - The reviewers of its change judge its design, and the `architect` agent judges it too where the change touches the big picture.
- **The development process.** The software grows one piece of work at a time, one behaviour or several related ones, each working end to end when it lands. Each promised behaviour gets a test that runs it as a user or a caller would. The test fails, on what it checks, against the code as it stood before the piece. The piece is done once its tests pass on the code that lands and the change is reviewed ([the reference, "The development process"](../../../.pkit/capabilities/software-engineering/README.md#the-development-process)).
- **The code-review panel.** Three reviewer agents, each with a remit of its own ([the reference, "The code-review panel"](../../../.pkit/capabilities/software-engineering/README.md#the-code-review-panel)):
  - `code-reviewer`: correctness, the quality of the code and its tests, and the design of its interfaces. It also checks that the change does what its task says. It reads each change twice, since one run misses faults the other finds. Neither run sees the other ([the reference, "The code-review panel"](../../../.pkit/capabilities/software-engineering/README.md#the-code-review-panel)).
    - **What each looks for first:** the first run looks at what your task says, and the second looks at what breaks the change. Each reports whatever else it finds.
    - **One verdict:** both runs make it, and a fault either one blocks on blocks the change.
    - **The price:** a project that finds the second run too dear sets the number to one.
    - **Your own choice:** list what each run looks for in project-management's settings, and your list replaces the two above. A project that compares measurements may keep the check against the task, and have the other run hunt for wrong units and rounding. A project that drops the search for what breaks a change may miss more such faults ([project-management's README, "Choosing what each reading looks for"](../../../.pkit/capabilities/project-management/README.md#choosing-what-each-reading-looks-for--reviewagentsfocuses-per-project-managementdec-108-project-sets-the-focuses)).
  - `security-reviewer`: authentication, secrets on a command line or in a log, shell injection, cryptography, insecure defaults, cross-site attacks and dependencies
  - `docs-reviewer`: whether the documentation keeps up with the code, and the answers the change wrote
- **When each is required.** In agent review mode, project-management's gate requires all three on a pull request whose diff changes code. It also requires `docs-reviewer` on each pull request whose closing issue has a `type`. The reference says which files count as code ([the reference, "When each reviewer is required"](../../../.pkit/capabilities/software-engineering/README.md#when-each-reviewer-is-required)). In human review mode, their verdicts only advise (project-management DEC-032).
- **The findings.** A reviewer withholds its approval only for a failure of the change in its remit, a `[block]` finding. That is an objective failure, or a judged block of the `code-reviewer`. A `[person]` finding goes to the person who authorises the merge, and an `[advisory]` one holds nothing ([the reference, "How a finding is tagged"](../../../.pkit/capabilities/software-engineering/README.md#how-a-finding-is-tagged)).
  - **A judged block** names what the `code-reviewer` sees break a line of the page of good practice. One such line says that a function does one job. Another says that a case the task leaves out gives no silent wrong result and loses nothing.
- **Its rules.** Wherever the capability is installed, every session also loads its two rules. `software-engineering:RS-SWE-001` says which tests a session runs while it builds. `software-engineering:RS-SWE-002` has a session that changes how your code behaves ship a test that fails without the change, or say why not.

## Turning it on

Install project-management first, since software-engineering needs it, and then software-engineering. The install deploys the four agents and the capability's skill, and loads the two rules ([the reference, "Installing it"](../../../.pkit/capabilities/software-engineering/README.md#installing-it)). Below, `grep` keeps the lines that name the agents and the rules:

```console
$ pkit capabilities install software-engineering 2>&1 | tail -n 2
    - 'project-management' (<any>) is not installed
Install or upgrade the required capabilities first.
$ pkit capabilities install project-management >/dev/null 2>&1
$ pkit capabilities install software-engineering | grep -e Installed -e binds -e "created .*agents/"
  Installed capability 'software-engineering' v<any> at .pkit/capabilities/software-engineering/
  Loaded rules — what this step newly binds (COR-070 point 3):
      binds    RS-SWE-001  While building, run the tests of what you changed
      binds    RS-SWE-002  Test a change of behaviour, or say why not
  created    .claude/agents/code-reviewer.md
  created    .claude/agents/docs-reviewer.md
  created    .claude/agents/security-reviewer.md
  created    .claude/agents/software-engineer.md
```

- **Name where your conventions live.** Add a `project-conventions` category to the agent overlay, listing the files that hold them ([the agents README, "Adopter overlay"](../../../.pkit/agents/README.md#adopter-overlay)). Then run `pkit sync`, as [the first fence above](#what-software-engineering-does-instead) shows.
- **Or start with no conventions yet.** Name a location your project owns that holds none yet, such as `docs/conventions.md`, and run `pkit sync`. Each agent then says when it finds no convention for a choice, and works by ordinary judgement. It reads each convention you add there later.
- **Let a walking skeleton write the first ones** there ([A walking skeleton](#a-walking-skeleton)). It writes none while no location is named.
- **Choose your reviewers.** Each of the three is required wherever its condition holds. To stop requiring one, opt out of it in project-management's configuration, with a reason ([project-management's README, "Opting out of a contributed reviewer"](../../../.pkit/capabilities/project-management/README.md#opting-out-of-a-contributed-reviewer-per-project-managementdec-032-conditional-reviewer-requirements)).
- **Use the agent.** In Claude Code, ask your session for it by name, such as "Use the software-engineer agent to build issue 12".

## Decide a new work's design from a brief

Work whose pieces would share a main choice nothing settles yet, such as its storage or its framework, starts with a *design brief*. It is a record of one to three pages that says what is built, how, on which technology and why (software-engineering DEC-020). You accept it before the work is cut into pieces.

Say you want a loan service for a library. The architect's brief opens with a picture of the service and what it talks to. Under the picture, a line for each main choice gives its reason, such as "Plain tables, since a reviewer can read every changed row". Decide in these steps:

1. **Ask for one.** In Claude Code, ask your session to have a design brief written for the work. The `design-brief` skill has it start the `architect` agent, check the brief and have two readers read it ([the reference, "The design brief"](../../../.pkit/capabilities/software-engineering/README.md#the-design-brief)).
2. **Read the first page.** It says what is built and gives each main choice in one line. Turn to the pages after it to ask why, since each main choice there says what it was chosen over.
3. **Hear what is left open.** The session tells you each doubt of a reader that the architect left standing, and each fault left in a picture. Where a picture and the text differ, the text governs.
4. **Accept it, or redirect a choice.** You alone accept a brief, at every level of delegation. Nothing is built on it until you do. An edit that changes what it decides comes back to you.

- **`pkit validate` holds a brief to its form.** It fails one that is over three pages, and says by how many words. It also fails one that lacks a section, its main picture or the line saying that you alone accept it ([the reference](../../../.pkit/capabilities/software-engineering/README.md#pkit-software-engineering-check-briefs)).
- **When a main choice changes later,** the architect writes a new brief that replaces the first, and you accept that one too.
- **What takes no brief.** A choice only one piece makes gets a record of its own with that piece, unless it changes a main choice of an earlier brief.

## Build a change under your conventions

Ask the `software-engineer` agent to make the change, such as the code an issue asks for. It works in this order ([the reference, "The producer"](../../../.pkit/capabilities/software-engineering/README.md#the-producer-software-engineer)):

1. It reads the pages of good practice ([The pages of good practice](#the-pages-of-good-practice)), then your conventions corpus, before it writes any code. Where the corpus is silent on a choice, it says so: "no project conventions found for X; proceeding by the pages of good practice".
2. It reads the code the change touches and the code around it, and looks for code it can reuse.
3. It builds the code and its tests by the development process ([Build a piece of work](#build-a-piece-of-work)). It first frames the change's structure in a short design, and weighs what the change can break. It applies the corpus to each choice the change settles, such as naming, layout and error handling.
4. Where a design fork arises that nothing settles, it names the fork and its trade-off, and you decide. It also names any restructuring the change did, or leaves for later.
5. Where the change makes a document owe an answer, it writes the answers the change check asks of your change. Any other answer is yours to decide ([the next task](#decide-the-answers-your-change-was-not-asked-for)).
6. It reads its diff again against the corpus, and corrects what does not conform. It checks the diff against the pages of good practice and the change's short design too.
7. Where you installed a language's checks, it runs the floor's check on the change and mends what fails it ([The floor of checks](#the-floor-of-checks)).
8. It commits only the files its change touched, each by name. A file it finds changed that its change did not touch stays out of the commit, as it was, and its hand-off names it.
9. It hands the change back for review, and its hand-off says whether it wrote answers. The reviewers of the change judge its design. It opens no pull request, invokes no reviewer, and merges nothing.

### The pages of good practice

A page of good practice is a checklist of how code is written, such as "a function does one job". software-engineering ships a general one, and one for each kind of software it names, such as a command-line tool. A capability for a language may add its own.

A kind's page reaches your agents only where your project declares that kind ([the reference, "The kinds a project declares"](../../../.pkit/capabilities/software-engineering/README.md#the-kinds-a-project-declares)). The software-engineer builds to the pages, and the reviewers judge the change by the same pages. Your conventions win wherever they speak, and a language's page wins over the general one (software-engineering DEC-007).

You never write that declaration yourself. The software-engineer writes it before the first files of a new kind, and you accept it (software-engineering DEC-015). Say your project holds only a command-line tool, and you plan a repair page:

1. **You are asked as you schedule the page's Task.** Your session says that it will be the project's first web page, in `shop/`, and asks whether to declare that kind first. New work that starts from a foundation names its kinds in the plan you approve instead.
2. **On a yes,** the software-engineer first makes a small change that holds no code. Its pull request shows the declaration, `web-frontend` covering `shop/**`. Authorising the merge accepts that text, so read it first. No delegate and no setting merges it for you.
3. **The page is then built by the web page of good practice,** and reviewed by it. The short design in the pull request answers that page's questions, such as "Who opens this page, and what must they see first?".

On a no, the page is built without that practice, and you are not asked about that kind again.

- **Installing software-engineering puts its pages on the list, with no step of yours.** For each change, one command tells every agent which pages to read. It reads the list as the commit the change started from holds it ([the reference, "The answer the agents take"](../../../.pkit/capabilities/software-engineering/README.md#the-answer-the-agents-take)). The first `pkit connections resolve` in the fence below shows the list right after the install.
- **The list must answer.** Say a language's capability is out of step with software-engineering, so the list cannot answer. The software-engineer then changes nothing and tells you why, and no reviewer approves. `pkit validate` names the fix.
- **Drop a page** by writing its id and your reason in your project's file for the list, `docs/pkit/fillers/pkit/good-practice/pages.yaml`. From the next change on, no agent reads that page, the software-engineer and every reviewer alike. Say your own conventions already hold the standard you build to:

```console
$ pkit capabilities install project-management >/dev/null 2>&1
$ pkit capabilities install software-engineering >/dev/null 2>&1
$ pkit connections resolve pkit::good-practice:pages
    pkit::good-practice:pages
                         additive · inert fail · default always — resolved
                         entry    software-engineering — the default
                         entry    software-engineering.command-line-tool — the default
                         entry    software-engineering.library — the default
                         entry    software-engineering.web-frontend — the default
                         entry    software-engineering.web-service — the default
                         filler   default of software-engineering (always): taken
$ mkdir -p docs/pkit/fillers/pkit/good-practice
$ printf 'schema_version: 1\nvalue: []\nremove:\n  - id: software-engineering\n    reason: Our conventions hold the standard we build to.\n' > docs/pkit/fillers/pkit/good-practice/pages.yaml
$ pkit connections resolve pkit::good-practice:pages
    pkit::good-practice:pages
                         additive · inert fail · default always — resolved
                         entry    software-engineering.command-line-tool — the default
                         entry    software-engineering.library — the default
                         entry    software-engineering.web-frontend — the default
                         entry    software-engineering.web-service — the default
                         removed  software-engineering — Our conventions hold the standard we build to. (from the default)
                         filler   project filler docs/pkit/fillers/pkit/good-practice/pages.yaml: taken
                         filler   default of software-engineering (always): taken
```

The list first holds software-engineering's general page and its pages for a command-line tool, a library, a web frontend and a web service. Once the general page is dropped, the list leaves it out, and shows the removal with your reason. To replace a page, drop it and write what you want in your own conventions ([the reference, "The point of pages"](../../../.pkit/capabilities/software-engineering/README.md#the-point-of-pages)).

### A walking skeleton

A walking skeleton is the one thin slice a foundation builds end to end, before the slices after it are planned. project-management plans one when the Tasks of new work would share a choice that nothing settles yet (project-management DEC-060). Ask the agent to build the skeleton's Task, and it also writes down the conventions the skeleton settles ([the reference, "A foundation fills the corpus"](../../../.pkit/capabilities/software-engineering/README.md#a-foundation-fills-the-corpus)):

- **A new kind of software first.** Where the work brings one, such as a web page, a Task before the skeleton declares it. You accept that declaration as above.
- **An entry for each convention.** It writes one for each convention that building the skeleton settles, such as the layout of the code and its tests. Each goes in the skeleton's change, where your corpus already keeps conventions, in the form the corpus gives them.
- **You accept the entries,** once, with that change, having read them. In a corpus that gives entries a status, such as a rule set, you set each proposed entry accepted. Otherwise you accept them in the pull request's description, where the agent lists them. Authorising the merge accepts none, so the change waits in review until you do.
- **No single location, no entries.** Where your corpus offers no single location your project owns, the agent writes none. Its hand-off lists each convention with the entry it would have written, so you can name a location before the slices are planned.

### The floor of checks

The floor is the set of checks that tools hold on every change to your code. Today it holds a formatter, a linter, a type checker, limits on the size and complexity of code, and a finder of copies. Each language's checks come in a capability of their own, installed beside software-engineering:

- **For Python** it is `software-engineering-python`: ruff, pyright, and a counter and a finder of copies of its own ([its page, "What a project needs"](../../../.pkit/capabilities/software-engineering-python/README.md#what-a-project-needs)).
- **For JavaScript, TypeScript and style sheets** it is `software-engineering-javascript`: Biome, with limits and patterns of its own, and TypeScript's own checker over each whole program. It has no finder of copies yet ([its page, "What it checks"](../../../.pkit/capabilities/software-engineering-javascript/README.md#what-it-checks)).

What the floor does on a change:

- **The software-engineer runs it on each change it builds,** as `pkit software-engineering check`. It runs each language's tools on the files the change touches, at the change and at your default branch. It fails only on what the change added. Say you add `src/report.py` with an import it never uses: the check names the file, the line and ruff's rule `F401`, and fails.
- **A caller your change breaks fails it, wherever the caller lies.** Say your change drops a parameter from `area()` in `shapes.py`, and `app/main.py` still passes two. The type checker reads the whole program, so the check fails on `app/main.py`, a file your change did not touch.
- **What it lists and never fails on.** An unused import the file already had before your change is listed as held. A file no installed language covers, such as a `README.md`, is listed too.
- **A web page nobody declared is warned of.** Say your change adds `shop/index.html`, and your project has not declared its web pages. The check names the file and still passes. It cannot see a page that a program of yours writes, so check for yourself that the declaration covers such a program ([the reference, "`pkit software-engineering check`"](../../../.pkit/capabilities/software-engineering/README.md#pkit-software-engineering-check)).
- **Sizes may not grow past their limit.** Say `src/app.py` already has 1,400 lines, over Python's limit of 1,000. A change that adds a line to it fails. A change that splits it in two passes, while the two parts together are over the limit by no more than the file was. Code moved or renamed keeps its findings and sizes, and code copied does not.
- **Comments are held to what a tool can count.** With Python's checks, a comment of more than three lines in a row fails, and so does a docstring of more than one paragraph. A comment already over its cap is held, but in each file the lines and paragraphs past the caps may not grow in number. Code left commented out fails as well, and so does a `# TODO` that names no issue, such as `#123`. A suppression's reason and a licence header at the top of a file count toward no comment ([the Python page, "How the counter holds comments"](../../../.pkit/capabilities/software-engineering-python/README.md#how-the-counter-holds-comments)).
- **A write that could run a script in a page fails.** Say a page's script sets `cell.innerHTML = run.name`. A run's name could carry a script, so the check fails, and says to write `cell.textContent` ([the JavaScript page](../../../.pkit/capabilities/software-engineering-javascript/README.md), and ["What it checks"](../../../.pkit/capabilities/software-engineering-javascript/README.md#what-it-checks) there).
- **A colour written in place fails.** Say a style sheet sets `color: crimson`. The check fails, unless that file is one your project names for its colours ([the JavaScript page, "What it checks"](../../../.pkit/capabilities/software-engineering-javascript/README.md#what-it-checks)).
- **A copy fails, never the code it copied.** With Python's checks, say your change copies twelve statements from `orders.py` into `report.py`. The check fails on the copy in `report.py`, and names the lines in `orders.py` the copy matches, which carry no finding. Two pieces of code copied before your change are listed as held, also where your change reformats one of them.
- **Every exception needs its reason,** written beside it, such as `# noqa: F401  # the plugin loader imports it`. Each path you leave out and each number you raise has its reason in the floor's project file ([the reference, "The floor's project file"](../../../.pkit/capabilities/software-engineering/README.md#the-floors-project-file)). The check lists each with its reason on every run, and fails on one without a reason that your change added.
- **A missing tool fails it,** and the check says how to install it, such as `uv add --dev ruff`. The tools come from your project's own environment, and the capability installs nothing.
- **One line in each tool's configuration.** Each language's capability ships its tools' settings. Until your configuration extends them, the check fails and prints the line to add, such as `extend = "…"` in `pyproject.toml`'s `[tool.ruff]` table. The software-engineer adds it in the change it builds, where you review it, and `pkit validate` warns while it is missing.
- **The reviewers leave its findings to it.** No reviewer of the panel repeats a finding the check reports.
- **It warns at the merge.** project-management's `land-work` runs it on the pull request it lands, and shows what fails as a warning above its `ready:` line. To merge past it, you run the command that line names, with the warning's code ([project-management's README, "Landing a pull request in one command"](../../../.pkit/capabilities/project-management/README.md#landing-a-pull-request-in-one-command--land-work-1203)). The warning never refuses a merge, so only a check your CI requires holds one ([the reference, "The floor at the landing"](../../../.pkit/capabilities/software-engineering/README.md#the-floor-at-the-landing)).

## Build a piece of work

Whether the agent builds it or you do, a piece of work follows the development process (software-engineering DEC-006). Say the Task's two criteria are "`report --since <date>` prints only the entries after the date" and "`report --since` refuses a date it cannot read, naming it":

1. **Frame it.** In the pull request's summary, say what the option does and where it goes in the code. Where a page of good practice for those files asks questions, as the web page's does, answer each one there too. Under its test plan, name a test for each criterion: `report --since 2026-01-01` prints only the later entries, and `report --since tomorrow` stops with an error naming `tomorrow`.
2. **Build it, with its tests.** Each test runs `report` as a user would, on real files, with nothing of your own code replaced. Write the tests first if that suits you.
3. **See each test fail at the base.** Revert your implementation, and run the tests with the command your project's checks use. Each fails on what it checks, since `report` does not yet take `--since`. A test that cannot run because what it calls is new gets a stub that does nothing, so it fails on its check. Then bring the implementation back, and say in the pull request how you ran them and how each test ended.
4. **Land it.** Run the tests at your last commit, open the pull request and land it through project-management, as [Have the change reviewed, and land it](#have-the-change-reviewed-and-land-it) says. Note in the pull request anything building it taught that changes the work still to come.

A change to code that changes no behaviour, such as a tidying, needs no test of its own. Give the reason in the pull request, in a line. A change to documents alone needs no reason.

## Decide the answers your change was not asked for

Any answer the change check did not ask of your change is yours to decide, not the agent's ([the reference, "The answers it writes"](../../../.pkit/capabilities/software-engineering/README.md#the-answers-it-writes)). The check asks for an answer on each document whose anchors your change changed. It also asks for a revisit where a changed link asks for one. Any other answer is one of these:

- an answer on a document the check did not ask about, or for a debt the whole-repository check reports
- a revisit entry for a target your change asks no revisit of, or one whose outcome alone changed
- a reason for having no anchors

Decide each in these steps:

1. **Read the hand-off.** The agent writes none of these answers, and names each in its hand-off.
2. **Decide each answer.** Accept its words, change them, or decline the answer. A declined answer is never written, and the document stays as it was.
3. **Write each one you accept,** yourself or through an agent you direct. A revalidation is written with `pkit friction revalidate`, as [the second fence above](#what-software-engineering-does-instead) shows. The CLI reference gives the writers of a deferral ([“friction defer”](../../../.pkit/cli/README.md#friction-defer-artefact---anchor-anchor---reason-text---yes----dry-run)) and of a revisit entry ([“friction revisit”](../../../.pkit/cli/README.md#friction-revisit-artefact---target-anchor---outcome-unchangeddeferred---reason-text---yes----dry-run)). A reason for having no anchors goes in the document's own front matter, as the same fence shows.
4. **Say who decided each.** The `docs-reviewer` checks each such answer against what it answers, and blocks on one that does not hold. It cannot tell who decided one, so it names each in an `[advisory]` finding ([the reference](../../../.pkit/capabilities/software-engineering/README.md#the-reviewer-of-a-changes-answers)). Say in the pull request who decided it.

Your default branch's delegation setting may name a delegate. That agent then decides in your place each such answer another agent drafted, on a document whose level is `answer` or higher. It does so only where a reviewer checks these answers.

It may refer any of them to you, and you are told afterwards what it decided (COR-064, COR-072). Never name the `docs-reviewer`, which checks these answers.

## Have the change reviewed, and land it

Open the pull request as your project does, such as with project-management's `open-pr` ([project-management's README, "Opening and editing a PR"](../../../.pkit/capabilities/project-management/README.md#opening-and-editing-a-pr--open-pr--edit-pr)). Then have the reviewers its gate requires judge it, and land it once they approve.

In agent review mode, project-management runs each required reviewer and posts each verdict on the pull request. Its landing command, `land-work`, runs the same review as one of its steps ([project-management's README, "Landing a pull request in one command"](../../../.pkit/capabilities/project-management/README.md#landing-a-pull-request-in-one-command--land-work-1203)). Each command needs GitHub, and the reviews need Claude Code, so they are shown here without their output. Each takes the issue the pull request closes:

```sh
pkit project-management open-pr 12
pkit project-management review-pr 12
pkit project-management land-work 12
```

- **Fix what blocks.** The agent fixes each `[block]` finding, save a judged block it contests (below), and the fix is reviewed again. It records each `[advisory]` one in the pull request, with how it was answered ([the reference, "The producer"](../../../.pkit/capabilities/software-engineering/README.md#the-producer-software-engineer)). A `[person]` finding waits for whoever authorises the merge.
- **A judged block may be contested.** Say the `code-reviewer` names a CSV export as the third job of a function that loads orders and prints reports. Its judged block quotes the page's line that a function does one job. The agent moves the export into a function of its own, or contests the block: the export is part of printing reports. The change then waits for you to rule, and `land-work` lets a finding ruled for the agent pass ([project-management's README, "Findings a person judges"](../../../.pkit/capabilities/project-management/README.md#findings-a-person-judges-per-project-managementdec-028-agent-as-approver-paths-project-managementdec-055-pr-lists-answers-point-3-and-project-managementdec-091-judged-blocks)).
- **What your task says is checked** (software-engineering DEC-021). Say your task promises to name every bad file, and one broken folder hides the other bad files. The `code-reviewer` blocks, quoting the promise and showing the folder and what came out. Where your words can be read in two ways and the change fits one, it only advises.
- **What your tests leave out is tried** (software-engineering DEC-018). The `code-reviewer` runs the change on input its tests do not hold, or follows the input by reading where it may not run the change.
  - **Say a command finds a sentence in a book,** and the book prints its page numbers as `- 14 -`. The command says that a sentence running over a page break is not there. Your task said nothing of page numbers, yet the answer is wrong and nobody can tell. The `code-reviewer`'s judged block shows the page, the command and its output.
  - **Where the agent holds that no reasonable user would meet the case,** it contests the block with its reason, and you rule.
  - **A case that goes wrong and does not block** is listed as `[advisory]`, with the reason.
- **Your tests are reviewed,** as software-engineering DEC-006 point 8 says. The `code-reviewer` blocks on a criterion with no test that runs it as a user would. It also blocks on a test that replaces your own code with a stand-in, or on no reported run of the tests at the base. So does a change to code with neither a test nor a reason that holds.
- **A change to a web page says whether the page was looked at** (software-engineering DEC-022). Say your change moves the "Save" button on a page. The pull request says one of these, and the `code-reviewer` blocks one that says none:
  - the page was looked at in a real browser
  - "pictures only, nothing pressed", and why
  - the page was not looked at, and why
- **The agent looks at the page before you do.** It runs `pkit software-engineering look`, which opens the page at a phone's size, a sideways phone's and a computer's. The command presses each button, fails on plain faults and saves pictures, which the agent then opens.
  - **Say the "Save" button now lies under a banner on a phone.** The command fails the page and names the banner, and the agent mends it.
  - **Where no browser can run,** as in a sandbox that stops one, the page is not looked at. The agent asks whoever started it to look, or to tell you before you open the page.
  - **The merge does not wait for a look.** A page only a server hands out is not opened yet.
- **What the `docs-reviewer` blocks on.** It reads the answers from the change check's own list, never from the author's account ([the reference](../../../.pkit/capabilities/software-engineering/README.md#the-reviewer-of-a-changes-answers)). Among its `[block]` findings are these:
  - a reason why a document is still accurate that does not hold against the change
  - a deferral whose reason does not hold, or that names no open follow-up issue
  - a deferral the change drops, while the document is still out of date in what the deferral said
  - a document updated in the change with no sentence on what changed, or with one that does not match the diff
  - a revisit of a target that does not hold against what the change modified
- **Write the sentences.** The pull request's description holds one for each document the change updated, under `## What changed in each updated document`. Write each as an item of the form ``- `path`: sentence``, which the reviewer reads.
- **Land it.** The landing command shows you what changed in each updated document, in its sentence, and what is left out of date. It also shows each answer the change check did not ask for. This is information, and stops no merge ([project-management's README, "The answers a change wrote, in its pull request"](../../../.pkit/capabilities/project-management/README.md#the-answers-a-change-wrote-in-its-pull-request-project-managementdec-055-pr-lists-answers)). Without `--yes`, it stops on its `ready:` line, which names the command that merges the head you were shown ([project-management's README](../../../.pkit/capabilities/project-management/README.md#landing-a-pull-request-in-one-command--land-work-1203)).

In these cases, no reviewer's check of the answers holds the merge ([the reference](../../../.pkit/capabilities/software-engineering/README.md#the-reviewer-of-a-changes-answers)):

- **A pull request that changes only documents, and closes no issue with a `type`.** The gate requires no `docs-reviewer` for it. Have the pull request close an issue that has a `type` when the change wrote answers.
- **A project that opts out of the `docs-reviewer`,** and names no other reviewer of the answers.
- **Human review mode.** The `docs-reviewer`'s verdict only advises there, and the person who approves checks the answers only by reading them. `pkit pm show-pr <PR> --field answers` prints what the landing command tells, and `pkit friction check` at the head gives every answer. Away from a checkout at the head, the view may print nothing, so read the answer files in the pull request's diff.
- **A bypass on record.** A person merges past the `docs-reviewer`, or past the whole gate, with a reason (project-management DEC-050).
- **A sentence edited after the verdict.** Editing the description makes no verdict stale, so nothing checks the new sentence.
- **A change committed straight to your default branch.** The reviewer works from a pull request, and checking such a change's answers before the commit is not built yet.
