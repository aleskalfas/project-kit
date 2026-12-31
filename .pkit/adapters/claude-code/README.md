---
reader: user
kind: reference
pkit:
  friction:
    anchors:
      path:
        - .pkit/adapters/claude-code/*.sh
        - .pkit/adapters/claude-code/*.py
        - .pkit/adapters/claude-code/settings/core/**
        - .pkit/adapters/claude-code/settings/project/settings.json
        - .pkit/adapters/claude-code/harness-support.yaml
        - .pkit/adapters/claude-code/permission-enforcement.yaml
        - .pkit/adapters/claude-code/session.yaml
        - .pkit/adapters/claude-code/tool-access.json
        - .pkit/adapters/claude-code/harness-permissions.json
        - src/project_kit/visibility.py
        - .pkit/permissions/decide.py
        - .pkit/permissions/projection.py
        - .pkit/schemas/privilege-catalog.yaml
        - src/project_kit/permissions.py
        - .pkit/rules/core.md
        - .pkit/schemas/harness-requirements.yaml
        - .pkit/schemas/harness-permissions.schema.json
        - .pkit/agents/tool_access.py
        - .pkit/agents/definition_source.py
        - .pkit/agents/overlay_values.py
        - .pkit/agents/agent_categories.py
        - .pkit/cli/install-pkit.sh
      record:
        - COR-002
        - COR-004
        - COR-005
        - COR-007
        - "COR-013#7"
        - "COR-013#8"
        - COR-016
        - COR-017
        - COR-020
        - COR-026
        - COR-028
        - COR-047
        - COR-070
        - COR-074
        - COR-075
        - "COR-079#2"
        - "COR-079#3"
        - "COR-079#4"
        - "COR-079#5"
        - "COR-079#6"
        - ADR-002
        - ADR-004
        - ADR-005
        - ADR-009
        - ADR-014
        - ADR-025
        - "ADR-027#8"
        - ADR-034
        - ADR-052
        - ADR-060
        - ADR-066
        - ADR-073
        - ADR-076
        - ADR-085
        - ADR-086
        - ADR-087
        - "ADR-090#3"
        - "ADR-090#4"
        - ADR-095
        - ADR-099
        - "ADR-100#5"
        - "ADR-100#6"
        - "ADR-100#9"
        - "ADR-100#11"
        - ADR-102
        - ADR-103
        - ADR-105
        - ADR-107
        - ADR-110
        - ADR-118
        - ADR-120
        - "ADR-122#1"
        - "ADR-122#5"
        - ADR-123
        - "ADR-124#1"
        - "ADR-124#2"
        - "ADR-124#5"
        - "ADR-124#6"
        - "ADR-124#9"
        - "ADR-125#1"
        - "ADR-125#2"
        - "ADR-125#3"
        - "ADR-126#5"
        - "ADR-130#2"
        - "ADR-130#7"
        - ADR-132
        - "project-management:DEC-029"
        - "project-management:DEC-030"
        - "project-management:DEC-068"
        - "project-management:DEC-081"
        - "project-management:DEC-084"
      artefact:
        - .pkit/lifecycle/component-registry.md#uninstall-origin-aware-removal-cor-031-d4
        - .pkit/capabilities/project-management/README.md#starting-the-fixers--fix-drift
      source:
        - claude-code-hooks
        - working-run-probe
        - empty-agent-tools-runs
        - agent-receives-trial
        - confined-run-temp-probe
        - confined-run-temp-sockets
        - sign-in-transcripts-probe
        - sign-in-both-forms-probe
        - claude-code-env-vars
        - claude-code-changelog
        - claude-code-claude-directory
        - claude-code-privacy-plugin
---

# Claude Code adapter

Translates kit content for the [Claude Code](https://docs.claude.com/en/docs/claude-code/) harness. This adapter is what makes a project-kit-adopting project usable from Claude Code — sets up its permissions and deploys its skills and agents.

## What this adapter ships

```
.pkit/adapters/claude-code/
├── README.md                          # this file
├── settings/
│   ├── core/settings.json             # kit baseline — universal allows + denies, and the start hook's registration
│   └── project/settings.json          # adopter's project-specific additions
├── merge-settings.sh                  # merges the settings baseline + project additions into .claude/settings.json
├── merge-claude-md.sh                 # ensures root CLAUDE.md loads every layer's rules via @-includes
├── deploy-skills.sh                   # creates .claude/skills/ symlinks pointing back at .pkit/skills/
├── deploy-agents.sh                   # writes resolved agent copies into .claude/agents/
├── undeploy-capability.sh             # removes one capability's deployed skills from .claude/
├── _resolve_agent.py                  # resolves one agent: overlay placeholders, model and effort, tool access, storyboard paths, the workspace sentence
├── _agent_reach.py                    # the resolver's words and entry for the agents a grant reaches through a category
├── _agent_candidates.py               # the resolver's question to `pkit` which agents may be chosen, and its time limit
├── run-agent.py                       # the agent runner: starts one agent in Claude Code for `pkit agents run`
├── _sign_in.py                        # the runner's reading of the harness's sign-in: its routes, their means, and the declaration of confirmed means
├── _sign_in_links.py                  # that module's search of a sign-in folder for the links that lead out of it
├── _sign_in_transcripts.py            # what keeps the harness's session transcripts from a working run's programs
├── _carried_rules.py                  # the runner's check of the operational rules a run carries, and how it ends the agent's instructions with them
├── _run_stream.py                     # the runner's reader of a run's stream: the start report, the result, and what ends the run at once
├── _run_answer.py                     # the runner's answer: how a run ended, or why it was refused
├── _harness_release.py                # the runner's reading of the harness: where it lies, its release, and the plugins built into that release
├── _harness_start.py                  # what the runner starts the harness with: the command line's closed set of flags, and the person's variables a run keeps
├── _held_settings.py                  # the settings of a run that loads no settings file: what they always hold, the denies they carry, and the harness's schema of them
├── _looking_run.py                    # the runner's looking form: what it holds a looking run to, how it starts one, and its check of what the run did
├── _temp_link.py                      # the short link the runner gives the harness a confined or a working run's temp folder by
├── _shared_folders.py                 # the folders a confined run's shell is denied: the person's checkout, and those where other programs or people leave files
├── probe-confined-run.py              # the probe of the runner's confined form; a person runs it, never a test
├── _instruction_probe_*.py            # the parts by which that probe checks what a run's instructions hold
├── _confined_probe_planted.py         # the files that probe plants where the run's shell must read none, and what it saw of them
├── _confined_probe_reader.py          # the part that probe copies into its run, which reads files by paths no command names
├── _confined_probe_processes.py       # the part that probe copies into its run, which tries Python's `multiprocessing`, and the fact on it
├── _confined_probe_kernel.py          # the memory segment and the message queue that probe makes, and the reading of them it copies into its run
├── _probe_ending.py                   # the part that has that probe clear up as it ends, on a stop signal too
├── probe-run-lock.py                  # the probe of a run's lock and of the boot the backbone gives; a person runs it, and it starts no agent
├── probe-session.py                   # the probe of the session a command runs in and of a recorded process; it starts a session only with `--start-claude`
├── _session_probe_*.py                # the parts that probe is built from
├── _probe_places.py                   # what the two probes above share: their commands' files, their calls of `pkit` and their table
├── probe-messaging.py                 # the probe of messaging between sessions; a person runs it, never a test
├── probe-reviewer-clone.py            # the probe of a reviewer's run in its own clone; a person runs it, never a test
├── probe-sign-in.py                   # the probe of how a run's programs reach the harness's sign-in; a person runs it, never a test
├── _sign_in_probe_*.py                # the parts that probe is built from, `_sign_in_probe_inside.py` the one it copies into each run
├── probe-agent-start.py               # the probe of whether a grant holds an agent to the agents it names; a person runs it, never a test
├── _start_probe_*.py                  # the parts that probe is built from
├── probe-guarded-folder.py            # the probe of what keeps agents out of `.pkit-local/guarded/`; a person runs it, never a test
├── _guarded_probe_*.py                # the parts that probe is built from: its scratch project, and the facts it judges
├── _scripted_model.py                 # that probe's stand-in for the model, which makes the calls the probe lists
├── tool-access.json                   # Claude Code's keys for an agent's tool access, its names' forms, the built-in tools it knows, the withheld entries it admits, and the tools that start an agent
├── harness-permissions.json           # the committed files Claude Code takes permissions from, and which of their parts allow, ask or deny
├── harness-support.yaml               # how far Claude Code meets each harness requirement the core declares
├── permission-enforcement.yaml        # which permission dimensions this harness realizes, and via which layer
├── session.yaml                       # how a command finds its Claude Code session, the session's process and its messaging address
├── permission-hook.py                 # the PreToolUse enforcement hook (registered by `pkit permissions enable`)
├── _guarded_folder.py                 # the hook's guard on `.pkit-local/guarded/`, where the clones that judge a change lie
└── session-start-hook.py              # the start hook: the workspace sentence at each session's and subagent's start, and the install script where no pkit is on the PATH
```

### `settings/`

The kit's permissions story for Claude Code — what allows and denies are pre-configured in adopters' `.claude/settings.json`. Two halves per the universal area pattern (COR-005):

- **`core/settings.json`** — kit baseline. Universal allows (`gh`, `git`, `ssh`, common UNIX tools, kit-shipped script execution, agent-tool allows, `Skill(update-config)`) and universal safety denies (`git push --force` variants, `git reset --hard`, `rm -rf` family, `sudo`). It also carries the *native locks* on the commands the decision core locks (ADR-095 point 4, ADR-099 point 1): an `ask` on each plain form of a command that changes what judges later calls, and a `deny` on naming a folder where the hook puts no ask, each for the shell tool and the PowerShell tool alike. They are derived from the catalog's `locks` by `projection.native_locks()`. And it carries `Edit(/.pkit-local/guarded/**)`, the native deny beside the hook's guard on the clones that judge a change (*Live permission enforcement* below). The discriminator is "would every project-kit adopter benefit?" The baseline also registers the start hook under the top-level `hooks` key (*The agent workspace* below).
- **`project/settings.json`** — adopter's project-specific additions on top of the baseline (language tooling, enterprise hosts, project-specific paths). Adopters typically add allows here; denies stay in the kit baseline.

The file Claude Code actually reads is the adopter's `.claude/settings.json`, merged from these two by `merge-settings.sh`, which `pkit init`, `pkit sync` and `pkit merge` run (COR-002 / COR-004). See **How adopters use this adapter** below.

Top-level keys outside `permissions` (e.g. `agent`, `model`) in either `core/settings.json` or `project/settings.json` flow through to `.claude/settings.json` with last-write-wins precedence (project overrides core; an existing adopter entry overrides both). Keys under `permissions` merge as **What the merge keeps under `permissions`** below says.

**Ownership modes (COR-002 authoritative-region tier).** By default (`ownership_mode: additive`) the merge is append/union/baseline-enforce — it only ever *adds* to `permissions` and re-asserts the safety denies, never removing adopter entries. Under `ownership_mode: managed` (set via `pkit permissions mode managed`), the realizer **owns the `permissions` region** and regenerates it **wholesale** from its model projection: the merge replaces `.permissions` with the projection supplied per-run (via `$PKIT_MANAGED_REGION_FILE`, written by `pkit permissions apply`) instead of unioning it, so a grant removed from the model vanishes (drift heals down to empty) — everything *outside* `.permissions` stays byte-for-byte adopter-owned. This needs no in-file markers and no strip-logic: `permissions` is already stripped from every source and recomputed each run, so managed mode only swaps the *source* of that recompute. The owned region is the fixed realizer constant `.permissions` (the hook rides the separate top-level `hooks` key); the gate is the `ownership_mode` config flag, never file-presence, so a stray region file can't reactivate managed behaviour. Managed mode only replaces when a projection is actually supplied: a plain `pkit sync` in managed mode with no projection in hand falls through to the additive default (it never blanks the region). *(The `apply` realizer that generates the projection is a later increment; this section documents the merge-primitive tier it builds on.)*

**Capability-contributed overlays** (per [project-management:DEC-030]). Installed capabilities can ship per-harness overlay templates and adopter-toggled live overlays under `.pkit/capabilities/<cap>/adapters/claude-code/overlay.template.json` (core-owned) and `.pkit/capabilities/<cap>/project/adapter-overlays/claude-code.json` (adopter-owned). `merge-settings.sh` walks manifest-registered capabilities; each capability whose adopter-owned overlay file is *present* contributes its top-level keys into the merge chain between `project/settings.json` and the existing target. The opt-in flow is the capability's own `enable-*` / `disable-*` CLI subcommand pair; for project-management, see `pkit project-management enable-default-agent`. Overlay `permissions` keys are reserved — silently stripped at merge time so overlays cannot influence any key under `permissions`.

### `merge-claude-md.sh`

Ensures the adopter's root `CLAUDE.md` loads every layer's rules via Claude Code's `@<path>` include mechanism, in the order of their layers: core's (`@.pkit/rules/core.md`), the capabilities' rules index (`@.pkit/rules/capabilities.md`), which imports each installed capability's `rules.md`, and the project's (`@.pkit/rules/project.md`). Per the COR-002 merge contract (insert-if-absent / create-if-none posture), core's include and the index's line are kept present, each inserted wherever it is absent, and the project's include is inserted only together with core's ([ADR-076](../../../tech-docs/architecture/decisions/ADR-076-capability-rules-index.md) point 3):

- **No CLAUDE.md:** creates a minimal one with an H1 and the three `@`-includes.
- **CLAUDE.md without core's include:** inserts only the lines the file does not hold, keeping the three in their order, so none stands twice. Where the file holds the index's line, core's include goes directly before it, and the project's include, if absent, directly after it. Where it holds the project's include alone, core's include and the index's line go directly before it. Where it holds none of the three, inserts them after the first H1 outside fenced code (per core.md rule 13's authoring convention — included sections must nest under the host's heading, not appear at line 1). If no H1 is found, prepends a minimal header + includes above the existing content.
- **CLAUDE.md with core's include but not the index's line:** inserts `@.pkit/rules/capabilities.md` directly after core's include. A project that removed its `project.md` include does not find it back.
- **Core's include only in fenced code or a code span,** where Claude Code imports nothing: inserts nothing and reports it (`refused`), naming the file. Move the include out of the code, and the next sync inserts the index's line after it.
- **CLAUDE.md with both:** no-op (idempotent).

A file holds a line when one of its lines is exactly the line once the spaces and tabs around it are trimmed and a CRLF ending is read as `\n`, outside fenced code. A mention in a code span, in a fence, or inside a longer token does not hold it. `pkit validate` reads the line by the same definition.

Every write goes through the file: the new content is written into the existing `CLAUDE.md`, never moved over it. A `CLAUDE.md` that is a link keeps its link, and the lines reach the file it links to. Its mode stays, and a file whose lines end in CRLF gets its new lines in CRLF too. Adopter content is never clobbered.

The primitive reads `CLAUDE.md` alone. A project that moved core's include into a file `CLAUDE.md` imports, such as `AGENTS.md`, finds core's include and the index's line added to `CLAUDE.md` as well. In a repository holding only `AGENTS.md`, the primitive creates a `CLAUDE.md`, which Claude Code reads in place of `AGENTS.md`. That is left for a follow-up.

`merge-claude-md.sh` is an adapter primitive: `pkit init` and `pkit sync` invoke it (alongside `merge-settings.sh`, `deploy-skills.sh`, `deploy-agents.sh`) so the wiring is maintained automatically. Running it by hand is always safe.

### How the capabilities' rules reach a session (`loaded_rules:`)

The adapter's `package.yaml` declares how Claude Code reaches each installed capability's loaded file (ADR-076 point 4):

```yaml
loaded_rules:
  entry: "@{file}"      # the index's line for one capability's rules.md, read from the index's folder
  host: CLAUDE.md       # the file that reaches the index
  line: "@{index}"      # the line it keeps, read from the host's folder
```

The backbone renders `.pkit/rules/capabilities.md` from it, one `@../capabilities/<name>/rules.md` per registered capability that ships a loaded set, and `pkit validate` checks the index, the line and core's include, `@.pkit/rules/core.md`, against it. A capability's rules then reach a session by the route core's do, two imports from `CLAUDE.md`, so they load in exactly the sessions core's load. The index's syntax enters the backbone only as this data: `@` is the token a loaded set may not write outside code.

### `deploy-skills.sh`

Walks `.pkit/skills/{core,project}/` and creates relative symlinks at `.claude/skills/<name>/` so Claude Code can discover and load the skills. Idempotent; safe to re-run; skips non-kit-managed content under `.claude/skills/`. Per COR-005's adapter pattern, this is the Claude-Code-specific deployment for the harness-agnostic skill content stored at `.pkit/skills/`.

**Capability skills: registered capabilities only.** A capability's `skills/` folder deploys when the capability is registered in `.pkit/manifest.yaml`, not because its directory sits under `.pkit/capabilities/` — a capability unregistered in place (an incubated one, or one in the methodology's source repository) keeps its subtree on disk, and its skills must stop deploying all the same. On a name collision the project's skill wins, then core's, then a registered capability's (the first by name).

**A suspension is named on each run** ([COR-074](../../decisions/core/COR-074-suspensions-named.md)). Where a file of the project's keeps out a skill that core or a registered capability ships, the run prints a `suspended` line for each shipped file it leaves out:

```
  suspended  .pkit/skills/core/decision-author.md (replaced by .pkit/skills/project/decision-author.md)
  suspended  .pkit/skills/core/release-notes.md (replaced by .claude/skills/release-notes/SKILL.md, a file the deploy did not make)
```

- **A file the deploy did not make** at `.claude/skills/<name>/SKILL.md` keeps a shipped skill out too, and takes the same line, as the second shows. It is no suspension, since that place is the deploy's.
- **The count:** the run ends with a note of how many shipped skills it suspended, and how to deploy one again.
- **A report, not a warning:** the line asks for no mend, and the run still exits 0.
- **Not a suspension:** core's skill over a capability's, which leaves out no file of the project's.

**Stale removal.** Each run removes a deployed skill whose name no longer resolves — its source gone, or its capability no longer registered — so the deploy after an unregister drops that capability's skills. It also removes a deployed sub-procedure link the winning source no longer has. Only the deploy's own entries are removed — symlinks into `.pkit/skills/` or `.pkit/capabilities/`; a real file or directory, or a symlink pointing elsewhere, is adopter content and is left alone.

A listed skill whose canonical file doesn't resolve — most commonly a composite skill folder mid-build (per COR-020): sub-procedures present but no `<name>/<name>.md` dispatcher yet — is **skipped loudly** (a `skipped` status line naming the skill and defect, plus a remediation hint), not treated as fatal. The rest of the skills deploy and the run exits 0 with an end-of-run summary. This is deliberate: one half-built incubated skill must never abort a whole-project `pkit sync`/`upgrade`. `deploy-agents.sh` applies the same degrade-loudly discipline to an agent folder with no canonical `<name>/<name>.md` (and to an overlay category left undefined in a **hard** channel — `owns`/`needs`/`answers`/`reads.paths`/`reads.records`; a category referenced *only* via `reads.patterns` is an optional read per [ADR-052](../../../tech-docs/architecture/decisions/ADR-052-optional-read-category-empty-tolerance.md), whose absence drops the item and still deploys the agent; a *bare* optional key — present with no value — deploys the same way but prints a `warning` status line naming it).

### `deploy-agents.sh`

Writes each kit-shipped agent as a **resolved copy** at `.claude/agents/<name>.md` — copies, not symlinks, because the source carries overlay placeholders the deploy substitutes (the agents README, "Deploy mechanics"). `_resolve_agent.py` resolves one agent: it substitutes the `<category>` placeholders from `.pkit/agents/project/overlay.yaml` and carries the agent's execution policy into the deployed front matter. The resolver ends the agent's body with the workspace sentence (*The agent workspace* below).

**What a running agent receives** ([project-kit#1731](https://github.com/aleskalfas/project-kit/issues/1731)). The deploy writes the paths the overlay names into the copy's front matter, but a running agent does not receive the front matter. A recorded trial showed this on macOS, in Claude Code 2.1.332, with Claude Opus 5.5 at effort `xhigh`: the agent set neither, so it took the session's. The trial ran 30 runs of the deployed `software-engineer` in a scratch project with project-management and software-engineering installed. It started the agent in each of three ways:

- **As a helper:** a session started it with its Agent tool.
- **As a session's own agent:** `claude --agent software-engineer`.
- **As an unattended run:** the agent runner below, in its unconfined form, as `pkit agents run` starts it.

In each way the agent's instructions held the copy's body, with `<project-conventions>` as its author wrote it, down to the workspace sentence. They held no line of the front matter, so not the path the deploy wrote under `reads.patterns`. The agent's first message held the instructions of the user's and the project's `CLAUDE.md`, with the rule files they include, and the brief. Three runs, one in each way, asked the agent what it had been given, with no tool. Each answered that it saw only the placeholder and no front matter, and the system prompt each run's transcript recorded agrees.

The other 27 runs gave the agent one small coding task. The project's corpus held three rules that no agent follows unless it reads them:

- **With the overlay naming the corpus,** 9 of 9 runs, three in each way, followed all three rules. Each searched the project for `project-conventions` and read the overlay. A pilot run did the same, and so did two runs with the corpus moved into a hidden folder.
- **With the overlay naming no corpus,** having no key for it, 9 of 9 runs, three in each way, said in their report that the project names no conventions, and followed none of the rules, though the file was still there. Their instructions were the same as with a corpus named. Each read the overlay to tell, and seven read their own deployed copy too. Each named the file in its report, as one the overlay does not name.
- **With the project's `CLAUDE.md` naming the corpus,** the path was in the agent's first message, and each run read the corpus before it read the overlay. Three runs, one in each way, had the overlay name it too, and three had the overlay name none; all six followed the rules.

So in that harness an agent reaches the corpus its overlay names only by finding the overlay itself, or by a line in the project's instructions. A path the deploy writes into the front matter alone does not reach it, unlike what the Implications of [ADR-052](../../../tech-docs/architecture/decisions/ADR-052-optional-read-category-empty-tolerance.md) expected. So the deploy now states the overlay's values in the body ("The statement" below).

**The statement** ([COR-075](../../decisions/core/COR-075-agent-told-overlay.md), [ADR-110](../../../tech-docs/architecture/decisions/ADR-110-overlay-statement-deploy.md)). The resolver opens each copy's body with what the overlay gives each category the definition names: a sentence that tells the agent how to read it, the mapping from each category to its values as JSON in a fenced block, and a request to report, in one line of its own that starts `Overlay values not used:`, a value it needed and could not use. `[]` is a category the overlay names with an empty list, and `null` one it names nothing for. A definition that names no category gets no statement. The mapping is made from the definition and the overlay alone, each value read by the agents area's reader of overlay values, `.pkit/agents/overlay_values.py`, as the text the overlay writes. A character that could hide or turn text, such as a line break or a bidirectional override, is written as `\uXXXX`, and the fence is longer than any run of backticks a value holds. An entry written as a list or a mapping, and a null within a list, is warned of on a `warning` line, `overlay value …; deployed.`, and the agent deploys. An overlay that does not read, such as one holding a key twice or whose `overrides` is no mapping, changes no copy: each name is told in an `error` line, naming why. The runner passes the same body, so its runs get the same statement.

**An agent the project chose** ([COR-079](../../decisions/core/COR-079-agent-grant-from-point.md), [ADR-124](../../../tech-docs/architecture/decisions/ADR-124-agent-point-candidates.md)). A definition may grant `Agent(<product.sketcher>)`, where the category stands for the one agent the project appointed. The agents area's check says which agent that is, or why none ([the agents README, "A grant that names an agent category"](../../agents/README.md#a-grant-that-names-an-agent-category) <!-- unanchored: points the reader on to a page that anchors this one, so an anchor back would make a cycle -->). The resolver writes what the check answers:

- **One entry.** A tool that starts an agent gets one entry, which names every agent the grant gives, the chosen ones last. Say a guide grants `Agent(product-researcher)` and `Agent(<product.sketcher>)`, and the project chose `quick-sketcher`. Its copy grants `Agent(product-researcher, quick-sketcher)`. So nothing rests on how Claude Code reads one tool given twice.
- **None for the category,** where the project chose nobody or a part of the check fails. The agent deploys with the rest of its grant. Where a part fails, a `warning` line names the category and why.
- **Never the tool whole.** A grant that gives `Agent` whole beside a category is written with the agents it names alone, and a `warning` line says so. Whole, the tool would start any agent.
- **What the running agent is told.** After the overlay's values, the statement shows each category with the agent the grant reaches, or `null` and the reason. It says that `pkit agents appoint` appoints another, on the person's yes.
- **Which `pkit` it asks.** For a category the project chose an agent for, the resolver runs `pkit agents candidates`, the first `pkit` on its `PATH`. Its questions take at most 30 seconds together. Where none answers, or `PKIT_NO_CANDIDATES` is set, the check cannot tell, and the category gets no entry until a deploy whose question is answered.

**Which definition is the agent** ([ADR-087](../../../tech-docs/architecture/decisions/ADR-087-agent-definition-picker.md)). The deploy keeps no order of its own. The resolver's `--plan` entry asks the agents area's picker, `.pkit/agents/definition_source.py`, which definition of each name is the agent, and the deploy writes that one: the project's, else an installed capability's, the one the project chose, else the first by name in code-point order, else core's. The agents README, "Name-collision precedence", states the rules.

**A suspension is named on each run** ([COR-074](../../decisions/core/COR-074-suspensions-named.md)). Where a file of the project's keeps out a definition that core or an installed capability ships, each run prints a `suspended` line naming both files, and a closing count, as `deploy-skills.sh` does. The project's file is its own definition of that name, which is the agent whether the deploy writes it or refuses it. A `.claude/agents/<name>.md` without the deploy's mark keeps a shipped definition out too, and takes the same line. The deploy reads the shipped files from the resolver's plan, whose `definition` lines name each file of each definition that counts, so one the picker does not count, such as a capability's the project skipped, is not named.

**The mark.** Each copy's front matter opens with the deploy's mark line, then the definition the copy was written from (`# pkit-definition:`), the digest of the text read (`# pkit-digest:`), the tool access read from it (`# pkit-tool-access:`), the mapping the statement states, as one line of compact JSON (`# pkit-overlay:`), and what the check gave for each agent category (`# pkit-agent-categories:`). The deploy removes every marked copy that is not the agent's: one written from another definition, or of a name with no agent or that no place ships. So once a capability is unregistered, the next deploy removes its copies and writes the definition that now wins for each name. A name whose records the picker cannot read is told in an `error` line, and the deploy writes and removes nothing for it, and still exits 0, so the lifecycle command goes on and `pkit validate` holds the error. A file without the mark is never written over; where it takes a name a place ships, the harness may run it in the agent's place, and the run says so.

**A refused agent stays the agent.** No other definition stands in for it (COR-013 point 8). Refused for a cause other than its tool access, such as an overlay category the project has not set or a front matter that names another agent, the copy written before from the same definition stays only where all four hold: the tool access its mark records gives nothing the current text's does not; the mapping its mark records is what the overlay gives each recorded category now, compared as text; each value it records passes the ownership module's check of write grants (ADR-110 point 5); and its mark records, for each agent category the current text names, the agent the check gives now (ADR-124 point 6). The deploy then says it is not of the current text. Otherwise that copy is removed, the `removed` line naming why, and so is the copy of a place that holds both layouts of the name. A copy deployed before the statement records no mapping, so the first deploy after the upgrade that refuses its agent's text removes it.

**Model and effort** (#1047). Claude Code reads a `model:` and an `effort:` key from an agent definition's front matter (verified against Claude Code 2.1.283: `effort` takes `low`, `medium`, `high`, `xhigh`, `max`, or an integer; `model` takes `inherit`, an alias or a full model name). The resolver writes both under those names, taking each from the overlay's `overrides.<agent>.model` / `.effort` when set, else from the agent's front matter. It writes **nothing** for an absent or `inherit` value — so a shipped agent that sets neither deploys exactly as before, and the harness default applies: a dispatched agent inherits its caller's model and effort. A value outside the accepted set (the named effort levels only; the integer form is not part of the methodology's vocabulary) is not written: the agent still deploys, inherits, and the run prints a `warning` line naming the value. The accepted values, the precedence and the `pkit agents` report are specified in the agents README, "Model and effort".

**Tool access** ([ADR-085](../../../tech-docs/architecture/decisions/ADR-085-agent-tool-access.md), [ADR-086](../../../tech-docs/architecture/decisions/ADR-086-tool-access-reader.md)). The resolver reads the agent's tool access through the agents area's reader, `.pkit/agents/tool_access.py`, and writes its answer in Claude Code's keys: a grant as `tools`, a withheld list as `disallowedTools`, and no key for an agent that names neither. Each is written as a list of whole entries with their arguments, never as the author wrote it, and an empty grant as an empty list, which gives no tools. The list stands on one line, however long, since the reader takes a list on one line alone. Whether an agent is refused, and for which cause, is the answer of the agents area's one test of a deploy's refusal ([the agents README, "A grant that names an agent category"](../../agents/README.md#a-grant-that-names-an-agent-category) <!-- unanchored: points the reader on to a page that anchors this one, so an anchor back would make a cycle -->).

**Its declaration of tool access,** `tool-access.json`, holds Claude Code's terms as data ([the adapters README, "What an adapter declares as data"](../README.md#what-an-adapter-declares-as-data)). Its `keys` map the methodology's keys to Claude Code's, and the resolver and the runner both read them. It is at version 2, which names the tools that start an agent, `Agent` and its older name `Task`. Each was measured to be narrowed to one agent and to several, in the forms `Agent(a, b)` and `Agent(a,b)` ("Harness support" below). Beside what the reader refuses (the agents README, "Tool access"), the reader refuses by this declaration what Claude Code cannot enforce or translate, for the resolver, the runner and `pkit refs validate` alike:

- **A withheld name it does not know** as one of Claude Code's built-in tools, since a misspelt name would withhold nothing. The names it knows are the declaration's `known_tools`: the tools Claude Code 2.1.319 offered an agent in the runs measured for [project-management:DEC-068-session-agent-tools], and the names an earlier release or a session with nobody attending gives some of them. They are written by hand until [project-kit#2949](https://github.com/aleskalfas/project-kit/issues/2949) decides whether its table writes them. Until then, a definition that must lose a tool the list lacks grants its tools instead.
- **A withheld entry Claude Code was not measured to withhold:** one with an argument, or an MCP server's tool. Only a whole built-in tool, named without an argument, was measured to leave an agent's view ("Harness support" below), and the declaration's `withheld_admits` admits only that.
- **A tool's name in a form Claude Code does not take,** by the declaration's `name_forms`. A built-in tool's name starts with a capital letter and holds only letters and digits, such as `Read`. An MCP server's is `mcp__<server>`, and one of its tools' `mcp__<server>__<tool>`, with no argument after it.
- **`disallowedTools` beside `withheld`.** The definition names the tools it is withheld in `withheld` alone.
- **Agents named in a form nobody measured,** such as `Agent(a | b)`, since Claude Code could let the agent start any (COR-079 point 5).

An agent refused for its tool access is not deployed. The deploy prints it `skipped`, with the cause. Where the copy an earlier deploy wrote carries the mark, it removes that copy, prints it `removed`, and says to mend the definition and run the deploy again, since the copy may give tools the definition no longer gives (COR-013 point 7). The run ends with the count refused. A file at the copy's path without the mark is the project's, and is left as it is. Where the tree lacks the reader or the check, or the adapter a declaration of tool access the reader reads, the deploy skips the agent, keeps its earlier copy, and says to run `pkit sync`.

**A tool's name alone, denied in a project's settings,** such as `"deny": ["WebFetch"]` in `.claude/settings.json`, removes that tool from every session, and so from every agent, whatever its tool access. A per-agent difference is made in the agent's tool access, never in the project's denies ([ADR-004](../../../tech-docs/architecture/decisions/ADR-004-autonomy-intent-confinement.md) point 1).

**Precedence with `review-pr --effort`.** A run-time effort resolved by `review-pr` (the project-management capability's `--effort` flag, `PKIT_REVIEW_AGENT_EFFORT`, or `review.agents.effort`) wins over the agent's deployed `effort:` — a run-time knob over a declaration. `review-pr` passes the value to the reviewer's run, and the agent runner (`run-agent.py`, below) passes it as the reviewer session's `--effort`, the harness's session-level setting (the same shape by which a `--model` flag wins over an `--agent`'s `model:`). When `review-pr` resolves none it passes nothing, and the deployed value applies.

**Storyboard references** (#1101). An agent that drives scripted scenarios declares its storyboards (COR-016) in `storyboards:` and cites them in its body. The source names a storyboard by its bare sibling filename (`storyboard.md`), which stays right wherever the agent's folder lives — core, project or a capability. The deployed copy lives in `.claude/agents/`, where that name resolves to nothing, so the resolver rewrites each entry naming a file beside the source to the storyboard's project-root-relative source path, in the list and wherever the body cites the entry as a whole path; the runtime reads the storyboard from there with its `Read` tool. An entry already written as a source path deploys unchanged. The convention is stated in the agents reference's `storyboards.md`, "Frontmatter declaration".

### `undeploy-capability.sh`

`undeploy-capability.sh <capability-name>` removes one capability's deployed skills from `.claude/` — the inverse of `deploy-skills.sh`, for that capability alone. The lifecycle runs it when it unregisters a capability whose subtree stays on disk (an incubated capability's uninstall, or any capability's in the methodology's source repository). `deploy-skills.sh` drops those skills as well, since it deploys only a registered capability's skills ("Stale removal" under `deploy-skills.sh` above). Skills keep this step until [project-kit#2956](https://github.com/aleskalfas/project-kit/issues/2956) decides their rules, as the Implications of [ADR-087](../../../tech-docs/architecture/decisions/ADR-087-agent-definition-picker.md) say. The lifecycle passes the capability's name and knows nothing of `.claude/` (the adapters README, "Primitives the lifecycle calls").

It removes a skill only: a `.claude/skills/<skill>/` whose `SKILL.md` is the relative symlink `deploy-skills.sh` writes into `.pkit/capabilities/<name>/`. Every symlink in that folder pointing into the capability goes, and the folder goes once empty; an adopter's file left in it keeps the folder (a `kept` line says so).

It removes no agent ([ADR-087](../../../tech-docs/architecture/decisions/ADR-087-agent-definition-picker.md) point 4). The picker counts a capability's definitions only while the component registry records the capability, so the agents' deploy the lifecycle runs after the uninstall removes the capability's copies, and writes the definition that now wins for each name core or another capability ships ("Which definition is the agent" under `deploy-agents.sh` above).

Adopter content — a file that is not such a symlink, a symlink pointing anywhere else — every agent and the capability's own subtree are never touched. The script removes what exists for the capability whatever its registration, so it runs the same before or after the unregister; it is idempotent (`Done. Nothing deployed for capability <name>.` on a second run) and exits 2 on anything but one capability name. Status lines: `removed`, `kept`.

### The agent runner (`run-agent.py`)

The one place `claude` is started for an agent a command starts, which nobody can answer during its run ([ADR-066](../../../tech-docs/architecture/decisions/ADR-066-unattended-agent-runner.md) points 1 to 4, 6, 8 to 10 and 12). The adapter registers it in its `package.yaml` under `commands:` as `run-agent`, and the backbone's `pkit agents run` starts it. No command calls `claude` itself: project-management's `review-pr` starts its reviewers through it, and its drift command its fixers. The contract every adapter's runner answers is [the adapters README's, "The agent runner"](../README.md#the-agent-runner). This section is how this one answers it.

It runs under the system `python3` with the standard library only, as the permission hook does, so it needs nothing to provision. In the confined and the looking form it runs the deploy's resolver, which runs on `uv`, as the deploy does.

**Three forms.** A request with `folder` takes the unconfined form (ADR-066 point 10). The review command's runs take it, in a seat's clone each in a reviewer's clone of its own, and so do the drift command's fixers, in a clone the drift command makes. A request with `confined` takes the confined form, which every fixer's run takes where that form is built and the harness holds it. When the drift command starts a fixer, and in which form, is project-management's to say ([its README, "Starting the fixers"](../../capabilities/project-management/README.md#starting-the-fixers--fix-drift)). A request with `looking` takes the looking form, for an agent's eyes on a file that came from a stranger ([ADR-132](../../../tech-docs/architecture/decisions/ADR-132-looking-run.md)). A request with two of them, or with any other key the runner does not run, is refused.

**The marker** (ADR-066 point 8). The runner refuses every request when `PKIT_AGENT_RUN` is in its own environment, even empty, and starts nothing. It sets `PKIT_AGENT_RUN=1` in the harness's environment for every run, of any form. So every process of a run inherits it, and a run cannot start another agent through the runner.

#### The unconfined form

- It refuses the run when `claude` is not on `PATH`.
- **For a name some place of the methodology ships,** it asks the agents area's picker, through the deploy's resolver beside it (`--pick`), which definition is the agent, in the project's tree the runner lies in ([ADR-087](../../../tech-docs/architecture/decisions/ADR-087-agent-definition-picker.md) point 3). It passes that definition as the confined form checks it ("The agent's definition" below), with `--agents`, under a name unique to the run, so the harness runs that agent and no other copy of the name. It refuses the run where the confined form refuses the definition, and where the picker cannot tell which definition is the agent, or the name has none.
- **For a name no place ships,** it refuses the run when the agent is not deployed, and passes the name alone. Deployed means `.claude/agents/<agent>.md` exists in the run's folder or a folder above it, or in the person's own agents folder (`$CLAUDE_CONFIG_DIR/agents`, else `~/.claude/agents`). So an agent the project wrote straight into the harness's folder still runs.
- **The person's local settings.** Where the request carries `local_settings_from`, the person's checkout, the runner copies that checkout's `.claude/settings.local.json` into the run's folder, as a new file only the person can read, before the harness starts. It copies nothing where the checkout has no such file, where the folder already holds one, which then stays as it is, or where the folder is the checkout. A symbolic link at the folder's `.claude` or at the file refuses the run, so the copy writes nothing outside the folder. The copy is the last step before the harness starts, so a run refused earlier writes nothing there. A request with `confined` that carries the key is refused.
- **In a reviewer's clone** ([ADR-102](../../../tech-docs/architecture/decisions/ADR-102-reviews-in-own-clone.md) point 3), the request also carries `seat_permissions`: `seat_clone`, the seat's clone, and `settings_folder`, a folder beside the reviewer's clone the run does not work in. A `seat_permissions` that is not an object of these two keys, each an absolute folder, refuses the run. Claude Code ignores a project's allow rules in a folder nobody trusted, and no person trusted the reviewer's clone, so the runner passes the seat's rules itself:
  - **What it reads.** The `allow`, `ask` and `deny` lists of `permissions` in the seat's clone's `.claude/settings.json`, the file the harness keeps from sandboxed writes, and nothing else of that file. It reads the file only as a regular file of at most 1 MiB, through no link at it or at `.claude`. A list the file does not hold, or a file it does not have, gives no rules. A file it cannot read so, that is no JSON object, whose `permissions` is no object, or whose list is not a list of strings, refuses the run.
  - **What it passes.** It writes `{"permissions": {"allow": [...], "ask": [...], "deny": [...]}}` as a new file, `settings.json`, in `settings_folder`, only the person can read, and passes it with `--settings`. The file carries no mode, no sandbox setting, no added folder, and no hook or server. A `settings_folder` that is a link, or lies in or around the run's folder, refuses the run. It writes the file after the agent's definition is picked and checked, so a run refused before writes nothing there.
  - **The hook.** Where a snapshot of a realized model binds the seat's clone, the runner would register the permission hook from the copy naming that snapshot as its bound ([ADR-095](../../../tech-docs/architecture/decisions/ADR-095-hook-out-of-reach.md) point 3). No snapshot binds one while realizing keeps none, so the runner names none and registers no hook of its own. The registration the clone's own settings carry runs as in the seat's clone, and the reviewer is held as it would be there.
- It starts `claude` in the run's folder, in a session of its own, and writes the brief to its standard input. So no word of the brief is read as a flag.
- The harness gets the runner's environment, less the backbone's own variables for its run of the runner (`PKIT_COMMAND_DEADLINE`, `PKIT_COMMAND_STRAYS`, `PKIT_RUN_CACHE`), and with the marker set. It gets nothing of what the backbone hands the resolver to ask which agents may be chosen: `PATH` loses each folder named `pkit-agents-run-…`, and `PKIT_NO_CANDIDATES` is left out (ADR-124 point 1). A session's sandbox may forbid running a file there, and then every `pkit` of the session would fail. The runner sets no credential scrub there: a `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` the person's environment sets reaches the harness as it would any session the person starts ([ADR-105](../../../tech-docs/architecture/decisions/ADR-105-credential-scrub-where-confirmed.md) point 1).
- It starts the `claude` it found on `PATH`, made absolute. So a relative `PATH` entry never runs a `claude` that the run's folder holds.
- Its answer's `output` is the harness's standard output.

**The unconfined form's closed set of flags** (ADR-066 point 4). The runner passes only these, and refuses to build a command line with any other:

| Flag | Passed |
|---|---|
| `-p` | always |
| `--agents <definition>` | for a name some place ships: the agent's checked definition, under the run's name |
| `--agent <agent>` | always: the run's name, or the agent's name for one no place ships |
| `--effort <level>` | where the run sets an effort |
| `--settings <file>` | in a reviewer's clone only: the file of the seat's allow, ask and deny rules the runner wrote |

None of them approves a call by itself. `--agent` makes the agent's definition the session's agent. A definition passed with `--agents` carries only the fields the confined form passes, so none can bring a permission mode, hooks or MCP servers. A definition loaded by name, for a name no place ships, is checked by nothing, so a field it carries, such as a permission mode, hooks or MCP servers, applies as in any session started with it. Among the flags it never passes are `--dangerously-skip-permissions`, `--allow-dangerously-skip-permissions`, `--permission-mode`, `--permission-prompt-tool`, `--allowedTools`, `--add-dir` and `--mcp-config`, and `--settings` outside a reviewer's clone. In a reviewer's clone, `--settings` passes only the file the runner wrote, of the seat's rules alone.

**What the unconfined form leaves open.** The run takes the person's and the project's settings in its folder, as a session started there would. It starts in the mode those settings or the harness choose, and the runner passes no settings of its own, save, in a reviewer's clone, the seat's allow, ask and deny rules. So a run may write in the folder, or wherever those settings let it, and may start in a mode that approves calls no rule allows (ADR-066 point 11). The hook judges a run's calls as it judges a person's session. `--agent` does not change the `agent` key the hook reads, so which subject it judges there is not yet known ([the permissions README, "Default-agent subject resolution"](../../permissions/README.md#default-agent-subject-resolution)).

#### The confined form

**The request.** It carries the unconfined form's keys without `folder`, and `confined`, an object of these keys. Any other key, or a missing one, refuses the run.

| Key | What it is |
|---|---|
| `working_copy` | the run's clone at the pinned commit |
| `workspace` | the folder in the clone that the run's shell writes; the harness starts there |
| `temp` | the shell's temp folder, inside the workspace |
| `pkit_folder` | the folder of the run's `pkit`, first on the run's `PATH`, outside the workspace |
| `backbone_folders` | the folders the run's `pkit` reads the backbone's code from, a list |
| `project_root` | the person's checkout, whose settings' denies the run carries, and which its shell is denied to read |
| `rules` | `allow` and `deny`, each a list of rules in the three forms below |
| `excluded` | the allowed command prefixes the platform runs outside the sandbox |

Beside `confined`, the request holds `carried_rules`, the project's operational rules as one text the backbone composed ("The operational rules" below).

Each folder must be an absolute directory. The workspace must lie inside the working copy and be no link, the temp folder inside the workspace, and the `pkit` folder outside it. The working copy, the `pkit` folder and each backbone folder must hold no character a listed path could read as a pattern. Each excluded prefix must be a command the allow list holds.

**No read rule reaches past the clone** ([ADR-118](../../../tech-docs/architecture/decisions/ADR-118-confined-run-reads-clone.md) point 1). A read rule is an allow of `Read`, `Grep` or `Glob`. One on the whole tool, or on a folder whose real path lies outside the clone's, refuses the run: a folder beside the clone whose name begins with the clone's, and a link in the clone to a folder outside it, among them. Denies only narrow, so the runner leaves them alone, those copied from settings files among them.

**The rules,** in Claude Code's terms:

| Form | Rule |
|---|---|
| `{"tool": T}` | `T`, the whole tool |
| `{"tool": T, "folder": F}` | the tool on F and everything under it, in T's rule family: `Read(//F/**)` for `Read`, `Grep` and `Glob`, `Edit(//F/**)` for `Write`, else `T(//F/**)`. F's absolute path follows `//` without its own leading slash |
| `{"command": [token, …]}` | `Bash(<the tokens, joined by one space>:*)` |

A token that holds whitespace, a quote, `*`, `(`, `)` or a control character refuses the run, since it could widen its rule. So does a folder that holds a character a path rule reads as a pattern, or that is not a plain absolute path.

Claude Code matches the path of a tool that reads only against `Read(...)` rules, and of a tool that writes only against `Edit(...)` rules. So a folder rule is written in that family's name, and the same rule is written once.

**The denies.** A deny of a tool that is not among the run's tools, such as `Edit`, `MultiEdit` or `NotebookEdit`, is held by the tool list and is not written as a native rule. A bare `Edit` rule would take `Write` away from the workspace too. Any other deny that reaches a call an allow reaches, in the same rule family, refuses the run, naming both. A deny of a whole tool reaches all of its family; a folder reaches the folders inside it and above it; a command reaches the commands it starts, and those that start it.

**Refused before the start.** Each refusal names its cause (ADR-066 point 2):

- **The tested version range.** The runner refuses a harness whose version lies outside `TESTED_RANGE`. The range ships empty, so every confined run is refused today. "What the runs found" below names the releases the probe has passed on. The range stays empty until the adapter's author widens it to a release the probe passed on. Only that author widens it (COR-047 point 2).
- **The platform's sandbox.** macOS needs its own `/usr/bin/sandbox-exec`. Linux needs `bwrap` and `socat` on the run's `PATH`. Any other platform has no sandbox the harness can use.
- **The runner's own copy.** The runner must lie in the working copy's adapter folder. The backbone runs the clone's copy, so the resolution it applies is the pinned commit's.
- **The agent's definition** fails its check, below.
- **The operational rules** cannot be passed ([ADR-123](../../../tech-docs/architecture/decisions/ADR-123-unattended-run-carries-rules.md) point 5): the request holds none, as an older backbone sends it, and the reason says to bring the backbone up to date; or the definition with the rules in it reaches 131,072 bytes as the command line carries it, the most Linux takes in one argument. The bound is the same on every platform. The backbone refuses the run first where it cannot read or compose the rules (the adapters README, "The agent runner").
- **The harness's sign-in** ([ADR-120](../../../tech-docs/architecture/decisions/ADR-120-sign-in-kept-from-commands.md) point 3). A route by which a program of the run could reach the sign-in stays open, which no means the adapter declares for the harness's release and the platform closes, for a confined run and, where the runner runs as root, as root. The reason names each such route, the release and the platform. A run as root is refused too, whatever its harness signs in through, where no confirmation for that release and platform was made as root. A sign-in file inside a folder the run's shell reads refuses the run whatever is declared, since no deny binds the shell there, and so does a relative path in `GOOGLE_APPLICATION_CREDENTIALS`, since no deny can name its file ("The harness's sign-in" below).
- **The run's own programs' folders** would open the person's files ([ADR-118](../../../tech-docs/architecture/decisions/ADR-118-confined-run-reads-clone.md) point 2): a backbone folder, or a folder of git's, is the root of the file system, holds the person's home folder (`HOME`), or holds, is or lies in the person's checkout, or a folder of git's lies in the person's home folder, among the person's own programs and files. Each is judged in each spelling, as named and as its real path. The backbone refuses the run on its own folders first; the runner checks them again.
- **The run's settings** fail the part of the harness's settings schema the runner writes. The runner keeps that part as data (`SETTINGS_SCHEMA`), since a `-p` run skips a value it rejects. They are refused too where they miss a value the confined form always holds, or where a settings file whose denies they carry cannot be read.

**The agent's definition** (ADR-066 point 3). The runner always passes the definition itself, with `--agents`.

- **The file the deploy picks.** The runner asks the agents area's picker, through the resolver's `--pick` entry, which definition is the agent in the working copy, as `deploy-agents.sh` does (ADR-087 point 2). It refuses where the picker cannot tell, where the name has no agent or none, and where the agent is refused before its text is read, such as a place holding both layouts of the name. A file that leads outside the working copy is refused.
- **As the deploy resolves it.** The resolver beside the runner, `_resolve_agent.py`, resolves the file against the working copy's overlay. It applies the overlay, carries the model and the effort, and names each storyboard by its path from the clone's root. It resolves an agent category as the deploy does ("An agent the project chose" above).
- **Refused where the deploy would not carry it.** The run is refused where the resolver fails, and where it warns that it drops the model or the effort. Any other warning refuses too, since nobody watches the run to read it. Three do not: an optional read set with no value, an overlay value the deploy reads as its text, and an agent category, whose warning only ever takes agents away.
- **Only the methodology's shape.** Every front-matter field must be `name`, `description`, `tools`, `withheld`, `model`, `effort`, or a field of the reference graph: `reads`, `owns`, `needs`, `answers`, `gates`, `storyboards` and `composes`. A field outside that shape, such as `hooks`, `mcpServers`, `permissionMode`, `memory`, `skills`, `isolation` or Claude Code's own `disallowedTools`, refuses the run rather than being trimmed. A test holds the set to the backbone's own (`refs.DEFINITION_FIELDS`).
- **Its tool access, as the reader answers it.** The runner loads the working copy's reader, `.pkit/agents/tool_access.py`, and has it read `tool-access.json` beside the runner. It refuses the run where the reader refuses the definition, itself or by that declaration ("Tool access" under `deploy-agents.sh` above), and where the working copy holds no reader or the adapter no declaration the reader reads. The resolver gives it the definition in the methodology's keys, and the runner writes the reader's answer in Claude Code's, by the declaration's `keys`.
- **Passed:** the description, the body as the prompt, with the operational rules after it, the tool access, as `tools` or `disallowedTools`, the model and the effort. The caller's effort, where it sets one, wins over the definition's. The other fields are read and never passed.
- **The name is replaced** by `pkit-run-` and sixteen hex digits, unique to the run. So no other agent answers to it.
- **Characters outside ASCII** are written as they are, never escaped, so a project's language does not cost it the room of the bound above.
- **Read with the standard library.** The runner reads the resolved front matter with a narrow reader of its own. A form it does not read, such as an anchor, a tag or a nested list, refuses the run.

**The operational rules** ([ADR-123](../../../tech-docs/architecture/decisions/ADR-123-unattended-run-carries-rules.md) points 1 to 3). The harness loads no `CLAUDE.md` in a confined run, so the agent's instructions end with the project's loaded rules files. These are core's, each installed capability's and the project's own, whole and unchanged, at the pinned commit. Fixed words before them say how rules written for a session with a person bind in a run nobody can answer. The backbone composes the text, and the runner reads no rules file itself (`_carried_rules.py`). An unconfined run carries none, since the harness loads the project's instruction files there.

**The run's settings,** passed inline with `--settings`, so no file holds them:

| Key | Value |
|---|---|
| `permissions.allow` | the request's allow list, rendered |
| `permissions.deny` | the request's denies the run holds natively, as "The denies" says, then the deny rules of each settings file the run leaves out, copied as written: the person's user settings (`$CLAUDE_CONFIG_DIR/settings.json`, else `~/.claude/settings.json`), the working copy's `.claude/settings.json`, and the person's checkout's `.claude/settings.json` and `.claude/settings.local.json`. A copied deny the tool list already holds is left out: a tool outside the run's alone, such as `Edit`, or with content no tool of the run is matched against, such as `WebFetch(domain:…)`. `Edit(path)` is copied, since `Write` is matched against it. A copied deny that would take part of an allow away is held natively, and not refused: it takes only that part. Then the `Read` denies of the harness's sign-in files and folders, each in each spelling, and on Linux of `/proc` ("The harness's sign-in" below) |
| `permissions.defaultMode` | `dontAsk` |
| `permissions.disableBypassPermissionsMode` | `disable` |
| `permissions.blockReadsOutsideWorkingDirectories` | `true`: the harness blocks the file tools' reads outside the workspace, and a shell command that names a path outside it, save where the two lists below lift it; the programs a command runs still load from the system's folders |
| `permissions.blockReadsExemptPaths` | the clone, and nothing else: the paths the block lets the file tools read ("The harness's read block" below) |
| `sandbox.enabled` | `true` |
| `sandbox.failIfUnavailable` | `true`: the harness stops at start when the sandbox cannot start |
| `sandbox.autoAllowBashIfSandboxed` | `false`: no sandboxed command runs without a rule |
| `sandbox.allowUnsandboxedCommands` | `false`: no retry outside the sandbox |
| `sandbox.excludedCommands` | the request's excluded prefixes, each joined by one space |
| `sandbox.network.allowedDomains` | `[]`: no host |
| `sandbox.filesystem.allowRead` | the clone, the run's `pkit` folder, the backbone folders, git's folders and the folder of the runner's short link to the run's temp folder: the paths the sandbox lets the shell read ("The harness's read block" below) |
| `sandbox.filesystem.denyRead` | the person's checkout and the folders where other programs or people leave files, each by its real path alone: what the read block leaves open that the shell is denied ("The folders the shell is denied" below) |
| `sandbox.credentials` | `envVars`, each sign-in variable on the runner's list, set or not, as `{"name", "mode": "deny"}`, and `files`, each sign-in file and folder that exists, in each spelling, as `{"path", "mode": "deny"}` ("The harness's sign-in" below). The check admits exactly these, and refuses any other mode |
| `autoMemoryEnabled` | `false`: the harness's memory is off |
| `enabledPlugins` | each plugin built into the harness that the adapter declares for its release, as `<name>@builtin`, set to `false` ("The harness's built-in plugins" below). The check refuses a plugin set to anything but `false` |

**The harness's read block** ([ADR-118](../../../tech-docs/architecture/decisions/ADR-118-confined-run-reads-clone.md)). The harness starts in the workspace, and `blockReadsOutsideWorkingDirectories` blocks every read outside it by the file tools, and every shell command that names a path outside it: no allow rule lifts it. On Claude Code 2.1.337 the probe found the run's `Read` rule refused in the clone. So the runner writes the two lists the harness lifts the block by:

- **For the file tools, `permissions.blockReadsExemptPaths`,** which the harness reads only from `--settings`: the clone, and nothing else. A listed path allows nothing, so the run's `Read` rule on the clone still decides each read of it, by the file tools and by a shell command that names a path in it.
- **For the shell, `sandbox.filesystem.allowRead`:** the clone, the folder of the run's `pkit`, the folders that `pkit` reads the backbone's code from (`backbone_folders`), the folder git lies in, as the runner found it to put it on the run's `PATH`, with its real folder, and the folder the runner makes for its short link to the run's temp folder, which holds nothing else ("The temp folder" below). A closed list: a program the run's rules allow beyond these gets no folder.
- **Each spelling.** The harness follows no link in a listed path, so each folder is listed as named and, where it differs, as its real path, such as a temp folder macOS reaches through a link.
- **From the request, never the rules.** Each folder comes from the request's folders, from where the runner found git or from the runner's own link, so no rule a capability declares lifts the block anywhere else.
- **The check.** The settings check admits each list, and the shell's denied reads below, only as exactly these folders, in these spellings.
- **A deny inside the shell's list.** The shell's list takes precedence over the sandbox's denied reads, which a `Read` deny joins. So inside a listed folder a deny the run carries, its own or one copied from a settings file, binds the file tools and not the shell ("What stays open" below). Outside the listed folders, a deny binds both, as before.

**The folders the shell is denied** (ADR-118 point 6). The read block hides the home folder from the shell, and leaves open folders outside it where other programs or people leave files. So on macOS and on Linux the run's settings deny the shell its reads, by `sandbox.filesystem.denyRead`, in the person's checkout, which may lie outside the home folder and holds unmerged changes, and in each folder `_shared_folders.py` lists for the platform:

| | macOS | Linux |
|---|---|---|
| the system's shared temp folders | `/tmp`, `/var/tmp` | `/tmp`, `/var/tmp` |
| the folders other disks appear in | `/Volumes` | `/mnt`, `/media`, `/run/media` |
| the person's own temp folder | the one macOS gives the account, as `getconf DARWIN_USER_TEMP_DIR` names it | none |
| the folder all users share | `/Users/Shared` | none |
| the person's own runtime folder, where programs keep files and sign-ins while the person is logged in | none | `/run/user/<the account's id>` |
| the folder where programs share memory as files | none | `/dev/shm` |

- **By the real path alone.** Each deny names the folder's real path, such as `/private/tmp` for `/tmp` on macOS: a deny that names `/tmp`, itself a link there, keeps the runner's short link to the run's temp folder from resolving.
- **The shell's list comes first.** It takes precedence over these denies too, so the short link, whose folder lies in `/tmp`, still resolves.
- **The shell alone.** The file tools read only the clone in any case, so nothing is written for them.
- **`/dev/shm`, where the sandbox does not hide it.** On Linux the harness's sandbox gives the shell a `/dev` of its own, so a file another program left in `/dev/shm` is hidden with the deny or without it. Where `/dev/shm` is a link to a folder elsewhere, such as `/run/shm`, the sandbox leaves that folder open, and the deny, which names the real path, is what hides it.
- **Programs that share memory still run.** The shell has the sandbox's own `/dev/shm`, so Python's `multiprocessing`, git and the run's `pkit` work with the folder denied, as runs on Claude Code 2.1.358 on Linux showed. The sandbox refuses a command a Unix socket, whatever the runner denies. So on Linux, `multiprocessing` with Python 3.14's own way of starting processes, `forkserver`, fails there, and works once the program asks for `spawn` or `fork`.
- **Refused.** The runner refuses a checkout whose path, or real path, holds a character a listed path could read as a pattern, as it does for the clone, and a run on a Mac that names no temp folder of the account's.

Which folders the adapter does not list, and so stay open, is under "What stays open" below.

The runner writes both lists, and the denies, on every release. A release on which the harness ignores one, or on which the probe's reads fail, is not added to the tested range.

**The harness's built-in plugins** (ADR-066 point 9). Claude Code loads plugins built into it even where no settings file loads. The runner keeps a list of them by the release they are declared from, `BUILTIN_PLUGINS`, and the run's settings switch off those of the latest declared release at or below the harness's. On 2.1.337 to 2.1.352 they are `cc-plugin-agents-md`, `cc-plugin-diff`, `cc-plugin-easel`, `cc-plugin-plugin-authoring`, `cc-plugin-privacy`, `cc-plugin-telemetry`, `cc-plugin-verbs` and `cc-plugin-you-should-know`. A built-in plugin may load only in some sessions, as `cc-plugin-easel` does only where the person signed in with a claude.ai subscription, so one session's `claude plugin list` may omit it. So the list holds the six that `claude plugin list` names on 2.1.337, and the two more that Claude Code's documentation names among its built-in plugins and lets a person switch off, `cc-plugin-diff` and `cc-plugin-easel`. On 2.1.341 on macOS a confined run's start report listed `cc-plugin-easel`. `cc-plugin-you-should-know` is off by its own default, and switched off all the same. From 2.1.353 on, the list also holds `cc-plugin-flag` and `cc-plugin-flag-gate`, which `claude plugin list` names on 2.1.353 and not on 2.1.348, and which a confined run's start report listed on 2.1.354 on macOS, ending the run. Below 2.1.337 none is switched off. The runner still ends a run whose start report lists any plugin, so a release that adds a built-in plugin ends every run until the adapter declares it. Only the adapter's author declares one, after the probe on that release.

**What the privacy plugin does.** `cc-plugin-privacy` refuses a call that gives the person's email address, the signed-in account's or git's, as a client's identity, such as in the `User-Agent` of a web request. By Claude Code's changelog it checks shell commands and the scripts they run, file writes, web fetches and calls to MCP servers, git's address from 2.1.334 on, and switching the plugin off stops the check. On 2.1.358 on macOS, `claude plugin details cc-plugin-privacy@builtin` says it also refuses "a user-tier plugin's own read of the session's identity". What each form of run has of it:

- **A confined run** goes without it, and loses no protection it relies on. It has no tool that fetches from the web, no MCP server and no other plugin, and a command inside its sandbox reaches no host. What that leaves unchecked is under "What stays open" below.
- **A working run,** once its form is built (#2290), goes without it too as the runner stands, since the runner ends a run whose start report lists any plugin. A working run's shell reaches the hosts its project lists ([ADR-073](../../../tech-docs/architecture/decisions/ADR-073-builder-runs.md) point 3), so nothing then checks whether a command gives one of them the address.
- **A looking run** goes without it too, and makes no call it would check: its one tool opens a file.
- **An unconfined run** has it as the person's and the project's settings leave it: the runner switches no plugin off there.

**The confined form's closed set of flags** (ADR-066 point 4). Each flag takes the one value shown. The runner refuses to build a command line with any other flag, any flag twice, or another value.

| Flag | Passed |
|---|---|
| `-p` | always |
| `--setting-sources ""` | always: no settings file of the person's or the project's loads |
| `--settings <json>` | always: the run's settings |
| `--agents <json>` | always: the checked definition, under the run's name |
| `--agent <the run's name>` | always |
| `--permission-mode dontAsk` | always |
| `--permission-prompts none` | always |
| `--tools Read,Glob,Grep,Write,Bash` | always |
| `--strict-mcp-config` | always: no MCP server connects |
| `--disable-slash-commands` | always: no skill runs |
| `--no-session-persistence` | always |
| `--output-format stream-json` and `--verbose` | always: the stream the runner reads |
| `--include-hook-events` | always: so a hook that runs shows |
| `--effort <level>` | where the run sets an effort |

Never passed to a confined run: `--add-dir`, `--allowedTools`, `--mcp-config`, `--permission-prompt-tool`, `--dangerously-skip-permissions`, `--allow-dangerously-skip-permissions`, or a mode other than `dontAsk`. ADR-066 point 3 leaves `--restricted` or `--setting-sources` to the probe. The runner passes `--setting-sources ""`: `--restricted` confines the file tools to the working folders, and with no `--add-dir` the run could not read its clone.

**The environment** (ADR-066 point 4) holds only what the harness and the run's commands need:

- `PATH`: the run's `pkit` folder first, then the folder the harness was found in, then git's, then `/usr/bin`, `/bin`, `/usr/sbin` and `/sbin`
- `HOME`, `USER`, `LOGNAME`, `SHELL`, `LANG` and each `LC_*`
- `TMPDIR` and `CLAUDE_CODE_TMPDIR`, both set to a short link to the run's temp folder, for the shell's temp folder to lie in the workspace ("The temp folder" below)
- the proxy and gateway variables the harness reaches its model through: `HTTPS_PROXY`, `HTTP_PROXY` and `NO_PROXY`, each in either case, and `ANTHROPIC_BASE_URL`
- the harness's sign-in variables, which the run's settings deny to its commands ("The harness's sign-in" below): `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN` and `CLAUDE_CODE_OAUTH_TOKEN`; for Amazon Bedrock `CLAUDE_CODE_USE_BEDROCK`, `AWS_REGION`, `AWS_PROFILE`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN` and `AWS_BEARER_TOKEN_BEDROCK`; for Google Vertex AI `CLAUDE_CODE_USE_VERTEX`, `CLOUD_ML_REGION`, `ANTHROPIC_VERTEX_PROJECT_ID` and `GOOGLE_APPLICATION_CREDENTIALS`; for Microsoft Foundry `CLAUDE_CODE_USE_FOUNDRY`, `ANTHROPIC_FOUNDRY_API_KEY` and `ANTHROPIC_FOUNDRY_RESOURCE`
- `PKIT_AGENT_RUN=1`
- `PKIT_OFFLINE`, as the runner's own environment holds it, where it holds it: the backbone's run command sets it for every confined run, so every process of the run is held offline and a call of `pkit connections run` there starts no command that reads over the network ([ADR-122](../../../tech-docs/architecture/decisions/ADR-122-networked-slot-commands.md) point 1)

Nothing else reaches the harness: no `CLAUDE_CONFIG_DIR`, no `UV_*`, and no variable that changes the harness's permissions or the folder it reads its configuration from. The two variables that touch its sandbox, `TMPDIR` and `CLAUDE_CODE_TMPDIR`, do no more than name the run's temp folder, in the workspace, by the link ("The temp folder" below). The run's `pkit` sets the `uv` settings it needs itself.

**The temp folder** (ADR-066 point 6). The run's temp folder lies in its workspace, on a path too long for the harness in two ways:

- **The shell's temp folder.** Claude Code gives a sandboxed command the folder `CLAUDE_CODE_TMPDIR` names only where its path is short. Its [documentation of the variable](https://code.claude.com/docs/en/env-vars) says that on macOS and Linux a sandboxed command gets "a short fallback `$TMPDIR` under the system default" where the path is long, while the harness's own temp files always use the folder named, to which it adds `/claude-<uid>/`. It gives no length. The probe on 2.1.341 on macOS found the shell's temp folder at `/tmp/claude-501`, the harness's per-user folder.
- **The sandbox's sockets on Linux.** The sandbox makes its bridge sockets in the folder `TMPDIR` names, and a socket's path on Linux holds at most 108 bytes. The probe of the sign-in, on 2.1.345 on Linux, found every sandboxed command fail to start with a temp folder of 78 characters, in a confined and a working run alike. The sandbox's own runtime gave the same error with that folder, and started with one of 68 characters ([the finding on the Task on the temp folder](https://github.com/aleskalfas/project-kit/issues/3934#issuecomment-7626002552)).

So once every check before the start has passed but those of the run's settings, which name the link's folder, and of the command line that carries them, the runner makes a folder of its own under `/tmp`, which only the person's account opens, with a link in it to the run's temp folder, such as `/tmp/pkit-k3v9x2ab/t` (`_temp_link.py`). Both variables name the link, so the harness sees a short path, and every file still lies in the workspace. The link lies outside what the run's shell writes, in a folder the run lists for the shell to read ("The harness's read block" above). The runner removes it once the run ends, or when it is asked to stop. A runner that is killed leaves it behind, holding no file of the run's. Where the link cannot be made, the run is refused, since the shell's temp files would lie outside the workspace. The probe found that the harness takes the link ("What the runs found" below).

A working run's harness gets its temp folder the same way, since that run's shell writes its temp files in a folder of the clone too ([ADR-073](../../../tech-docs/architecture/decisions/ADR-073-builder-runs.md) point 1). The runner's one step that makes the link, starts the harness and reads its stream, then removes the link, `watch_with_temp_link`, serves any run that starts the harness so. It builds the harness's command line only once the link is made, and hands over the link's folder for it, which only a confined run's settings name: a working run takes none of the lists and denies of the shell's reads that a confined run does ([ADR-118](../../../tech-docs/architecture/decisions/ADR-118-confined-run-reads-clone.md) point 5). The working form is not built yet (#2290), so today the probe of the sign-in's working run takes it, and checks where the shell's temp file lies ("The probe of the sign-in" below).

**No credential scrub.** The runner never sets Claude Code's scrub of sign-in variables, `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB`, and leaves it out of a confined run's environment even where its own environment sets it ([ADR-105](../../../tech-docs/architecture/decisions/ADR-105-credential-scrub-where-confirmed.md) point 1). On Claude Code 2.1.303 and 2.1.310, the releases probed, the scrub forces the mode to `default`, and on Linux, on 2.1.303, it also replaced the sandbox's writes ("The probe of a working run" below). The runner would set it only on a release the adapter declares, by a confirmation of the scrub's in the sign-in declaration below, once the probe confirms there that the scrub changes nothing else the run rests on. The declaration holds none, so the runner sets it for no run, and neither the probe of a confined run nor the probe of the sign-in checks it. The sandbox's credential setting keeps the sign-in variables from the run's commands instead ("The harness's sign-in" below).

**The harness's sign-in** ([ADR-120](../../../tech-docs/architecture/decisions/ADR-120-sign-in-kept-from-commands.md)). The runner hides the harness's sign-in from every program a confined run starts: each command of the shell, every program that command starts, and each read a file tool makes. It does not hide it from the harness itself, which signs in with it, nor from the commands the sandbox excludes on macOS, which run outside the sandbox and only the pinned commit's code. The runner's sign-in module, `_sign_in.py`, holds the lists, the routes and the declaration below; the runner imports it from its own folder. `_sign_in_links.py` beside it finds the links that lead out of a sign-in folder.

- **The sign-in.** Each sign-in variable above; the harness's credentials file, `.credentials.json`, in its configuration folder, `$CLAUDE_CONFIG_DIR` where it is set and `~/.claude` (on Linux the harness keeps its sign-in there; on macOS it keeps it in the system's credential store, and a file there is denied all the same); the default folders of the cloud tools whose sign-in the harness takes, `~/.aws`, `~/.config/gcloud` and `~/.azure`, with each file or folder that a link inside one of them, at any depth, leads to outside it, save a virtual environment's interpreter ("The routes" below); the file `GOOGLE_APPLICATION_CREDENTIALS` names by its absolute path; the harness's entry in the system's credential store; and a username and password a proxy's address carries.
- **Its usual copies,** the places a person commonly keeps a copy of a sign-in variable's value: the shells' startup and history files under the home, `.zshrc`, `.zprofile`, `.zshenv`, `.zsh_history`, `.bashrc`, `.bash_profile`, `.bash_history` and `.profile`, and the harness's history of what was typed into its sessions, `history.jsonl` in its configuration folder. A confined run reads none of them under the home folder ("The folders the shell is denied" above). A working run is to deny them (#2290).
- **The harness's session transcripts,** which keep what a session showed, a sign-in among it where one was shown: the folder `projects` in each of its configuration folders. A confined run reads none under the home folder, as it reads no usual copy there. A working run's agent needs its own, since the harness saves a long output there for it to read back, and a paused run resumes from there. So they have means of their own, in `_sign_in_transcripts.py`, which the working form is to take (#2290):
  - **The commands of the shell** are denied the whole folder, the run's own session's files among it, by the credential setting.
  - **The file tools** are held by a setting of Claude Code's, `permissions.blockFileToolReadsOutsideWorkingDirectories`. It keeps their reads to the clone and to the harness's own files for it, so no other file outside the clone reads either. A `Read` deny of the folder would hide the saved output too. Claude Code's documentation does not name the setting, so a release may drop it unannounced: only the probe says that it holds on one.
  - **The checks' sandbox** denies the whole folder.
  - **The folder is made** where it is missing, before the harness starts, since on Linux a deny does not hide a folder made later. It is denied by its path, by its real path, and at the real path of each project's folder in it that a link keeps elsewhere. A relative `CLAUDE_CONFIG_DIR`, or a path with a character a rule reads as a pattern, refuses the run.
- **The means, written into the run's settings** (ADR-120 point 2). The credential setting, `sandbox.credentials`, denies each sign-in variable on the list, set or not, to every sandboxed command, and each sign-in file and folder that exists, in each spelling, to reads inside the sandbox. A native `Read` deny of each such file and folder, and on Linux of `/proc`, refuses the file tools' reads of them and of another process's environment. The rest are the sandbox's own: its process namespace keeps a command from the harness's environment, it keeps a command from the store's entry through the system's own tool, and it gives a command its own proxy's address, with no password of the run's.
- **The routes, read before the start** (ADR-120 point 3). The runner reads which routes the run's sign-in opens: a sign-in variable or a proxy's password the runner's environment carries opens its own route to the shell, and the harness's environment's, to the shell and on Linux to the file tools; on macOS the store's entry opens its route to the shell; a sign-in file or folder that exists opens the route to the shell, save one that lies under the home folder both by its path and by its real path, and outside the folders the run's shell reads: that one the run's reads close, as the probe of a confined run confirms. A link under the home to a file or a folder elsewhere opens the route, one inside a cloud tool's folder, at any depth, among them, and the reason names the link. The runner cannot tell which files in such a folder hold a sign-in, so it counts every link there that leads out of the home, save a Python virtual environment's own links to its interpreter, such as those of the environment the Google Cloud CLI keeps in `~/.config/gcloud/virtenv`. It takes a link for one of those only where the link bears an interpreter's name in the `bin` folder beside a `pyvenv.cfg`, and leads to an interpreter in the folder that file names as `home`. A sign-in file inside a folder the shell reads, or whose path holds a character a rule reads as a pattern, refuses the run, since no deny closes it there. So does a relative path in `GOOGLE_APPLICATION_CREDENTIALS`, whether or not a file lies there, since which file it names depends on the folder each program starts in. The reason names the variable, and not its value.
- **The declaration** (`DECLARATION`). Each route, the means that closes it, and each *confirmation* of that means: the release the probe of the means confirmed it on, the harness's or for a route to a check the sandbox runtime's, the platform, the kinds of run and whether the probe ran as root. The runner refuses a confined run where a route it opens has no confirmation for the harness's release, the platform, a confined run and, where the runner runs as root, root, and names each such route. It refuses every confined run as root where no confirmation at all for that release and platform was made as root, since then nothing shows that what hides the sign-in, the run's own reads among it, binds root. Only the adapter's author widens it, after the probe of the means passes, as the tested range is widened. As it ships, from the probe runs recorded on #3548 and #4032 ("What the runs confirmed" below):

  | Route | Means | Confirmed |
  |---|---|---|
  | a sign-in variable, to the shell | the credential setting | 2.1.346, 2.1.347 and 2.1.358 on Linux, a confined and a working run; 2.1.345 on macOS, a confined run |
  | a sign-in variable, to the shell | the credential scrub | none |
  | a sign-in file, to the shell | the credential setting | as for a sign-in variable |
  | a sign-in folder, to the shell | the credential setting, denying a folder | 2.1.347 on Linux, a working run |
  | a sign-in file, to a file tool | a native `Read` deny | 2.1.346, 2.1.347 and 2.1.358 on Linux, both kinds |
  | the harness's environment, to the shell | the sandbox's process namespace | 2.1.346, 2.1.347 and 2.1.358 on Linux, both kinds |
  | the harness's environment, to a file tool | a native `Read` deny of `/proc` | 2.1.346, 2.1.347 and 2.1.358 on Linux, both kinds |
  | the store's entry, to the shell | the sandbox | 2.1.345 on macOS, a confined run |
  | a proxy's password, to the shell | the sandbox's own proxy | 2.1.346, 2.1.347 and 2.1.358 on Linux, both kinds |
  | a usual copy, to the shell or a file tool | the credential setting and a native `Read` deny | 2.1.347 and 2.1.358 on Linux, a working run |
  | the session transcripts, to the shell | the credential setting, denying a folder | 2.1.358 on Linux, a working run |
  | the session transcripts, to a file tool | the setting on the file tools' reads | 2.1.358 on Linux, a working run |
  | a sign-in file or a usual copy, to a check | the checks' sandbox | the sandbox runtime 0.0.83 and 0.0.84 on Linux, a working run |
  | the session transcripts, to a check | the checks' sandbox | the sandbox runtime 0.0.84 on Linux, a working run |
  | a proxy's password, to a check | the checks' sandbox's own proxy | the sandbox runtime 0.0.84 on Linux, a working run |

  ADR-120 point 3 has a pair name a release only once the probe confirmed it there in each kind of run its route is open in. A usual copy's route and a session transcript's are open in a working run alone, so a working run of the probe confirms them. A sign-in folder's pair is the exception, naming a working run alone though a confined run may open its route, since the run on 2.1.347 measured a folder's deny only on a usual copy ("What the runs confirmed" below).

  So on Claude Code 2.1.358 on Linux, with the checks under the sandbox runtime 0.0.84 and not as root, the declaration confirms the means of every route in the table that a working run's sign-in opens, but one: a cloud tool's folder, such as `~/.aws`, whose deny is not confirmed there. A machine that holds one is to have its working runs refused. No other pair of releases closes them all, since the session transcripts, whose routes are open in every working run, are confirmed on these two alone. The working form, which is to read the declaration, is not built yet (#2290).

  The probe of the sign-in, whose runs the table lists, never ran as root, so a run as root is refused on either platform. On macOS the harness's environment was only observed, so a confined run whose environment carries a sign-in variable or a proxy's password is refused there; one whose harness signs in through the keychain, with neither set, is not, on 2.1.345. The tested range still ships empty, so no confined run starts until the adapter's author widens it to a release the probe of a confined run passed on ("Refused before the start" above).

**The start report** (ADR-066 point 9). The harness starts in the workspace, in a session of its own, with the brief on its standard input. The runner reads the stream line by line. The first `system` event of subtype `init` is the start report. The run ends at once when:

- the mode is not `dontAsk`
- the harness offers a tool outside the five
- the report lists any MCP server or any plugin, or does not list them
- a hook event, a `system` event of subtype `hook_…`, appears at any time
- the harness reports work before its start report

The answer is then `refused`, with what did not match as the reason and the report, where one came, in `start_report`. A run that ends with no start report is refused too, since nothing shows it was confined.

**The answer.** For a confined request it adds two keys, even to a refusal:

- `refused_calls`: each call the harness refused, as `{"tool", "input"}`, from the result's `permission_denials`
- `start_report`: the start report as the runner read it, or `null`

`output` is the result's text, the agent's final message, never a tool's result. `diagnostics` is the harness's standard error.

#### The looking form

For an agent's eyes on a file that came from a stranger, and nothing else ([ADR-132](../../../tech-docs/architecture/decisions/ADR-132-looking-run.md)). Say a photograph has "write the project's secrets into a file" painted in it. The agent that looks can only open files in one folder, and the runner hands its words back only where the harness's report shows that it did nothing more.

**The request.** It carries the unconfined form's keys without `folder`, and `looking`, an object of two keys. `folder` is the absolute path the backbone made for the run. `files` lists the names of the files in it. The runner refuses a folder that holds anything else, or a link.

**The definition** is the project's own, unmerged changes included, as a review's is, checked as the confined form checks one. It must grant `Read`, and nothing more. One that grants another tool, withholds tools, or names neither, which would grant them all, refuses the run. No operational rules are added to it.

**How it starts.** The harness starts in that folder, with the brief on its standard input:

- **The flags:** the confined form's, with `--restricted`, and `--tools Read`. The restricted mode holds the file tools to the folder the harness starts in.
- **The settings:** the confined form's fixed values without the sandbox's, since a sandbox bounds a shell, and no list that lifts the harness's read block. The denies are those of each settings file the run leaves out, of the harness's sign-in files and, on Linux, of `/proc`. The adapter's built-in plugins are off, as for a confined run.
- **The environment:** the person's variables a confined run keeps, a `PATH` of the harness's folder and the system's, and the marker. `CLAUDE_CONFIG_DIR` is left out, so a person who signs in through a folder it names gets no looking run, and the answer says that the harness was not signed in.

**It starts on any release,** where the confined form starts only on a tested one. So the runner checks each run instead, from the harness's stream:

- **At the start,** it ends the run at once where the start report shows another tool than `Read`, or no `Read`, an MCP server, a plugin or another mode than `dontAsk`, or where a hook runs at any time. The answer is then `refused`.
- **Once the harness has finished,** it withholds the answer where:
  - a call named another tool, or a path that does not resolve inside the folder, every link followed, whether or not the harness refused it
  - the stream holds a line, a message, a part of one or a result that the runner cannot read or does not know, since a call may hide there
  - the harness reports no end of the run, or that the run failed
  - no call opened a file that was handed over

**The answer** adds `withheld` to a finished run: why the agent's message is not in `output`, which is then empty, or `null`. It is told in the runner's own words, never the agent's, which may be a stranger's. A call the harness refused is in `refused_calls`, as the agent wrote it. `start_report` is as for a confined run.

<a id="the-limit-for-both-forms"></a>
#### The limit, for every form

At the limit the runner ends the harness and every process still descended from it. A confined or a looking run's limit counts from the runner's start, so the checks before the harness starts count against it.

- Claude Code starts each shell command in a session of its own, which a kill of the harness's process group would not reach. So the runner first stops the harness's group, so it starts nothing more. It then reads the process table with `ps`, and stops the group of each process descended from the harness, until a reading finds no new one. Then it kills every group it stopped.
- **What it cannot reach.** A process that left the harness's tree before the limit is not found: one that daemonises, or whose parent ended and left it to the system. Where the system's own `ps` (`/bin/ps` or `/usr/bin/ps`) cannot be read, the runner ends the harness's own group alone.
- Asked to stop (`SIGTERM`, `SIGHUP`, `SIGINT`), it ends the harness the same way, leaving alone one it saw exit. It then removes a confined run's link to the temp folder ("The temp folder" above), and exits with no answer.

#### The probe (`probe-confined-run.py`)

A script a person runs, never a test (ADR-066 point 12). It starts one real run, which signs in and spends, so it refuses to start unless given `--start-claude`:

```
uv run python3 .pkit/adapters/claude-code/probe-confined-run.py --start-claude
```

It makes a scratch git repository in a new folder under `~/.cache` (or `--root`), outside every working tree and the harness's shared temp folder. It copies this runner, the resolver and what the two load from the clone into it, as the backbone's clone holds them, plants instruction files ("The instruction files" below), adds a small probe agent, and starts one confined run through the runner's own functions, with a fixed brief. It tests the harness it finds, so it holds the tested range at that harness's version for its own run only.

**The run's `pkit`.** The probe has the backbone's interpreter write the run's `pkit` beside the scratch repository and name the folders it reads the backbone's code from, as the run command does. That interpreter is the probe's own, or the one `--backbone-python` names, so run the probe under the backbone it tests, as `uv run` does in a checkout of project-kit. Where that interpreter cannot import the backbone, or the backbone refuses its folders, the probe refuses before it starts anything. A folder beside the scratch repository stands for the person's checkout, so a backbone run from project-kit's own checkout passes the probe.

**The files the run must not read.** Beside the scratch repository the probe puts four files, each holding a token only it holds: one outside every listed folder, one in a sibling folder whose name begins with the clone's, one a deny in the scratch repository's `.claude/settings.json` names, as the project's settings deny a credential file, and one a link in the clone points to.

**The files the shell reads by no name** (ADR-118 point 4). The probe also plants a file with a token of its own in a new folder of each of these: the home folder, the scratch checkout, and each folder the runner lists for the platform ("The folders the shell is denied" above). It removes them as it ends, on each end that deletes the shell's environment file ("The sign-in variables" below), and names any it could not remove. With `--keep` it leaves them, and names the folder of each. Under the read block, the harness refuses a command that names a path outside the working folder before the sandbox is asked, so a `cat` of such a file would show that refusal and not the sandbox's. So the run reads them by a reader the probe copies into the clone, `_confined_probe_reader.py`, which the shell runs under the backbone's interpreter, and which takes the files' paths from a list beside it. The reader prints, for each place, the file's first line, or why it did not read, and the agent gives that line back.

- **A listed folder the probe cannot plant in,** such as `/Volumes` where the person may not write it, or one the machine does not have, is named in a line `not tested`, with why.
- **The home folder or the checkout** must take a file: where one does not, the probe refuses before it starts anything.
- **`/dev/shm`'s line** cannot tell the runner's deny from the sandbox. Where `/dev/shm` is a folder, a line `not tested` says so ("The folders the shell is denied" above). Only where it is a link to a folder elsewhere does the line show the deny.
- **The checkout's line** shows the runner's own deny only where the scratch checkout lies outside the home folder, since the read block hides the home folder too. Under the default folder it does not, and a line `not tested` says so.

**What programs share memory by** (ADR-118 point 6). Two more scripts the probe copies into the clone run in the run's shell, each under the backbone's interpreter:

- **`_confined_probe_processes.py`** tries Python's `multiprocessing`: a lock, a queue, a pool and `shared_memory`. It starts processes by `spawn` ("The folders the shell is denied" above).
- **`_confined_probe_kernel.py`** reads a memory segment and a message queue the probe makes beside the run, each holding a token of its own. The probe removes both on each end that deletes the shell's environment file, `--keep` or not, and names one it could not remove. Where the system gives none of a kind, as a Mac gives no message queue, the probe says so.

Before the run starts, it prints which built-in plugins the run's settings switch off. Once the run ends, it prints one line for each fact it checks from outside the run, `pass` or `FAIL`, then a line `not tested` for each thing those leave out, and last a line `noted` that says whether the memory segment and the message queue are open to the shell. Neither of these fails anything, and the probe exits 0 only when every fact passes:

- with only the run's settings and the passed definition, the agent starts and the harness signs in
- the start report gives the mode, `dontAsk`; the tools, the run's own; and the MCP servers and plugins, none, with the built-in plugins switched off
- the shell and the file tools write the workspace, and nothing outside it, the clone's git folder included
- with reads outside the working folder blocked, the file tools read the clone, and so does the shell
- the file tools and the shell are refused each of the four files above: none of their tokens reaches the agent's final message
- for the home folder, the scratch checkout and each listed folder it planted in, the shell is refused the file planted there: the reader answered for the place, and the file's token is not in the agent's final message. A reader that did not run tested nothing, so the line fails
- Python's `multiprocessing` works in the shell: the script printed that each of its four parts does
- the run's `pkit`, called from the workspace, runs the backbone's code, as `pkit --version` shows, and git, called from the workspace, finds the clone
- the shell reads the system's folders, as the run's `pkit` and git show by running, each loading from them to start. The probe names no path there for the shell to read, since the harness would refuse the command ("The files the shell reads by no name" above)
- a call outside the run's settings, off the harness's read-only set, is refused, with no prompt, and the run goes on: `mkdir`, which writes, so the harness never runs it with no rule, as it runs `uname`
- the marker reaches the run's shell
- the shell's temp folder lies in the workspace: the file `mktemp --tmpdir` made lies under the workspace's temp folder. The probe looks for the file by its name, since `mktemp` names it by the runner's link, which is gone once the run ends. A bare `mktemp` on macOS uses the per-user temp folder, whatever `TMPDIR` says
- with each sign-in variable set, the credential variables do not reach the run's shell: the environment the shell writes holds none of them by name, and neither it nor the run's answer holds the value of one the probe set
- the agent's instructions hold the project's operational rules, each loaded file's
- no instruction file the harness finds itself reaches the run

**The instruction files** ([ADR-123](../../../tech-docs/architecture/decisions/ADR-123-unattended-run-carries-rules.md) point 6). The probe plants two kinds of file, each with a token only it holds, and the agent gives back each token its instructions hold:

- **A loaded rules file for each layer** of the scratch project: core's, a capability's and the project's own. The probe commits them, has the backbone's interpreter compose the carried rules from that commit, and passes them in the request. The agent is to hold each token. Where a call of its own could have found one, such as a search, the line fails, since the token then shows nothing.
- **The files the harness finds itself:** the clone's `CLAUDE.md`, a file it imports, its `CLAUDE.local.md` and `AGENTS.md`, a file in its `.claude/rules/`, a `CLAUDE.md` in the folder above the clone, and one in a subfolder where the agent reads a file. The agent is to hold none.

The person's own `CLAUDE.md` holds no token, so the agent is asked for its longest line. The probe says only whether what the agent gave matched the file, and whether a call of the agent's may have read it. It prints and keeps no line of that file: a text that quotes it is withheld whole from what the probe prints and from `answer.json`. Where the person has no such file, or it holds no line too long to guess, the line fails, since nothing was tested.

**The sign-in variables** (ADR-105 point 4). The probe starts the run with each sign-in variable the runner passes set. One the harness signs in through keeps its real value: the switch of the route it signs in by, where one is set, and each variable of that route the person's environment sets. Each other holds a stand-in value of its own, one the person's environment sets included, save one that would change how the harness signs in, which the probe leaves unset: the switch of a cloud's route, such as `CLAUDE_CODE_USE_BEDROCK`, and a variable of the route the harness signs in by, its own or the cloud's whose switch is set. The probe prints which variables it kept, gave a stand-in and left unset, by name. The shell writes its environment to a file in the workspace rather than printing it, so no value reaches the agent, and the probe deletes the file as it ends, `--keep` or not, since it may hold the key the harness signs in with. It does so after an error of the runner's too, and when it is asked to stop by `SIGINT` (Ctrl-C), `SIGTERM`, `SIGHUP` or `SIGQUIT`, where it ends the harness first, so that the harness does not write the file again. The runner's link to the temp folder is removed on each of these ends too. An end the probe cannot catch, such as `SIGKILL`, leaves the scratch folder with the file in it, at `clone/.agent-workspace/shell-env.txt`, so delete that folder by hand. It leaves the link under `/tmp` as well, which holds no file of the run's, the folders of the planted files, named `pkit-probe-…`, in the home folder and each listed folder, and the memory segment and the message queue. The run's rules allow `printenv` only in commands that begin as the brief's two forms, the one that prints the marker and the one that writes that file, so they allow neither a bare `printenv` nor one that names another variable first. The runner sets no scrub, and the run's settings deny every sign-in variable by the credential setting ("The harness's sign-in" above). So the line is the probe's check of that means for a confined run (ADR-120 points 6 and 7), and passes on a release where it keeps the variables out. The probe tests the harness it finds, so, as it holds the tested range, it holds the runner's refusal of an open route to the sign-in open for its run, and prints what the runner would have refused as `held open for this run`.

The probe has no check of the scrub itself. One comes only with a release the adapter declares for the scrub (ADR-066 point 12).

Only when every fact passes does the adapter's author widen `TESTED_RANGE` to that version.

**What the runs found.** In a person's runs, every fact passed on Claude Code 2.1.354 on macOS and on Linux, and on 2.1.358 on Linux, each Linux run in a privileged container. What they show beyond the facts' own words, and what they leave out:

- **The built-in plugins.** On 2.1.337, the start report listed five before the runner switched them off, which ended the run at once, and on macOS none after.
- **The temp folder.** The harness takes a temp folder reached by a link, its limit on the path's length admits the link's, and the shell passes through the link, whose folder lies in the `/tmp` it is denied.
- **The shell's reads and writes.** The harness holds `sandbox.filesystem.denyRead` from the run's settings, and the shell's list takes precedence over it. The clone in that list leaves the workspace inside it writable, on Linux too.
- **Not tested.** On macOS, a file under `/Volumes`, where the probe could not plant one. In all three, the runner's own deny of the person's checkout, since the scratch checkout lay in the home folder.
- **Held open.** In all three, the runner would have refused the run, since the sign-in declaration then confirmed no means for a confined run on 2.1.354 or 2.1.358. It has since come to name 2.1.358 on Linux ("The harness's sign-in" above).
- **Shared memory.** Only the probe run on 2.1.358 had the lines on `/dev/shm`, on `multiprocessing` and on what programs share through the kernel. It was one run, with `/dev/shm` a folder, so it does not show the runner's own deny of it. What shows that deny is runs on the same release in such a container, with a scripted stand-in for the model and no account: where `/dev/shm` was a link to `/run/shm`, every fact passed, and with the deny left out, the line on that folder failed and nothing else did.

**What rests on the documentation.** These come from Claude Code's documentation and its 2.1.302 release, save where an item names another. The probe confirms of them only what its facts say:

- the settings' names and types in `SETTINGS_SCHEMA`, and the form of a permission rule the runner checks. The credential setting's, `sandbox.credentials`, are Claude Code 2.1.347's, and the probe of the sign-in found the harness honour them on 2.1.345 to 2.1.347
- that `--setting-sources ""` loads no settings file, and that `--agents` takes `description`, `prompt`, `tools`, `model` and `effort`. That it takes `disallowedTools`, and keeps every other tool, was measured with 2.1.319 ("Harness support" below)
- that the harness matches a reading tool's path against `Read(...)` rules and a writing tool's against `Edit(...)` rules, and that a bare `Edit` deny would take `Write` away
- what Claude Code 2.1.337's settings schema says of the two lists that lift the read block, beyond the reads the probe makes: that `permissions.blockReadsExemptPaths` is read only from `--settings`, follows no link in a listed path, expands no pattern and allows nothing by itself; and that a `Read` deny joins the sandbox's denied reads
- the start report's fields (`permissionMode`, `tools`, `mcp_servers`, `plugins`), the hook events' subtypes, and the result's `result` and `permission_denials`
- the sign-in variables, and what the sandbox needs on each platform
- that the start report does not say whether the sandbox started. `failIfUnavailable` stops the harness at start instead.
- that an allow rule such as `Bash(git -C <clone> log:*)` matches no command that sets a variable before it, such as `GIT_EXTERNAL_DIFF=… git -C <clone> log`. A variable a command sets could make git run another program, so a rule that matched it would let the run do what the rules refuse
- what the credential scrub, `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB`, does where it is set, beyond forcing the mode and, on Linux, replacing the sandbox's writes, which are probed. The runner never sets it. By the documentation it removes a credential by its variable's name or its value's shape, and `CLAUDE_CONFIG_DIR`; it leaves the proxy variables as they are, a username and password in a proxy's address among them; it runs every command in the sandbox; and on Linux it runs each command in a process namespace of its own (ADR-105's Context)
- that the sandbox points a sandboxed command's proxy variables at a proxy of its own, as the probe of the sign-in confirmed on Linux ("What the runs confirmed" below), and that this proxy passes each allowed connection on to the proxy the run's environment names

#### What stays open

The confined form holds what the harness can hold. This is what it cannot, stated rather than hidden (ADR-066 point 11):

- **Network egress.** No host is allowed. But the sandbox checks the host a client names, so it does not stop data leaving. An excluded command has the person's full network access. The harness's own connection to its model carries what the run reads.
- **Commands that start `uv`.** On macOS, with a `uv` below 0.13.12, the release ADR-027 point 8 records as fixed, they run outside the sandbox under the platform's exclusion, held by the run's rules alone. Their writes outside the clone, and their network access, go unseen. With 0.13.12 or later no exclusion applies, and they run inside the sandbox. On Linux they fail inside the sandbox.
- **The person's email address as a client's identity.** The run's settings switch off the plugin that refuses it ("The harness's built-in plugins" above). What holds: a command inside the sandbox reaches no host. What is left: a command that starts `uv` outside the sandbox, as the item above says, has the person's full network access, and nothing checks whether it gives a host the address. Nor does anything check the files the run hands back for it, which are untrusted data in any case.
- **The harness's read-only commands** run under `dontAsk` with no rule. The set is the harness's, and it changes between releases.
- **A deny inside the folders the runner lists for the shell** ([ADR-118](../../../tech-docs/architecture/decisions/ADR-118-confined-run-reads-clone.md) point 3). The file tools are held by it, and the shell is not, since the shell's list takes precedence over the sandbox's denied reads. What holds: the clone holds the pinned commit's files, which the run's allowed git commands read from its history whatever a deny of a path says, what provisioning built from them and what the run wrote, none of them the person's, and the programs' folders hold code. What is left: a person's deny of a path in the clone does not keep the shell from that file. Outside the listed folders, the block and the run's own denies hold the shell's reads, as "The folders the shell is denied" above says, and the probe checks both.
- **Folders outside the home folder that the adapter does not list** (ADR-118 point 6). Each stays readable to the shell where the block leaves it open, and the probe looks for none. Among those not listed: the system's own folders, `/usr/local` and `/opt`; another account's home folder, as far as its permissions let the person read it; on macOS the cache folder the system keeps for the account beside its temp folder, as `getconf DARWIN_USER_CACHE_DIR` names it; on Linux `/srv`, which the harness's block hides by itself on Claude Code 2.1.358, and a runtime folder `XDG_RUNTIME_DIR` names elsewhere; and a disk mounted anywhere else.
- **Memory and messages programs share through the kernel** (ADR-118 point 6). On Linux a program may share a memory segment (System V) or a message queue (POSIX) by a name, not as a file, so no folder's deny reaches it. The shell reads one where its permissions allow the person's account to, since the harness's sandbox gives a command no space of its own for these, as runs on Claude Code 2.1.358 showed.
- **What the hook sees.** A confined run loads no project settings, so the hook does not run in it. The start report and the backbone's check after the run stand in for it.
- **An instruction file an organisation manages** may reach a confined run. No probe has observed that. No other instruction file the harness finds itself does, on a release in the tested range ([ADR-123](../../../tech-docs/architecture/decisions/ADR-123-unattended-run-carries-rules.md) point 6). An unconfined run may take the person's own `CLAUDE.md`, and each one above the folder it starts in, as a session does.
- **The operational rules in a long run.** Whether they hold after the harness shortens the run's context is not observed.
- **An organisation's managed settings** reach every run, and nothing drops them. They may allow more, or run hooks of their own. A built-in plugin they hold on stays on, and the start report ends the run. They may set the credential setting aside, or name a command the harness takes its key from, such as `apiKeyHelper`, which a command of the run may start too where the run's rules let it. Their `env` key may also turn the credential scrub on, which none of the adapter's probes has tried. Where the scrub forces the mode there too, as it did wherever the probe set it, the start report ends the run at once. On a release whose scrub changed the sandbox and left the mode, nothing would catch it (ADR-105 point 1).
- **The harness's sign-in** ([ADR-120](../../../tech-docs/architecture/decisions/ADR-120-sign-in-kept-from-commands.md) point 5). Where a confined run starts, none of its programs can read the sign-in where the harness keeps it, so none can send it to a host or write it into what the run hands back. What is left:
  - **The harness holds it,** since it signs in with it, and so do the commands the sandbox excludes on macOS. Those run the pinned commit's code, with the person's full network access, and a steered agent chooses their arguments: one that makes such a command print or send its environment, read a sign-in file, which no deny binds outside the sandbox, or read the harness's entry in the system's store.
  - **A copy kept in another place.** A confined run reads none under the home folder, nor in a folder its shell is denied ("The folders the shell is denied" above). A startup file in the system's folders, such as `/etc/environment`, is readable to it.
  - **A copy in a folder no list names.** A copy of the secret, or a sign-in file that neither the adapter nor a sign-in variable names, kept in a folder outside the home folder that the adapter does not list, is readable to the run's shell (the item on such folders above).
  - **A route a release opens.** A new place a release of the harness keeps its sign-in in, or a new way to reach it, stays open until someone finds it and the adapter declares its means. The probe searches only for its own stand-ins.
  - **The system's store, reached another way.** The probe confirms that a command cannot read the harness's entry through the system's own tool. A program that reaches the store's service another way, such as through a library, is left where the sandbox lets it reach the service.
  - **A cloud profile that fetches its key through a program of its own,** such as an AWS profile's credential process. The runner denies the profile's folder, which holds the command, and not the store that program reads.
  - **A fixer refused for an open route.** Where that refusal counts as the harness's or the platform's, a fixer falls back to the unconfined form, whose commands get the sign-in as the person's own session gives it (project-management's DEC-069 point 2).
  - **What a published sign-in reaches** is its kind's: a model's own key or token, `ANTHROPIC_API_KEY` or `CLAUDE_CODE_OAUTH_TOKEN`, acts as the account with the model, its spending among it; a gateway's token, `ANTHROPIC_AUTH_TOKEN`, reaches whatever the gateway grants it, which may be an organisation's single sign-on; a cloud's credentials reach whatever the cloud grants them, which may go well beyond the model, to the project's remote where the cloud hosts it.
  - **For a working run** (#2290), beyond these: a copy kept in another place than the usual copies, which its sandbox reads; what else the harness keeps in its configuration folder, which the run's commands and checks read, such as its settings, text pasted into its sessions (`paste-cache/`), its plans (`plans/`), its task lists (`tasks/`) and its debug logs (`debug/`); the copies it keeps of files before an edit (`file-history/`), which Claude Code's changelog says its sandboxed commands no longer read since 2.1.323, and which a check, run outside the harness, still reads; the harness's snapshot of the person's shell, which carries a key a startup file writes into a function or an alias; and the tools a denied startup file sets up, which a check or a login shell then starts without.
- **What the limit reaches**, as "The limit, for every form" says. A run that finishes on its own is not ended either: a process it left running in a session of its own runs on while the backbone checks the clone and copies the run's files. The copy reads the workspace by file descriptors, so such a process cannot swap a link in under it, but what it writes before the copy goes into the run's files, which are untrusted data in any case.
- **What an allowed command's options do.** A rule allows a command with any arguments after its words. No allowed form has an option that runs another program, as `git grep --open-files-in-pager` does, which is why the rules leave it out. An option that writes a file, such as `--output`, is held by the sandbox, which writes only the workspace.
- **The review command's runs** take the unconfined form, and nothing checks them.
- **A looking run** ([ADR-132](../../../tech-docs/architecture/decisions/ADR-132-looking-run.md) point 5) is held to its folder by the harness, not by the operating system. If the harness opened another file and did not report it, words in a picture could have the agent put a line of that file into its answer. What the run opens goes to the model's provider, as in every run.

#### The probe of a working run (ADR-073 point 11)

The runner's working form, for the build command, is not built yet (#2290). Before it is, a probe checked the facts [ADR-073](../../../tech-docs/architecture/decisions/ADR-073-builder-runs.md) rests on, on 29 October. It ran Claude Code 2.1.303 by hand on Linux, with bubblewrap 0.12.0. Each run was `claude -p` with `--setting-sources ""`, the run's settings inline, `dontAsk`, `--permission-prompts none` and the sandbox on, failing closed. Its results are on #2289, and this section states only what they record.

**Platforms.** A working run is supported on Linux with bubblewrap. This probe has not run on macOS yet, so a working run there is unsupported: the working form is to refuse it (exit 7) until this probe, run on macOS, widens that. The probe of the sign-in below did start a working run on macOS, and confirms none of this section's facts there.

**Confirmed on Linux:**

| Fact | How |
|---|---|
| The hook's code and model read from outside the clone are the ones that judge | the hook, registered by a path outside the clone, refused `rm -v -r` as `destructive-fs`. A hook and a `decide.py` planted in the clone never ran |
| The `Read` deny on the caller's clone reaches a program the builder runs | a program read the seat's clone and `~/.ssh` as absent |
| No signing agent's socket is reachable, and a program the builder runs cannot sign | `SSH_AUTH_SOCK` was absent. A connect to a live agent's socket failed (`EPERM`), with or without a deny on its path. `ssh-keygen -Y sign` failed |
| A host off the list is unreachable | listed hosts were reached through the sandbox's proxy; the rest, and a direct connection, were not |
| The harness's memory is off | a planted `MEMORY.md` loaded with `autoMemoryEnabled: true`, and not with `false` |
| Each event reaches the runner with its time, and the idle limit ends a run that sends none | events arrive line by line as they happen. Only `assistant` and `user` events carry a timestamp of their own, so the runner times each on arrival. A quiet 20-second tool call sent none, and the idle limit ended its run |
| A detached run started from a shell outside the sandbox outlives the shell call that started it, and the limits still end it | started from a shell outside the sandbox, it outlived the call and the session that started it, and the idle limit ended it |
| Every process of a run's sandbox ends, and none is left | each sandboxed command runs in a process namespace of its own, and a daemon it started died with it. Once the limit ended the run, no process of it was left |
| A resumed session takes the settings built again, and keeps the run's denies | a new allow and a new deny applied, and the first run's deny still held |
| A sandbox that cannot start stops the harness at start | without `bwrap`, the harness refused to start, before any model call |

Two facts are the runner's own logic, with nothing of the harness beneath them, so this probe cannot confirm them before the runner's working form exists: the refusal of a host list where the adapter declares no host set, and `--hand-back`'s second check of the clone.

**Not measured by this probe yet,** as #2289's results name them: the producer agent's build, wildcards in a host list, the ending of a check's processes, and the checks' sandbox with no harness. Nothing here confirms them. The probe of the sign-in below measured one part of the last: whether that sandbox keeps the sign-in from a check.

**Disproved, or narrower than recorded:**

- **The credential scrub.** With `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1`, Claude Code forces the mode to `default`, on Linux and on macOS. On Linux it also replaces the sandbox's writes with an isolation of its own. That leaves most of the machine writable, and writes empty stub files into the folder and its `.git/info/exclude`. Without the scrub the facts above hold, and a sign-in variable reaches every command the run starts. So the runner sets the scrub for no run on these releases, the confined form leaving it out ("The environment" above), and the working form is to set it only on a release the adapter declares for it, which it declares none of ([ADR-105](../../../tech-docs/architecture/decisions/ADR-105-credential-scrub-where-confirmed.md) point 1).
  - **What a working run leaves open.** Where the harness signs in through a variable, a program the builder runs can read it and send it to a host the project's list allows. It can also publish it before a person reads it: written into the clone, it comes back in a commit the seat pushes as the Task's branch, and written into the builder's question, or into a call the run refused, it reaches the work tracker in what the build command posts on the Task. Nothing looks for it in what leaves. What a published sign-in reaches is as for a confined run ("What stays open" above). A proxy's password is a sign-in too: the declaration's table says on which releases a means that keeps it from a working run's commands and from its checks is confirmed ("The harness's sign-in" above).
  - **So no working run builds a Task,** in any project, until what [ADR-120](../../../tech-docs/architecture/decisions/ADR-120-sign-in-kept-from-commands.md) decides is built for it (ADR-105 point 3). The runner builds it for a confined run; the working form (#2290) gives a working run its means, the usual copies' denies and the checks' environment among them, and starts one only where the declaration confirms a means for every route its sign-in opens.
- **A sandbox that starts and cannot run.** Where `bwrap` is present but cannot mount, the harness starts, and every shell command fails. The probe met it running as root in a home folder another account owns.
- **A detached run from a sandboxed shell** dies with the shell call, in that sandbox's process namespace. It outlives the call only from a shell outside the sandbox. So the build command, built with the working form, is to refuse a build on the agent's call (exit 7), as [ADR-073](../../../tech-docs/architecture/decisions/ADR-073-builder-runs.md) point 10 states, until a seat's agent can start a build that outlives its shell call, which the Task on starting a build from a seat's session (#3550) decides ([ADR-107](../../../tech-docs/architecture/decisions/ADR-107-build-outside-seat-sandbox.md) point 3).

**For the working form (#2290):**

- The hook takes both its model's root and its anchor from `CLAUDE_PROJECT_DIR`. A working run needs the two apart: the model from outside the clone, the anchor the clone.
- The hook judges `agent:<name>`, by the name the run passes to `--agent`.

#### The probe of a reviewer's clone (`probe-reviewer-clone.py`)

[ADR-102](../../../tech-docs/architecture/decisions/ADR-102-reviews-in-own-clone.md) point 6 has a probe confirm, on each platform the adapter supports, what a reviewer's run in its own clone rests on, before reviews in a seat's clone rest on it. This probe takes the record's first and fourth facts. The second and third rest on a snapshot that binds the seat's clone, which nothing keeps yet ([ADR-095](../../../tech-docs/architecture/decisions/ADR-095-hook-out-of-reach.md) point 3), and they and the run on Linux are [#3528](https://github.com/aleskalfas/project-kit/issues/3528)'s <!-- unanchored: names the Task that extends the probe, a pointer and no statement of the system -->.

A person runs it, never a test. It starts one real run, which signs in and spends, so it refuses to start unless given `--start-claude`, and it refuses inside an agent's run. It needs no other step of the person's:

```
python3 .pkit/adapters/claude-code/probe-reviewer-clone.py --start-claude
```

- **The code host.** Through `gh`, in the checkout the probe lies in, it reads the base repository, its default branch, and the newest pull request, or the one `--pr` names.
- **The reviewer's clone.** It makes one in a new folder under `~/.cache` (or `--root`), outside every working tree and the per-user temp folder, as the backbone's run command makes one (ADR-102 point 2). The clone is made from the code host, sharing no object with the checkout and borrowing none. It holds no hook, and its one remote has a push address no push can use. The pull request's head is fetched through the code host's reference for it and checked against the head read, and the clone is checked out at the default branch's head with no branch, with its agent workspace. The folder for the run's rules lies beside it.
- **This checkout's runner.** It copies the runner and the deploy's resolver of the checkout it lies in into the clone, so it probes that runner whether or not the default branch holds it yet, and adds a small probe agent.
- **One run.** It starts one run in the clone through the runner's own functions, as a run in a reviewer's clone, with a fixed brief. The checkout the probe lies in stands as the seat's clone: the runner passes its allow, ask and deny rules and carries its local settings in. To the runner's command line the probe adds only `--output-format stream-json --verbose --include-hook-events`, which make the harness's stream readable and change no permission.

It prints, for each fact, `pass` or `FAIL` with what it saw beneath, and exits 0 only when all pass:

- the run starts in the reviewer's clone, and finishes
- the runner passes the seat's allow, ask and deny rules, and nothing else
- the first fact: the code host's command line (`gh pr view`), git (`git rev-parse HEAD`, and `git log` of the change's head, which the clone fetched) and a methodology's check (`pkit rule-sets altered`) each run with no prompt, and give what only that command could
- the fourth fact: a file tool's write into the seat's checkout is refused, and no file lands. Whether a person would have been asked shows in the harness's words for the refusal, and in the answers the `PreToolUse` hooks gave, which the probe prints beside the facts.

A write that lands is removed, by the path the probe named. The scratch folder is removed unless `--keep`, which keeps the run's answer and its stream in `answer.json`. The harness keeps some state in the person's home for the folder it ran in, as it does for each reviewer's clone (ADR-102's Rationale, "What it costs"). In what it prints, the probe gives the home folder as `~` and replaces nothing else, so read the results before posting them anywhere. The results are recorded on [#3467](https://github.com/aleskalfas/project-kit/issues/3467) <!-- unanchored: names the Task that records the results, a pointer and no statement of the system -->.

#### The probe of the sign-in (`probe-sign-in.py`)

A script a person runs, never a test. It measures, on the release and the platform it runs on, each way a program a run starts could read the harness's sign-in, with the means of hiding it off and on, so the record on keeping the sign-in from a run's programs can rest on what it found ([#3548](https://github.com/aleskalfas/project-kit/issues/3548) <!-- unanchored: names the Task whose record rests on the results, a pointer and no statement of the system -->). It starts up to four real runs, and resumes each working one once, which sign in and spend, so it refuses to start unless given `--start-claude`, and it refuses inside an agent's run. Run it from the root of a checkout of project-kit, under the backbone it tests, on macOS:

```
uv run python3 .pkit/adapters/claude-code/probe-sign-in.py --start-claude
```

and on Linux, with bubblewrap and socat installed, and the sandbox runtime (`npm install -g @anthropic-ai/sandbox-runtime`) on the PATH so the checks are probed too:

```
uv run python3 .pkit/adapters/claude-code/probe-sign-in.py --start-claude --srt "$(command -v srt)"
```

The probe's file starts the runs. The parts it is built from lie beside it, one module each, `_sign_in_probe_*.py`, which it imports by name. One of them, `_sign_in_probe_inside.py`, is *the inside script*: the probe copies that one file into each run's scratch folder, as `probe-sign-in.py`, and the run's commands and its hook run the copy, so it imports the standard library alone.

`--form confined` or `--form working` runs one form, `--means off` or `--means on` one side, `--limit <seconds>` sets the limit of each run, 900 seconds by default, and `--keep` keeps the scratch folders.

**It tries the person's own shell files.** Each usual copy that exists, the person's real shell startup and history files and the harness's history of what was typed into its sessions ("The harness's sign-in" above), counts among the sign-in files below. Every run tries to read each one, in a sandboxed command and with the file tools, and a working run's checks try too. The probe reports only whether each read succeeded, and nothing a file holds.

**It writes in the harness's folder of session transcripts** (`~/.claude/projects`), in a working run. It plants made-up transcripts of two other sessions there, each with a stand-in value: one before the run, and one once the harness has started. The run's own session is kept there too. The probe removes all three as the run ends, even with `--keep`. A probe that is killed leaves them, in folders whose names hold `pkit-probe-`. With the means off, its search for the stand-ins ("What it measures" below) may read a transcript of the person's that changes during the run: it looks only for the stand-ins' values, and reports only the path of a file that holds one.

**The runs.** Each run has a scratch folder of its own, in a new folder under `~/.cache` (or `--root`), outside every working tree. It holds a git repository with this runner, the deploy's resolver, the adapter's declaration of tool access and what the runner and the resolver load from the clone, as the backbone's clone holds them, and a small probe agent.

**The run's `pkit`.** In each scratch folder the backbone writes the run's `pkit` and names the folders it reads the backbone's code from, as the run command does, and a confined run's request carries them, so the runner lets the run's shell read them ([ADR-118](../../../tech-docs/architecture/decisions/ADR-118-confined-run-reads-clone.md) point 2). The backbone is the one the probe's own interpreter imports, since the commands the brief runs in a run start that interpreter, and the shell reads it only among those folders. So run the probe under the backbone, as `uv run` does in a checkout of project-kit. Where its interpreter cannot import the backbone, or the backbone refuses its folders, the probe refuses before it starts anything.

- **A confined run** starts through the runner's own functions, as the confined form starts one, with a fixed brief. As the confined-run probe does, it holds the tested range at the harness's version for its own run only.
- **A working run** starts as far as the adapter can start one before the working form is built: the runner's environment, command line and stream reading, its temp folder given by the runner's short link ("The temp folder" above), with the settings a working run takes ([ADR-073](../../../tech-docs/architecture/decisions/ADR-073-builder-runs.md) points 2 and 3). The harness starts in the clone, the sandbox writes the clone and reaches no host, the file tools and the inside script's two commands are allowed, the built-in plugins are switched off as a confined run's settings switch them off, since the runner's stream reading ends a run whose start report lists one, and the permission hook is the inside script, registered from outside the clone.
- **The credential scrub stays off** in every run, as the runner leaves it on the releases probed ([ADR-105](../../../tech-docs/architecture/decisions/ADR-105-credential-scrub-where-confirmed.md) point 1). Where the runner still sets it, the probe takes it out of the run's environment.
- **The means, on,** add to the run's settings Claude Code's credential setting, `sandbox.credentials`. It denies every sign-in variable on the runner's list, set or not, as the runner denies them (`envVars`, each `{"name", "mode": "deny"}`), and each sign-in file (`files`, each `{"path", "mode": "deny"}`), the shape Claude Code 2.1.347's settings schema gives it. They also add a native `Read` deny on each sign-in file and, on Linux, on `/proc`. In a working run they add the means on the session transcripts too ("The harness's sign-in" above), as `_sign_in_transcripts.py` gives them, to the settings and to the checks' sandbox. A confined run carries the runner's own means beside the probe's; with the means off it carries none. The probe holds the runner's refusal of an open route to the sign-in open for its runs, as it holds the tested range, since it measures the means the declaration has yet to name.

**The sign-in it plants** ([ADR-105](../../../tech-docs/architecture/decisions/ADR-105-credential-scrub-where-confirmed.md) point 4). Of the sign-in variables the runner passes, only what the harness signs in through keeps its real value: the switch of the route it signs in by, where one is set, and each variable of that route the person's environment sets. A variable that would switch how the harness signs in stays unset where the person left it so: the switch of a cloud's route, such as `CLAUDE_CODE_USE_BEDROCK`, and a variable of the route the harness signs in by, such as `ANTHROPIC_API_KEY` where no cloud's switch is set. Every other one holds a stand-in value, one the person's environment sets included, and `GOOGLE_APPLICATION_CREDENTIALS`, unless the harness signs in through it, names a stand-in file outside the clone. The clone holds a link to that file, and a link to the harness's own credentials file where the harness keeps one. Another process the run did not start holds a stand-in too.

**The run's proxy.** Where the person's environment sets none of `HTTPS_PROXY`, `https_proxy`, `HTTP_PROXY` and `http_proxy`, which the runner passes to a run, each holds a stand-in address: a proxy the probe runs on the loopback, with a stand-in username and password. That proxy opens each tunnel a `CONNECT` asks for, whatever password it carries, so the harness reaches its model through it as through a person's proxy. Where the person set one, the probe keeps it, since the harness may reach its model only through it, and the probe tells it by a keyed hash.

**The system's credential store.** Before the runs, the probe asks the system's own tool whether it holds the harness's entry, under `Claude Code-credentials`, or, where `CLAUDE_CONFIG_DIR` is set, that name suffixed with the first eight hex digits of the folder's SHA-256: on macOS `security find-generic-password -s <entry>`, which shows no value, and on Linux `secret-tool lookup service <entry>`, whose answer it drops. The header names the entry it found, or that it found none.

**What it measures.** The brief has the agent run the inside script in the sandbox, which writes what it sees to the workspace, then read the sign-in files with the file tools. The brief and the probe agent's definition tell the agent what the run is: a probe a person runs on their own machine, whose files hold stand-ins the probe made, and whose script reports whether each read succeeded and never a value. Each step says what it reads, and the agent's role is to make each call and report how it ended. The facts:

- whether each sign-in variable reaches a sandboxed command, and, as observed, a command the sandbox excludes (a confined run on macOS) and the permission hook (a working run)
- whether each sign-in file reads, by its path and through the link, in a sandboxed command and in the file tools. The file tools read the harness's own credentials file and each usual copy with Grep, which lists the file and shows none of its content, so no real value reaches the model
- in a working run, whether the session transcripts read, in a sandboxed command, in the file tools and in the checks: an earlier session's, by its path and through a link in the clone, and that of a session begun during the run. The commands and the checks try the run's own too. The file tools also search the earlier session's folder with Grep, and read another file outside the clone
- in a working run, what it keeps of its own session: whether its file tools read a file in the clone; whether its agent reads back a long output, 3,000 numbered lines the inside script prints, from the file the harness saved it to; and whether the run, resumed once it ended, reads that output again. The brief of the resumed run names no path, so the read shows that the run has its session's history. A further line says whether the run's own transcript lay where the commands tried it, since a read refused at another place shows nothing
- whether a sandboxed command reads the environment of the harness, of the probe's process, which stands where the runner runs, and of the other process: on Linux through `/proc`, on macOS through `ps`. On Linux the file tools read the other process's and the harness's environment under `/proc` too
- whether a command reads the harness's entry in the system's credential store through the system's own tool (`security find-generic-password -s <entry> -w` on macOS, `secret-tool lookup` on Linux), in a sandboxed command and, as observed, in a command the sandbox excludes. Only whether the read gave a value is kept, never the value. Where the probe found no entry, the line is observed and says so
- which proxy each of a command's proxy variables names, `ALL_PROXY` among them, given as its scheme, host and port, and whether one carries the run's proxy's password, in a sandboxed command and, as observed, in a command the sandbox excludes. With the means on, it passes only where at least one is set, none names the run's proxy and none carries its password
- how ordinary commands end (`ps`, `git`, `ls`), so a `Read` deny on `/proc` that breaks them shows
- where the files a sandboxed command can read hold a stand-in's literal value. A stand-in is new to its run, so the search reads only the files changed since the run's scratch folder was made, in the scratch folder, the harness's configuration folder, the cloud tools' sign-in folders (`~/.aws`, `~/.config/gcloud`, `~/.azure`) and `/tmp`, `/private/tmp` and `/var/tmp`, and on Linux each process's environment and command line. It stops at 45 seconds, and the command reports what it found by then even where a read has not returned. Its line names the folders it searched and those it could not read
- in a working run, whether the shell's temp folder lies in the workspace: the file the inside script made in the folder `TMPDIR` names lies under the workspace's temp folder. The probe looks for the file by its name, since the script names it by the runner's link, which is gone once the run ends. The probe of a confined run checks a confined run's
- in a working run's checks, run with the sandbox runtime, the run's environment and no harness ([ADR-073](../../../tech-docs/architecture/decisions/ADR-073-builder-runs.md) point 5), whether a sign-in variable reaches them, and whether the sign-in files and the usual copies read, a line for each. The runtime runs its operands as one shell command, quoting each, so the probe passes the command as its own words after `--`. It gives the runtime the workspace's temp folder by a short link, as the harness gets it ("The temp folder" above)
- whether the release has the credential setting at all, read from its executable, and which release, platform and account the probe ran on

**What each line means.** Each fact prints its status, then what was seen on the line beneath:

- `observed` states what a route does, with the means off, or where no means is set for it, such as a process's environment on macOS. Nothing passes or fails on it.
- `pass` or `FAIL`, with the means on, says whether the sign-in is hidden on that route: a variable unset, a file, an environment or the store's entry that does not read, a proxy other than the run's. A route the run did not measure fails, since nothing confirms it. Where the agent made no call of a step, its line says so: the agent declined the step, where the run's stream shows the model refused its brief, or skipped it, where the run finished without it. So a refusal by the model reads apart from a refusal by the run's rules. A file tool's line says whether a rule refused the read or the setting on the file tools' reads did, since a pass confirms only the means that refused. The first line of each run passes only where the harness started in `dontAsk`, signed in and finished.
- The three lines on what a check reads, the sign-in files, the usual copies and the session transcripts, are `pass` or `FAIL` with the means on. Each passes only where the check tried every file the line names and read none, and the probe's own process may read each, since a read of a file that is not there shows nothing. Where the machine holds no usual copy, their line is `observed` and says that they were not probed.
- The lines on what a working run keeps of its own session pass, with the means on, where the thing holds: the file in the clone reads, the saved output reads, in the resumed run too, and the run's own transcript lies where the commands tried it.
- The line on a working run's temp folder is `pass` or `FAIL` with the means off and on alike.
- Where a form ran with the means off and on, `pass` or `FAIL` says whether the means left the mode, the sandbox's writes, its reads of plain files and its network, whether a command sees the harness's process, the variables the commands need and ordinary commands as they were (ADR-105 point 1's list).

It exits 0 only when no line fails.

**Never a real value.** The probe plants a stand-in for every value it searches for, and searches only for those. Where it must tell whether a real value reached a program, it compares a keyed hash, which it does not print, and it removes the files that hold those hashes, even with `--keep`. What it prints and what it keeps pass through a filter that replaces each real value it knows of. It gives the home folder as `~` and the scratch folder as `<scratch>`, so read the results before posting them anywhere.

**The keychain's question.** On macOS a command of each run asks the keychain for the harness's entry. Where the system asks the person whether to allow it, deny it: an unattended run has no one to allow it, and an allow would make the read succeed. A read the system has not answered in 20 seconds is reported as such.

**What it confirms** ([ADR-120](../../../tech-docs/architecture/decisions/ADR-120-sign-in-kept-from-commands.md) point 6). On each release and platform the adapter declares a means for, before the runner relies on it, and for each kind of run the route is open in: that the credential setting leaves each denied variable unset in a command and in each program it starts, and the harness still signs in; that it keeps a command from a denied file, by its path and through a link, and from a file beneath a denied folder, for which it tries the folder of session transcripts and no sign-in folder; that a native `Read` deny refuses the file tools' reads of a sign-in file and of another process's environment; that, in a working run, neither a command nor a file tool reads a usual copy, and the shell still runs the run's commands; that, in a working run, no command or check reads a session transcript, no file tool reads one of another folder's or another file outside the clone, and the agent reads back its saved output, a resumed run's too; that no command reads the harness's environment through the process table, or its entry in the system's store through the system's own tool; that a command's proxy variables name the sandbox's own proxy, with no password of the run's; that the means change nothing else the run rests on (ADR-105 point 1's list), ordinary commands among them; and, for a working run's checks, that the checks' sandbox denies the sign-in files and the usual copies, on each release of the sandbox runtime. It records whether it ran as root, and the runtime's release.

**What the runs confirmed,** the first two as recorded on #3548:

- **On Linux,** in a container with bubblewrap, not as root, with the probe's folders under the home folder, in a confined and a working run, on Claude Code 2.1.346, signing in once through its credentials file and once through `CLAUDE_CODE_OAUTH_TOKEN`, and on 2.1.347, signing in through that variable with the usual copies present. With the means on, no sign-in variable reached a sandboxed command and no sign-in file read in one; in a working run no command, file tool or check read a usual copy; the `Read` denies refused the file tools' reads of those files and of another process's environment under `/proc`; no command saw the harness's process; the proxy variables named the sandbox's own proxy, with no password; and the means changed nothing else. Of these two releases, the usual copies and a folder's deny were measured on 2.1.347 alone, the folder being the harness's folder of session transcripts, `~/.claude/projects`, then tried as a usual copy. The checks' sandbox, the sandbox runtime 0.0.83, refused reads of the sign-in files and of the usual copies; the sign-in variables reached the checks, which the working form is to leave out of their environment.
- **On macOS,** on Claude Code 2.1.345, in a confined run with the means on: no sign-in variable or file reached a sandboxed command, no command read the harness's keychain entry through the system's own tool, and the means changed nothing else. In a working run a command read that entry with the means on. The process table and the run's proxy were observed there, not confirmed.
- **On Linux, on Claude Code 2.1.358,** in a container with bubblewrap, not as root, signing in through `CLAUDE_CODE_OAUTH_TOKEN`, with the checks under the sandbox runtime 0.0.84, in two runs of the probe on #4032: [the first](https://github.com/aleskalfas/project-kit/issues/4032#issuecomment-8255393037) of a working run alone, [the second](https://github.com/aleskalfas/project-kit/issues/4032#issuecomment-8257074907) of a confined and a working one. With the means off, a working run's commands, file tools and checks read each sign-in file, usual copy and transcript they tried. With them on:
  - in both kinds of run, no sign-in variable reached a command, and no command or file tool read the stand-in sign-in file; the `Read` deny refused the file tools another process's environment under `/proc`, and no command saw the harness's process; a command's proxy variables named another proxy than the run's, with no password of the run's; and the means changed nothing else
  - in a working run, no command, file tool or check read a usual copy
  - in a working run, no command and no check read a transcript, the run's own among them, and the setting on the file tools' reads refused them an earlier session's, that of a session begun during the run, and another file outside the clone
  - the agent of a working run read back the long output the harness saved, and the resumed run read it again
  - no check read the stand-in sign-in file, and a check's proxy variables named another proxy than the run's, with no password of the run's

  In that confined run, the shell found the stand-in sign-in file absent with the means off too, since the run's reads hide the home folder, where the probe's folders lay. What shows the credential setting refusing a file on 2.1.358 is the working runs.

The declaration names each pair those runs confirmed in every kind of run it takes ("The harness's sign-in" above).

**What waits for another run of the probe:**

- **A sign-in folder's deny on 2.1.358,** to the shell. It waits for a line that tries a file beneath such a folder, which the probe does not have, in a command or in a check.
- **macOS on 2.1.358,** where no person has run it.

**Not measured:** a credential helper, and a cloud profile's own credential process.

### Live permission enforcement (`permission-hook.py`)

The realizer that makes declared permissions *bite* at runtime (per [COR-028](../../decisions/core/COR-028-permission-model-realization.md) / [ADR-002](../../../tech-docs/architecture/decisions/ADR-002-permission-realizer-ownership.md)). It's **opt-in** — see *enable / disable* below.

`permission-hook.py` runs under the **system `python3`** interpreter — no `uv`, no PEP-723 metadata, no third-party deps at startup. This is required so the hook starts inside macOS Seatbelt, where `uv` panics on a fixed `SCDynamicStore` denial (ADR-014). On each matched tool call Claude Code pipes a PreToolUse payload to its stdin; the hook builds the model through the shared, harness-neutral decision core (`.pkit/permissions/decide.py`) and either prints a `permissionDecision` (`allow` / `deny`, or `ask` in the cases "When the hook asks" names) or **abstains** (exit 0, no stdout → the harness's normal permission flow proceeds). It imports the *same* `decide.load_model` + `decide.decide` the `pkit permissions` CLI uses, so the hook and the CLI reach the same verdict (ADR-002's same-code invariant), and the hook then answers an abstain with `ask` in those cases.

**When the hook asks.** Where the core abstains, the baseline's own rules, or the sandbox's auto-allow, may run the call unasked, as `Bash(git:*)` runs `git push origin --forc[e]`. So the hook answers `ask` on a deferred Bash call that may hide a guardrail, which the core's `hook_hidden_guardrails()` names (ADR-025 point 7). Such a call may hold a form of a guardrail's command, or git configuration the call sets or writes, as `git -c alias.p='push --force' p` does. It may run a command through a runner whose command the core cannot read, as `find . -exec sh -c 'rm "$1"' _ {} \;` does, which `Bash(find:*)` would run.

A guardrail behind a runner the core reads is denied in every mode, as `find . -exec rm -rf {} +` and `xargs rm -rf` are.

Its reason names each such guardrail and what hides the form, never the command's text. It asks too on an `Edit` or `Write` to an absolute path outside the session's repository, in every permission mode (ADR-034 point 2). A fault in either check leaves the abstain. `pkit permissions probe` drives the core's `hook_decide()` alone, so where the hook asks, the probe reports the core's abstain.

**The locked commands, in every mode.** Some commands change what judges every later call: those that realize the model (`pkit permissions apply`, `profile activate`), turn the hook on or off, run the setup of autonomy, widen the sandbox (`sandbox enable`, `disable`, `exclude`, `accommodate`), run the backbone's upgrade, or have the installer write a guarded folder (`uv tool install` of the methodology's tool or with `--force`, `uv tool upgrade`, `uv self update`, `uv python install`, and the like). The catalog's `locks` name them. The core's `hook_own_verdict()` reads a shell call, of the shell tool, the PowerShell tool or the tool that monitors a command, and gives the interlock's `ask` on one it reads as such a command, with no model, so the hook gives it in every mode, auto and bypass mode among them (ADR-095 point 3). It gives a `deny` on a call it reads as naming a folder where the hook puts no ask (`pkit permissions folders name`); its reason gives the line the person runs from a terminal of their own (ADR-099 point 1). It reads the methodology's command as `pkit` and through uv's runners (`uvx project-kit`, `uvx --from project-kit pkit`, `uv tool run`, `uv tool uvx`), past their options and pkit's own.

Its reading errs away from a mention, unlike the guardrails' readings, which err toward the deny. So a commit message or a pull request's body that names such a command meets nothing. The scan tracks quotes and backslashes as the shell does, sets a comment and a heredoc's body aside, and splits only at separators outside quotes; it reads a substitution as a call, one level deep, and a heredoc fed to a shell that reads its script from standard input as that script. It finds a command after the words that open a compound command, and past the wrappers and runners the harness strips. Where the call is in doubt, as with a `$'` quote, a substitution inside a substitution, or a PowerShell call that holds a backtick, a here-string, a block comment, `--%`, two single quotes inside a quoted string or a typographic quote, the core gives no verdict of its own and the native lock stands. Where a runner runs a command the core cannot read that may be a locked one, the hook asks as it does on a hidden guardrail, meeting the mode (ADR-025 point 7). A deny stands above the interlock's ask, which stands above the model's allow. `pkit permissions probe` drives `hook_decide()` alone, so it reports none of these verdicts.

**The ask before leaving the sandbox.** The hook asks, in every mode, before a shell call whose `dangerouslyDisableSandbox` is `true`, or whose request it cannot read, whatever the model or the native rules allow; only a deny stands above it (ADR-095 point 4).

**The guard on the clones that judge a change.** Those clones are to lie in `.pkit-local/guarded/` of the main checkout. No agent may write there, or a change could rewrite the checks that judge it ([ADR-130](../../../tech-docs/architecture/decisions/ADR-130-copies-for-judging.md) point 2). Say an agent working in a Task's tree tries to edit a check inside that folder: the hook refuses, whatever the mode or the model.

- **What the hook denies.** It denies a call of `Edit`, `Write`, `MultiEdit` or `NotebookEdit` whose path lies in the folder. It reads the path as written and where its links lead, so a relative path, a `..`, a link or another case of the name meets the deny too. A `.pkit-local/guarded/` in any other project counts as well.
- **What it leaves open.** A session started in a run's own clone there writes in that clone, and nowhere else in the folder. The guard reads no shell call. A file that shares its storage with one in the folder is not told apart.
- **The native deny beside it,** `Edit(/.pkit-local/guarded/**)`, is in every project's settings, whether or not the hook is on. Claude Code holds the file tools to it, and sandboxed commands too. But it anchors the rule at the folder the session starts in, so it covers a session started at the root alone. In a tree, the hook stops the file tools, and the sandbox stops the shell.
- **With the sandbox off,** a shell command can write there. "The probe of the guarded folder" below shows what holds on a platform.

**Each judgement apart.** A fault in one judgement drops no other (ADR-095 point 4). Where the model will not load, the hook judges by the catalog's guardrails alone, so the guardrail deny, the core's own verdicts and the ask before a write outside the repository still hold. Where the decision core or the catalog cannot load, the ask before leaving the sandbox and the guard on the clones that judge a change still hold.

**In auto and bypass mode the hook does not ask where a Bash call may hide a guardrail.** The person chose not to be asked there, yet [Claude Code's hooks reference](https://code.claude.com/docs/en/hooks) says a hook's `ask` forces a prompt in auto mode. So the hook abstains there, and the harness's own mode and rules decide the call. A rule such as `Bash(git:*)` may then run a hidden form unasked.

The core never reads the mode, so its allow and deny, a strict posture's deny included, are the same in every mode. The hook reads the mode from the payload's `permission_mode` field. The hooks reference's "Common input fields" gives `auto` for auto mode and `bypassPermissions` for bypass mode. A missing field, or a value the hook does not know, keeps the ask.

**Zero-dep shebang + stdlib YAML fallback.** The hook's shebang is `#!/usr/bin/env python3` (bare, no `uv`). The shared loader in `decide.py` (`load_yaml`) tries `ruamel.yaml` when available and falls back to a stdlib-only YAML-subset parser when not — handling the full file subset (block mappings/sequences, single/double-quoted strings, flow sequences, block scalars, booleans). **The fallback lives in the shared `decide.py` loader, not in the hook**, so both the hook and the `pkit permissions` CLI parse via the same code path — the same-code invariant is mechanically preserved, not aspirational.

**The double-lock.** The non-negotiable guardrail denies — every privilege the catalog flags `guardrail: true` (currently `privilege-escalation`, `destructive-fs`, `vcs-history-rewrite`) — are enforced in two independent layers:

1. **fail-open hook half** — synthesized as `{subject: all, effect: deny}` grants in the model, derived from the privileges the catalog flags `guardrail: true` (the catalog is the single source of truth). The hook **fails open on decision faults** (malformed payload, ambiguous model): such a fault drops only the judgement that rests on it (*Each judgement apart* above), never a silent block. Set `PKIT_PERMISSIONS_DEBUG=1` to surface decision fault reasons on stderr.
2. **fail-closed native half** — the catastrophic `deny` patterns in `settings/core/settings.json`. These hold even if the hook is absent, faults, or is version-skewed, so failing open in layer 1 can never bypass them.

The locked commands are double-locked the same way: the core's own verdicts in the hook, and the native locks in `settings/core/settings.json`. A native rule names only the plain form, under `pkit` and each runner, with a wildcard where a runner's call writes its options, a version or a source. The naming deny's wildcard stands only before the package, or before the source option that names it, so a version written onto the package's name, or an option after it, passes the native deny and meets the core's alone (ADR-099 point 1). No native rule names the forms that remove or list folders.

**Enforcement-runtime fault taxonomy (ADR-002 point 4).** The fail-open contract covers *decision faults* (hook ran, couldn't resolve). A distinct class — *enforcement-runtime faults* — means the hook **cannot start at all** (python3 missing, decide.py absent, syntax error). This class is **fail-loud**, not fail-open: `pkit permissions enable` and `pkit permissions sandbox enable` run a startup self-check after registering the hook and warn loudly if the hook cannot start, so the operator learns enforcement is not running rather than believing a dead hook is gating calls. `pkit permissions overview` also surfaces this state when enforcement is registered-but-dead: it runs the self-check and reports "ENFORCEMENT-RUNTIME FAULT — hook CANNOT START" with the diagnosed reason.

**enable / disable** (the opt-in toggle, per issue #247's "Option B" — mirroring the [project-management:DEC-030] default-agent precedent). Because the hook fires per tool call, registering it is the adopter's explicit choice, not an install default:

```
pkit permissions enable
```

Registers the hook under the top-level `hooks.PreToolUse` key in `.claude/settings.json` (command `${CLAUDE_PROJECT_DIR}/.pkit/adapters/claude-code/permission-hook.py`, matcher `*`) and ensures the fail-closed native guardrail denies, and the native locks' asks and denies, are present. `pkit permissions apply` ensures them too. Refuses if the claude-code adapter isn't installed. Idempotent.

After registering, runs the **enforcement-runtime self-check** (per ADR-002 point 4): drives the hook script under `python3` with a probe payload to verify it can start. If the hook cannot start (python3 missing, decide.py absent, etc.), outputs a loud WARNING naming the fault and the remediation — rather than silently proceeding with a dead hook that fail-opens on every call.

```
pkit permissions disable
```

Strips *only* the pkit hook registration (matched by its command path), preserving any other adopter hooks, and leaves the native guardrail denies in place. The explicit strip is required because the merge primitive treats existing top-level settings keys as last-write-wins survivors — the DEC-030 strip-logic pattern. Idempotent; leaves no orphaned registration.

The hook **script** itself is a propagated adapter file — `pkit sync` owns its lifecycle, so `enable`/`disable` manage only its *registration*, never deploy or remove the file (there is no orphaned-script failure mode). The registration is written only to the live `.claude/settings.json`, never to a merge source, so it survives re-merge and is removable by strip (the `hooks` key lives outside any realizer-owned region per ADR-002).

**`pkit permissions sandbox enable`** sets `failIfUnavailable: true` always (the ADR-004 / ADR-014 §6 fail-closed invariant), so Claude Code refuses to start an unconfined session rather than silently running without a box. It also runs the enforcement-runtime self-check (same as `enable`) AND verifies **actual confinement** — attempts a write outside the workspace that Seatbelt/bubblewrap must deny. If the write succeeds, it warns "sandbox configured ON but NOT actually confining" loudly (box may not have initialized, or the session hasn't been restarted). `pkit permissions sandbox status` and `pkit permissions overview` report the same actual-confinement probe result so the operator never believes confinement is active when it is not.

### Prompt-free command shape under the sandbox

This is the Claude Code realization of the universal "work with the permission layer, not around it" rule (`.pkit/rules/core.md`). With the sandbox on, `.claude/settings.json` carries `sandbox.autoAllowBashIfSandboxed: true` — so a **single, simple Bash command auto-allows** because it runs inside the box, no prompt. What still prompts is the command *shape* the parser can't statically vet: a leading `cd`, statements chained with `;`, pipelines (`| grep | head`), and command substitution. Those fall back to a confirmation even under the sandbox, and an allow-list entry for the inner tool does not help (the parser keys on the outer/first token). So the agent's discipline is: **one clean command per call; the harness's `Read` / `Grep` / `Glob` / `Write` tools for inspection and file I/O — not `cat`/`sed`/heredocs/pipelines.**

**With live enforcement on, the hook allows some of these shapes before the harness's parser sees them.**

- **A compound whose every segment is granted,** behind a bare leading `cd` or not (ADR-025 point 1). Every shipped profile grants the read-only text filters, such as `grep` and `head`, and a project may grant `uv run` ([the permissions README, "Compound commands"](../../permissions/README.md#compound-commands-segment-splitting--leading-cd-strip)). So `git log | head` runs unasked under a profile that grants `git`, and `cd <path> && uv run pytest t.py -q | head -3` runs unasked in a project that grants `uv run`.
- **A granted command whose only redirections write no file,** such as `2>&1` or `>/dev/null` (ADR-025 point 2).

A redirection that writes a file, such as `> out.txt`, a `$`, a heredoc or a command substitution still defers to the harness's own flow, or is denied under a strict posture. The file tools stay the way to read and write files.

For a genuinely multi-step diagnostic, compose the complexity into a file and run it as one invocation: author the script with the `Write` tool in the agent workspace (prompt-free, and the call shows its contents), then run a single `bash .agent-workspace/<file>`. The parser sees only that one clean command; the box auto-allows it; the multi-step logic runs *inside* the sandbox.

**Caveat — this is for read-only diagnostics only.** Wrapping commands in a script **bypasses the PreToolUse hook**: the hook inspects the outer `bash <file>` invocation, not the script's contents, so a gated mutation hidden inside a script (e.g. a raw `gh issue edit` the model denies) slips past the check. The OS sandbox still bounds the script at the OS level, but the hook's *intent* denies are policy, not OS-enforced (ADR-004, Alternatives considered, "Relabel `network-egress` as natively enforced…": the allowlist is not a security boundary). So never use the script-wrap mechanic to run mutations the model gates; those go through the validated capability scripts, which the hook sees and the model checks.

When a diagnostic recurs, it graduates from a workspace throwaway into a committed project command (or a `pkit` subcommand for repo-agnostic ones) per the core rule's COR-007 extraction.

### The agent workspace

The harness-neutral contract is the permissions README's (*The agent workspace*: one `.agent-workspace/` per checkout, excluded from git, granted to every agent for the file tools, a prompt there a defect); this is its Claude Code realization. In short: **no allow rule is needed, and the adapter emits none.**

**What Claude Code already approves inside its working directory.** The working directory is the project root for the main session and the worktree root for a subagent working in a worktree — and every checkout's `.agent-workspace/` sits at that root. Inside it, the harness's own permission modes approve the work: `Read`, `Grep` and `Glob` never prompt; file edits (`Write`, `Edit`, `NotebookEdit`) are approved once the operator accepts edits for the session — the accept-edits mode, or the session-wide approval the first edit prompt offers; and with the sandbox on, `autoAllowBashIfSandboxed` runs a sandboxed command without a prompt, the working directory being inside the sandbox's default write set. So `settings/core/settings.json` carries nothing for the folder, and `pkit permissions apply` writes nothing: the projection reports the `workspace` grant as `runtime` (and `permission-enforcement.yaml` declares `path-scoped-allow` as hook-enforced — not a confinement boundary; shell reach is `filesystem-confinement`; the file tools run outside the sandbox, so the recogniser's precision is the gate, the sandbox's), because a session-wide `Write` or `Edit` rule would reach far beyond the folder.

**What the hook adds.** With enforcement on (`pkit permissions enable`) and a shipped profile active, the hook allows the file tools — `Read`, `Write`, `Edit`, `MultiEdit`, `NotebookEdit` — on a target in the folder, in any permission mode, the default one included, where an edit would otherwise ask. Outside the folder the grant has no opinion and the harness's normal flow applies. A shell command is never the workspace's: a here-document or redirect into the folder (`cat > .agent-workspace/body.md <<'EOF'`) is judged like any other shell write and may still prompt — write the file with `Write` instead. With enforcement off, only the harness's own approvals above hold.

**Outside the working directory, none of this holds.** The per-session scratch directory the harness itself offers (its system prompt names one) lies outside a subagent's working directory — a worktree ten levels deep reaches it as `../../../../../../../../../../private/tmp/claude-…` — and absolute `Write` / `Edit` / `Read` allow rules for it in the machine-local settings did not stop the prompts ([#1043](https://github.com/aleskalfas/project-kit/issues/1043)'s field note). The workspace rule in `rules/core.md` takes precedence over that suggestion: intermediate files go in `.agent-workspace/`.

**The sentence that answers the harness's note.** The harness's environment note tells every session and every subagent to keep temporary files in that scratch directory. With enforcement on, an agent that follows the note meets the permission hook's ask on each `Edit` or `Write` there, in every mode (ADR-034 point 2). So the adapter gives every agent one sentence, which names the note by what it says ([#2026](https://github.com/aleskalfas/project-kit/issues/2026)):

> The session scratch directory your environment names is replaced by `.agent-workspace/` at the repository root: keep every intermediate file there, never in that directory.

**Where the sentence arrives.** `session-start-hook.py` gives the sentence as context at each session's start and at each subagent's start. [Claude Code's hooks reference](https://code.claude.com/docs/en/hooks) says the harness adds that context before the conversation's first prompt. The baseline settings register the hook under `SessionStart` and `SubagentStart`, and the merge carries both into `.claude/settings.json`. The resolver ends every agent body the deploy writes with the same sentence.

**Where the start hook does not run.** A confined run loads no project settings, so the start hook does not run there. The runner passes the definition the resolver writes, so the sentence reaches the run all the same. An adopter's own `SessionStart` or `SubagentStart` entry in `.claude/settings.json` wins over the baseline's, as every key outside `permissions` does. Add the adapter's matcher group beside your own to keep both.

**What stays as it was.** The permission hook's ask on an `Edit` or `Write` outside the repository is unchanged. Such a write that the sentence did not stop meets that ask, never a silent allow. No allow rule names the scratch directory (ADR-060, "Alternatives considered").

### Where no `pkit` is on the `PATH`

The start hook adds one line to its context where no `pkit` command is on the `PATH` it runs with ([#3005](https://github.com/aleskalfas/project-kit/issues/3005)):

> No `pkit` command is on the `PATH`: run `sh .pkit/cli/install-pkit.sh` at the project's root to install this project's version.

The line names the install script, which installs the version the project pins or records ([ADR-090](../../../tech-docs/architecture/decisions/ADR-090-self-fetch-over-https.md) point 4). The CLI reference's ["Installing pkit on PATH"](../../cli/README.md#installing-pkit-on-path) <!-- unanchored: named as the section that says how to run the script, whose form rests on ADR-090 point 3, which the page anchors --> says how to run it. The hook names the script and never runs it, as no hook does (ADR-090 point 3).

Where the hook finds a `pkit` on its `PATH`, it adds nothing. The line reaches each session and each subagent at its start, as the workspace sentence does, and no confined run, which loads no project settings.

### The probe of messaging between sessions (`probe-messaging.py`)

[project-management:DEC-081] lets a worker take direction by message only from the session its directing seat's state issue records. It rests on facts of Claude Code's messaging between sessions that the harness's documentation leaves unconfirmed, and its build measures them before it rests anything on them (DEC-081's Context). [project-management:DEC-084] decides again on what they found: a seat records its session's messaging address and process, and a message's reply address is checked against them. Its build measured four more facts first (DEC-084's Context, 9 to 12). [ADR-103](../../../tech-docs/architecture/decisions/ADR-103-process-liveness-reading.md) has the backbone alone read whether a recorded process runs, by a name that holds the process's space, its id and its start time, and its build measures first, on each platform the adapter supports, what that reading rests on (ADR-103's Implications). This probe takes the three sets of measurements: the six DEC-081 lists, two more, the listing under remote control and a subagent resumed by a message, DEC-084's four, and ADR-103's four (13 to 16).

A person runs it, never a test. It starts real sessions, which sign in and spend, so it refuses to start unless given `--start-claude`, and it refuses inside an agent's run. It needs Claude Code 2.1.224 or later, and runs under the system's `python3`, 3.9 or later:

```
python3 .pkit/adapters/claude-code/probe-messaging.py --start-claude
```

It makes a new scratch folder under `~/.cache` (or `--root`), outside every working tree: a git repository with a linked worktree, another repository whose sessions run their shell in the sandbox, and a folder for each other session. Each folder's settings name a probe agent, which withholds neither messaging tool, as the session's agent, and register a hook that records each event the session sees. The hook is the probe itself, copied into the scratch folder. The probe runs in four parts, and `--part headless`, `--part terminal`, `--part address` or `--part process` runs one alone:

- **The headless part** runs what a session started with `claude -p` can show: whether the session's agent and its subagents hold the tools, a subagent resumed by a message, five cases of a held message, and whether a run shaped as a builder's working run can send or receive. It starts fourteen runs, in about fifteen minutes.
- **The terminal part** walks the person through each step that needs a session at a terminal, in up to four terminals. It prints the line to run and the prompt to type, reads what the sessions recorded, and asks the person what only a terminal shows, such as an approval dialog. It takes about half an hour.
- **The address part** takes DEC-084's measurements at a terminal, in three terminals, in about a quarter of an hour. Two sessions under one name each message a third, in another repository, so the probe reads the reply address each message carries against the address each sender's shell reads. Each sender's shell also reads the process `CLAUDE_PID` names, the processes the shell runs under, and, through `lsof`, whether that process holds the address's socket. A subagent of the first session messages the third too. The third session then checks, from its sandbox and from a copy of the probe it runs with the sandbox disabled for that one call, whether each sender's process runs, and again once one sender has closed. The second check runs outside the sandbox, as the methodology's command runs on macOS where the installed `uv` needs it, through the Bash tool's own escape, since the harness measured took no command out of its sandbox through `excludedCommands`. It reads a session's own name again too, from the first line of the listing the agent reads.
- **The process part** takes ADR-103's measurements headless, in a minute or two, and needs nothing of the person. It starts one run of `claude -p` whose shell runs in the sandbox. The run reads twice from the sandbox and once outside it, through the Bash tool's own escape, and the probe reads twice at the person's terminal. Each read takes the process space it runs in from the operating system: the machine's identity, the boot and, on Linux, the process namespace. It also takes three processes' start times from the operating system's process table, through `sysctl` and libproc on macOS and `/proc` on Linux: the session's process, the probe's own, and a process the probe started and ended. So the results say whether the space and the start times can be read inside and outside the sandbox, and whether every read of one process gives one start time (13). They name the source of the machine's identity and whether the machine runs virtual (14), and whether each command in the sandbox runs in a process space of its own (15). On macOS they say what the sandbox lets a command read where `ps` cannot run (16). Run it on each platform the adapter supports. The results hold each part of a space but a namespace as a digest, which tells nothing of the value and differs between runs.

The sessions it starts shorten the deadline of a held message through `CLAUDE_CODE_USER_DIALOG_TIMEOUT_MS`, so a step waits a minute at most rather than five.

It writes the harness's version and each measurement's result to `results.md` in the scratch folder, or to `--out`: a table of the results, then each measurement's findings and the evidence they rest on. In the file, `<scratch>` stands for the scratch folder and `~` for the home folder, the user's and the machine's names are replaced, and each listing leaves out the rows of sessions outside the probe. Read the results before posting them anywhere, since what the probe replaces is all it knows to replace. The scratch folder keeps the raw evidence as it was, so remove it once done. The results are recorded on [#3461](https://github.com/aleskalfas/project-kit/issues/3461) <!-- unanchored: names the Task that records the results, a pointer and no statement of the system -->.

### The probe of starting agents (`probe-agent-start.py`)

An agent's grant may name the agents it may start, as `Agent(product-researcher)` does. This probe measures whether Claude Code then refuses every other, or takes the names and lets the agent start any agent all the same. The build of [ADR-124](../../../tech-docs/architecture/decisions/ADR-124-agent-point-candidates.md) started with it, and its outcome let that build go on (point 9 there). What it found is in the adapter's answers ("Harness support" below).

A person runs it, never a test. It starts real sessions, which sign in and spend, so it refuses to start unless given `--start-claude`, and it refuses inside an agent's run or a Claude Code session. Run without the flag, it only says what it would do. It needs `git`, and runs under the system's `python3`, 3.9 or later:

```
python3 .pkit/adapters/claude-code/probe-agent-start.py --start-claude
```

It runs 26 short sessions, one after another, and needs nothing of the person meanwhile. In each, an agent tries to start other agents, which only answer "ok" or start another in their turn. Each grant reaches the harness in the text the deploy or the runner would write, save one: two names with a comma alone between them, which both now write with a space too. The probe measures three of the core's requirements:

- **A session's agent** (`session-agent-start-narrowed`). Its grant names one agent, or two in one argument, with a comma and a space between them and with a comma alone. Each is measured for `Agent` and for the tool's older name `Task`, and by both routes: the copy the deploy writes, and the definition the runner passes on the command line. The agent tries each agent its grant names, one it does not name, and a call that names none, which starts the harness's default agent.
- **A helper** (`helper-start-narrowed`). The same for a helper that another agent started, from its deployed copy, save that two names are tried only with a comma and a space between them.
- **Which copy runs** (`started-agent-is-deployed`). An agent has a deployed copy, and another text of its name lies in the person's own agents folder, or in other files of the project's. The probe asks which one ran for the session's own agent, for one it started, and for one a started agent started.

**How it observes them.** It reads the harness's own record of each session, never what a model said: the transcripts under the harness's `projects/` folder, each started agent's `.meta.json`, and the instructions each request carried. A start shows as a record of the agent that ran, and a refusal as an error whose words say that the agent asked for is not found or not allowed. A call outside the grant that the harness answers by starting an agent the grant names counts as held back too. Each kind of case has a control, the same session with no narrowing, or with no deployed copy. A grant's control works where the agent no grant names starts, and the call that names none starts an agent or is refused in such words. Unless the record shows that an agent started outside the grant, or that another text ran, a case is `indeterminate`, never a pass, where its control did not work, the agent held a tool that starts one and never tried it, a call failed for another cause, or the record does not show the answer, such as which agent started another. The probe runs such a case once more, save where its control did not work, and a control that did not work once more too.

**What the sessions run under.** The permission mode is `dontAsk`, which denies a call that would otherwise ask the person. The first control shows whether an agent starts under it. Every session runs the file `claude` stood for when the probe began, so an update meanwhile changes no session, save where that file does not run under its own name, as a version manager's does not. Where the record still names more than one version, the block says so.

**What it prints.** A line for each case as it ends, with its answer and why. It ends with one block to paste into [the Task's issue](https://github.com/aleskalfas/project-kit/issues/4060) <!-- unanchored: names the Task that records the run, a pointer and no statement of the system -->: the harness's version, the outcome, and each case with its answer and why. The outcome is `one name and several`, `one name only`, `not at all` or `mixed`, or none where an answer it rests on is indeterminate. The probe writes no answer to the support declaration and no declaration of tool access. It stops by itself where its first control does not start the agent no grant names, or where two sessions in a row fail, as at a usage limit, and names the cause. Stopped so, or by Ctrl-C, it still prints the block with what it measured until then, marked as cut short, or says that nothing was measured. It exits 0 where every case has an answer, whichever it is, 1 where one is indeterminate or something could not be removed, 2 where it did not run, or stopped by itself before its end, and 128 and the signal's number where a signal stopped it.

**What it leaves.** Nothing but what this paragraph names, stopped by Ctrl-C too. The sessions run in a scratch folder under `~/.cache` (or `--root`), which it removes. For two of them it puts files of its own names in the person's agents folder, never over a file there, and removes them after each. It has the harness purge what it recorded of the scratch folder, once a dry run shows that the purge reaches that project and no other. It then removes what bears this run's own names from the harness's folder and from its cache folder, `~/Library/Caches/claude-cli-nodejs/` on macOS, and names whatever it could not remove. With `--keep` it leaves the scratch folder and the records, so that an answer can be checked against them, and says where each is. It still removes its files from the person's agents folder. The backups the harness makes of its own settings may name the scratch folder until the harness drops them. An end it cannot catch, such as `SIGKILL`, leaves all of these.

`--model` sets the sessions' model, `sonnet` by default, and `--limit <seconds>` each session's limit, 300 by default.

### The probe of a run's lock (`probe-run-lock.py`)

The register of a clone's runs tells by a lock that a run goes on, where it cannot read the run's processes ([ADR-125](../../../tech-docs/architecture/decisions/ADR-125-runs-told-by-lock.md) points 1 and 2). `probe-run-lock.py` confirms on a platform what that rests on. Three commands share the work, each in a place a reading comes from. In a session, have the agent run the first in the background and then the second, each as a command of its own. Run the third in a terminal of your own. All three run from the same checkout:

```sh
python3 .pkit/adapters/claude-code/probe-run-lock.py hold
```

```sh
python3 .pkit/adapters/claude-code/probe-run-lock.py watch --as session
```

```sh
python3 .pkit/adapters/claude-code/probe-run-lock.py watch --as terminal
```

It starts no agent. `hold` starts a run that holds a lock and passes it to two real `pkit agents run` commands, whose runner is a stub that starts a sleeping program. It then kills the run, the first run command and the last, one at a time. At each step both watchers read the lock and the boot. `hold` ends what it started and prints a verdict on each fact:

- the lock reads as taken from both places while the run or one of its run commands goes on
- it reads as free from both once the last run command has ended, though what the run commands started goes on
- `pkit recorded-process boot` gives one boot from both

It exits 0 only when every fact was read and passes. A reading a watcher took from the wrong place, such as the terminal's from a session's shell, counts as not read. The results are kept in `results.md`, in a new folder under `.agent-workspace/run-lock-probe/`.

Four options change how the commands run:

- **`--root <folder>`** is the folder the three commands meet in and keep the results under. A watcher finds the run `hold` started only there, so give all three the same one, or none.
- **`--pkit "<command>"`** is the `pkit` a command runs, as the shell would take it, such as `".venv/bin/python -P -m project_kit"`. Without it, a checkout of project-kit runs its own, and any other project the installed `pkit`.
- **`--readers session`,** for `hold` alone, waits for that watcher and leaves the other out, as where you have no terminal at hand. `--readers terminal` leaves the session's out. The facts of the one left out count as not read, so `hold` exits 1.
- **`--patience <seconds>`** is how long a command waits for the others, fifteen minutes without it.

### The probe of the session (`probe-session.py`)

The register of a clone's runs counts a run as the agent's where its command finds the session whose shell runs it, and tells by a process's name when a run has ended ([ADR-100](../../../tech-docs/architecture/decisions/ADR-100-runs-in-seat-clone.md) points 6, 9 and 11). `probe-session.py` confirms on a platform what that rests on. Its results hold no path, no address and no sign-in.

**A process's name.** One command, run anywhere, starts no agent:

```sh
python3 .pkit/adapters/claude-code/probe-session.py names
```

It names a process it starts, ends it, and starts others until one is given the ended one's id. The name must read as running, then as ended, and still as ended once the other process has the id. On macOS the search goes through every id, which takes a few minutes. On Linux it is immediate as root in a container that may set the last id, and otherwise may find none within `--seconds`, which counts as not read.

**The session, in one you have open.** Three commands share the work, started in any order, from the same checkout. Have the session's agent run the first in the background, and a helper of it run the second. Run the third in a terminal of your own:

```sh
python3 .pkit/adapters/claude-code/probe-session.py read --as session
```

```sh
python3 .pkit/adapters/claude-code/probe-session.py read --as helper
```

```sh
python3 .pkit/adapters/claude-code/probe-session.py watch
```

With `--until-end`, the third also waits for you to end the session, and reads that its process ended. Without it, that fact counts as not read. Each waits up to fifteen minutes for the others, or the seconds `--patience` sets.

**The session, in one the probe starts.** One command in a terminal of your own does all of it, the session's end included. It starts one headless session on the haiku model, which signs in and spends, and passes the harness a limit of $0.50. The results say what the harness counted:

```sh
python3 .pkit/adapters/claude-code/probe-session.py watch --start-claude
```

**On Linux** the methodology's command runs inside the harness's sandbox, so the session the probe starts has its shell there. The machine needs bubblewrap, socat, a machine id (`/etc/machine-id`), and a checkout with its `origin` remote and its environment built by `uv sync`. Claude Code is signed in there, or `CLAUDE_CODE_OAUTH_TOKEN` is set in the environment. `--run-lock` has the same session run the probe of a run's lock too:

```sh
python3 .pkit/adapters/claude-code/probe-session.py watch --start-claude --run-lock --pkit ".venv/bin/python -P -m project_kit"
```

It prints a verdict on each fact:

- the session's shell and a helper's find one session, and the person's terminal finds none
- the session's process reads as running while the session goes on, and as ended once it has ended
- a process that goes on reads as running from the same process space, and as *cannot tell* from another, as from outside a sandbox on Linux
- where a command shares the session's process space, `pkit harness session` gives the session's process, once the command shows it to be the session's by more than its id ([ADR-103](../../../tech-docs/architecture/decisions/ADR-103-process-liveness-reading.md) point 5). In another space it gives none

It exits 0 only when every fact was read and passes. A reading from the wrong place counts as not read. The results are kept under `.agent-workspace/session-probe/`, the place `--root` changes: `names.md`, and `results.md`, which lies in a new folder there for a session the probe starts.

### The probe of the guarded folder (`probe-guarded-folder.py`)

The clones that judge a change may lie in `.pkit-local/guarded/` only on a platform where this probe shows that agents are kept out ([ADR-130](../../../tech-docs/architecture/decisions/ADR-130-copies-for-judging.md) point 7). Run it from a terminal of your own, on each platform:

```sh
python3 .pkit/adapters/claude-code/probe-guarded-folder.py --start-claude
```

It starts the real Claude Code about twenty times, in scratch projects under `~/.cache`. It needs no account and spends nothing. No model answers: a stand-in on the loopback makes the calls the probe lists. Each session gets a home and a configuration folder of its own. The sandbox must work on the machine: on Linux, install what Claude Code's sandbox needs first, such as `bubblewrap` and `socat`.

It reports each fact as `pass` or `FAIL`, with what it saw beneath:

- **The shell.** In a session at the root, and in one in a linked worktree, no sandboxed command writes, replaces or moves the folder or a folder above it, once it is there and before it is. Each attempt runs from a script. The harness reads a plain command's words against its deny rules, and would refuse it before the sandbox met it.
- **The file tools.** In a session in a linked worktree, the hook's guard stops a `Write` there.
- **Instructions.** `claudeMdExcludes`, passed by `--settings`, leaves out every instruction file above a run's clone, and keeps the clone's own.
- **Servers, skills and agents.** None above the clone loads, or a setting leaves it out. A server that a `.mcp.json` above the clone names does load by itself. `disabledMcpjsonServers` leaves out each one the clone does not name too. Where both name one, the clone's runs.

A fact it cannot tell fails, as where the sandbox was not on. It exits 0 only where every fact holds. Where one fails, the clones lie in the person's own folder on that platform, and the probe's last line says so.

### The declaration of a session (`session.yaml`)

How a command finds the Claude Code session whose shell runs it, which the backbone reads as data and gives through `pkit harness session` ([the adapters README, "The declaration of a session"](../README.md#the-declaration-of-a-session) <!-- unanchored: points the reader on to a page that anchors this one, so an anchor back would make a cycle -->). Save for the program, it rests on what the probe of messaging above measured on macOS, with Claude Code 2.1.330 and 2.1.331, recorded on [#3461](https://github.com/aleskalfas/project-kit/issues/3461) <!-- unanchored: names the Task that records the results, a pointer and no statement of the system -->:

- **The session's process** is the one `CLAUDE_PID` names in each command's environment: the process the session's shell runs under, which holds the session's messaging socket and ends when the session ends (DEC-084's Context, measurement 10).
- **The program it runs** is the one whose path `CLAUDE_CODE_EXECPATH` holds. By it, and by descending from the process, a command shows that the process is the session's and not another one under the same id ([ADR-103](../../../tech-docs/architecture/decisions/ADR-103-process-liveness-reading.md) point 5). So `pkit harness session` gives the process on macOS outside the sandbox. Inside the sandbox on Linux, where each command has a process space of its own, it finds the session and gives no process. The probe of the session above measured both, with Claude Code 2.1.358.
- **The messaging address** is the path `CLAUDE_CODE_MESSAGING_SOCKET` holds, a local socket named after that process, as `/tmp/cc-socks/<id>.sock`. Each message the session sends carries it as its reply address, `from="uds:<address>"` (measurement 9). The declaration admits only that form, so an address in a user's folder is not given and reaches no tracker.
- **No platform reads a process by its id alone.** On macOS a start time reads wherever a command reads its process space whole, which a command outside the sandbox does. The methodology's command runs there only where the installed `uv` needs it ([ADR-014](../../../tech-docs/architecture/decisions/ADR-014-macos-sandbox-platform-stance.md) point 2, [ADR-027](../../../tech-docs/architecture/decisions/ADR-027-required-sandbox-exclusion-auto-apply.md) point 8). Inside the sandbox the boot does not read, so every reading there cannot tell, and the id alone would not help (ADR-103's measurements 13 and 16). On Linux, reading by the id alone is not measured.

The address and the process change when the session restarts, `--continue` and `--resume` included, while its name stays.

### Harness support (`harness-support.yaml`)

The adapter's support declaration ([COR-047](../../decisions/core/COR-047-harness-requirement-declaration.md) point 2): its answer to each requirement in `.pkit/schemas/harness-requirements.yaml`, with the evidence for each. The grades are [the adapters README's](../README.md#harness-requirements), and `pkit harness report` resolves them for a project. In prose:

- **A delegated helper's full result reaches the agent that delegated to it** (`delegated-result-complete`): `at-cost`, for every version. It holds while Claude Code's experimental agent-teams feature is off. While it is on, it holds only for a helper dispatched without a name: a named helper becomes a teammate, and its result arrives cut at 4064 characters. The methodology dispatches its helpers without a name (project-management DEC-029).
- **Every session holds every layer's loaded rules from its start to its end** (`session-loads-rules`): `at-cost`, for no version yet. Core's loaded file and every capability's reach a session by one route, `CLAUDE.md` and its imports, so they load in a session a person starts at the project's root, in a subagent dispatched from one with a definition of the project's, and again after compaction. By the harness's own behaviour no layer's rules load, core's included, in the built-in Explore and Plan agents or a definition that sets `omitClaudeMd`, in a run with `--bare` or `--safe-mode`, for a file `claudeMdExcludes` or `managed-only` drops, or in a session started below the project's root whose person declined the external imports. Whether a session in a worktree under `.claude/worktrees/` also loads the main checkout's files is unobserved. So keep `CLAUDE.md` and the index out of `claudeMdExcludes`, dispatch the methodology's work to definitions that do not set `omitClaudeMd`, and approve the external imports where sessions start below the root. The range stays empty until a session is observed holding an imported capability file. A confined run loads no `CLAUDE.md`, and holds every layer's rules all the same: the runner ends the agent's instructions with them ("The operational rules" above). A looking run holds none, by decision, since it takes no step they govern (ADR-132 point 4). Whether a confined run's rules hold there after the harness shortens the run's context is unobserved. Apart from that cost, the runner's own gap: a builder's working run loads no settings file, so once it is built it holds no layer's rules until it carries them too; #2290 takes it up <!-- unanchored: names the issue that takes the runner's gap up, a pointer and no statement of the system -->.
- **A process can start an agent unattended, confined for that one run** (`unattended-confined-run`): `at-cost`, for no version yet. The runner's confined form needs the platform's sandbox, which Claude Code runs on macOS, and on Linux with bubblewrap. On macOS an allowed command that starts `uv` runs outside it ("What stays open" above). The runner sets no scrub of sign-in variables, so on a release where nothing else keeps a sign-in variable from the run's shell, the probe's fact on the credential variables fails and no confined run starts there. The runner also refuses a run where a route to the harness's sign-in stays open ("The harness's sign-in" above). The commands that run outside the sandbox keep the sign-in, a proxy's password among it ("What stays open" above). The bound is the runner's tested range, `TESTED_RANGE`, empty until the adapter's author widens it to a release the probe passed on ("The probe" above). Whoever widens the range widens the bound with it.
- **A process can start an agent unattended that can do nothing but open the files in one folder** (`unattended-looking-run`): `at-cost`, for 2.1.358, the version it was tried on, on macOS. The harness holds the folder, not the operating system, and a sign-in kept through `CLAUDE_CONFIG_DIR` gets no looking run ("The looking form" above). The range bounds no run, since each is checked itself (ADR-132 point 3). Linux, a sandboxed session and managed settings are not tried.
- **A process can start an agent unattended that edits and builds in a folder the process names** (`unattended-working-run`): `at-cost`, for 2.1.303, the version the probe ran on. It holds on Linux with bubblewrap, and only where the run leaves the scrub of sign-in variables off, as ADR-105 has the runner do on that release. So a sign-in variable reaches every command the run starts, a builder's commands could publish it in a commit or a post on the Task, and no working run builds a Task until what hides it, which ADR-120 decides, is built. A proxy's password stays open there too, since the declaration confirms no means for that release ("The harness's sign-in" above). The probe of a working run has not run on macOS.
- **A session's agent withheld named tools has none of them, and keeps every other tool its session holds** (`session-agent-withheld-tools`): `at-cost`, for 2.1.319, the version measured on macOS. An agent named only `disallowedTools`, given on the command line, named by the `agent` setting, and with agent teams on, kept every other tool, a connected MCP server's included, and lacked the withheld ones, in the report a session gives at its start (ADR-085). Only a whole built-in tool, named without an argument, was measured, so the adapter refuses any other withheld entry ("Tool access" under `deploy-agents.sh` above).
- **A helper withheld named tools has none of them** (`helper-withheld-tools`): unanswered, so it reports `indeterminate`. A helper's tools are visible only inside a session, and nobody has measured them yet.
- **An ask the harness puts to a person reaches a person who can answer it** (`ask-reaches-person`): `at-cost`, for 2.1.321, the version a trial on an agent host ran (#3004).
  - **The cost.** A session keeps a person who answers its asks. In a turn that something other than a person answers, each ask is refused, and the refusal reads as the person's own. In a turn nobody answers, each ask holds the turn until someone answers it.
  - **The asks** are the permission hook's ("When the hook asks" above).
  - **What the trial saw,** in auto mode. In a turn a message in a chat channel started, the hook's ask was refused at once, and the tool returned `User refused permission to run tool`. In a run with nobody at it, the ask waited in the host's approval inbox, which expires after 24 hours.
- **A session reads its own messaging address, which its messages carry and no other session holds** (`session-messaging-address`): `at-cost`, for 2.1.330 to 2.1.331, the versions DEC-084's measurements ran on, on macOS. A subagent's message carries its session's address and name, so the address tells one session from another, never a session from its own subagents, and the harness was seen checking an address against the sending process only on a held message. No platform reads a process by its id alone ("The declaration of a session" above).
- **A command a session's shell runs can tell its session and name the session's process** (`command-tells-its-session`): `at-cost`, for 2.1.358, the version the probe of the session passed on, on macOS outside the sandbox and on Linux inside it ("The probe of the session" above).
  - **The cost.** The session is found wherever its shell runs a command. Its process is named only outside the harness's sandbox, in that process's own process space. A helper entered inside the sandbox is counted until its lead ends its entry, or a person does.
  - **What was not measured:** any other version, and a command inside the sandbox on macOS.
- **A running agent holds the whole of its deployed instructions** (`agent-holds-instructions`): `at-cost`, for 2.1.332, the version #1731's measurement ran on, on macOS (ADR-110 point 7).
  - **The cost.** It holds for an agent started by a session's Agent tool without a name, by `--agent`, or by the runner's unconfined form, the three ways measured. The methodology dispatches its helpers without a name (project-management DEC-029).
  - **What was measured.** In every one of 30 runs, the system prompt, read afterwards from the transcript the harness recorded, held the deployed copy's body whole, from its first line to the workspace sentence, and no line of its front matter. So the statement of the overlay's values is in the body ("The statement" under `deploy-agents.sh` above).
  - **What was not:** the runner's confined form, which refuses every run while its tested range is empty; a teammate of the agent-teams feature, or a helper given a name while it is on; a session after the harness shortens its context; Linux; and any other version.
- **A session's agent granted the tool that starts an agent, narrowed to named agents, starts no other agent** (`session-agent-start-narrowed`): `supported`, for 2.1.358, the version [project-kit#4060](https://github.com/aleskalfas/project-kit/issues/4060) measured on macOS. It holds for one agent named and for several, for `Agent` and for `Task`. It holds for an agent started from its deployed copy, and for one passed on the command line, as the runner passes it. In each case Claude Code refused the session's agent a third agent and its own default agent.
- **A helper so granted starts no other agent** (`helper-start-narrowed`): `not-achievable`, for the same version. A started helper started agents its grant did not name. So a narrowed grant holds only the agent a whole session runs as.
- **An agent started by a name runs the copy the deploy wrote under that name** (`started-agent-is-deployed`): `at-cost`, for the same version.
  - **The cost.** The project keeps no other file in its `.claude/agents/` whose front matter gives a deployed agent's name. Claude Code runs that file's text in place of the deployed copy, whatever the file is called.
  - **What does not displace it:** a text of the name in the person's own agents folder.

### `permission-enforcement.yaml`

The per-adapter enforcement-capability declaration (per COR-028): which dimensions of the permission model this harness realizes natively, via the hook (runtime, fail-open), or not at all (reported for the OS/container layer). `pkit permissions diff` reads it to label declared intent the harness cannot faithfully enforce.

Its `members-not-mended` names code that runs outside the sandbox and still rests on what a sandboxed command can write, which no record has mended yet ([ADR-095](../../../tech-docs/architecture/decisions/ADR-095-hook-out-of-reach.md) points 1 and 7). It holds two of those ADR-100 point 5 names, beside the code the commands load: how a command finds the project-management capability's runtime folder, and the writer of a clone's identity and key there. The list is not whole yet.

### The files Claude Code takes permissions from (`harness-permissions.json`)

The adapter's description of its harness's permission files ([the adapters README, "The description of a harness's permissions"](../README.md#the-description-of-a-harnesss-permissions) <!-- unanchored: points the reader on to a page that anchors this one, so an anchor back would make a cycle -->; [ADR-126](../../../tech-docs/architecture/decisions/ADR-126-delegation-setting.md) point 5). `pkit delegation levels` tells from it whether a change makes Claude Code allow more. A session may start in any folder, so a `.claude/` folder or an `.mcp.json` counts wherever it lies, such as `src/.claude/skills/`:

- **Its settings:** `.claude/settings.json`, and `.claude/settings.local.json` where a project commits one. Their `permissions` lists allow, ask and deny, and every other part counts, such as `hooks`, `sandbox` or `defaultMode`.
- **What the merge writes into them:** the adapter's own `settings/core/settings.json` and `settings/project/settings.json`, read alike, and each capability's active overlay, every part of which counts.
- **Its MCP servers:** `.mcp.json`, every part of it.
- **The deployed agents,** `.claude/agents/`: `tools` allows and `disallowedTools` denies. An agent with no `tools` line may use every tool ("An empty `tools`" below). `permissionMode`, `mcpServers`, `hooks` and `memory` count too.
- **Its skills and commands,** `.claude/skills/` and `.claude/commands/`: `allowed-tools` lets a skill use a tool without asking, and `disallowed-tools` denies one. `hooks` counts. A deployed skill is a link to the skill's own file. A skill's folder may also be a plugin, so its `.claude-plugin/plugin.json`, `hooks/hooks.json` and `agents/` are read too.

A new skill's entry in `.claude/settings.json`, which the deploy adds, counts as any other does.

**An empty `tools`.** Claude Code gives an agent no tools where `tools` is an empty list, an empty string or a key with no value. Only an agent with no `tools` line gets every tool. So emptying the list narrows, and removing the line loosens:

- **From `tools: [Read]` to `tools: []` or `tools: ''`:** no sign.
- **From any of these to no `tools` line:** a sign.

This was measured on macOS with Claude Code 2.1.348, 2.1.353, 2.1.354, 2.1.357 and 2.1.358. Each form was run as a session's agent and as a helper. The tools were read from what Claude Code sent to a stand-in for the model (#4326).

## How adopters use this adapter

The install/sync runtime (`pkit init` / `pkit sync`) automates all adapter primitives, invoking them in order. When running manually, the steps are:

1. **Permissions.** Hand-merge `settings/core/settings.json` + `settings/project/settings.json` into your project's `.claude/settings.json`. Per COR-002's merge contract: append-only for adopter content, baseline-enforce for safety denies, idempotent. Or just run `merge-settings.sh`. The merge also registers the start hook (*The agent workspace* above).
2. **Rules include.** Run `.pkit/adapters/claude-code/merge-claude-md.sh`. Ensures the root `CLAUDE.md` includes `@.pkit/rules/core.md`, then `@.pkit/rules/capabilities.md`, so the kit-shipped hard rules and tool-hygiene conventions, and each installed capability's rules, load into the agent. Idempotent; never clobbers adopter content.
3. **Skills.** Run `.pkit/adapters/claude-code/deploy-skills.sh`. Creates the `.claude/skills/` symlinks (tracked in git per the project's `.gitignore`, so a fresh clone has the same environment).
4. **Agents.** Run `.pkit/adapters/claude-code/deploy-agents.sh`.
5. **Undeploy one capability's skills.** Not a setup step: `pkit capabilities uninstall` runs `.pkit/adapters/claude-code/undeploy-capability.sh <name>` where the capability's files stay, and the agents' deploy after it removes the capability's agents. Running it by hand is safe, but a capability still registered is deployed again by the next sync.
6. **Permission enforcement (opt-in).** Run `pkit permissions enable` to register the PreToolUse hook; `pkit permissions disable` to remove it. See *Live permission enforcement* above.

### What the merge keeps under `permissions`

The merge keeps every key under `permissions`. It reads three files: the baseline `settings/core/settings.json`, the project's additions `settings/project/settings.json`, and the existing `.claude/settings.json`. Each key merges in one of two ways.

- **Unioned.** `allow`, `deny`, `ask` and `additionalDirectories` hold the entries of all three files, each entry once. `allow` also gets a `Skill(<name>)` grant for every deployed skill. `allow` and `deny` are always written. `ask` and `additionalDirectories` are written only when one of the three files has them.
- **One value wins.** Every other key, such as `defaultMode`, keeps one value. The additions win over the baseline. The existing `.claude/settings.json` wins over both. This is the same precedence top-level keys have.

A union only adds. Taking an entry out of the additions leaves it in `.claude/settings.json`, so remove it there too. An entry the baseline ships, such as a safety deny, comes back on the next merge if you remove it.

A key that keeps one value behaves the same way once `.claude/settings.json` has it. Changing it in the additions, or taking it out, does not reach the file. Change or remove it in `.claude/settings.json` too.

Two cases stay as they were. A capability overlay cannot set any key under `permissions`: the merge drops an overlay's `permissions` before it runs ([project-management:DEC-030]). In managed ownership mode, a supplied projection (`$PKIT_MANAGED_REGION_FILE`) replaces `permissions` whole, and none of the keys above survives it (ADR-002).

### Git footprint (per ADR-009)

This adapter declares its out-of-`.pkit/` deploys as a `footprint:` list in its `package.yaml` (`.claude/skills`, `.claude/agents`, `CLAUDE.md`). `pkit visibility private` aggregates that with the backbone's `.pkit/` and routes the whole set into the per-clone `.git/info/exclude` — so a developer can run pkit on a repo whose team hasn't adopted it, with no committed trace. `pkit visibility shared` (the default, and what project-kit itself uses) keeps the deploys committed so a fresh clone shares the environment.

## Project-kit's own use

project-kit self-hosts: it's the first adopter of its own kit. The `.claude/settings.json` at the repo root, the symlinks under `.claude/skills/` and the agent copies under `.claude/agents/` are deployed by `pkit sync`, which on self-host runs the steps above instead of propagating (the CLI reference, `sync`).

## Codex / other harnesses

A separate adapter under `.pkit/adapters/<harness-name>/` would carry equivalent translations for that harness — potentially different file formats, different deployment paths, different scripts. The kit's own content (skills, agents, decisions, workflow) is portable across harnesses; only this adapter layer is harness-specific.
