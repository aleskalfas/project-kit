---
id: DEC-002
title: Code-review panel shipped from software-engineering
status: accepted
date: 2026-08-19
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

*Partially superseded by [software-engineering:DEC-009-structure-lines-block], [software-engineering:DEC-010-design-before-code] and [software-engineering:DEC-011-comments-that-restate-block].* DEC-010 overturns point 3's "only on objective failures of the change", for a judged block on the line of its point 7. DEC-011 overturns point 3's "only on objective failures of the change", for a judged block on the comment line of its point 1.

> Ship a **code-review panel** from the `software-engineering` capability — a generalist **`code-reviewer`** (the headline: a general "review this PR"), plus **`security-reviewer`** and **`docs-reviewer`** — registered through the reviewer-contribution socket ([project-management:DEC-032]) so it gates code-carrying PRs through the *existing* binary all-must-approve gate ([project-management:DEC-028]). This closes bug #715: today the merge gate assesses conventions but nothing reviews the code. Each agent **blocks only on objective failures of the change** (softer findings, and defects the change merely sits beside, are advisory comments), and the panel lives in `software-engineering` to share one knowledge base with the producer. Wherever `docs-reviewer` reviews a change, it also checks the answers the change wrote, its revisits of the targets of a link included ([COR-050] points 3 and 16). The gate *mechanics* this relies on — activation on code-carrying diffs, a per-reviewer override, and an honest gate summary — are **pm-owned companion decisions** cited here, not decided here.

## Context

The `software-engineering` capability ships exactly one agent — `software-engineer`, a *producer* that emits no verdicts ([software-engineering:DEC-001]). [project-management:DEC-032]'s reviewer-contribution socket lets a capability contribute required reviewers into the merge gate, but **no capability ships a code reviewer**, so in agent mode the gate is satisfied by `pm-reviewer`, which is conventions-only. Report #715 documented the consequence: a real PR with two security defects (an auth token passed as a subprocess argv; `shell=True` interpolating a remote-fetched tag) passed the gate `APPROVED`, because nothing in the shipped stack reviews code.

The design space was explored in the scratchpad note `2026-08-12-code-review-discipline.md` and reviewed by `critic` and `architect`. This DEC records the **`software-engineering`-owned half** — the panel, its home, and its authoring discipline. The **pm-owned half** — the activation-predicate extension, the per-reviewer override, and the honest gate summary — is a set of companion decisions (sibling Tasks under the same EPIC), kept on the pm side of the boundary per the architect's Fit-1 ruling (pm owns the gate mechanism; capabilities supply the reviewers).

## Decision

**Ship a three-agent code-review panel from `software-engineering`, registered via the reviewer-contribution socket, folding through the existing all-must-approve gate.**

### 1. The panel

Three reviewer agents, each emitting the standard [project-management:DEC-028] verdict grammar (`APPROVED`/`CHANGES_REQUESTED` + the `<!-- pkit-verdict -->` marker — the block token is `CHANGES_REQUESTED`; DEC-028 deliberately declined `REJECTED` as too terminal), registered through the reviewer-contribution declaration (the pm-owned schema):
- **`code-reviewer`** — the generalist headline: correctness/logic at its core, plus general code quality, which includes reading a change's tests against its criteria and short design (refinement per [software-engineering:DEC-006-development-process] point 8), and reading the diff against the structure approved before its code and against the triggers of the design step (refinement per [software-engineering:DEC-010-design-before-code] point 7); the "review this PR" an operator reaches for.
- **`security-reviewer`** — illustratively: auth, secrets-in-argv, `shell=True`/injection, crypto, dependency hygiene (its contract lives in the agent body, not this record).
- **`docs-reviewer`** — documentation completeness, understandability, docs-match-behaviour (leaning on [project-management:DEC-015]'s doc obligations), and the answers a change wrote (below).

**`docs-reviewer` and a change's answers.** Wherever `docs-reviewer` reviews a change, it also checks the answers the change wrote ([COR-050] point 3). Among them are the change's revisits of the targets of a link ([COR-050] point 16): each revisit entry the change writes, and each target the change revisited by changing it. It checks them as a reviewer other than their writer, the role [COR-050] point 3 and [project-management:DEC-055] point 3 describe. Which reviewer fills that role is the project's choice.
- **What it reads.** It takes the answers from the change check's own list, never from an account the author wrote. Only the sentence on each `updated` artefact is the author's own.
- **What it blocks on.** Each of these withholds `APPROVED`:
  - on an artefact the change check asked about, an `unchanged` reason that does not hold against the change
  - on such an artefact, a deferral the change writes or rewords whose reason does not hold, or that names no open follow-up
  - any `updated` artefact with no sentence from the change's author on what changed, or with one that does not match the diff
  - for a target that owes an answer, an entry the change writes with a new reason that does not hold against the change, or a `deferred` one that names no open follow-up
  - a target the change revisited by changing it, where the target contradicts what the trigger fields the change modified now say
  - an answer no change owes that the change writes, where it does not hold against what it answers, whoever decided it ([COR-064] point 4)
- **Answers no change owes.** An answer on an artefact the change check asked nothing about is a person's decision, or the decision of the delegate a person named ([COR-064]), even when an agent writes it. So is a reason for having no anchors, and a revisit entry the change check does not ask for: one for a target that owes no answer, or one whose outcome alone changed. `docs-reviewer` checks each, as the last item above says. It cannot tell who decided one, so it also names each in an `[advisory]` finding.
- **What it does not block on.** A deferral the change keeps as it was is not judged again. A changed target that contradicts nothing, yet leaves part of the change to its source unmet, is an advisory finding of its own, since point 3 keeps blocks to objective failures.
- **Where it does not review a change.** No reviewer of this panel checks that change's answers (see Implications).

### 2. Home: `software-engineering`

Co-located with the producer (rationale below). Recorded here as the boundary call per [COR-026].

### 3. Block-threshold discipline (per-agent)

Each agent withholds `APPROVED` **only on objective failures of the change** within its remit; softer or subjective findings, and defects the change merely sits beside, are posted as `APPROVED`-with-comments (advisory). This keeps the binary all-must-approve gate from becoming a subjective merge-blocking veto.
- **What the change owns.** A defect it introduces — including one it newly exposes (a new caller, a default path that now reaches it), one in code it moves or copies, and one whose reach it widens.
- **A pre-existing defect blocks only when the change asserts it away.** The assertion is the PR's title or body stating that the change fixes, prevents, or guards against a behaviour, or text the diff adds or edits (documentation, a help string, a message, a comment, a test name) stating that the case is handled. A surviving defect the assertion rules out makes the assertion false — a failure of the change. The remedy is to make it true (fix the defect) or retract it (narrow the claim, remove the sentence). Commit messages are not a claim source: squash-merge discards them and the PR body becomes the commit ([project-management:DEC-013]).
- **The criteria, for the reading of a change's tests alone.** For that reading (point 1), the `code-reviewer` also reads the criteria of the work the change closes, as DEC-006 point 1 says, and blocks where DEC-006 point 8 says the tests fail the change. Whether the change meets its criteria is the work tracker's question, not the reviewer's (refinement per [software-engineering:DEC-006-development-process] points 1 and 8).
- **What the engine measures of a design step.** On a change under the design step, the `code-reviewer`'s blocks on what the engine measures are among the objective failures it blocks on (refinement per [software-engineering:DEC-010-design-before-code] point 7).
- **Limits.** The assertion must be stated, not inferred from the change's topic; a defect that shares vocabulary with the claim, or errs in the direction the claim permits, does not contradict it. The surviving defect must lie in the agent's own remit, so each remit blocks at most once per defect — a false doc the diff adds is also `docs-reviewer`'s own failure. An assertion whose scope is ambiguous resolves to advisory.
- **Everything else pre-existing is advisory however severe**, surfaced for the caller to file, and labelled as pre-existing with a one-line reason why no assertion of the change is falsified.

### 4. Knowledge split

Each agent body carries only **universal** review knowledge; project-specific rules are read from the overlay-resolved `<project-conventions>` corpus (ADR-013), as it stands at the change's base, from the one answer ADR-116 decides, mirroring DEC-001's producer discipline — so a later generation-side sharing (feeding `software-engineer`) is a non-breaking addition, not a body-extraction migration. The pages of good practice that software-engineering and the capabilities for languages ship are the one home of universal opinions on how code is written: each agent body keeps the universal failure modes of its remit, such as wrong results, leaks, races, security defects and incomplete documentation, and the `code-reviewer`'s lens on code quality points to the pages rather than listing opinions of its own. Each reviewer reads the pages through the point of pages, taking them, with the files each binds on, from that same answer, beneath the project's own rules, and judges a change by the text its builder followed (refinement per [software-engineering:DEC-007-page-of-good-practice] points 6 and 7, and per [software-engineering:DEC-013-pages-by-kind-of-software] points 3 and 4). Reading a change's tests against its criteria is universal review knowledge, since it holds in any project; the criteria, the paths and the project's test command are the change's and the project's own, read from the change (refinement per [software-engineering:DEC-006-development-process]). No reviewer of the panel repeats a finding the floor's check reports (refinement per [software-engineering:DEC-005-floor-of-checks]). The panel judges the exceptions, exclusions and loosenings a change makes to the floor, and whether their reasons hold, and may judge design the floor does not hold, such as a short function that does two things.

### 5. Composability

`code-reviewer` alone = *basic* review; adding specialists = *complex* review. Install-driven per DEC-032.

### 6. Aggregation is unchanged

Verdicts fold through DEC-028/DEC-032 binary all-must-approve. This DEC introduces **no** new aggregation.

### 7. Increment 1 is human-triggered

**Increment 1 is human-triggered** (local identity, via `review-pr`); the fully-autonomous remote-contributed path is deferred.

### Required pm-side companion decisions (cited, decided in sibling Tasks — not here)

(a) the reviewer-contribution predicate keyed on the `type` axis **plus a diff-touches-code floor**, so the panel activates on any code-carrying PR regardless of the closing issue's classification (closes #715's mislabeled/unclassified escape); (b) a **per-reviewer override** — override one agent's block with an audited reason, without discarding the whole gate; (c) an honest **`done-work` gate summary** enumerating which perspectives reviewed and any required-but-missing one.

## Rationale

**Why the `software-engineering` home.** The load-bearing reason is the *deferred generation-side feedback loop*: the producer (`software-engineer`) and the generalist (`code-reviewer`) will share one knowledge base — the producer reads it to generate, the reviewers apply it as verdicts. Co-locating keeps that a capability-internal seam rather than a cross-capability mutual dependency. Note what does *not* justify the home: "share the conventions corpus" — ADR-013 already decouples `<project-conventions>` from any capability, so a dedicated capability could read the identical corpus. COR-007 (one instance of a review discipline — a dedicated capability is premature) and avoiding a second [COR-030] dependency edge round it out. **The cost, named honestly:** install-granularity ([COR-017]) — installing `software-engineering` for code-generation help also acquires the review gate. Accepted as low (an un-invoked reviewer is opt-in-to-run), with the **split-later seam** recorded: extract a dedicated `code-review` capability if review grows its own release cadence, a large specialist set, or independent adopter demand.

**On the two specialists' home.** `security-reviewer` rides the same code-knowledge loop as the generalist — security review *is* code review. `docs-reviewer`'s tie to that loop is weaker. Its triggers are [project-management:DEC-015]'s doc obligations (pm-owned) and a change's answers ([COR-050] point 3), not the code-conventions corpus the producer reads. Its home here is therefore a deliberate **panel-coherence** call, distinct from the shared-knowledge argument: the three are one code-review panel — authored under one block-threshold discipline, shipped and versioned as one contribution, composable together — and splitting doc review into pm or a separate capability would fracture that for a single instance (COR-007). If doc review later grows its own weight it follows the same split-later seam.

**Why `docs-reviewer` checks a change's answers.** The answers are the change's own claims about the artefacts it affects, and a revisit makes the same claim about a target such an artefact links to. Checking them means reading those artefacts against the change, which `docs-reviewer`'s remit already does for documentation. Checking a target means checking that an artefact and what it links to still agree, which is docs-match-behaviour seen from the other side. The target is often code, such as a test. Yet [COR-050] point 3 gives the one list of answers to one reviewer. Split by kind of target, the list would leave two reviewers each judging part of it, and neither accountable for all of it. A target that contradicts its source is an objective failure of the change. Whether the target covers all of the change is a judgment, so it is advisory (point 3). So of the three reviewers, `docs-reviewer` is the one placed to check them. Which reviewer a project relies on for them stays the project's choice ([COR-050] point 3).

**Why the panel (three), not one.** A maintainer call, over the `critic`'s ship-one lean: the generalist `code-reviewer` is the most-wanted deliverable, and shipping the specialists alongside gives real multi-perspective coverage at once. The critic's compounding-false-block risk is real and is **actively mitigated**, not ignored: the per-agent block-threshold (point 3), the universal/project knowledge split (point 4), and the required per-reviewer override companion decision together keep the panel from becoming a merge-halting nuisance.

**Why block-only-on-objective.** Binary all-must-approve ANDs identical tokens; a subjective lens that hard-blocks on taste becomes a veto that trains the `--bypass` reflex — reintroducing #715's "green means nothing" from the other side. Pushing "block vs advise" into each agent body keeps the gate binary and the reviewers useful. Scoping review to what the change introduces is right almost always, and is what keeps the threshold narrow; it fails in one shape — a change that claims to remove a behaviour, or documents it as handled, while an instance survives. The surviving instance falsifies the change's own assertion, and a change that documents the case as handled leaves the gap harder to find than before it. Treating that false assertion as the change's failure applies the rule rather than excepting from it: the reviewer still judges only the change, and the only pre-existing defect it can block on is one the author asserted away. Both halves are checkable — the assertion is text, the surviving instance is code. Narrowing a claim to what the change actually does is the intended outcome, not an evasion: the squash body becomes permanent history ([project-management:DEC-013]).

**Why `security` and `docs` specifically.** Security is #715's demonstrated harm (a correctness generalist plausibly misses `shell=True` injection). Docs leans on existing DEC-015 doc-obligation machinery, which applies to any adopter that installs project-management.

### Alternatives considered

- **Ship one reviewer first (security-first).** The critic's lean (compounding false-blocks; #715's harm was security). Rejected by maintainer: the generalist is the headline, and the false-block risk is mitigated (above).
- **A dedicated `code-review` capability.** Rejected for increment 1 (COR-007 — one instance; a second COR-030 edge; splits the producer⇄reviewer knowledge loop). Recorded as the split-later seam.
- **Register the panel as *baseline* reviewers** (project config) rather than contributed. Rejected — reintroduces the project↔capability coupling DEC-032 exists to remove ([COR-014]/[COR-026]).
- **Invent a per-finding severity aggregation.** Rejected — reuse DEC-028/DEC-032 all-must-approve untouched; the block-vs-advise distinction lives per-agent instead.
- **`code-reviewer` checks a revisited target that is code.** Not taken. It splits one list of answers between two reviewers, so neither is accountable for all of it, and one defect could draw two blocks.

## Implications

- **Three agent files** under `software-engineering/agents/`, plus the **reviewer-contribution declaration** (the pm-owned schema) declaring them and their activation predicates. The declaration depends on the `type` axis and the diff-property floor of the pm-side [project-management:DEC-032] D1 to resolve.
- **`requires_capabilities: project-management`** ([COR-030]) — the capability declares the pm dependency for the socket + gate.
- **Block-threshold and knowledge-split are authoring disciplines** for the agent bodies. They are currently *convention*, not a validated contract; a testable expression of the objective/advisory line is flagged as future work (the `critic`'s G1). The pre-existing-defect clause is carried verbatim in all three bodies, and a test pins the copies to each other.
- **Verdict grammar, freshness, all-must-approve: unchanged** (DEC-028/DEC-032).
- **A known freshness limit.** Point 3 makes the PR body a claim source, and point 1 has `docs-reviewer` check the sentences the body gives on `updated` artefacts. Verdict freshness is keyed on commits ([project-management:DEC-028]): a body edit after an `APPROVED`, adding a false claim or changing such a sentence, does not stale the verdict. That is gate mechanics, pm-owned, and not decided here.
- **A claim no activated reviewer can check goes unchecked.** A PR-body claim about code, on a PR where only `docs-reviewer` activates, is outside every activated remit; nothing blocks on it and nothing reports it.
- **Answers the panel does not check.** `docs-reviewer` checks a change's answers only where it reviews the change. Where it does not, they stand checked by their writer alone unless another reviewer checks them.
  - [COR-050] point 3 accepts this limit where a person skipped the review on record, or the project chose no reviewer of the answers. [project-management:DEC-055] point 5 counts a review bypassed or overridden as such a skip.
  - An unclassified docs-only pull request activates no reviewer of this panel ([project-management:DEC-032]). [COR-050] point 3 does not name that case, and whether such a change must bring in a reviewer of its answers is not decided here.
  - No merge gate brings `docs-reviewer` to a direct commit to the default branch. It checks such a commit's answers only where the author has it review the change before committing ([COR-050] point 3).
- **Split-later seam for the introduced-vs-pre-existing line.** It lives here because only this panel's gating reviewers judge code the change did not write. If a gating reviewer outside the panel needs the same line, lift it to a shared principle then.
- **Surface change** ([PRJ-002]) → `software-engineering` capability + backbone bump; ships via `pkit upgrade`. **No migration** — additive (new agents, new declaration; a project without the capability, or a PR the predicate doesn't match, behaves as today).
- **Companion pm decisions / sibling Tasks:** DEC-032 D1 (`type` axis + diff-property floor); per-reviewer override; `done-work` gate-summary attribution. ADR-013 gains a forward-pointer (architect-owned) noting the panel realises its predicted review consumer.
- **Implementation is gated with those companions (acceptance-gate honesty).** DEC-002 records the panel *decision*; the panel's activation cannot resolve without the pm resolver extension, so **no panel code ships until the companion decisions are also accepted.** They accept as one EPIC-level set under #725 — DEC-002 does not build against an unaccepted companion.
- **Deferred (not this increment):** the remote-contributed (autonomous) path; a structured `review-rules` knowledge corpus; the generation-side sharing wiring; `testing`/`performance` reviewers (meanwhile the `code-reviewer` reads a change's tests against its criteria, and a reviewer of testing is left to a later testing discipline; refinement per [software-engineering:DEC-006-development-process]); the review-to-file preview and native-GitHub-review companion Tasks.
- **Retires** the scratchpad note `2026-08-12-code-review-discipline.md` (this DEC + EPIC #725 are what it produced).
