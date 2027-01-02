---
reader: maintainer
kind: reference
pkit:
  friction:
    anchors:
      path:
        - scripts/check.sh
        - scripts/pyright_ratchet.py
        - scripts/prose_lint.py
        - scripts/prose-lint.yaml
        - tech-docs/rule-sets/writing.md
        - scripts/check_deployed_agents.py
        - .pkit/capabilities/doc-examples/project/config.yaml
        - scripts/page_contents.py
        - scripts/short_check.py
        - scripts/visual_drawings.py
        - .githooks/pre-push
        - .github/workflows/checks.yml
        - .github/workflows/friction-report.yml
        - scripts/friction_report_body.py
        - scripts/friction_tracking_issue.py
        - tests/README.md
        - scripts/suite_selection/switch.json
        - src/project_kit/router.py
        - src/project_kit/__init__.py
        - .pkit/rules/project.md
      record:
        - COR-003
        - COR-004
        - COR-013
        - COR-014
        - COR-050
        - "COR-062#1"
        - "COR-062#4"
        - "COR-062#7"
        - "COR-062#10"
        - "COR-066#1"
        - "COR-066#5"
        - PRJ-001
        - PRJ-004
        - PRJ-009
        - PRJ-010
        - PRJ-015
        - ADR-019
        - ADR-039
        - ADR-055
        - ADR-067
        - ADR-068
        - ADR-078
        - "ADR-080#5"
        - ADR-114
        - "ADR-126#6"
        - "project-management:DEC-053"
        - "project-management:DEC-065"
        - "software-engineering:DEC-002#1"
        - "living-docs:DEC-002"
        - "doc-examples:DEC-001"
      artefact:
        - RS-OPS-020
        - .pkit/capabilities/project-management/README.md#the-answers-a-change-wrote-in-its-pull-request-project-managementdec-055-pr-lists-answers
        - .pkit/capabilities/doc-examples/README.md
        - .pkit/capabilities/visual-communication/outputs.md#a-pipelines-drawings
        - .pkit/cli/README.md#version
        - .pkit/cli/README.md#standard-flags
        - .pkit/decisions/README.md
        - .pkit/decisions/README.md#checking-a-changes-numbering
        - .pkit/decisions/README.md#writing-a-record
        - .pkit/lifecycle/upgrade-flow.md#syncs-guard-no-path-down-and-no-migration-passed-over
---

# Contributing to project-kit

This document is for people working on **project-kit itself** — adding or amending the methodology, evolving the kit's structure, contributing code. It is not synced into adopting projects; it lives only in project-kit's own repo.

If you have a project that has *adopted* project-kit and you want to record decisions in that project, see [`.pkit/decisions/README.md`](.pkit/decisions/README.md) instead. That file is the adopter-facing spec; this one covers the kit-maintainer responsibilities the adopter README deliberately doesn't.

---

## Running checks

There is one source of truth for "what must pass before this lands": **`scripts/check.sh`** — the check aggregator. It runs ruff's lint and format check (`uv run ruff check .`, `uv run ruff format --check .`), the type check (`uv run python scripts/pyright_ratchet.py`), the test suite, `pkit validate` (the one umbrella over every registered check of the tree's state — the CLI reference's "validate" section lists the members), and the diff-scoped checks: `pkit migrations check-diff`, the numbering check of decision records (`pkit decisions check-diff` — a point renumbered, reused or dropped without being retired, or a point or record id the base took first: [the decisions README, "Checking a change's numbering"](.pkit/decisions/README.md#checking-a-changes-numbering)), the check of the delegation setting (`pkit delegation check-diff` — a raise of how much agents decide that lacks what its level needs: [the CLI reference, "Delegation commands"](.pkit/cli/README.md#delegation-commands)), the friction change check (`pkit friction check`), the prose lint (`uv run python scripts/prose_lint.py`, "The prose lint" below), software-analysis' number check (`pkit analysis check-numbers` — a use case or journey number the base took first, or a use case's step or variant renumbered or removed), software-analysis' pointer check (`pkit analysis check-pointers` — a commit the default branch does not hold, named by a planned revalidation record the change adds), the documentation check (`pkit pm check-doc-mapping`) and `pkit release lint`. Between `pkit validate` and the diff-scoped checks, it runs the deployed agents' check, the pages' console fences and the pages' contents lists, each described below. Run it any time:

```
./scripts/check.sh
```

`pkit validate` runs the capabilities' query commands with the offline marker set, and they fetch nothing, so on a fresh clone run `uv run pkit sync` once first: it provisions their environments into uv's cache (CI does the same on checkout). Without it, validate names the missing step — "environment not provisioned — run `pkit sync`".

The same aggregator runs in two places, so the gate can't drift:

- **Pre-push hook** (`.githooks/pre-push`) — runs it before every push for fast local feedback. Opt in once per clone: `git config core.hooksPath .githooks` (bypass in a pinch with `git push --no-verify`).
- **CI** (`.github/workflows/checks.yml`) — runs `pkit sync`, installs the Biome and the TypeScript some tests run ([`tests/README.md`](tests/README.md), "The tools of the JavaScript bundle"), then runs the same aggregator, on clean Linux runners for every PR into `main` or into a branch under `integration/`, every merge the merge queue is about to make, and every push to `main`: the unbypassable backstop plus the platform / clean-install / post-merge coverage a local hook can't give.

**How CI splits a full run** ([ADR-078](tech-docs/architecture/decisions/ADR-078-ci-suite-parallel-jobs.md)). CI runs the aggregator as seven parts side by side, each a job on a runner of its own, and the aggregator defines them:
- **five slices,** `./scripts/check.sh --shard 1/5`, `--shard 2/5`, `--shard 3/5`, `--shard 4/5` and `--shard 5/5`. Each runs its share of the suite's parallel pass, cut where a committed table of measured test times balances them. The maintainer adds one, up to five, once a slice has taken over 35 minutes, or been stopped at the 45-minute limit, in two of the last ten full runs on `main`, and a refreshed table does not bring it back under. Past five, the suite's own time is what must fall.
- **the quick checks,** `./scripts/check.sh --quick`: every line but the test step and the console fences. They end within a few minutes, and the reviewers start on them.
- **the remainder,** `./scripts/check.sh --rest`: the console fences, with the tests marked `serial`.

A job before them decides the form and pins the base every part reads. One job named `checks`, the status `main` requires, runs last and passes only when every part said that it passed. Its summary lists each part, with how it ended and how long it took.

Each part names its own failures in its job's summary, and a slice names each failing test and how to run the slice again. Run any part by hand with the same argument. The hook runs the aggregator whole, so it runs what the parts run. [`tests/README.md`](tests/README.md), "Running the suite", says how the suite is cut and how the table of times is kept.

**Which tests a pull request's run holds** ([ADR-114](tech-docs/architecture/decisions/ADR-114-ci-test-selection.md)). While selection is on, a pull request's full run holds, of the suite, only the tests its change can reach, by a map a traced run of the whole suite on each push to `main` records. Planted faults prove the selector before it is switched on, and a change to the selector turns it off until they prove it again. While selection is off, the run holds the whole suite, naming each failing test the selection would have left out. Every doubt runs the whole suite, and so do a change to what sets up the tests or to the backbone's code, and a red `main`, which also denies the short check. A test a pull request's run left out first runs on `main` after the landing; one that fails there twice is a miss, which turns selection off until a change sets it on anew. No run follows a landing into an integration branch, so a test left out of a pull request into one first runs on that branch's pull request into `main`, whose selection holds the tests the branch's whole change from `main` can reach, or else on `main` after that landing. [`tests/README.md`](tests/README.md), "Running the suite", says how the map is made, where the selector keeps the paths that run everything, and how the proof is run.

**The drawings job.** On a pull request, CI runs one more job, `drawings`, once the quick checks end. It draws each piece's HTML pages on the runner's Chrome, through `scripts/visual_drawings.py`, and keeps them as the artefact `visual-drawings-<commit>`. [The visual-communication outputs page, "A pipeline's drawings"](.pkit/capabilities/visual-communication/outputs.md#a-pipelines-drawings), says what it keeps and how an agent fetches it. `checks` does not wait on it, and `main` does not require it. A look that stops fails the job all the same, so the pull request shows a failing check.

**When CI runs the short check.** On a pull request, CI runs `scripts/check.sh --short` in the remainder's job, beside the quick checks, and no slice, instead of the full run's parts only where all three hold ([ADR-067](tech-docs/architecture/decisions/ADR-067-answers-only-short-check.md)):
- **The most recent full run on the pull request passed.** CI reads that from GitHub's own record of the workflow's runs.
- **Only answers changed since.** `pkit friction since` says every change from that run's head lies in the answer files the change adds, where its answers to friction live (COR-062 point 1). A merge of the base counts only for what differs from git's merge of it.
- **`main` is green.** Its newest finished full run on a push passed ([ADR-114](tech-docs/architecture/decisions/ADR-114-ci-test-selection.md) point 4).

The short check runs every line of the aggregator but the test suite, and of the suite only the tests marked `answers` ([`tests/README.md`](tests/README.md), "Running the suite"). The base's copy of the decider, `scripts/short_check.py`, decides, so a pull request that changes it is decided by the copy on its base, such as `main`. Every other run is full, and so is every doubt, such as a re-run or a pull request whose base was changed. A merge-queue run and a push to `main` are always full. The deciding job's summary says which form ran and why. The pre-push hook always runs the whole aggregator. The same predicate decides whether `uv run pkit pm land-work` lands a later head, with only answers changed, under the person's earlier authorisation ([project-management:DEC-055](.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md) point 3). So such a head has usually passed only the short check, and the full run on `main` after the landing is the first to run the suite on it. Landed into an integration branch, which no push run follows, the head first meets the suite on that branch's pull request into `main`.

**The full suite is the hook's and CI's, not a builder's.** The aggregator's test step runs the suite in parallel workers, then the tests marked `serial` on their own, and lets at most two full suites run on a machine at once — a third waits and says whose runs it waits for. While you build, run the test modules for the files you changed and the fast gates below instead (project rule 2, in `.pkit/rules/project.md`); [`tests/README.md`](tests/README.md) "Running the suite" has the details.

**The fast gates.** CI runs them again, `pkit release check` in a step of its own.

- `uv run pkit validate`
- `uv run pkit friction check`
- `uv run pkit migrations check-diff --include-working-tree`
- `uv run pkit decisions check-diff`
- `uv run pkit delegation check-diff`
- `uv run pkit release check`
- `uv run ruff check` and `uv run ruff format --check`, on the files you changed
- `uv run python scripts/pyright_ratchet.py`
- `uv run python scripts/prose_lint.py`

**Writing tests.** Test-authoring guidance lives in [`tests/README.md`](tests/README.md) — in particular the shared adopter-repository fixture (`make_adopter_repo` / `adopter_repo`) to use instead of hand-rolling `git init` + `install_kit` in each test module. It hands each test a copy of a repository the session built once; a module whose tests start with the same slow setting-up hands that to it as `prepare`, and a test of the install itself asks for `fresh=True` ("Built once, copied for each test").

Add a check by editing `scripts/check.sh` once; both the hook and CI pick it up.

**Lint and format.** `pyproject.toml` settles the house style for ruff: every rule the code writes against on purpose is switched off there with its reason, so a finding the gate reports is a defect to fix, not a disagreement to argue. `uv run ruff format .` lays the code out; `uv run ruff check --fix .` takes the fixes ruff can make. A line the formatter cannot break — a string, a docstring, a comment — is held to the same 100 columns: split a string into adjacent literals, rewrap the prose. Where a long line is the output itself (a command in a usage example, a template whose paragraphs are one line each), excuse that string after its closing quotes with `# noqa: E501` and the reason.

**Type checking** ([PRJ-010](.pkit/decisions/project/PRJ-010-type-checking-mode.md)). The aggregator's `types` step, `uv run python scripts/pyright_ratchet.py`, runs pyright once over `src/`, `tests/` and `scripts/` as `pyproject.toml`'s `[tool.pyright]` table sets it: the package (`src/`) in strict mode and everything else in standard mode. The mode is set by directory, so a new module in the package is strict from its first commit, and your editor reads the same table. Outside the package the step fails on any finding. The package is held by a ratchet: its strict findings, counted per file and per rule, are committed in **`scripts/pyright-baseline.txt`**, and a count above its entry — or a finding in a file or under a rule with no entry — fails the step with the findings listed. `uv sync` installs the pinned pyright and the Node it runs on (`pyright[nodejs]`). The baseline holds for that locked environment and the configured import paths, so a finding that comes and goes with your host, or with an import path pyright is not told about, is fixed in the table and never written into the baseline. Nobody owns the package's typing: it is typed where changes work on it.

- **When the step names entries to lower** — the package has fewer findings than the baseline admits — lower them in the same pull request: commit the change, run `uv run python scripts/pyright_ratchet.py lower`, and commit the baseline it writes. `lower` measures the commit, so it refuses while a package file, `uv.lock` or the pyright table differs from it, and it writes only lower counts, never a higher one or a new entry. The step passes on an improvement either way, so the pre-push hook, which checks the working tree, never demands a baseline edit for uncommitted work; review asks for the lowering.
- **When your change raises a count**, fix the findings: the baseline does not rise to admit them. That includes your callers' findings when annotating a helper turns a value they used unknown into a type they misuse.
- **A raise is a reviewed hand edit, for two causes only**: moved code — a module moved or split takes its entries with it, and every per-rule total stays — and an upgrade of pyright or a dependency, or a change to the pyright table, which changes what is reported for unchanged code. `uv run python scripts/pyright_ratchet.py measure` prints the counts in the baseline's form and writes nothing; copy what the move or the upgrade needs, and give the reason in the pull request. A guard backs review: the step fails when the baseline's total for any rule rose against the branch's base, unless the change also alters `uv.lock` or the pyright table.
- **Slack is not yours to spend.** An entry above the package's count is an improvement nobody has recorded yet. A change that adds findings under it passes the step but still writes findings — fix them. Lowering slack another change left is welcome, not owed.
- **Suppressions.** The package carries none: no `# type: ignore`, which pyright is told to honour nowhere, and no `# pyright: ignore` — an annotation, a `cast` to the type the code knows, or a typed wrapper around an untyped library answers the finding instead. Outside the package a suppression names its rules and gives its reason on the same line, for code that is ill-typed on purpose ([`tests/README.md`](tests/README.md), "Type checking"). Nowhere may a file comment set the mode or a rule's severity (`# pyright: basic`); a rule is relaxed for the tests in the pyright table, with its reason beside it. The step also fails when the table narrows what the package is checked for — an `include`, `exclude` or `ignore` entry that leaves part of `src/` out, a strict list that stops covering it, `enableTypeIgnoreComments` other than false, or `reportMissingModuleSource` below a warning — and it counts warnings with errors.

**The friction gate, in enforcing mode** ([ADR-055](tech-docs/architecture/decisions/ADR-055-first-adopter-analysis-and-living-docs.md) point 5). The aggregator runs the change check of the anchors-and-friction record ([COR-050](.pkit/decisions/core/COR-050-anchors-and-friction.md)) against the same base as the migration check, and project-kit sets `friction.mode: enforcing` in `.pkit/project/config.yaml`. A pull request then fails on **friction** — an anchored surface changed and the artefact anchored to it carries no answer — on a **dead anchor** or an **anchor of an unresolved kind** it introduced, on a kept **anchor whose resolver it took away**, on an **anchor whose resolver gave no answer** — a kind a capability registers, which the check could then not judge — and on a **marker bump with nothing behind it**; an outdated base is reported, never failed. It also fails on a **target not revisited**: a capability declared a link, the pull request changed a trigger field of the link's source, and the target neither changed nor carries an answer with a new reason on the source (COR-050 point 16). Answer it with `uv run pkit friction revisit`. Answer friction in the same pull request, as core rule 20 has a change answer what the check asks of it (`backbone:RS-OPS-020`): revalidate the artefact (`outcome: updated` with the content change, or `outcome: unchanged` with a new `unchanged-because`), or defer the anchor with a reason. Write the answer file by hand, or with `uv run pkit friction revalidate` / `uv run pkit friction defer`, which write it for you. `uv run pkit friction check` shows the same findings locally, uncommitted work included; the CLI reference's "Friction checks" section has the rules. Answers in answer files never conflict. When you merge `origin/main` into your branch and `main` answered on a document your change answered on too, each of your answers on that document must name `main`'s answer file in its `read`, or the check fails it (`read-incomplete`, COR-062 point 4): add the name to `read`. Two revalidations of one document that land apart, neither reading the other, are debt, never a failure, until the next revalidation that reads both judges the combined state (COR-062 point 7). The aggregator is a required status on `main`, through the repository's "main protection" ruleset, so the gate binds every merge ("How CI splits a full run" above names the job that reports it). The check becomes binding only when the project makes it a required status (COR-050 point 12). That is a repository setting the operator holds, not something a script or this guide can change. `tests/test_friction_gate.py` meets the gate as a pull request does: a stale page fails it, and the page revalidated passes. A reviewer other than you checks your change's answers, and you say in one sentence what changed in each document you revalidated as `updated`, as core rule 20 has it (`backbone:RS-OPS-020`). In project-kit that reviewer is the software-engineering capability's docs reviewer ([PRJ-009](.pkit/decisions/project/PRJ-009-self-adopt-code-review-panel.md); [software-engineering:DEC-002](.pkit/capabilities/software-engineering/decisions/DEC-002-code-review-panel.md) point 1). Your sentences go under `## What changed in each updated document` in the description ([the project-management README, "The answers a change wrote, in its pull request"](.pkit/capabilities/project-management/README.md#the-answers-a-change-wrote-in-its-pull-request-project-managementdec-055-pr-lists-answers), its bullet "Where the sentences live"). No command writes a list of the answers into the description: each reader takes them from the change check at the pull request's head. `uv run pkit pm review-work` refuses an updated document with no sentence, and `uv run pkit pm land-work` tells what changed and what is left out of date above its `ready:` line ([project-management:DEC-065](.pkit/capabilities/project-management/decisions/DEC-065-answers-read-from-check.md)).

**Landing a pull request through the merge queue** (#1011; ADR-055 point 5). Pull requests land with `uv run pkit pm done-work <N>`. When `main` merges through a GitHub merge queue, `done-work` does not merge: after its gates it enqueues the pull request, and the queue runs `checks` — the required status — on the merge it is about to make, on top of `main` and of every pull request queued ahead. The workflow runs on the queue's `merge_group` event for that, and its diff-scoped checks compare with the commit the queued merge is built on (`merge_group.base_sha`), so the friction and migration results are computed against the base the merge actually lands on: two pull requests landing back to back no longer let a stale page through, and nobody rebases to refresh a check. `done-work` prints the pull request's place in the queue and waits for the merge — as long as the queue estimates, plus a margin, at most 30 minutes — then moves the issue to Done, closes and cascades, and cleans up the branch. Pass `--no-wait` to return as soon as the pull request is queued; that run, or one whose wait ran out, exits 4 with the issue still in Review, and `done-work <N>` run again once the queue has merged it — from any clone — completes it. A pull request the queue drops (its checks failed on the queued merge) is fixed, pushed and landed again with `done-work`. The queue is the only path into `main` then: `--admin` and `--bypass-ci` are refused, and `merge-pr` goes through the queue as `done-work` does. The queue itself is a repository setting the operator applies — the default squash-commit title and message set to the pull request title and body, and a "Require merge queue" rule, merge method squash, in the ruleset that protects `main` — not something a script or this guide can do; until it is on, `done-work` merges directly and the outdated-base caveat of ADR-055 point 5 holds.

**The whole-repository report, after every push to `main` and once a day** (ADR-055 point 5). `.github/workflows/friction-report.yml` runs `pkit friction check --all` on `main` with the full history: every artefact against the current history. It finds the friction no pull request answers — stale debt that slipped past the change check, or an anchor that changed outside its artefact's own change. The daily run finds nothing a push did not; it repeats a publication that failed and restores an issue changed by hand.

The findings go to **one tracking issue**, its body rewritten in place when they change, with no comment per run. `scripts/friction_report_body.py` renders the body and counts the findings that need an answer; `scripts/friction_tracking_issue.py` keeps the issue. The run's step summary carries the same body.

The issue is open exactly while a finding needs an answer (ADR-055 point 5). Every finding needs one except four kinds, which the body lists without holding the issue open:

- a deferral, which is itself an answer, listed with its reason
- a finding the check reports as owing nothing: a `left-out` finding, or a `whole-and-parts` anchor (ADR-080 point 5)
- two revalidations of one artefact answered apart, debt that no change owes, counted in the headline apart from what needs an answer (COR-062 point 7, ADR-068 point 6)
- an over-broad anchor, listed in a section of its own: its count moves as the window of commits slides with no anchor changed, and nothing records a person's judgement that an anchor is fine, so it would hold the issue open for good (ADR-055 point 5)

The body also holds the two measures, unanchored artefacts and uncovered surface, and neither holds the issue open. With nothing to answer the issue is closed, and none is opened where none exists. A finding that needs an answer reopens it.

The tracking issue is the one the workflow's token opened that carries either sign: the hidden marker `<!-- pkit-friction-report -->` in its body, or the `friction-report` label. A person's issue with those signs is never taken for it. A run puts back whichever sign is missing. The body says that edits to it are lost: the next run rewrites it.

The workflow gates nothing, and never fails on what the check finds. It fails when the check cannot run, a shallow clone included, and when the issue cannot be written: `gh` refuses, or the listing of the token's issues may be incomplete, so the run cannot tell whether a tracking issue exists. It also fails when it finds more than one tracking issue. It then keeps the oldest in step, changes nothing on the others, and names them all in its log and step summary; close the others and remove their marker and label.

Answer what it reports in a pull request like any friction (the friction gate, above): revalidate, or defer with a reason. The next run closes the issue once nothing needs an answer, and a deferral stays listed in its body. Revalidations answered apart stay listed until the next revalidation of their artefact judges them together and replaces them.

`uv run pkit friction check --all` gives the same report locally from HEAD (uncommitted work is not read), and `--json` the machine form. `uv run pkit friction check --all --json | uv run python scripts/friction_report_body.py -` prints the rendering the issue's body is made from, without the marker and the notice line the publisher sets above it. The publisher runs only in the workflow; run by hand, outside GitHub Actions, it refuses and writes nothing, since an issue a person's token opened is never taken for the tracking issue and would stay open beside it.

**The documentation check, with the pages' friction enforced** ([project-management:DEC-053](.pkit/capabilities/project-management/decisions/DEC-053-doc-check-slot.md) point 3). Beside the core check, project-management's documentation check holds a pull request to the obligations of the documentation-check point, `pkit::work-tracking:doc-check`, and each source of obligations has its own setting in `.pkit/capabilities/project-management/project/config.yaml`. project-kit **enforces the `friction` source**, the one living-docs contributes, read at the branch's head: a **stale page** (`page-stale`), and a **path of the declared surface no page anchors** (`code-undocumented`). The code-to-doc **mapping** stays advisory, with no rules — they became page anchors. A `## Doc impact` line meets neither friction obligation. The aggregator runs it as its `doc check` line, against the same base as the friction change check, so it binds every merge as the friction gate does. Run it alone with `uv run pkit pm check-doc-mapping` (against the default branch); `uv run pkit living-docs fill-doc-check` lists what the head owes. When it refuses:

- **`<page> → no answer in the diff (page-stale)`** — something the page anchors changed. `uv run pkit friction explain <page>` names what changed and the command that clears it; answer for the page in this pull request, as the friction gate above says, by revalidating it — `uv run pkit friction revalidate <page> --outcome updated` with the content change, or `--outcome unchanged --because "<why>"`, or defer the anchor with its reason (`uv run pkit friction defer`). A deferral answers both checks and owes nothing afterwards: a deferred page gives no obligation, and `uv run pkit friction debt` lists it as debt until a revalidation names the deferral settled (`--settled`). A page whose revalidations were answered apart is no friction either, so it gives no obligation; it stays debt until a revalidation reads both (DEC-053 point 4, COR-062 point 7).
- **`<path> → no page anchors it (code-undocumented)`** — new code in the declared surface that no page describes. Anchor it from the page that describes it: add the path to the page's `pkit.friction.anchors.path`, describe it there, and revalidate the page (`--outcome updated`). If no page should ever describe it, narrow the declared surface instead — `friction.surface` in `.pkit/project/config.yaml` — and give the reason in that file's comment and in `NOT_SURFACE` of `tests/test_self_host_documentation.py`, which fails on a file under the surface's trees that is neither.

**The escape hatch.** Enforcing mode must never fail on a defect of the tool (ADR-055 point 5). When the check fails for any other reason than those findings — it crashes, or anchor resolution or the configuration is wrong — the hatch is one line: `uv run pkit config set friction.mode warning --yes`, which changes `mode: enforcing` to `mode: warning` under `friction` in `.pkit/project/config.yaml` and no other line of the file. Make the flip in the pull request it unblocks, file the defect, and disclose the flip in the pull request description among its judgment calls — what failed, the defect filed, and that the flip goes back with the fix; then revert it in the pull request that fixes the defect. Never flip it silently: the anchors-and-friction record sees to it that enforcement is never switched off silently (COR-050 point 12), and the disclosure is how a deliberate flip keeps to that. Friction a pull request cannot answer in time is no defect and no reason for the hatch: defer the anchor with its reason (`uv run pkit friction defer`) — a deferral answers the check, and the debt listing keeps it in sight (COR-050 point 4). The documentation check takes the same hatch, disclosed and reverted the same way: set `doc_check.sources.friction: advisory` in project-management's project configuration. Validation findings — a malformed block or answer file, an answer left in an artefact's block, a cycle between artefacts — are outside the hatch: they fail `pkit validate` in either mode and are fixed, not waived.

**The prose lint** (#1415). The aggregator's `prose lint` line, `uv run python scripts/prose_lint.py`, checks the mechanical parts of the writing rules in the text a change adds or moves. It exits 0 when it finds nothing, 1 on a finding, and 2 when it cannot run. A finding names the file, the line, the rule's id and, for a collection entry, the entry. It shows each control or format character as `<U+XXXX>`, so the report shows what the file holds.

- **Where it looks:** in each artefact the change altered, where an accepted rule binds that declares the lint. It reads those artefacts, their rules and the base from `pkit rule-sets altered` (the CLI reference, "Rule-set commands"), and keeps no list of paths. Its base is the friction check's, and `--base REF` compares with another.
- **What is the change's:** for a count, a sentence or a paragraph that holds text the change adds or moves, in any of the paragraph's blocks. For a nesting entry, a list item that holds such text in any of its blocks. A nesting entry's item is the change's too when the change alters its marker's line, as an indent alone does. For the other types, the match itself. A break the change only sits beside is left alone, so a page not yet rewritten does not fail the gate.
  - **Moved text:** text the diff deletes in one place and inserts in another is the change's where it is inserted. Where two blocks of a file swap places, the diff keeps one in place, and only the other is the change's.
  - **A moved file:** a file moved with its content alters nothing in `pkit rule-sets altered`, so the lint does not read it. A file moved with edits is compared with its old self, so only the edits are the change's.
  - **An entry:** the span `pkit rule-sets altered` gives holds the entry's section only. The lint also reads the entry's values from its file's front matter. An entry that reads the whole file reads the lines of the entry's data there.
  - **Joined paragraphs:** a change that only deletes the blank line between two paragraphs adds no text, so the lint does not report the paragraph it joins.
- **How it reads:** words and sentences as RS-WRITE-005's *How* says (`tech-docs/rule-sets/writing.md`). Where the *How* is silent, it reads as follows:
  - A full stop before a space ends a sentence after an abbreviation or an initial too, as in "e.g.".
  - A full stop before a closing quotation mark or bracket ends nothing.
  - A full stop inside a code span ends nothing.
  - A code span's own spaces split no token. So the text joined to a code span up to a space is part of its word, as in `` `pkit`'s ``.
  - Each block ends a sentence: a paragraph, a list item, a table cell and a front-matter value.
  - A line inside a block's text that opens with a number other than 1, as `2026.` does, goes on from the block. In CommonMark, such a list cannot interrupt a paragraph.
  - A bold label is bold text that opens a block and ends in a colon or a full stop, such as `**2a.**`. RS-WRITE-005's *How* counts no bold label, so a label holds no sentence, and a block that is only a label holds none at all.
  - A quoted example of a broken rule runs from the first quotation mark to the last, in a block labelled "Breaks the rule".
  - Every text value of the front matter is read, except inside the methodology's `pkit` container. Its answers are never rewritten for style (RS-WRITE-013).
  - Only fenced code is a code block. A fence closes on a bare fence of its own character, at least as long as the one that opened it. A fence opened in a block quote closes there, or where the quote ends.
  - A block quote's words count, and its text is quoted, so RS-WRITE-008 exempts its semicolons.
  - An HTML comment is not read, and a setext heading is a heading. For a count, a bare URL and an HTML entity are tokens like any other. A link's target is part of its link's last token. No pattern searches them, so a URL holds no semicolon.
- **How it counts a paragraph:** RS-WRITE-007's at most four sentences, in a paragraph as that rule's *How* reads one. That *How* counts a list item as one paragraph, and exempts table cells. Where the *How* is silent, the lint reads as follows:
  - A list item is one paragraph with every block indented to its text.
  - A nested item is a paragraph of its own, and so is each paragraph of a block quote, inside an item too.
  - Any other block is one paragraph alone, a front-matter value included.
  - A paragraph's finding names the line of its first word.
- **How it counts levels:** a list's levels as RS-WRITE-017's *How* counts them. Where the *How* is silent, it counts as follows:
  - An item is inside another while it is indented to that item's text. The text starts after the marker and the spaces that follow it. Where more than four columns follow, or nothing else on the line, it starts one column after the marker. A tab reaches the next multiple of four columns.
  - A line that starts a block closes each item it is not indented to. So a paragraph, a heading, a table or a fence at the margin closes every item. A line that goes on from the line before it closes none, even at the margin.
  - A block indented to an item's text belongs to that item.
  - A list in a block quote counts its levels afresh. The quote's indent before its `>` closes the items it is not inside, and those it sits in stay open past its end.
  - An item that opens with a fence is a level, and its code is not read. Front matter holds no list the lint counts.
- **The whole file:** a `forbid` entry with `in: file` reads every character of an artefact. For a document, that is the whole file. For an entry, it is the lines of the entry's data and its section.
  - It reads code, headings, front matter, link targets, comments and the `pkit` container too.
  - YAML refuses most control characters. One in an artefact's front matter fails `pkit validate` instead, and the lint does not read that artefact.
- **On a given text:** `lint_text` reads a text whole, so a test of stamped template text calls it rather than counting again.

Each mechanical part of a rule is an entry in `scripts/prose-lint.yaml`, of one of five types: `count`, `forbid`, `substitute`, `link-resolves` and `nesting`. The file's header gives each type's fields. A part gets an entry only when three things hold. It is deterministic with near-zero false alarms, an AI reviewer is unreliable at it, and its findings recur (COR-007). A part that fails any of the three stays with the reviewer. To add an entry for a rule:

1. Add the entry to `scripts/prose-lint.yaml`, naming the rule by its id.
2. Declare the part beside the rule, under its set's `checks`, naming the check `prose-lint` (COR-051 point 2). A declaration changes no rule, so it flags nothing. Give the set the version COR-051 asks, and run `uv run pkit validate`.
3. Test the entry on a text in `tests/test_prose_lint.py`. A test there fails while an entry and a declaration do not pair.

**The deployed agents' check** (#1559). project-kit tracks the harness copy of each agent, `.claude/agents/<name>.md`. The Claude Code adapter's `deploy-agents.sh` writes each copy from its agent's source. A change that edits a source without running the deploy leaves the tracked copy stale, and the reviewers a landing dispatches run the old body. The aggregator's `deployed agents` line, `uv run python scripts/check_deployed_agents.py`, fails that change. It runs the deploy over git's index of `.pkit/` and `.claude/agents/` in a temporary directory, and writes nothing in the checkout. It reads the index, not the working tree, because CI's `pkit sync` redeploys the working tree's copies before the aggregator runs. A finding names the agent and what is wrong:

- the tracked copy is not what the deploy writes from the source,
- the deploy writes a copy that git does not track,
- the deploy removes a tracked copy, as its agent no longer ships, or
- the deploy skips the agent, for the reason it prints.

To fix a copy, run `.pkit/adapters/claude-code/deploy-agents.sh` and commit what it changes in `.claude/agents/`. A rerun skips a skipped agent again, so its finding carries the remediation the deploy prints. Follow it, then run the deploy and commit what it changes. The check exits 0 when it finds nothing, 1 on a finding, and 2 when it cannot run.

**The pages' console fences** (#1807, #2098). A page shows a command and its output in a `console` fence, each command after the prompt `$ ` ([living-docs:DEC-002](.pkit/capabilities/living-docs/decisions/DEC-002-visual-elements.md) point 6). The aggregator's `console fences` line runs each such fence as a test, with the doc-examples capability's run: `uv run python .pkit/capabilities/doc-examples/scripts/run-examples.py`. The contract a page is written against is in [the capability's README](.pkit/capabilities/doc-examples/README.md). The run reads the documents of living-docs' page type, `living-docs:page`, its default.

- **project-kit's scratch project:** the setup step in `.pkit/capabilities/doc-examples/project/config.yaml` builds it. It is a repository with project-kit installed from your checkout by `pkit init`, and committed. Git there reads only the scratch home's configuration, which signs nothing and allows no SSH.
- **Its environment:** `pkit` is your checkout's, since `uv run` puts the checkout's environment first on your `PATH`. uv gets a cache of its own in the run's scratch area, which fills from the network once for each run. No Python run writes bytecode, so nothing a command imports from your checkout writes in the repository.
- **The version:** `<VERSION>` stands for your checkout's version, the one `.pkit/VERSION` holds and project-kit's commands print.
- **New output:** `uv run python .pkit/capabilities/doc-examples/scripts/run-examples.py --update` writes each command's new output into its page. Review the new output as any change to the page.

Name pages to run only those, such as `uv run python .pkit/capabilities/doc-examples/scripts/run-examples.py README.md`. The run exits 0 when every fence matches, 1 when one fails, and 2 when it cannot start ([the capability's README, "The run"](.pkit/capabilities/doc-examples/README.md#the-run)).

**The pages' contents lists** (#2053). A page a reader moves around in, such as a long guide or a reference, holds a contents list of its second-level sections near its top. The aggregator's `contents lists` line, `uv run python scripts/page_contents.py`, fails on a list that is stale. The line reads the same pages as the console fences' line.

- **How a page opts in:** the page holds two markers, each alone on its line outside fenced code. They are `<!-- pkit:contents -->` and, below it, `<!-- /pkit:contents -->`. A host renders both as nothing, since each is an HTML comment.
- **Where the markers go:** put them under a second-level heading of their own, such as `## Contents`, after the page's opening paragraph. A rename then changes only the Contents section, not the page's lead. Markers in the lead work too, and their list names every second-level section.
- **What the list holds:** one item for each second-level heading, in the page's order, linked to the heading's address. The section that holds the markers is left out. A heading is an ATX heading outside fenced code, as the backbone reads one. The item shows the heading's text, with a link in it read as its words.
- **The address:** the one GitHub renders for the heading. The heading's text loses its markup, and keeps a code span's text and a link's words. That text takes the backbone's slug, with its underscores kept. A second heading of any level with the same address takes `-1`, and a third takes `-2`.
- **A section anchor's slug:** drops underscores and numbers no repeated heading (COR-050 point 2). So a section anchor's slug and the list's address for one heading can differ.
- **An explicit anchor:** a page may keep an anchor for a section's old address, such as `<a id="old-address"></a>` on the line before the heading. Such an anchor changes no item: the item links the heading's own address.
- **A refresh:** `uv run python scripts/page_contents.py --update` writes each stale list between its markers, and changes nothing else in the page. Commit the list with the change that adds, renames or moves a section.
- **What fails:** a stale list, and markers that make no one pair. Examples are a marker alone, a closing marker above its opening one, and a second pair. `--update` writes no list in a page whose markers fail.

Name pages to check only those, such as `uv run python scripts/page_contents.py README.md`. The script exits 0 when every list is fresh, when no page holds one, or when `--update` wrote every stale list. It exits 1 on any other finding, and 2 when it cannot start.

**Installing `pkit` for multi-checkout development — one install, no separate router.** If you work on several project-kit source checkouts *and* adopter projects at once, the single global install picks the right `pkit` automatically per directory: the installed binary is CWD- and pin-aware (per [ADR-039](tech-docs/architecture/decisions/ADR-039-pkit-entry-point-router.md)). Inside any project-kit source checkout it runs **that checkout's working tree** (delegating to its `.pkit/cli/pkit` dispatcher); in an adopter that pins a version different from the running binary it runs that **pinned version** under `uvx`; everywhere else it runs itself. It's a real executable on PATH, so it works in non-interactive agent shells too (a directory-env hook does *not* — testing confirmed mise's `[env]` venv-activation never applies in those shells). There is no separate shim to install and keep on PATH.

1. **Install** — `uv tool install --force git+https://github.com/aleskalfas/project-kit.git`. Installs/refreshes the global pkit from main's head and puts `pkit` on PATH via `uv tool dir --bin`. That is the development install, which no version vouches for ([PRJ-004](.pkit/decisions/project/PRJ-004-distribution-channel.md)). To run a release outside your checkouts instead, add its tag, `@v<version>`.
2. **Verify** — `command -v pkit` should resolve to that bin dir, and [`pkit --version`](.pkit/cli/README.md#version) prints the version of what bare `pkit` runs where you are: inside a checkout, the checkout's own `.pkit/VERSION` (route 1).

Routing happens *before* the CLI loads, so the common path (running self, or execing a checkout) stays cheap. An adopter pin that can't be resolved (offline, missing tag, missing auth, no `uvx`) **degrades loudly to running self** — it never hard-fails a routine command. When the binary it runs is older than the pin, the notice says so. `pkit upgrade` refuses a binary older than the project rather than take the project back to it (#1212), and under that degrade it refuses any binary, older or newer, rather than move the pin to a version it did not resolve. `pkit sync` stops under any binary that is not the project's version. Both are set out in [the lifecycle reference's upgrade flow, "Sync's guard"](.pkit/lifecycle/upgrade-flow.md#syncs-guard-no-path-down-and-no-migration-passed-over) ([ADR-065](tech-docs/architecture/decisions/ADR-065-upgrade-runs-the-transition.md) points 7 to 9). Escape hatches: `PKIT_NO_ROUTE=1` forces in-process execution; `PKIT_ROUTED=1` is the internal loop guard.

> **Retiring the old `pkit-router` shim.** Earlier setups installed a separate `scripts/pkit-router` shim at `~/.pkit/shim/pkit` and put it ahead of the pinned binary on PATH. That shim is gone — the binary now routes natively. If you have one, remove it (`rm ~/.pkit/shim/pkit`) and drop the `export PATH="$HOME/.pkit/shim:$PATH"` line from your shell profile so bare `pkit` resolves to the global install.

Prefer not to install globally? `uv run pkit …` inside a source checkout always binds to that checkout and touches no global state.

---

## How the methodology is structured

project-kit's methodology is captured in two layers.

**The math — `.pkit/decisions/README.md`.** The spec of the decision-record system: schema, statuses, namespaces, the no-shared-files invariant, what's structural and what's contractual. The spec describes the framework, not any particular decision in it. This file is synced into every adopter, so it speaks in adopter voice.

**The physics — `.pkit/decisions/core/COR-NNN-*.md`.** The kit's actual architectural decisions. Each record is a substantive choice the kit has made among viable alternatives, about how it works.

The spec lives in the README rather than as a record because a record about how records work would be self-referential. The same applies to the **no-shared-files invariant**: it is foundational, not a peer choice among alternatives — without it the system is a different system. Foundational rules belong in the README; viable choices belong in records.

---

## Adding a core record (COR)

Core records are kit-owned. They sync into every adopting project. Adding one means committing project-kit and every adopter to a methodology choice.

1. **Pick the next COR number** in `.pkit/decisions/core/`. Numbering is independent of `project/`.
2. **Create `COR-NNN-slug.md`** with the schema and four sections described in `.pkit/decisions/README.md`.
3. **Open as `proposed`** while it is discussed in its change; the maintainer accepts it there, its named edits follow, and it reaches the default branch accepted (COR-066 points 1 and 5).
4. **Respect the disciplines a core record follows.** They live in the decisions README, ["Writing a record"](.pkit/decisions/README.md#writing-a-record), which ships to every adopter, so an adopter's agent finds them there too. Every record leads with meaning, holds principles, not inventory, and names the role rather than its current holder. A core record also follows the axiom discipline and project-neutrality, the methodology maintainers' case. The sections below keep only what is project-kit's own.

### Axiom discipline

Stated in the decisions README, ["Writing a record"](.pkit/decisions/README.md#writing-a-record). In project-kit's core records it means no `pkit sync`, `pkit init` or other command name of the CLI until a record decides that name. Write "the sync operation", "first-time install" or "the CLI" instead, or defer the topic to a later record.

### Project-neutrality

Stated in the decisions README, ["Writing a record"](.pkit/decisions/README.md#writing-a-record), with COR-014 extending its test to every artifact kind that has a core / project split. project-kit's own choices, such as the CLI binary's name `pkit`, the templating engine, the distribution channel and self-hosting, are PRJ records in `.pkit/decisions/project/`.

Adopter-relevance heuristic for the open questions:

- **Templating engine choice** — PRJ (internal; adopters get stamped files, they don't write templates).
- **Customisation tracking** — the *rule* (don't edit kit-owned files) lives in the README invariant; the *internal mechanism* is PRJ.
- **Distribution channel** — PRJ (mostly).
- **Minimal init params** — COR (adopters have to provide these).
- **Agent variance** — COR (adopters need to know how to add their own agents).
- **CLI command surface (the public interface)** — COR (adopters use it).
- **Self-hosting** — PRJ (project-kit-specific).

### Principles, not inventory

Stated in the decisions README, ["Writing a record"](.pkit/decisions/README.md#writing-a-record). Two core records to read for its shape:

- **COR-003** — captures the *principles* for assigning a mechanism + delivery to any artifact type. It does not list which paths use which mechanism. The actual path-to-mechanism map lives in each area's README plus the install/sync manifest.
- **COR-004** — captures the *design rules* for the CLI command surface (one operation per command, merge as a command of its own, init is one-shot, etc.). It does not list the current commands. The command list lives in `.pkit/cli/README.md`.

When the boundary blurs and a single area's specifics outgrow a general COR, that area earns its own focused record — not by stuffing more state into the existing one.

### Lead with meaning

Stated in the decisions README, ["Writing a record"](.pkit/decisions/README.md#writing-a-record).

---

## Adding or evolving a project record (PRJ) in project-kit

project-kit is itself an adopter of its own kit (it self-hosts), so it has its own PRJ namespace at `.pkit/decisions/project/`. Records there capture project-kit-the-project's own implementation choices: the CLI binary name, the templating engine, distribution channel, self-hosting, and so on.

The process for adding a PRJ record in project-kit's own tree is the same one described in `.pkit/decisions/README.md` for any adopter — pick the next PRJ number, create `PRJ-NNN-slug.md`, follow the schema. The axiom and project-neutrality disciplines do **not** apply to PRJ records: project-kit's project-side records can name `pkit`, reference the templating engine, talk about self-hosting, and so on.

---

## Refinements and supersessions

Same as the spec in `.pkit/decisions/README.md`. The spec applies symmetrically to COR and PRJ records; the only difference is which directory they live in and who maintains them.

---

## Refining the spec itself

The spec in `.pkit/decisions/README.md` is part of the kit's payload — every adopter receives it on sync. A change to the spec (the schema, statuses, naming convention, the invariant) propagates to every adopting project. Treat changes to the spec with the same care as a COR record.

Refinements to the spec go in the README directly. They are **not** recorded as a COR record — codifying the system in a record it is supposed to define would be self-referential. The same is true for the no-shared-files invariant: it lives in the README because it is foundational. Don't write a COR record that re-states it.

If a refinement is large enough to warrant a record, that record is *about* a specific change to the README, not about the system as a whole.
