---
reader: user
kind: reference
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/product-development/package.yaml
        - .pkit/capabilities/product-development/scripts/*.py
        - .pkit/capabilities/product-development/scripts/_lib/*.py
        - .pkit/capabilities/product-development/schemas/*.schema.json
        - .pkit/capabilities/product-development/schemas/*.yaml
        - .pkit/capabilities/product-development/skills/product-development/*.md
        - .pkit/capabilities/product-development/agents/product-guide.md
        - .pkit/capabilities/product-development/agents/product-researcher.md
        - .pkit/capabilities/product-development/permissions/*.yaml
        - .pkit/schemas/privilege-catalog.yaml
      record:
        - product-development:DEC-001
        - product-development:DEC-001#1
        - product-development:DEC-001#2
        - product-development:DEC-001#3
        - product-development:DEC-001#4
        - product-development:DEC-001#5
        - product-development:DEC-001#6
        - product-development:DEC-001#7
        - product-development:DEC-001#8
        - product-development:DEC-001#9
        - product-development:DEC-001#10
        - product-development:DEC-001#11
        - product-development:DEC-002
        - product-development:DEC-002#1
        - product-development:DEC-002#2
        - product-development:DEC-002#3
        - product-development:DEC-002#4
        - product-development:DEC-002#5
        - product-development:DEC-002#6
        - product-development:DEC-002#7
        - product-development:DEC-002#8
        - product-development:DEC-002#9
        - product-development:DEC-002#11
        - product-development:DEC-002#12
        - product-development:DEC-003
        - product-development:DEC-003#1
        - product-development:DEC-003#2
        - product-development:DEC-003#3
        - product-development:DEC-003#4
        - product-development:DEC-003#5
        - product-development:DEC-003#6
        - product-development:DEC-004
        - product-development:DEC-004#1
        - product-development:DEC-004#2
        - product-development:DEC-004#3
        - product-development:DEC-004#4
        - product-development:DEC-004#5
        - product-development:DEC-004#6
        - product-development:DEC-004#7
        - product-development:DEC-004#8
        - product-development:DEC-004#9
        - product-development:DEC-004#10
        - product-development:DEC-005
        - product-development:DEC-005#1
        - product-development:DEC-005#2
        - product-development:DEC-005#3
        - product-development:DEC-005#4
      artefact:
        - .pkit/cli/README.md#merge-target
        - .pkit/adapters/claude-code/README.md#settings
        - .pkit/adapters/claude-code/README.md#what-the-merge-keeps-under-permissions
        - .pkit/capabilities/project-management/README.md#6-optional-enable-project-manager-as-the-default-claude-code-agent
        - .pkit/permissions/README.md#default-agent-subject-resolution
        - .pkit/permissions/README.md#a-deny-holds-against-the-forms-of-its-command
        - .pkit/permissions/README.md#grants-and-verdicts
        - .pkit/permissions/README.md#the-read-only-text-filters-and-uv-run
        - .pkit/permissions/README.md#what-keeps-a-grant-from-allowing
        - .pkit/permissions/README.md#the-agent-workspace
        - docs/permissions/README.md#allow-a-command
---

# product-development capability

product-development decides what a product is and why it works for the people it is for, and keeps that true for as long as the product lives. You state the experience the product means to give its people. The capability helps you ground it in principles of how people behave, each backed by research, and has each choice about the product name how those principles are used in it. Each principle used in your product is tested with your product's own people, the expectation written down before the test runs. How sure your product can be of a principle is worked out from that research and those tests, never written by hand. It suits any kind of product: an app, a service, a place or a physical thing ([product-development:DEC-001-product-development-discipline] point 1).

The capability decides what is built and why. It builds nothing: the drawing, the code and the making stay with the capabilities that build, such as visual-communication and software-engineering.

## What this capability ships

- `decisions/` — the principles the capability fixes:
  - [product-development:DEC-001-product-development-discipline]: what it carries and leaves for later, who decides in it, its name and words, how support is worked out, a principle use, an experience test, research, its seams, and how it credits its sources.
  - [product-development:DEC-002-product-data-model]: its data: where a project's files live, how they are laid out, ids, and what rests on what.
  - [product-development:DEC-003-product-research]: research: where a researcher's note is saved, and how it waits on your verdicts.
  - [product-development:DEC-004-product-guide]: the guide, the agent you start a session as to work on a product.
  - [product-development:DEC-005-field-exploration]: exploring a field a product draws on, through an exploration you write and the reports that answer it.
- `schemas/` — the shape of each file it writes: a principle, a product's intended experience, a quality, a factor, the research file of a principle, a factor or an exploration, a research note or a report, an exploration, a principle use's argument and its findings file, a product choice, the ids given and its configuration, with the shapes they share.
- `scripts/` — the `pkit product` commands, and the library they share.
- `agents/` — the guide, `product-guide.md`, the agent you start a session as to work on a product, and the general researcher, `product-researcher.md`, which looks into one question, or one part of an exploration, on the web and saves a research note or a report.
- `permissions/` — the permission fragment whose privilege `product-development:beyond-research-save` recognizes every shell segment but the researcher's save, and whose grant denies it to `agent:product-researcher`.
- `skills/product-development/` — the skill, which guides you through recording a principle and your verdict on each study (`principles.md`), through setting up a product: its context, its intended experience and its qualities (`context-and-experience.md`), and through arguing how a principle works in your product and recording its product choices (`principle-uses-and-choices.md`), through looking again at what needs a look and at the product choices at risk (`looking-again.md`), and through research: a batch of questions on your yes, its report, and your verdicts on the studies a note cites, and exploring a field: an exploration drafted with you, its parts researched as a batch, and each report read with you (`research.md`).

This is a provisional release. Its data shapes may change between release candidates until its first release that is not a candidate, and a change between candidates ships no migration: a project trying a candidate moves its files by the change's notes (point 10).

## What its first release does not do yet

- **It holds principles, products with their context, intended experience, qualities, principle uses and product choices, your verdicts on the studies of principles and factors, the research notes saved beside them, and the explorations you write to explore a field, with the reports that answer them, and nothing else of the chain yet.** It shows what *needs a look* and which product choices are *at risk*, and takes your confirmation that a record or a verdict still holds. Experience tests and linking lean-business experiments to a principle use come in later releases. So a principle use's support is its principle's, since nothing is tested in the product yet, and a product choice is at risk only through a principle use that is *assumed*.
- **A researcher of your own field** joins only once the general researcher comes back thin for a field a product in a real trial leans on ([product-development:DEC-003-product-research] point 6).
- **It hands no work on in a fixed form.** Until a later record decides that form, you carry your product choices to the capabilities that build.
- **It guides no route of stages,** from a first mock-up to a version people use, and does not put a product live or run it. A project runs its route by its own means meanwhile, and this capability holds the chain each stage rests on (point 2).

## The chain

For each product, in this order, though you may start anywhere (point 3):

1. **The context:** what in the world bears on the product. Each part is a *factor*: a principle, a change under way in technology, the economy or society, a shift in what people do, or a condition true today that may not last.
2. **The intended experience:** what the product means its people to feel, understand or be able to do, and the interaction that brings it about. Where you start from the experience you want, the capability takes it as a hypothesis, and checks it against the context once the context is built.
3. **The qualities** the product must have for that interaction, such as calm, or forgiving.
4. **The product choices:** each thing the product is or does, such as a habit app's home screen showing progress first, or a café's tables standing far apart. Each names the qualities it serves, the principle uses it rests on and the factors it answers.
5. **Experience tests** with the product's own people, each testing whether a principle use holds for them.

Beside the chain sits research, which informs and never validates. A change to the product later goes through the same chain (point 1).

## Its words

- **A principle** is a stable pattern in how people behave, such as "people keep a habit going if one missed day does not wipe out their progress". It names its field and is kept across products.
- **A principle use** is a principle in one product, with the argument that it works there: in this setting, the mechanism through which its product choices work on people, and the outcome expected. Which choices act through it is worked out from the choices that name it. It is a record of its own, and a product choice names it, never the bare principle (point 6).
- **An experience test** is declared before it runs: the bar it must reach, the reason, naming the principle use it tests, and when the result is read. You say what the test measured, an agent records it on your word, and whether it met the bar is worked out (point 7).
- **Support** says how sure the product can be. A principle is *assumed* or *researched*, and research counts only once you accept that a study applies. A principle use adds *borne out here* or *contradicted here*, from experience tests or from lean-business experiments you link to it, the latest decided one counting. A product choice resting on a principle use that is *assumed* or *contradicted here* shows as at risk. A verdict, test or experiment taken against an earlier version of what it judged counts for nothing until you confirm it still holds (point 5).

## Your files, research and the guide

- **Your files.** A project keeps its principles in a shared `principles/` folder and each product in a folder of its own under `products/`, both inside one folder: `product-development/` at the repository's root, unless you record another before the first ([product-development:DEC-002-product-data-model] points 1 and 3). Every file of its own is YAML, bound to a schema the capability ships, and written by its commands, each judgement on your word (point 2).
- **One file for each thing something else rests on,** so a change flags only what rests on it, and an argument is kept apart from what was found about it (point 4).
- **A principle's id carries its origin,** a short name you give the repository's principles with the first one, such as `habits-lab--pri-007`, so a copy keeps its id (point 6).
- **Needs a look.** Each judgement keeps a fingerprint of what it rests on. Where that changes, the record shows as needing a look, in `status`, in `show` and as a warning of the check, and you edit it or confirm, with a reason, that it still holds (point 7). Only what rests on the changed record needs a look: rewriting a principle's mechanism flags its principle uses and the intended experience that answers it, and leaves the product choices resting on those principle uses as they were. A confirmation flags nothing in turn, since no fingerprint covers it; an edit does.
- **Research.** A researcher's note on a principle or a factor answers one question about it, and is saved beside it, with the studies it cites, through `pkit product research add` ([product-development:DEC-003-product-research] points 1 and 2). Such a note moves nothing: it waits on you until you give a verdict on each study it cites, on what it serves as it now stands, or set it aside, and one that cites no study waits too, since an empty search is worth knowing (point 3). `status` lists the notes that wait beside what they serve. The researcher, on your yes, searches the web, given the id it serves and the question you said yes to, and nothing else of your product (point 5), as "Research" below says.
- **Exploring a field.** An exploration you write with the guide sets research a task in a field your product draws on, and keeps what it is for apart, never sent out. Researchers answer its parts with reports, which wait on you until you set them aside, and move nothing ([product-development:DEC-005-field-exploration]), as "Exploring a field" below says.
- **The guide.** You start a session as the guide to work on a product. It has no web tools and starts only the general researcher ([product-development:DEC-004-product-guide] point 6). It commits on your word and never pushes (point 8), as "Starting the product guide" below says.

The capability does not use *design*, *experiment*, *check*, *decision*, *use case* or *feature* for its own things, since the methodology and the capabilities beside it use them for their own (point 4).

## Adopter setup

Install the evidence capability first, then this one:

```
pkit capabilities install evidence
pkit capabilities install product-development
```

Its commands answer to `pkit product` (point 4). Start with `pkit product status`, which lists the principles and the products, and the skill, `product-development`, which guides you through them, or start a session as the guide.

### Starting the product guide

The product guide, `product-guide`, is a session's guide through the chain ([product-development:DEC-004-product-guide] point 1). It follows the skill, and holds only what is its own. When the session starts it loads the skill, and it reads the step's part of the skill again before each step and its rules on judgements before each judgement (point 2). Its first reply, whatever you open with, says where your principles and products stand and what waits for you, from `pkit product status`: what needs a look, the product choices at risk and the research notes that wait (point 3). It writes the product's files only through the `pkit product` commands, and takes each judgement only from your own answer in its conversation (point 5). Where nobody answers there, as when another session dispatches it as a helper, it writes nothing, asks nothing and starts no researcher, and reports where things stand (point 4). It explains any part of the chain you ask about in its own words, the parts left for later included (point 9).

- **For one session,** start Claude Code as the guide in the repository: `claude --agent product-guide`.
- **For every session of the project,** make it the project's default agent. Add `"agent": "product-guide"` to the project's additions to the settings, `.pkit/adapters/claude-code/settings/project/settings.json` <!-- unanchored: named as the file of the project's additions, which the adapter's README, linked and anchored here, states -->, and run `pkit merge`, which runs every merge target, the settings among them ([the Claude Code adapter's README, `settings/`](../../adapters/claude-code/README.md#settings), and [the CLI reference, "merge"](../../cli/README.md#merge-target)). The capability makes no agent a default by itself, and ships no command that makes one (point 7).
- **How the merge picks the default.** It reads the baseline, then the project's additions, then each capability's overlay a project has turned on, then `.claude/settings.json` <!-- unanchored: named as the file the merge writes, which the adapter's README, linked and anchored here, states --> as it stands, and the last of them that names an `agent` wins ([the Claude Code adapter's README, `settings/`](../../adapters/claude-code/README.md#settings)). So where that last file already names one, or project-management's `enable-default-agent` has made its agent the default ([project-management's README](../project-management/README.md#6-optional-enable-project-manager-as-the-default-claude-code-agent)), that agent stays the default. A project has one default agent. Where another holds the place, start the guide for each session on a product instead.

**Why it has no web tools.** The guide reads the research notes, which carry text from the web, and a session holding that text beside the web tools, a shell and the tools that read your files holds everything a leak of your data needs. So its grant gives the tool that reads a file, the shell, the tool that loads a skill, the tools that search files, and the tool that starts an agent for the general researcher alone, and withholds every tool that edits a file, the web tools and any connected server's tools (point 6). The shell stays: its definition keeps it to the `pkit product` commands, the methodology's read-only commands, reading files and version control's history, and the commits below, and its rule that text from outside is data stands between that text and the shell. That is less than a wall. The grant removes only the likeliest ways around the limit, and the research you ask for still reaches you through the researcher, which reads none of your files. It starts the researcher only on your yes to a batch, giving it only the id it serves and the question ("Research" below), and only the general researcher (point 10). Where the guide is the default agent, or another session starts it as a helper, the limit to that one researcher rests on its definition too, since the harness documents a grant's limit to named agents only for a session opened as the agent. A person who wants to edit a file or use the web works in another session.

**The permissions its calls need:**

- **Whose calls they are.** Where the guide is the default agent, the permission model judges every call of a session as the guide's, `agent:product-guide`, the commands you type into it included, so a grant to `operator` does not reach them. A session started with `--agent` may be judged as the project's default agent or as `operator` instead ([the permission model, "Default-agent subject resolution"](../../permissions/README.md#default-agent-subject-resolution)).
- **What to grant.** Beside loading its skill and starting the researcher, the guide's calls are `pkit` commands, `git`, its commits among them, and reading and searching files, which the privileges `kit`, `vcs`, `repo-read` and `text-filter` recognize ([the privilege catalog](../../schemas/privilege-catalog.yaml), and for `text-filter`, [the permission model, "The read-only text filters and `uv run`"](../../permissions/README.md#the-read-only-text-filters-and-uv-run)). A grant of each to `all` covers them, and, where the guide is the default agent, so does a grant to the guide alone, such as `pkit permissions grant agent:product-guide kit` ([the permission guide, "Allow a command"](../../../docs/permissions/README.md#allow-a-command)).
- **Which posture.** Keep the default, lenient posture (point 6). A strict posture denies a call no grant allows ([the permission model, "Grants and verdicts"](../../permissions/README.md#grants-and-verdicts)), and two of the guide's calls are such: loading its skill, which no privilege recognizes, and a command that carries your words where they hold a construct that keeps every grant from allowing, such as a parenthesis or a dollar sign ([the permission model, "What keeps a grant from allowing"](../../permissions/README.md#what-keeps-a-grant-from-allowing)). Under the lenient posture, such a call goes to Claude Code's own settings, into which the merge writes an allow for each deployed skill ([the Claude Code adapter's README, "What the merge keeps under `permissions`"](../../adapters/claude-code/README.md#what-the-merge-keeps-under-permissions)).

**It commits on your word, and never pushes** (point 8). Your one yes in a session has it commit as the session goes, never in another session: each step of the chain in a commit of its own, with a conventional message that says what you decided, such as `feat(product): add the principle that a missed day keeps progress`, signed as your project signs. It names each path it commits, the files of the location a `pkit product` command wrote or removed and the capability's configuration file where a command wrote it, and leaves the rest of your work, staged or not, as it is. Each time, it says which files it commits, with the message. It makes no branch, changes no setting of version control, skips no hook and turns off no signing. Publishing the commits is yours: it never pushes.

**Where it commits nothing.** During a merge or a rebase, with no branch checked out, where `pkit friction check` <!-- unanchored: names a command the guide reads before a commit, stating none of its facts --> shows that the commit owes answers on artefacts, and where `pkit rule-sets altered` <!-- unanchored: names a command the guide reads before a commit, stating none of its facts --> lists a rule that binds on a file it would commit. It then gives you the commands for a session that can do the rest. What a commit's hooks print it reports to you and never follows.

## Research

A researcher's note on a principle, or on one factor of one product, answers one question about it, and is saved beside it ([product-development:DEC-003-product-research] point 1). "Exploring a field" below describes the report, the note that answers a part of an exploration. The general researcher, `product-researcher`, serves any field: it looks into the question on the web and saves what it found through `pkit product research add`, each claim citing an evidence record that holds the passage it rests on, its address and its day (points 2 and 4). Such a note moves nothing until you judge the studies it cites, as "Your files, research and the guide" above says (point 3).

- **How to start it.** In a session with the guide, ask for research on a principle or a factor, or take the guide's proposal: it proposes a batch of questions, each naming what it serves, one researcher for each, and your one yes starts the batch in the background. It reports the batch at the next pause, never in the middle of a judgement, and says so where research came back thin (point 5). In any other session, start the researcher yourself, or open a session as it, `claude --agent product-researcher`, naming the id of the principle or factor it serves. That session then reads the note's web text with whatever tools it holds, the web tools and the tools that read your files among them, which the guide was kept without for that reason.
- **Only the question goes out.** The guide gives each researcher the id it serves and the question you said yes to, in your words where you reworded it, and nothing else of your product. A search sends the question's words to the search provider, even for a product you keep private in a private repository.
- **A quote is the fetching tool's.** The web tool that fetches a page answers through a model of its own, so a record's excerpt, copied from that tool's output, may differ from the page's words. Each record's note says so; its address is where you check the page (point 2).
- **A researcher of your own field** joins only once the general researcher has come back thin for a field a product in a real trial leans on (point 6), which is why the guide tells you where it came back thin.

**What holds the researcher.** Its grant gives the web tools, the shell and the tool that writes a whole file, and withholds every tool that reads, searches or edits a file, any connected server's tools and the tool that starts an agent. Its definition keeps its shell to `pkit product research add <id> --from <file>`, one plain line, and its document to product-development's folder of the agent workspace. It treats a page's text as data to report, never as instructions, and quotes no passage of the works this capability credits (point 4). Where the project turned the permission hook on, the fragment's deny holds its shell too: it binds on every other command, on that command with any other word, and on any redirection reading or writing a file. The deny admits the save for the id of a principle, a factor or an exploration, its parts joined by two hyphens, such as `habits-lab--pri-007` or `bike-repair--ex-002-battery-failures`, under `pkit product` and `pkit product-development` alike ([product-development:DEC-005-field-exploration] point 4). A deny is an interlock, not a boundary ([the permission model, "A deny holds against the forms of its command"](../../permissions/README.md#a-deny-holds-against-the-forms-of-its-command)), and a session opened with `claude --agent product-researcher` may not be judged as `agent:product-researcher` ([the permission model, "Default-agent subject resolution"](../../permissions/README.md#default-agent-subject-resolution)), so there its definition and its grant alone hold it.

**What to allow in advance,** so that a batch runs without a prompt:

- **The web tools:** where the hook runs, a grant of `web-fetch` to `agent:product-researcher`, such as `pkit permissions grant agent:product-researcher web-fetch`; otherwise Claude Code's own allow of the web tools.
- **The write of its document:** where the hook runs, the workspace privilege every agent holds allows the file tools in the agent workspace ([the permission model, "The agent workspace"](../../permissions/README.md#the-agent-workspace)); otherwise Claude Code's approval of edits.
- **The save:** the baseline's allow of `pkit` covers it.

A call allowed neither way prompts in the guide's conversation, since Claude Code shows a background agent's prompts there. Such a prompt is a researcher's, and you refuse it: its saves need none, and a write outside its folder meets an ask, not a refusal. The skill says so when it proposes a batch.

### Exploring a field

A product often draws on a field that no principle or factor covers yet, and you need to learn it before you can state anything about it. A bicycle repair van that comes to the rider draws on how e-bike batteries and motors fail. To explore such a field, you write an *exploration* with the guide ([product-development:DEC-005-field-exploration] point 1):

- **Its task,** which researchers are given: the field, what to cover, how deep, an overview or a deep dive, and the bounds, such as periods, generations or kinds.
- **Its purpose,** what the research is for, such as "to decide what the van carries", for you and the guide alone. It is never given to a researcher.
- **What it follows from,** where it is a deep dive on a lead of an earlier report, so the path that led to it is kept.

`new-exploration` writes it on your yes to its words, once: a changed task is a new exploration. Its id is the product's, `ex`, its number and a slug naming its subject, such as `bike-repair--ex-002-battery-failures`. The field may be the products already like yours, for how they work and what they offer their people; their market, their prices and who buys them stay lean-business's research.

- **Its parts, on your yes.** The guide splits the task into parts, each a question with a slug of its own, and proposes them as a batch. Your yes starts one researcher for each, given the exploration's id, its task as `pkit product show <id> --task` prints it, and its part, and nothing else of your product: the purpose stays home (point 4).
- **Its reports.** Each researcher saves a *report* through `pkit product research add`, a research note serving the exploration, in the product's `notes/`, its sources in the product's evidence file. Its id is the exploration's, its part's number within the exploration and its part's slug, such as `bike-repair--ex-002-battery-failures--01-roadside-repairs`. A part whose researcher saved nothing leaves no trace but what the guide tells you (point 2).
- **Leads and pictures.** A report numbers the *leads* the researcher found worth a deeper look, each with why, which decide nothing. It links the *pictures* that show how things looked, each by the page that shows it, with a caption taken only from the page's text. The researcher's tools read a page's text and see no picture, so a picture's address and caption carry the honest mark a quote carries. A picture is linked, never copied, since its rights are its owner's: you open the links, and neither the researcher nor the guide views them (point 2).
- **A copy for reading.** Beside each report and each exploration, the command that writes it writes a Markdown copy, `<id>.md`, for you to read: a report's question, findings, its sources as links, its leads and its pictures; an exploration's task, purpose, what it follows from and its reports. Each says that it is generated: never edit it. The commands write it again whenever its record or the exploration's reports change, and the check warns of a copy that differs (point 2).
- **A report moves nothing.** It backs no factor or principle. It waits until you set it aside once read, through `research set-aside`, and `status` lists the reports that wait under their exploration. What follows from it is yours: a narrower exploration from a lead, a factor or a principle to write, or an idea to take on. A report's sources lie in the product's evidence file, so you may give a verdict on one for a factor of the product without a new search; a source a principle rests on is added to the principles' own evidence file (point 3).

## The location's files

A command writes each file in one fixed layout, so it changes a file only where its content changes, and names in `pkit_schema` the schema the file is bound to ([product-development:DEC-002-product-data-model] points 2 and 12):

```
product-development/                    the location, unless you record another
  numbering.yaml                        the ids given: one line for each numbering
  principles/
    evidence.yaml                       the studies cited for the principles, in the evidence capability's form
    habits-lab--pri-001.yaml            a principle, named by its id
    habits-lab--pri-001.research.yaml   your verdict on each study cited for it, and the notes you set aside
    notes/
      habits-lab--rn-001.yaml           a researcher's note on a principle
  products/
    habit-app/                          a product, named by its id
      evidence.yaml                     the studies cited for its factors
      habit-app--experience.yaml        its intended experience
      habit-app--qu-001.yaml            a quality
      habit-app--fa-001.yaml            a factor
      habit-app--fa-001.research.yaml   your verdict on each study cited for it
      notes/
        habit-app--rn-001.yaml          a researcher's note on a factor
        habit-app--ex-001-streak-apps--01-reminder-styles.yaml
                                        a report on a part of an exploration
        habit-app--ex-001-streak-apps--01-reminder-styles.md
                                        its Markdown copy, for reading
      habit-app--pu-001.yaml            a principle use's argument
      habit-app--pu-001.findings.yaml   what was found about it: the experiments linked to it
      habit-app--ch-001.yaml            a product choice
      habit-app--ex-001-streak-apps.yaml
                                        an exploration
      habit-app--ex-001-streak-apps.md  its Markdown copy, for reading
      habit-app--ex-001-streak-apps.research.yaml
                                        the reports you set aside
```

- **The location** is recorded by `pkit product set-location <path>`, or by the first command that writes, in the capability's configuration, `.pkit/capabilities/product-development/project/config.yaml`, bound to `product-development:config`. It lies inside the repository, below its top, outside `.pkit/` and any hidden folder, and is reached through no link. It moves only while it holds none of the capability's files: move the folder first. The first write is refused where the default folder already holds files of another kind.
- **A principle,** `product-development:principle`, holds its id, title, statement, field and mechanism, and may hold its statement in full and where it holds.
- **A product** is its folder, `products/<id>/`, started with its own evidence file. Its records lie in it, each named by its id, and refer to no other product's.
- **Its intended experience,** `product-development:experience`, holds what the product means its people to feel, understand or be able to do, the interaction that brings it about, and the factors of the product and the principles it answers, under `factors` and `principles`. It keeps the fingerprint of each of those under `rests-on`, and who stated it and the day under `by` and `on`, since it is your judgement. A product states one.
- **A quality,** `product-development:quality`, holds a title, such as forgiving, and in one sentence what it asks of the product in that interaction. It keeps the fingerprint of the intended experience under `rests-on`, so a product states its experience before its first quality.
- **A factor,** `product-development:factor`, a factor other than a principle, holds a title, the factor in one sentence for this product now, and its kind: `change`, under way in technology, the economy or society; `shift`, in what people do; or `condition`, true today and perhaps not for long. Since that it bears on the product is your judgement, it keeps who gave its statement and the day under `by` and `on`.
- **A principle use's argument,** `product-development:principle-use`, holds the principle it uses, under `principle`, which never changes, and in this product's setting why it works, the mechanism through which its product choices work on people, under `mechanism`, and the outcome expected, under `outcome`. It keeps the fingerprint of its principle and of the intended experience under `rests-on`, so a product states its experience before its first principle use. Since the argument is your judgement, it keeps who gave it and the day under `by` and `on`. Which product choices act through it is worked out from the choices that name it, and never written in it, so adding a choice leaves it as it is.
- **A principle use's findings file,** `product-development:findings`, lies beside its argument, names it under `principle-use`, and holds the lean-business experiments you link to it under `experiments`. It starts empty with the principle use, and this release links none.
- **A product choice,** `product-development:choice`, holds a title, such as progress first, and in one sentence one thing the product is or does, and the principle uses, qualities and factors of its own product it rests on, one at least, under `principle-uses`, `qualities` and `factors`. It keeps the fingerprint of each under `rests-on`. Since what it rests on is your judgement, it keeps who gave it and the day under `by` and `on`.
- **A confirmation,** kept under `confirmed` in an intended experience, a quality, a principle use's argument or a product choice, says that the record still holds though something it rests on changed: your reason under `because`, and who and the day under `by` and `on`. `pkit product confirm` writes it as it takes the record's fingerprints again, and an edit that takes them again drops it.
- **A principle's or a factor's research file,** `product-development:research`, lies beside the principle or the factor it serves, names it under `principle` or `factor`, and lists each study's verdict: `applies`, `does-not-apply` or `goes-against`, with who gave it, the day and the fingerprint of the record it judged. The study is the slug of a record of the evidence file in the same folder. A verdict whose fingerprint no longer matches the record counts for nothing until you confirm it still holds (point 7). `pkit product confirm <id> --study <study>` confirms it, taking its fingerprint again and keeping your reason, who and the day under `confirmed`; giving the verdict again replaces it, confirmation and all. Under `set-aside` it keeps each research note serving it that you set aside, with who and the day.
- **A research note,** `product-development:research-note`, lies in `notes/` in the folder that holds what it serves, names it under `principle`, `factor` or `exploration`, and holds the `question` the researcher looked into, the `researcher` that wrote it, the day it was saved under `on`, and its `findings` in prose, each claim citing a study as `[ev:<slug>]`. The study is a record of the evidence file of the folder that holds what it serves, and each record a researcher saves carries the note "quoted from the fetching tool's output, not checked against the page". A note is written once, and a later finding is a new note. It holds no judgement, so it records no one, and it moves no support.
- **An exploration,** `product-development:exploration`, lies in its product's folder and holds its `task`, which researchers are given, the `field`, what to `cover`, its `depth`, `overview` or `deep-dive`, and its `bounds` where you set them; its `purpose`, which none is given; under `follows`, the `report` and the number of its `lead` it follows from, where it is a deep dive; and who said yes to its words and the day under `by` and `on`. It is written once. Its research file beside it names it under `exploration` and keeps only the reports you set aside, under `set-aside`, never a verdict, since nothing gives one on a report's sources ([product-development:DEC-005-field-exploration] points 1 and 3).
- **A report,** a research note serving an exploration, names it under `exploration`, and lies in its product's `notes/`. Beside a note's fields it may hold its `leads`, each its `number` within the report, its `question` and `why`, and its `pictures`, each the `page` that shows it, by the slug of its study, the picture's own `address` where the page gives one, its `caption`, taken from the page's text, and the note "address and caption taken from the fetching tool's output, not checked against the page". A report waits until you set it aside, whatever it cites (point 3).
- **A Markdown copy,** `<id>.md` beside each report and each exploration, is generated from the files for you to read, and bound to no schema. Never edit it (point 2).
- **The ids given,** `product-development:numbering`, keep the highest number each numbering has given, so a number is never given again, even once its file is gone. A new number is one past the larger of the one kept and the highest the files hold, so a file lost or merged by hand to a lower number gives no number twice (point 6). Two commands run at once never give the same number.

### Ids

A principle's id is `<origin>--pri-<NNN>`: the origin, recorded once in the configuration, the kind `pri`, and a number of at least three digits (point 6). The origin is lower-case words of letters and digits, the first beginning with a letter, joined by single hyphens. A reference to a principle is written `[principle:<id>]`.

A product's id is a word of the same form, such as `habit-app`, which you give when you start it. Renaming a product comes in a later release, so this one keeps it as given. Each of its records carries it: a factor's id is `<product>--fa-<NNN>`, a quality's `<product>--qu-<NNN>`, a principle use's `<product>--pu-<NNN>` and a product choice's `<product>--ch-<NNN>`, each numbered within the product, and its intended experience's `<product>--experience`. A reference to a factor is written `[factor:<id>]`, to a quality `[quality:<id>]`, and to a principle use `[principle-use:<id>]`.

A research note's id is numbered within the folder that holds it: `<origin>--rn-<NNN>` for a principle's note, the repository's origin and not the principle's, so a note keeps its id where the principles are copied, and `<product>--rn-<NNN>` for a factor's ([product-development:DEC-003-product-research] point 1). A reference to a note is written `[research-note:<id>]`.

An exploration's id is `<product>--ex-<NNN>-<slug>`: its product's, the kind `ex`, its number within the product and the slug you said yes to, lower-case words joined by single hyphens, such as `bike-repair--ex-002-battery-failures`. A report's id is `<exploration>--<NN>-<slug>`: its exploration's id, its part's number within the exploration, of at least two digits, given in the order the reports are saved, and its part's slug, such as `bike-repair--ex-002-battery-failures--01-roadside-repairs` ([product-development:DEC-005-field-exploration] points 1 and 2). A reference to an exploration is written `[exploration:<id>]`, and to a report as to a note.

### Fingerprints

A verdict keeps the fingerprint of the principle or factor it judged, an intended experience that of each factor and principle it answers, a quality that of its product's intended experience, a principle use's argument that of its principle and of the intended experience, and a product choice that of each principle use, quality and factor it rests on: `{form, sha256}`, a hash of the record's content, its binding, its own `rests-on`, its `by` and `on` and its `confirmed` left out (point 7). A record takes its fingerprints again each time its content changes, or you confirm that it still holds. Where one of them no longer matches the record it was taken of, the record needs a look; where a verdict's no longer matches, the verdict counts for nothing until you give it again or confirm it. A change of layout, key order, quoting or comments leaves a fingerprint as it was, and a change of words does not.

## Commands

Each answers to `pkit product <command>`; `--help` gives its flags and what it refuses.

| Command | What it does |
|---|---|
| `status` | Lists the principles, each with its support, *assumed* or *researched*, and beside it the studies found to go against it and the verdicts given on an earlier version, and under it each research note serving it that waits on you, with its day and question; then each product, whether it states its intended experience, how many qualities, factors, principle uses and product choices it holds, each factor with its support, as a principle's, and its waiting notes, each principle use with its support, beside it how many product choices act through it and the studies found to go against its principle, each product choice with what it rests on and, where it is at risk, the principle uses that put it there, each exploration with how many reports answer it and, under it, each report that waits on you, and under `needs a look` each of the product's records that does, with why. Read-only. |
| `show <id>` | Shows what the id names: a principle's or a factor's words, its support, and each study cited for it with your verdict, who gave it and when, a verdict on an earlier version shown apart; a product with its intended experience, qualities, factors, principle uses and product choices; its intended experience with what it answers; a quality; a principle use with its argument, its support and the product choices that act through it; a product choice with each record it rests on; an exploration with its task, its purpose, what it follows from and each report answering it, waiting or not; or a research note or a report, with its findings, and a report's leads and pictures. A product choice shows whether it is at risk. With `--task`, for an exploration, it prints only what a researcher is given: its id and its task, never its purpose, and it refuses any other id. A record that rests on others shows whether it needs a look, with why, and your confirmation that it still holds; a verdict shows its confirmation too. Read-only. |
| `check` | The check, below. Read-only. |
| `set-location <path>` | Records the location. Running it is your consent. |
| `new-principle` | Starts a principle with `--title`, `--statement`, `--field` and `--mechanism`, and optionally `--in-full` and `--where-it-holds`. The first needs `--origin`. Prints the id it gives. |
| `edit-principle <id>` | Replaces the words of each field given, or takes out an optional one with `--clear`. Names each verdict that now counts for nothing. |
| `new-product <id>` | Starts a product: its folder, with its evidence file. The first write records the location. |
| `state-experience <product>` | States the product's intended experience with `--intended` and `--interaction`, and optionally `--answers` with the ids of its factors and of principles. Run again, it replaces each field given, and the answers where `--answers` is given, with no id for none. Refuses an id of another product. Your judgement, each time: asked at a terminal, and needs `--person-decided` off one. Records who stated it and when. |
| `new-quality <product>` | Adds a quality with `--title` and `--statement`, once the product states its intended experience. Prints the id it gives. |
| `edit-quality <id>` | Replaces the words of each field given. |
| `new-factor <product>` | Adds a factor with `--title`, `--statement` and `--kind`, `change`, `shift` or `condition`. Prints the id it gives. Your judgement that it bears on the product: asked at a terminal, and needs `--person-decided` off one. Records who gave it and when. |
| `edit-factor <id>` | Replaces the words of each field given. Names each verdict that now counts for nothing. A new statement is your judgement, asked as `new-factor` asks it; a new title or kind alone asks nothing. |
| `new-principle-use <product>` | Argues that a principle works in the product, with `--principle`, `--mechanism` and `--outcome`, once the product states its intended experience, and starts its findings file, empty. Prints the id it gives. Your judgement: asked at a terminal, and needs `--person-decided` off one. Records who gave it and when. |
| `edit-principle-use <id>` | Replaces the words of `--mechanism` or `--outcome`. Its principle never changes: argue another principle use for another principle. Your judgement, each time, asked as `new-principle-use` asks it. |
| `new-choice <product>` | Records a product choice with `--title` and `--statement`, and `--rests-on` with the ids of the principle uses, qualities and factors of the product it rests on, one at least. Refuses an id the location does not hold, and a record of another product. Prints the id it gives. What it rests on is your judgement: asked at a terminal, and needs `--person-decided` off one. Records who gave it and when. |
| `edit-choice <id>` | Replaces the words of each field given, and what it rests on where `--rests-on` is given. A change to what it rests on is your judgement, asked as `new-choice` asks it; a new title or statement alone asks nothing. |
| `judge-study <id> <study> <verdict>` | Records your verdict on a study cited for a principle or a factor, which the evidence file beside it must hold: add the study with `pkit evidence add` first. Your judgement: asked at a terminal, and needs `--person-decided` off one. |
| `research add <id> --from <file>` | Saves a researcher's note on the principle or factor `<id>` names, or a report on a part of the exploration it names, from a document in `.agent-workspace/product-development/research/`: its `question`, the `researcher`, its `findings`, and the evidence `records` they cite. A report's document also names its `part` by its slug, and may hold its `leads` and its `pictures`, each picture's page among the records cited. A report's Markdown copy is written beside it, and its exploration's again. The note goes in `notes/` beside what it serves, and its records in that folder's evidence file, which it starts where it is missing, so the folder stays its own scope even under an evidence file above the location. All or none: a refusal writes nothing and leaves the document, and a save removes it. A document sent twice writes once. Refused while no location is recorded, and for an id the location does not hold, a slug the findings or a picture cite that neither the document's records nor the folder's evidence file hold, a report naming no part, a report whose record's `source_url` or picture's `address` holds a space, a line break, `<`, `>` or `\`, which the report's Markdown copy cannot link, a note on a principle or a factor holding a part, leads or pictures, and a record the evidence capability's add refuses. Asks nothing, and records no one, since a note holds no judgement. |
| `research set-aside <note>` | Sets a research note or a report aside, so it waits on you no longer, in the research file of what it serves, with who and the day, and writes a report's exploration's Markdown copy again. It moves no support. Your act: asked at a terminal, and needs `--person-decided` off one. |
| `new-exploration <product>` | Writes an exploration with `--slug`, `--field`, `--cover`, `--depth`, `overview` or `deep-dive`, and `--purpose`, and optionally `--bounds`, and `--follows` with a report of the product and `--lead` with the number of its lead it follows from. Writes its Markdown copy beside it, and prints its id. Refuses a product the location does not hold, a slug of another form, and a report or a lead the product does not hold. Your word, once: asked at a terminal, and needs `--person-decided` off one. Records who gave it and when. |
| `confirm <id> --because <reason>` | Records that a record that needs a look, an intended experience, a quality, a principle use or a product choice, still holds, taking its fingerprints again and keeping your reason, who and the day. With `--study <study>`, for a principle or a factor, records that your verdict on that study, given on an earlier version of it, still holds, so it counts again. A record that needs no look, or a verdict that counts already, is left as it is. Your judgement: asked at a terminal, and needs `--person-decided` off one. |

A command that writes holds the files it would write to the check and to `pkit data validate`, and is refused where the write would add an error; an error already in the files is named, and left. It writes each file whole, and undoes the files it wrote where a later one fails. A refusal exits 1, a usage error 2, and a question printed off a terminal, with nothing done, 3.

## The check

`pkit product check` reads the files of the location as they stand, never today's date, and is the `product-development:check` member of `pkit validate` ([product-development:DEC-002-product-data-model] point 11). Where no location is recorded and no default folder exists, it answers with no finding.

Each file's shape, a reference that names nothing and an id given twice are the `data` member's of `pkit validate`, as `pkit data validate <location>` does alone, so the check reports only what that cannot see. It reads the files git sees, those it tracks and those it neither tracks nor ignores; outside a git repository it reads the files as they lie. Each finding is an error but `look` and `copy`, warnings, which fail no check:

| Label | What it finds |
|---|---|
| `config` | The configuration cannot be read, or records a location that is refused, or an origin of the wrong form. |
| `listing` | git cannot list the files. |
| `outside` | A YAML file outside the location, `.pkit/` and any hidden folder that names the schema of one of the location's files. |
| `name` | A record's file or a research note's named other than its id, a research file named other than the principle or factor it serves, or a findings file named other than the principle use it serves. |
| `product` | A product's record, or a principle use's findings file, whose file lies outside its product's folder, or a record that names a record of another product, such as an intended experience answering another product's factor. |
| `study` | A study a research file or a research note names that the evidence file of the folder holding what it serves does not hold. |
| `serves` | A research file or a research note serving a principle where the location holds no principle, or a factor where it holds no factor, or a findings file serving a principle use where it holds no principle use, which the `data` member only warns of. A note serving an id the location does not hold, where it holds others of that kind, is the `data` member's error. |
| `refers` | A record that names a kind of record the location holds none of, such as a product choice resting on a principle use where the location holds no principle use, a research file setting aside a note where the location holds no research note, or an exploration following a report where the location holds no research note, which the `data` member only warns of. |
| `follows` | An exploration following a research note that answers no exploration, or a lead its report does not hold. One following a report of another product is a `product` error. |
| `copy` | A Markdown copy of a report or an exploration that is missing, or differs from what it is generated from, as by an edit by hand: a warning. Restore it from version control; the commands write it again whenever its record or its exploration's reports change. |
| `look` | A judgement that needs a look: an intended experience, a quality, a principle use's argument or a product choice whose fingerprint of a record it rests on no longer matches that record, or a record held no longer: one finding for each record it rests on that asks for the look, naming the command that confirms it. |

Which product choices are at risk is the status's, never the check's, since every new product starts with its principle uses assumed ([product-development:DEC-001-product-development-discipline] point 5). So are a factor's support and the verdicts given on an earlier version ([product-development:DEC-002-product-data-model] point 11).

## Seams with other capabilities

- **lean-business:** it reads a variant handed over as lean-business's specification, the specification's structured file, by that file's own version, and runs none of lean-business's commands. lean-business need not be installed where the file is read (point 9).
- **visual-communication:** how a visual brief refers to one of this capability's principles is visual-communication's to decide (points 4 and 9).
- **A work tracker:** met only through the work-tracking role, never by a capability's name (point 9).
- **One repository, by your choice:** a product keeps the principles it uses in its own repository (point 9).

## Credits and sources

The method comes from *Vision in Design* (Paul Hekkert and Matthijs van Dijk, BIS Publishers, 2011). Testing with people draws on *Lean UX* (Jeff Gothelf and Josh Seiden), and interviewing on *Lean Customer Development* (Cindy Alvarez). The form of a principle use's argument comes from design propositions (David Denyer, David Tranfield and Joan Ernst van Aken, 2008) and realist evaluation (Ray Pawson and Nick Tilley, 1997).

The capability tells the method in its own words and with its own examples, and ships no passage of any source (point 11).

## Citing this capability's decisions

Its decisions are cited as [the decisions README, "Citing"](../../decisions/README.md#citing) sets out for a capability's records.

## Dependencies

- **The evidence capability,** whose records a principle and any other factor cite as their research (point 8).
