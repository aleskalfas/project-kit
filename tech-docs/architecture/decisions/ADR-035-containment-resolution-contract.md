---
id: ADR-035
title: Resolve containment through one read seam and construct it through one write point — native-where-present, native-wins, textual the universal spine
status: accepted
date: 2026-06-30
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** a parent's children can live under two substrates — GitHub's
native sub-issue links where the tracker supports them, and a textual first-line
parent-ref on each child where it does not. This contract says: there is **one
place** that answers "what are this parent's children, and via which substrate"
(every consumer asks it, none re-derives by parsing bodies itself), and **one
place** that constructs a containment write (the native link, and the
render-on-demand textual children view where there is no native panel). The read
seam unions the two substrates with **native-wins** dedup so a repo holding
children created under
either substrate resolves correctly, and it says whether the set it returns is the
*complete* one — a gate that closes a container cannot act on a child set that might
be short. The same seam answers the edge from the child's end — "what is this
issue's parent" — by holding the issue's native parent to the parent its first line
names and saying how the two stand, so everything that walks upward follows one
parent. That is the whole decision; everything below is the rigor behind it.

[project-management:DEC-039](../../../.pkit/capabilities/project-management/decisions/DEC-039-containment-substrate-selection.md)
decided the *rule* — containment is a **selectable substrate** (native sub-issues
where the tracker supports them, a textual representation where it does not); the
native ideal stays, project-kit's adaptation layer carries the fallback; the
child-side textual parent-ref is the universal spine written in both modes; the
textual parent-side view is render-on-demand (a generated do-not-edit comment the
read path overwrites), not a stored body block. This ADR records the
*containment-resolution contract* DEC-039 named as its ADR follow-up — the **third
sibling** to [ADR-026](ADR-026-substrate-map-read-path-contract.md) (the label
read-path/sole-constructor seam) and
[ADR-031](ADR-031-substrate-write-path-contract.md) (the non-label write-path
sole-constructor): **how** containment resolves on read and constructs on write,
and the invariants each side must never violate. It is the on-call/maintainer
reference for the seam realized by the merged #344 (native write) + #345
(`resolve_children` read seam) + #865 (seam-owned corpus acquisition and the
completeness verdict) + #869 (the *unsupported* verdict attributed by probe, one
definition for both paths) + #863 (both non-gate consumers on seam acquisition, and
the read-vs-write postures on a partial answer); it
pins the contract, not the selector schema or the render-on-demand UX (those belong
to the Track-2 textual-view Feature, EPIC #343, citing DEC-039).

**The contract, in one breath:** containment has **one read seam** — a single
resolution point (`resolve_children` in `_lib/containment.py`) answering "what are
this parent's children, via which substrate, and is that answer complete,"
native-where-present / textual-otherwise, with **native-wins** and **an honest
completeness verdict** as seam invariants, and answering from the child's end
(`resolve_parent`) "what is this issue's parent, and do its native link and its
first line agree" — and **one write construction point** per
containment substrate (the native sub-issue link; the render-on-demand textual
children-comment), each under the grep/AST sole-constructor guard ADR-031
established. No consumer re-derives containment by parsing body parent-refs itself,
or holds a native parent to a first line itself
(ADR-026's one-reader discipline, applied to the containment axis); no script
string-builds a containment write inline (ADR-031's sole-constructor discipline,
applied to a third substrate).

**The load-bearing invariants — one read seam with native-wins and honest
determinacy, one write constructor per substrate.** Four parts, structural only
together: (i) **every containment consumer resolves the edge only by asking the
seam** — `show-tree`, the [project-management:DEC-034](../../../.pkit/capabilities/project-management/decisions/DEC-034-cascade-slot-binding.md)
closure-fold child-walk, `close-issue`'s open-children walk and the waits seam all
route through `resolve_children` for a parent's children, and the forward cascade,
the closure cascade's eligibility report, the fold's per-candidate step, `show-tree`
and the waits seam route through `resolve_parent` for an issue's parent (refinement
per [ADR-109](ADR-109-issue-waits-read-write.md)); none re-parses body parent-refs
directly or compares a native parent with a first line itself, so there is one
place containment is resolved and one place native-wins is enforced; (ii) **the
seam unions the two substrates with native-wins dedup** — a child present under
both substrates resolves to NATIVE, a child present only textually resolves to
TEXTUAL, and a native child the textual scan missed is still NATIVE; this is
DEC-005's native-wins rule lifted from a single-substrate tie-break to a
**mixed-mode reconciliation** invariant (a repo may hold children created under
either substrate after a forward switch, and the seam unions them deterministically),
and a child is identified by the repository it lives in as well as its number — a
native sub-issue in another repository is never taken for this repository's issue
of the same number, and holds a close gate like any other child wherever the
parent's sub-issue list names it (point 5 states the limit: one the list leaves
out is not seen);
(iii) **the seam reports whether its answer is complete, and an incomplete answer is
an indeterminacy rather than a child set** — the native read distinguishes
*unsupported* (no native substrate, so textual is the whole answer) from *unreadable*
(a native child set may exist and was not seen) — a distinction it *establishes* by
asking the API, never infers from a failed call's status — the textual scan reports
*complete* vs *truncated*, and either indeterminacy makes the whole resolution
incomplete; a
gate consumer maps an incomplete resolution to indeterminate, never to a child set
and never to "no children", while a non-gate consumer may *render* an incomplete
answer only if it marks the output partial and must *refuse* to write one anywhere
durable; and (iv) **every containment write is constructed in
exactly one point per substrate** — the native link via `add_sub_issue_args` /
`link_sub_issue`, the textual view via the single render-on-demand writer
(`refresh_children_comment`) — never string-built inline, under the same grep/AST
guard ADR-031 holds for field-value and milestone writes. The textual parent-side view is a **full-overwrite of a generated
do-not-edit comment** (single source, render-on-demand), **never an append** —
DEC-039 D4's storage decision, recorded here as a write-construction invariant.

## Context

DEC-039 settled the containment substrate-selection rule and explicitly deferred
the formal contract to a sibling ADR: *"The formal read-seam + sole-constructor
contract (the consistency invariants) is pinned in a sibling architect-owned ADR
(the third sibling to ADR-026 read-path / ADR-031 write-path); this record decides
the rule, the ADR the contract."* DEC-039 is now `accepted`; this is that ADR.

Containment is a **third non-label substrate**, distinct from the two ADR-031
covers (Projects-v2 field-value and milestone assignment) and from the label axis
ADR-026 covers. It establishes the native parent ↔ child edge that surfaces a
child in the parent's sub-issues panel and feeds the Projects-v2 "Sub-issues
progress" field. Because it is a different operation (`gh api …/sub_issues` rather
than `gh project item-edit` / `gh issue …--milestone` / a `<axis>:<value>` label),
it lives in its own module (`_lib/containment.py`) with its own sole-constructor
guard — the same discipline as ADR-031's substrate-write seam, **not a widening of
that seam's covered set**. ADR-026's label invariant and ADR-031's field/milestone
invariant both stay scoped to their own substrates and untouched.

[project-management:DEC-005](../../../.pkit/capabilities/project-management/decisions/DEC-005-linking-and-containment.md)
is where native-wins originates — its "native sub-issues canonical, textual
first-line projection in parallel, native wins on disagreement" rule. DEC-039
refined DEC-005 to native-*where-available* and made the textual child-side ref
the universal spine written in both modes. This ADR pins how that refined rule
resolves at the seam.

**The realization surface — the seam fetches, resolves, and vouches.** As ADR-026
enumerated its ~26 inline label sites and ADR-031 its four (then six) non-label
sites, this Context names the containment realization as-built. Unlike those two,
containment landed seam-first: #344 supplied the native write through one
construction point (`add_sub_issue_args` / `link_sub_issue`), #345 supplied the
one read seam (`resolve_children`), converging the three pre-existing
body-parent-ref walkers onto it, #865 moved corpus acquisition and the
completeness verdict behind that same seam, #869 made the *unsupported* verdict
an attribution the seam establishes rather than a reading of the failed call's text,
with the write path routed through the same classification, and #863 converged the
last two consumers — the tree renderer and the children-view refresh — onto seam
acquisition. The seam fetches the corpus itself (`fetch_issue_corpus`, whose
`limit` defaults to `CORPUS_CEILING`), reads the native panel three-valued
(`read_native_children` → `READ` / `UNSUPPORTED` / `UNREADABLE`, the two non-`READ`
verdicts decided in one classification point that *attributes* a failed call rather
than reading its error text), and returns `complete` + `incomplete_reason` alongside
the child set; every gate consumer holds on an incomplete answer rather than acting
on it. **Every consumer acquires through the seam**, and the two that are not gates
answer an incomplete corpus differently according to what each emits: the tree render
labels itself partial and continues, the children-view refresh refuses to write. The
seam resolves the edge from the child's end as well: `resolve_parent` reads an
issue's own record once and holds the native parent it carries to the parent its
first line names, and the first line is read for both directions by one reader
(`_lib/body_parent_ref`). The sites below name where each one stands against that
contract.

As project-kit's own capability-architecture record, concrete site names
are in scope (per [PRJ-005](../../../.pkit/decisions/project/PRJ-005-adopt-adrs.md));
the selector schema (`substrate-map.yaml`'s `containment: native | textual` axis)
and the render-on-demand textual-view UX are not — they belong to the Track-2
Feature (EPIC #343), citing DEC-039. The sites:

1. **`resolve_children`** (`_lib/containment.py`) — the one read seam, and the one
   corpus fetcher. Native side: one `GET …/sub_issues` per parent
   (`read_native_children`) — with one read of the parent's own record only
   where the listed entries name repositories and none says which is this one
   (point 2) — three-valued: `READ`, a determinate `UNSUPPORTED`, or an
   indeterminate `UNREADABLE`. A non-zero exit is classified in one place
   (`_classify_native_failure`): a conclusive status (410) is `UNSUPPORTED`
   outright; an ambiguous 404 is `UNSUPPORTED` only when a probe of the parent
   issue itself succeeds, attributing the 404 to the sub-resource rather than to
   the repository; everything else — a 422 whatever its message says, a probe
   that fails or cannot run, a missing `gh`, an unparseable payload — is
   `UNREADABLE`. A read that answers places each sub-issue it lists by holding
   the repository its entry names to this repository's own name: this
   repository's children by number, a sub-issue in another repository by that
   repository and its number (`ForeignIssue`), which the resolved set carries as
   a child with its `repository`, named `owner/repo#<n>` (point 2). An answer
   whose entries cannot be placed — one names a repository the hosting service
   could not have spelled, or this repository's own name could not be read — is
   `UNREADABLE` too. Textual side: every issue in the corpus whose first body line
   names the parent — in any form, as `_lib/body_parent_ref` reads it, a milestone
   ref naming no issue — where the corpus is either fetched by the
   seam (`fetch_issue_corpus`, *truncated* when the **requested** `limit` is struck —
   `CORPUS_CEILING` is that parameter's default and the value a gate takes, while a
   renderer may deliberately ask for less and is then judged against its own ask) or
   supplied by the caller *with* a completeness claim — a corpus handed over without
   one is not vouched for. Union with native-wins dedup among this repository's
   issues, the children in other repositories beside them, returned with
   `complete` / `incomplete_reason`. **The sole resolver — consumers route through
   it.**
2. **`resolve_parent`** (`_lib/containment.py`) — the same seam asked from the
   child's end, and the one place an issue's native parent is held to its first
   line. It reads the issue's own record once (`read_issue_record`: the native
   parent the record carries, and the body) or takes a record the caller already
   holds; reads the first line through `_lib/body_parent_ref`, which says which
   issue the line names and whether it names it in a form the issue's type allows
   (for an issue whose type cannot be told, any `<Label>: #<N>` line); and returns
   a `ParentResolution` — the parent, and which of six ways the two records stand
   (point 1). Where the record cannot be read the result is *unread*, and the
   first line is read from the body the caller holds, so the parent it names is
   reported all the same. The comparison alone is `compare_parents`, for a caller that
   has the native parent from child sets it already resolved. The seam words the
   fact and its remedy once — which parent each record names, and that the native
   one wins and the first line is rewritten to name it — and a consumer adds only
   its own consequence. **The sole resolver of an issue's parent — four consumers
   route through it:** the forward cascade (`move-issue`), for the moved issue and
   for each ancestor, from the one read the walk makes of it; the closure
   cascade's eligibility report (`close-issue`, site 5); the fold's per-candidate
   step (`cascade_membership`, site 4); and `show-tree` (site 3), through
   `compare_parents`.
3. **`show-tree`** — the parent → children tree renderer. **Converged — resolves
   *and* acquires through the seam;** it asks `fetch_issue_corpus` at the operator's
   `--limit` (default 500) and `--state` — the view controls the seam admits for a
   renderer — and the verdict on *that ask* is one of the two containment facts the
   render reports: a tree built from a struck limit is marked `[partial]` in text (on
   stdout *and* stderr, so a redirected render keeps the caveat), as a
   `> **Partial view**` note in markdown, and as `"complete": false` with an
   `incomplete_reason` beside it in JSON, while a complete render carries no mark
   at all — which is what makes the mark informative. A renderer rather than a gate,
   so point 5 licenses it to use an incomplete answer *labelled*; its own write
   trigger does not inherit that licence (site 7). The second fact is each parent's
   own `ChildResolution`: `_link_parents` forwards the corpus's completeness claim
   into the seam and returns the parents it could not vouch for, so an *unreadable*
   native panel marks the render partial even when the corpus was whole. The note
   names whichever of the two it established — truncation first when both hold,
   since a bounded corpus reaches the seam as an unvouched one and every parent then
   reports incomplete as a *consequence*, so naming the consequence would tell the
   operator the corpus had been read in full — and asserts nothing when neither is
   established. A third cause sits outside containment: a PR list that strikes the
   same `--limit` also marks the render partial, its reason appended to either
   containment reason with "; " rather than ranked against it, because the PR list
   is independent of the tree. Each issue's parent is the seam's as well:
   `_link_parents` takes an issue's native parent from the native child sets it
   has already resolved and hands it to `compare_parents` with the issue's first
   line, so the render reads no issue upward and places each issue under the
   parent the seam resolves — the native one wherever one was seen. A child whose
   first line names one parent under a native link to another is placed under its
   native parent and also listed under the other, marked with the native parent
   it has; a first line in a form the issue's type does not allow is marked
   wherever the child is listed under the parent that line names, whether or not
   a native link agrees with it; and the JSON says how each issue's two records
   stand. A native parent in another repository is in no child set the render
   resolves, so there the render follows the first line and asserts nothing about
   the native link. A native child in another repository is not among the issues
   the render fetched, so the tree shows it as a leaf under its parent — named
   `owner/repo#<n>` and marked as in another repository, with no state, since
   the render reads nothing there — and the JSON lists it apart from the
   parent's `children`, under `children_in_other_repositories`.
4. **The DEC-034 closure-fold child-walk** (`_lib/lifecycle_predicates.py`) — the
   read of the cascade's member set. **Converged — resolves *and* acquires through the seam;**
   `cascade_members` asks `resolve_children` with no corpus of its own and maps an
   incomplete resolution to indeterminate. It hands the engine each child under a
   subject id of its own — the number for a child in this repository,
   `owner/repo#<n>` for one in another (`member_id`, read back by `read_subject`)
   — so no per-member step reads a child elsewhere as this repository's issue of
   that number. Its sibling `parent_has_active_descendant`
   takes the corpus from `fetch_issue_corpus` and holds on an incomplete one; it
   filters by the first-line ref itself, through the same first-line reader,
   because it needs each row's state, labels and milestone to infer position —
   which the child set does not carry. The fold's
   per-candidate step, `cascade_membership`, reads each child in this repository
   that `cascade_members` listed through `resolve_parent` (site 2) — one read of
   the child's record, the child taken as untyped, since which issue a line names
   and how the two records stand do not depend on its type — and answers
   indeterminate for one it cannot read; it reports the issue the child's first
   line names and how the two records stand as an account, and takes no second
   reading of whether the child has a parent (point 5). A child in another
   repository is a member on the seam's word and is not read at that step, since
   no first line in this repository can name it; the member-state read that
   follows (`classify_state`) reads its record once, in its own repository
   (`read_issue_record`, given the repository), by the tracker's open/closed
   alone — closed is `done`, open is none of the lifecycle's states and holds the
   fold, and a record that cannot be read there is indeterminate (point 5).
5. **`close-issue`** — the open-children walk behind the refusal of a held
   container (`_find_open_children`). **Converged — resolves *and* acquires through the seam;**
   it takes the corpus from `fetch_issue_corpus` (it needs each row's state to filter
   the resolved children of this repository to the still-open ones), hands it to
   `resolve_children` *with* its completeness claim, reads a child in another
   repository from its own record there — by open/closed, as the fold reads it —
   and names no child from a resolution that is incomplete. The fold is the
   decision; the refusal says what held it, from its own read of the children,
   and keeps two causes apart (point 5): open children, each named — one in
   another repository as `owner/repo#<n>`, with the command that removes its
   sub-issue link from this repository — with what releases the container; and
   a read that failed — the child set not read in full, a child whose state
   could not be read, or a fold the engine's own counts show stopped on a read
   before it counted a member that holds it (`_stopped_on_a_read`) — with the
   engine's reason, left out where open children were found and the reason may
   name one of them. Both found, both are said. A child in another repository
   that could not be read is given its two ways out — made readable, or its link
   removed — and the advice to run again goes with every other failed read.
   Neither found, the engine's reason is given under a header that claims no
   cause. Its closure-cascade report resolves the closed
   issue's parent through `resolve_parent` (site 2) and checks for eligibility
   every parent in this repository whose child set holds the issue — its native
   parent and the parent its first line names, one or both — so the report and
   the gate name the same parents; how the two records stand is said after the
   checks.
6. **`link_sub_issue` / `add_sub_issue_args`** (`_lib/containment.py`) — the one
   native containment write construction point; `create-issue` and `link-parent`
   link through it, `set-field --parent` re-parents through its sibling
   `move_sub_issue` (the same add, posted with `replace_parent`), and any further
   parent-link mutation reuses it. Each of the three reads the `containment`
   write selector first and attempts no native write in textual mode. Each finds
   the first line it links from or rewrites through `_lib/body_parent_ref` (site
   2): where `create-issue` or `link-parent` takes the parent from the first line,
   it links only from a line in a form the issue's type allows, and the line
   `set-field --parent` replaces is the line every reader takes as the
   parent-ref, in whatever form it stands. **The sole
   constructor of the native containment write.** Its `UNSUPPORTED` verdict comes
   from the read side's classification point, not from a predicate of its own, so the two paths
   cannot hold different notions of "unsupported" — a write that fails on a
   credential fault reports `FAILED` to the operator rather than quietly
   degrading to the textual spine, and one GitHub refuses with a 422 is reported
   as what the refusal says (a link already in place, a `CONFLICT`, or `FAILED`
   with GitHub's message), never as `UNSUPPORTED`.
7. **`refresh_children_comment`** (`_lib/containment.py`) and its two triggers — the
   one construction point for the textual parent-side children view, and the only
   containment write rendered *from* a resolved child set. `create-issue --parent`
   refreshes it once the child-side textual ref is written; `show-tree
   --refresh-children-views` refreshes every parent explicitly. **Both triggers
   refuse on an incomplete corpus** — `create-issue` skips the publish and leaves the
   previous render standing, `show-tree` exits non-zero without writing — and the
   same refusal covers a corpus that could not be read at all, which would otherwise
   render an *empty* children list indistinguishable from a parent that genuinely has
   none. Each refusal reports the fact the seam established and prescribes no
   remedy that presumes another — the message is the operator's only route to
   unblocking the write, so a misattributed cause there costs more than on a render
   (point 5's non-gate bullet). The refusal sits at each trigger rather than inside
   the writer, which renders from whatever corpus it is handed; a third trigger must
   carry the check itself (point 5's write posture).

The architecturally-significant pins, each carrying an alternative DEC-039 already
rejected or this ADR holds against:

1. **One containment read seam** (the consumers ask `resolve_children` for a
   parent's children and `resolve_parent` for an issue's parent) vs. each
   consumer re-deriving the edge itself — parsing body parent-refs, or holding a
   native parent to a first line, by a rule of its own — the exact
   re-derivation ADR-026's one-reader discipline forbids, applied here to
   containment.
2. **Native-wins as a seam invariant** spanning mixed-substrate repos vs. a
   per-consumer tie-break that could disagree across consumers; and the
   mixed-mode reconciliation it entails (a forward-switched repo holds children
   under either substrate; the seam unions them).
3. **One write construction point per containment substrate** (the native link, the
   render-on-demand textual view) vs. inline `gh api …/sub_issues`
   construction at each parent-link site — the scatter ADR-031 converges for
   field/milestone writes.
4. **Render-on-demand full-overwrite of a generated comment** for the textual
   parent-side view vs. a stored body block appended on every child-create
   (DEC-039 D4 rejected the latter; recorded here as a write-construction
   invariant, not re-litigated).
5. **The seam answers with a determinacy** (complete vs incomplete, with the native
   read three-valued and acquisition behind the seam) vs. answering with rows alone
   and leaving each consumer to fetch its own corpus under its own ceiling — the
   shape that lets a truncated scan or an unreadable native panel reach a close gate
   as a confident, silently short child set.
6. **The `UNSUPPORTED` verdict is attributed by asking the API** (a conclusive
   status — a 410 — or a 404 the parent-issue probe pins on the sub-resource) vs.
   inferred from the failed call's status or error text — which cannot separate an
   absent endpoint from a repository the caller may not see, nor from a request
   GitHub merely refused, and so grants determinacy on no evidence.

## Decision

**In plain terms:** containment consumers stop parsing body parent-refs themselves
and start asking *one seam* "what are this parent's children?" The seam answers
with the union of the two substrates, native-wins on conflict, degrading to
textual-only where native is unsupported — and it says whether that answer is the
whole story, because a child set that might be short is not an answer a close gate
can act on. Asked from the child's end — "what is this issue's parent?" — the same
seam holds the issue's native parent to the parent its first line names: the native
one is the parent, and the seam says whether the two agree. And every containment
*write* — the native link, the textual children
view — is constructed in *one place* per substrate, never string-built inline. What
a consumer may then *do* with an incomplete answer depends on what it emits: a render
may show it labelled, a write may not publish it at all. The same split governs a
parent the two records disagree on: a consumer that only reads follows the native
parent and says so, a consumer that writes on the parent waits until they agree.

### 1. One containment read seam — resolution lives in exactly one auditable place

"What are this parent's children, and via which substrate?" is answered by a
**single read seam** (`resolve_children`), not re-derived per consumer. `show-tree`,
the DEC-034 closure-fold child-walk, `close-issue`'s open-children walk and the
waits seam (refinement per [ADR-109](ADR-109-issue-waits-read-write.md)) all
resolve through it; none re-parses body parent-refs directly. The seam takes a
parent number, and either acquires the corpus itself or accepts one the caller
supplies *with* its completeness claim (point 5); it returns the resolved child set
— each child with the repository it lives in (point 2) — the substrate each child
came from, and how determinate that answer is.

This is ADR-026's one-reader discipline applied to the containment axis: the
indirection (corpus acquisition + native panel read + textual body-ref scan +
native-wins dedup + the completeness verdict) sits in one place where it can be
audited, tested, and reasoned about as a unit, and no second consumer re-derives
what one seam already resolves. A consumer re-parsing
body parent-refs itself would (a) duplicate the native-panel read and the dedup
logic, and (b) give native-wins N places to drift instead of one to audit —
exactly the scatter the single seam exists to prevent. The first line is read in
one place too — `_lib/body_parent_ref`, which the seam calls for the textual side
of a child set — so a consumer routing through the seam never re-parses a body
itself.

**The edge is resolved from either end by the seam.** "What is this issue's
parent?" is answered by `resolve_parent`, the upward counterpart of
`resolve_children`: it reads the issue's own record once — the native parent it
carries and the body whose first line names one — or takes a record the caller
already holds, and returns the parent together with how the two records stand:
agreeing, native alone, first line alone, disagreeing, none, or unread. The native
parent is the parent wherever one was read (DEC-005); where none was, the parent
is the one the first line names. *Unread* is the record that could not be read:
the native parent is then not known, the first line is taken from the body the
caller holds, and the result names the parent that line names and says the two
were not compared. The forward cascade, the closure cascade's eligibility
report, the fold's per-candidate step, the tree renderer and the waits seam
(refinement per [ADR-109](ADR-109-issue-waits-read-write.md)) resolve a parent
only through it — the renderer through the comparison alone, with each issue's native
parent taken from the native child sets it has already resolved, so it reads
nothing upward. None compares a first line with a native parent itself.

**One reader of the first line.** Which issue a first line names, and whether it
names it in a form the issue's type allows, is read in one place
(`_lib/body_parent_ref`), and the seam reads through it in both directions — so
the issue a line names is the same for `resolve_parent`, for the textual side of
`resolve_children`, and for every consumer. A line reading `<Label>: #<N>` names
issue N whatever its label, the spacing after the colon, or what follows the
number; a milestone ref, in either of its forms, names none. Three things that match such a
line are not readings of an issue's parent and sit outside the rule: the check of
a body's shape before it is written (filing and editing), the Milestone
axis's count of milestone refs toward a Milestone's children, and the
capability's one section reader, which reads a typed line such as
`Blocked by: #<N>` inside a section of a body and never a first line
(refinement per [ADR-109](ADR-109-issue-waits-read-write.md)). Likewise the
scripts that write the native link read where the child sits natively before
they write — the idempotency of point 3, not a resolution of the parent. A guard
(`tests/test_pm_parent_reading_guard.py`) holds both halves: outside those named
exemptions, no script but the reader carries a pattern that matches a parent-ref
line, and none but the seam compares a native parent. The guard sees what it keys
on — a parent-ref regex, and the two ways a native parent is compared (the seam's
own predicate, or the record's raw parent field) — so a reading assembled by
other means is outside it, and is caught by review against this point rather
than by the test.

### 2. Native-wins as a seam invariant — and mixed-mode reconciliation

The seam unions the two substrates with **native-wins dedup**, governed by a
single rule: *a child present under both substrates resolves to NATIVE; a child
present only textually resolves to TEXTUAL; a native child the textual scan missed
is still NATIVE.* Native-wins is DEC-005's original tie-break — but DEC-039 lifts
it from a single-substrate disagreement rule to a **mixed-mode reconciliation
invariant**:

- **A repo may hold children under either substrate.** DEC-039's selector is a
  *forward* switch — an operator who moves from textual to native (or runs on an
  instance that gains sub-issue support) leaves a corpus with some children linked
  natively and some carrying only the textual ref. The seam must resolve such a
  repo correctly, not assume one substrate.
- **The seam unions them with native-wins dedup.** The resolved child set is the
  *union* of the native panel and the textual body-ref scan, deduped by issue
  number among this repository's issues, with NATIVE winning any child present
  both ways. A native child absent from the corpus scan is still NATIVE (the
  native panel is authoritative even for a child the textual scan missed); a
  textual-only child is TEXTUAL.
- **A child is identified by its repository and its number, never by its number
  alone.** A native sub-issue may live in another repository, and the native read
  places each sub-issue it lists: one whose repository is its parent's is this
  repository's; one in another repository is a child with that repository, named
  `owner/repo#<n>`. It resolves as NATIVE — no first line here can name it — and
  it is a different issue from this repository's issue of the same number: the
  two are never deduplicated against each other and neither is read for the
  other, so a parent may hold both. Placement holds the repository a listed
  entry names to this repository's own name. An entry naming this repository
  is this repository's, whatever else it lacks; one naming another is a child
  there; one naming no repository gives no evidence of another one and is this
  repository's. This repository's name comes from the answer itself — an
  entry's `parent_issue_url` names the parent asked about, which is this
  repository's issue — and, only where entries name repositories and none
  carries it, from one read of the parent's own record. No entry is placed on
  a guess: where that read fails, or an entry names a repository the hosting
  service could not have spelled, the native read is `UNREADABLE` (point 5),
  because taking an entry for a local issue on no evidence is the misreading
  this rule exists to prevent. The same strictness holds where a child's id is
  read back (`read_subject`): one whose repository name the hosting service
  could not have spelled, or whose number is not ASCII digits, names no issue,
  and no request is addressed to such a repository name. The edge
  reads the same from the child's end: an issue's native parent in another
  repository is carried with its repository and is never this repository's issue
  of that number. What a consumer may do across that boundary — a child
  elsewhere holds a close gate, and nothing is written there — is point 5's.
- **A first line naming one parent under a native link to another holds both.**
  Native-wins decides which parent the issue *has*; it does not remove the issue
  from the child set of the parent its first line names, where it resolves as
  TEXTUAL, so a close gate on either parent waits for it. The disagreement ends
  when the first line is rewritten to name the native parent (DEC-005), not by
  the seam dropping one of the two. A first line in a form the issue's type does
  not allow is read the same way: it names its parent for every child set and
  gate, and is reported as non-conforming rather than passed over. No child set
  holds an issue under itself: a first line naming the issue itself counts it
  nowhere.
- **Native support is a property of the read, not of the repo.** When the native
  `GET …/sub_issues` establishes the substrate **unsupported** — a conclusive status
  (410 gone: an older GHES, the feature off), or a 404 the seam
  has *attributed to the endpoint* rather than to the repository — the seam degrades
  to **textual-only**: the read mirror of the write side's UNSUPPORTED no-op, and a
  *determinate* answer, because there is no native substrate for a child to hide in
  and textual is the whole story. A merely **unreadable** panel (auth, a token
  missing issue scope, a repository the caller may not see, network, a transient 5xx,
  a request GitHub refused with a 422, a missing `gh`) is a different fact and does
  not license that degradation: a native
  child set may exist and was not seen, so the resolution is incomplete (point 5). An
  *empty* native read is distinct again — a successful read of a parent with no
  native children, which does **not** trigger textual fallback.
- **Attribution, not inference — the seam asks the API which fact obtains.** The two
  facts above are not separable from the failed response: GitHub answers **404** both
  for an endpoint that does not exist here and for a repository the caller may not
  know exists, with the same status and the same message. So the seam does not read a
  verdict off the status or the error text. It settles the ambiguous case by making a
  second, narrower request — the parent issue itself, the call child-id resolution
  already makes. **Probe succeeds** ⇒ repository, credentials and parent are all
  visible, so the 404 belongs to the sub-resource ⇒ `UNSUPPORTED`. **Probe fails, or
  cannot run at all** ⇒ a repository, credential or visibility fault ⇒ `UNREADABLE`,
  the fail-closed default. Only a conclusive status short-circuits the probe: an
  invisible repository never produces a 410. One extra call, on the failure
  path only, once per parent resolved — paid only when something is already wrong.
- **A refusal is not an absence.** A **422** is GitHub refusing a request it could
  not process — on the add, a child that already has a parent, a link already in
  place, or a malformed id, all on an instance where sub-issues work (#808) — and
  it says nothing about whether the substrate exists. It is therefore never
  `UNSUPPORTED`, on its status or on any wording, and it is not probed, because a
  visible parent changes nothing about a refusal. On a read it is `UNREADABLE`; on
  a write it is what the refusal itself establishes (point 3) — a link already in
  place, a conflict, or a failure carrying GitHub's message.

State the invariant precisely: **native-wins is enforced once, at the seam, over
the union of both substrates — so a mixed-substrate repo resolves deterministically
regardless of which consumer asks.** This is what makes the forward switch safe: no
consumer sees a different child set depending on whether it happened to read the
native panel or the textual refs.

### 3. One write construction point per containment substrate — sole-constructor

Each containment substrate has **exactly one construction point**, and every write
of that substrate routes through it — ADR-031's sole-constructor discipline applied
to a third (containment) substrate:

- **The native sub-issue link** is constructed in one place (`add_sub_issue_args`
  builds the `gh api …/sub_issues` POST argv; `link_sub_issue` composes the
  id-resolve / idempotency-read / add). A mutating script obtains the containment
  write **only by asking this module**; it never string-builds the `gh api
  …/sub_issues` argv inline. A link and a re-parent are the same write: the
  re-parent (`move_sub_issue`) is the add posted with `replace_parent`, built by
  the same `add_sub_issue_args`. Every script that writes a parent link (Context,
  site 6) goes through this point, and any further parent-link mutation (promote,
  a batch re-parent) reuses it.
- **The render-on-demand textual children view** (`refresh_children_comment`) is
  likewise a single construction point: one writer renders the parent-side children
  comment and the read path refreshes it. There is no second place a
  children-comment is written. Because that write replaces the parent's view
  wholesale, every trigger of it refuses on an incomplete resolution rather than
  publishing a labelled one — the write half of point 5's posture rule.

This is ADR-031's instinct at a new substrate boundary: a single auditable
construction point makes "no script string-builds a containment write inline" a
*structural* property (there is no other way to build the write) rather than a
*remembered* one (do not mis-spell the `gh api …/sub_issues` call at each site).
The containment write is a different operation from ADR-031's two (`gh api
…/sub_issues`, not `gh project item-edit` / `gh issue …--milestone`), so it gets
its **own** construction point and its **own** grep/AST guard
(`tests/test_pm_containment_write_seam.py`) — **not a widening of ADR-031's covered
set.** ADR-031's invariant stays field/milestone-scoped; ADR-026's stays
label-scoped; both untouched.

The construction point is **failure-posture-neutral** in the same spirit as
ADR-031 point 6: the construction point records the outcome (`LINKED` / `MOVED` /
`ALREADY` / `CONFLICT` / `UNSUPPORTED` / `FAILED`) in a neutral `LinkResult`; the
caller decides what the outcome means. Two postures read it. The caller that
creates the child treats every outcome as non-fatal — the textual ref it has just
written is the spine — and reports a one-line note keyed on the outcome. The caller
that re-parents reads the same outcomes as a gate on its own second write, so a
`CONFLICT` or a `FAILED` stops it before the first line changes and the two records
never come to name different parents. An UNSUPPORTED
instance degrades the native write to a no-op (the textual ref carries the
relationship); a native write never fails the create.

**The outcome names only what the seam established.** Each outcome is reported on
evidence of exactly the fact it names, and a write GitHub refuses with a 422 is
reported as whichever of them the refusal establishes. `ALREADY` says the link is
in place: the child's own record naming this parent, the parent's native list
holding the child, or GitHub refusing the add as a duplicate. `CONFLICT` says the
child is spoken for: the child's own record naming another parent on a plain link,
or GitHub's refusal stating the one-parent rule. On a move the child's existing
parent is the precondition rather than a finding, so a refused move is a `CONFLICT`
only when the refusal states that rule — never a conflict with a remedy the refusal
did not ask for. `UNSUPPORTED` is the classification point's verdict and no other's
(defined once for both directions, below), and a 422 never reaches it. A refusal
that establishes none of these is `FAILED`, and GitHub's message reaches the
operator as GitHub wrote it — the same bound point 5 puts on a consumer's account
of an incomplete read, applied to a write.

**"Unsupported" is defined once, for both directions.** The write path does not
carry its own notion of feature-absence: when the add fails, it asks the *read*
side's classification point (point 2's attribution) what the failure was, and only
its `UNSUPPORTED` answer degrades the write to a no-op. This matters because the
two paths have opposite postures on the same fact — the read degrades to
textual-only, the write degrades to silence — so a second definition would let
them disagree about the same instance, and the cheap wrong one loses the operator
signal outright: a broken credential announced as "native sub-issues unsupported
on this instance" is a no-op the operator has no reason to investigate, where
`FAILED` names the fault. One definition, two postures. What a 410 establishes on
the write path — the instance lacking the feature, as the classification takes it,
or the parent issue itself being gone — is an open question, tracked separately
together with the seam-owned presence guard (#1247).

**A refusal's words may say which refusal it is; they never grant the verdict.**
GitHub's message is read to tell one refusal from another — a 422 refusing a
duplicate is the link already in place, a 422 stating the one-parent rule is the
`CONFLICT` it names, a 422 rejecting the id is a defect in the request — and it
reaches the operator as GitHub wrote it. It is never read to
conclude that the substrate is absent. A 422 is therefore never `UNSUPPORTED`, on
its status or on any wording: the add answers 422 for a child that already has a
parent and for a malformed id on an instance where sub-issues work, so reading the
status as feature-absence reports a working instance as lacking the feature (#808),
and a pattern matched against a message that seems to say the feature is off would
grant the seam's one fail-open verdict on a guess at GitHub's phrasing.

**Where the seam cannot establish absence, the adopter declares it.** An adopter
whose GitHub offers no sub-issues, and whose seam cannot establish that by
attribution, has the `containment: textual` write selector
([DEC-039](../../../.pkit/capabilities/project-management/decisions/DEC-039-containment-substrate-selection.md)
D2): every caller of the native link reads it first, and in textual mode attempts
no native write at all. That selector governs writes
only (point 5), so it is the way out of a refused write and not of an unreadable
read — a read the seam cannot attribute stays incomplete under either mode.

### 4. The textual parent-side view is render-on-demand full-overwrite, never append

Where there is no native panel, the parent-side children view is a **generated
do-not-edit comment the read path refreshes by full overwrite** — a single source —
**not** a body block appended on every child-create. This is DEC-039 D4's storage
decision, recorded here as the write-construction invariant it implies: the textual
view's one construction point (point 3) writes by **overwrite**, never by append.

The reason is the read-seam's own existence (point 1): the seam already *derives*
the parent's children from the child-side refs + native panel on demand, so a
stored parent-side block would be a **second source of truth** that can drift from
what the seam derives, bought at the cost of parent-body write-amplification on
every child-create (a read-modify-write of the *parent* body, with its concurrency
race and partial-failure drift). Render-on-demand overwrite delivers the same
in-UI visibility with none of those failure modes — the visibility goal and the
storage decision are separable, and only visibility is wanted (DEC-039 Rationale).
The child-side textual ref remains the **universal spine** written in both modes;
the parent-side comment is a derived, regenerable view, never the source.

### 5. The seam reports determinacy — an incomplete answer is never a child set

**In plain terms:** "I found three children" and "I found three children and I know
there are no others" are different answers, and a close gate needs the second. The
seam has to say which one it is handing back.

Points 1 and 2 settle *how* the two substrates reconcile; completeness is a separate
property, and rows alone cannot carry it. A scan that stopped at a pagination
ceiling returns a child set indistinguishable from an exhaustive one — a **silently
short** answer feeding a gate whose whole job is to refuse on doubt, and the one
failure mode such a gate cannot detect for itself. The native side carries the same
hazard in a different form: *unsupported* (the instance has no native substrate, so
textual genuinely is the whole answer) and *unreadable* (auth, a token without issue
scope, network, a transient 5xx, a missing `gh` — a native child set may exist and
was not seen) are different facts about the world. Degrading an unsupported read to
textual-only is sound; degrading an unreadable one discards children and presents the
remainder as though it were everything.

**And the failed response does not say which fact obtains.** Both native calls are
REST, so a non-2xx carries a status — but the statuses do not partition cleanly:
GitHub returns **404** for an absent endpoint *and* for a repository the caller may
not see, identically. The read that matters most is the one a scope-poor credential
produces, because it is silent: a fine-grained token without issue read on a private
repository answers 404 rather than 401, so taking the status at face value hands a
close gate a *determinate* textual-only answer precisely when the native panel is
invisible — and public-repo work keeps succeeding, so nothing surfaces the fault
(#869). No predicate over the status or the error text can separate the two causes,
because there is nothing in the response to separate them by. Determinacy here is
therefore something the seam must **establish**, not something it may infer: a
conclusive status (410, which an invisible repository never produces) settles it
directly, and an ambiguous 404 is settled by the parent-issue probe of point 2 —
`UNSUPPORTED` only when that probe proves the repository, the credentials and the
parent are all visible. A failure the seam cannot attribute is `UNREADABLE`, and a
422 is one of them: GitHub answers it for a request it refused, on an instance where
sub-issues work (#808), so neither its status nor its wording is evidence about the
substrate. This is the load-bearing direction of the bias, and the reason the
ambiguous case is settled by an API call rather than a string match:
the cheaper text predicate is exactly the one that resolves an unknown into a
confident answer, and simplifying to it reopens the gate fail-open without changing
a single visible behaviour on a well-credentialed repo.

The contract therefore carries a determinacy channel:

- **Each half reports its own outcome, not just its rows.** The native read is
  three-valued — a successful read (possibly empty), a determinate *unsupported*,
  or an indeterminate *unreadable*. The textual scan is two-valued — *complete* (the
  corpus was enumerated to exhaustion) or *truncated* (a ceiling was struck, or the
  caller supplied a corpus it does not claim is exhaustive).
- **The resolution is complete only when neither half is indeterminate.** A
  successful-or-unsupported native read plus a complete textual scan is complete.
  An unreadable native panel, or a truncated textual scan, makes the resolution
  **incomplete** whatever the other half returned. A non-empty native panel does not
  rescue a truncated textual scan: the rows never fetched are exactly where a
  textual-only child would be.
- ***Unsupported* is the only failed native read that still counts as complete —
  so it must be earned, not assumed.** It is the one verdict that converts a call
  that did not answer into a whole answer, which makes it the single fail-open
  surface among the seam's own verdicts (a sub-issue the hosting service does
  not list is the other way a whole answer can be short, and is the limit named
  below). It is reached two ways and no other: a conclusive status (a
  410), or a 404 the parent-issue probe attributes to the sub-resource. No other
  status reaches it, and no wording grants it. `gh`'s code-less "Not Found" is read
  as the 404 it stands for, which sends the failure to the probe and settles nothing
  by itself; a message that seems to say the feature is off is
  quoted to the operator, never matched into a verdict. Every failure the seam
  cannot attribute — including one it could not probe, and any 422 — falls to
  *unreadable*. The default direction of the ambiguity is indeterminate.
- **An incomplete resolution is an indeterminate answer for any gate consumer.** It
  is never reported as a confident child set and never as "no children" — the
  fail-closed posture the process substrate requires (COR-033), which the cascade
  slot states explicitly for membership: indeterminate membership overrides the
  `on_empty` policy (COR-037). A gate's refusal is bounded as any consumer's
  account is (below): a container held by an open child and a container held by
  a read that failed are different facts, and the refusal says each one it
  established — both, where both hold — and claims no cause where it
  established neither. A remedy goes only with the fact it asserts: the advice
  to run again goes with a failed read and never with an open child, and a
  child in another repository that could not be read is given its two ways out
  instead — made readable, or its link removed — since a run under the same
  access fails on it the same way.
- **No second reading removes a member the seam returned.** The cascade's
  per-candidate membership test confirms a candidate in this repository can be
  read — one it cannot read holds the fold indeterminate — and does not re-derive
  whether it has a parent. A natively linked child's first line may name no issue
  at all (a sub-issue linked in the tracker's UI, or one whose first line is its
  milestone ref), so a test that looked for a parent there would answer a
  determinate "not a member", the fold would drop the child, and the container
  would close over it while it is open — the silently short child set this point
  exists to prevent, produced after the seam vouched for a whole one.
- **A child in another repository holds a gate like any other child — read where
  it lives, never written.** It is in the container's child set on the native
  panel's word (point 2), so a gate that left it out would close the container
  over work the tracker's own panel shows under it. A gate consumer reads its
  state from its record in its own repository, and reads one thing: the
  tracker's own open or closed. Closed is done — the one reading every binding
  of the state axis shares (ADR-026 point 5), whatever the reason for the close
  (DEC-034). Open holds: the child is in none of this lifecycle's states, because
  the labels, the milestone and the substrate map that place an issue in one are
  this repository's encoding and say nothing of an issue elsewhere. A child the
  sub-issue list names whose record cannot be read there — no access, not found,
  a failed read — leaves the gate indeterminate, the answer an unreadable member
  of this repository gets; the membership test takes a child elsewhere on the
  seam's word, and the read of its state is what establishes whether it can be
  read. Nothing is written in that repository: the child is not closed, moved,
  labelled or commented on from here, and a children view written here names it
  in a form the tracker does not link, so no reference to it lands on its
  timeline — its repository's issues are under its own governance (COR-039) —
  and what releases the container is the child closing there, or its sub-issue
  link being removed from this repository's side, by a command the refusal
  prints and nothing here runs. This is one rule with the parent in another
  repository, below:
  **across a repository boundary a consumer reads what a decision about an issue
  *here* needs, and decides and writes nothing *there*.** A container here waits
  on a child elsewhere, so that child's state is read; whether a parent elsewhere
  may close is its own repository's question, so that parent is named, never
  checked and never moved.
- **The limit: a gate sees a child elsewhere only as an entry of the container's
  sub-issue list.** What it guarantees: a child that list names holds the
  container, whether or not its record can then be read. What it cannot see: the
  hosting service may leave out of the list a sub-issue in a repository this
  reader may not see, and a child left out is in no child set — the read that
  omitted it answers `READ`, the resolution is complete, and the container can
  close over it. Nothing detects the omission: no entry and no status marks it,
  and the seam makes no second read to look for it. The parent's own record
  carries a count of its sub-issues (`sub_issues_summary.total`); whether that
  count includes a sub-issue the reader may not see is not established, and the
  seam does not hold it to the entries listed. So the completeness this point
  vouches for is of what the hosting service listed to this reader, and a
  container with children elsewhere is closed soundly only by a reader who can
  see every repository they live in.
- **For a non-gate consumer the posture turns on what it emits: a read may label,
  a write must refuse.** One verdict, two admissible answers, and the discriminator
  is not the consumer's rank but whether its output outlives the command. A consumer
  that only *renders* — a tree view, a diagnostic listing — **may** use an
  incomplete resolution provided it **marks the output partial in every format it
  emits**, and
  provided a complete answer carries no such mark, so the mark carries information
  rather than becoming a permanent disclaimer nobody reads. A consumer that *writes*
  the child set somewhere durable **refuses**: it declines the write and leaves
  whatever stood there. The asymmetry is in the blast radius of being wrong. A short
  render is discarded with the terminal by the one operator who chose the limit and
  can see the caveat; a short *written* view is read later by someone who did not run
  the command, and where it is the only parent-side view of children — the no-native
  case the textual substrate exists for — it carries no hedge of its own, so it reads
  as the parent's children, full stop. Stale beats confidently wrong. The refusal
  covers a corpus that could not be read at all for the same reason: rendering that
  as an empty children list is indistinguishable from a parent that genuinely has
  none, which is the silently-short failure in its purest form.
  **Whichever of the two answers a consumer gives, the account it prints is bounded
  by what the seam established.** A partial mark, or a refusal's stated reason, may
  say *less* than the seam knows — "the view may be short; the reason was not
  established" is an honest signal — but it must never assert a cause the seam did
  not establish. A prescribed remedy is that assertion in working clothes: *re-run
  with a higher limit* says the corpus was bounded, so printing it when the corpus
  was read in full and a native panel was merely unreadable sends the operator to
  raise the limit, meet the same signal again, and learn nothing, while the access
  fault that actually hid the children goes unnamed. Distinguishing causes at all
  sits *below* this contract — a consumer with one possible cause has nothing to
  distinguish, and nothing here obliges one to name a cause. The contract binds only
  the other direction: whatever a signal does name must be what the seam
  established. The prohibition binds the refusing consumer hardest: a
  blocked write's message is the operator's only route to unblocking it. This is
  the *unsupported* verdict's shape one layer out — the cheap wrong answer converts
  an indeterminacy into a confident diagnosis, and is wrong in exactly the case the
  signal exists for while reading correctly on every well-credentialed repo, which
  is why it is pinned here rather than left to each site's wording.
- **A parent the two records do not agree on gets the same split: a read follows
  and labels, a write waits.** How an issue's native parent and its first line
  stand is a second thing the seam reports beside its answer, and the posture
  again turns on what the consumer does with it. A consumer that *writes* on the
  resolved parent — the forward cascade, which moves each ancestor's state — acts
  only where the two records name the same issue, or where a first line in a form
  the issue's type allows is the only record (every parented issue, on an instance
  without sub-issues). Anywhere else — a native parent no first line names, two
  that disagree, a native parent in another repository, a lone first line in a
  form the type does not allow, a record that could not be read — it writes
  nothing on the parent in doubt or above it, and says what settles it: where a
  native parent is in play, that it wins and the first line is rewritten to name
  it; where a lone first line is not in an allowed form, the forms the type
  allows. A first line in a form the type does not allow, under a native parent
  naming the same issue, is followed, with a note. A consumer that only *reads* —
  the closure cascade's eligibility report, the fold, the tree renderer, and the
  waits seam, which reads an issue's ancestors for the waits they record and to
  refuse a wait on one of them — follows the native parent, counts the parent the
  first line names as well, and labels the disagreement. Where a record could not
  be read, or a parent lies in another repository, the waits seam's answer on the
  ancestors is not whole, since a parent whose waits it did not read may carry
  the wait that holds the issue. Where a record could not be read, its writer
  refuses the wait; a parent in another repository ends its writer's ancestor
  check there, as it ends every upward walk of this seam (refinement per
  [ADR-109](ADR-109-issue-waits-read-write.md)). The report checks every parent in this repository the fold
  counts the issue under, so the report and the gate cannot name different
  parents; a native parent in another repository it names and does not check —
  whether that parent may close is its own repository's question, the rule above
  read from the child's end; and where the record could not be read it checks
  the parent the first line names and says the native one was not compared. The asymmetry is the one above: a
  gate that counts a child under both parents can only hold longer, and a
  report's wrong line is read beside its caveat, while state written on the wrong
  chain of ancestors stays there. Each consumer states the fact and the remedy in
  the seam's words and adds only its own consequence, so one disagreement is not
  described three ways.
- **The seam owns acquisition, not only resolution.** Completeness is a property of
  *how the corpus was fetched*, so the fetch belongs behind the seam: the seam
  supplies the corpus read (paginate to exhaustion, under a *default* ceiling set far
  above any plausible corpus, and report *truncated* whenever the limit actually
  **requested** is struck — a gate takes that default because it wants every row or
  an honest refusal, a renderer may ask for less and is then judged against its own
  ask), and a caller holding a corpus already passes it in *together with* its
  completeness claim. One fetcher, one place the ceiling semantics live. Leaving
  acquisition to each consumer puts a separately chosen ceiling at every call site
  behind a seam that cannot tell one from another, and both failure modes then show
  up at once:
  a tracker that crossed 507 issues struck the closure fold's own 500-row ceiling
  and refused every container close, while `close-issue`'s hint fetched the same
  500 rows with no truncation check and would have served a short child set as a
  whole one (#846). That is why this half of the contract is not optional.

**The write-mode selector never selects the read strategy.** The seam consults
*both* substrates on every resolution, regardless of the `containment: native |
textual` axis
[DEC-039](../../../.pkit/capabilities/project-management/decisions/DEC-039-containment-substrate-selection.md)
D2 introduces. That axis declares how this capability **writes**; it makes no claim
about what a pre-existing corpus **contains** — a brownfield import, a hand-filed
issue, an issue predating native linking, or a native write that degraded (DEC-005:
a native-link failure never fails the create) all leave children the declared mode
does not describe. Reading native-only because the mode says `native` would miss
every such child and answer "no children" to a close gate. This is point 2's
mixed-mode reconciliation restated as a prohibition: the seam does not assume one
substrate, and the selector is not an input to it.

**What this forecloses.** Resolving the textual half through the tracker's *search*
index (matching the parent-ref text) is rejected as a gate mechanism. Search
indexing is asynchronous — stale in exactly the window after child activity when a
close gate runs; the query cannot express the first-line-position constraint the
textual ref actually carries, so its matches need post-filtering and its misses are
invisible; and the index offers no completeness guarantee at all. It would convert a
loud indeterminate into a quiet false negative, the precise failure this section
exists to prevent. Full enumeration with an honest truncation signal is the only
textual mechanism that can answer a gate.

### Boundaries — what this contract is NOT

- **Not the selector schema.** How `substrate-map.yaml` spells the
  `containment: native | textual` axis (DEC-039 D2) belongs to the Track-2 Feature
  (DEC-039 Implications), not here. This ADR pins the resolution + construction
  contract, not the schema field.
- **Not the render-on-demand UX.** How the generated children comment is formatted,
  when the read path refreshes it, and the `do-not-edit` marker convention are
  Track-2 Feature work (EPIC #343). This ADR pins only that the write is a
  single-source full-overwrite, never an append.
- **Not auto-detection of sub-issue support.** DEC-039 deferred auto-detection (and
  its per-machine sidecar cache, [ADR-032](ADR-032-per-machine-activation-routing-axis.md)
  routing) explicitly; the selector is a manual operator declaration. The seam
  degrades on the *read* (unsupported native call → textual-only) regardless; the
  manual selector is the operator's deliberate choice, orthogonal to the read-time
  degradation. The parent-issue probe (point 2) is **not** auto-detection either: it
  runs only after a call has already failed, it attributes *that* failure, it is
  never cached, and its answer feeds the resolution in hand — never the selector.
- **Not a reconciliation back-fill.** Switching existing issues from textual to
  native (a [project-management:DEC-037](../../../.pkit/capabilities/project-management/decisions/DEC-037-adoption-ceremony.md)
  `migrate`-family op) is deferred by DEC-039, not pinned here. This ADR pins that
  the seam *reads* a mixed-substrate repo correctly (point 2); back-filling one
  substrate from the other is a separate operation.
- **Not the containment graph.** Which type may sit under which (DEC-005's
  `can_contain` / `parent_issue_types`) is a rule on filing and re-parenting. The
  seam resolves the parent an issue *has*, whatever the two issues' types, and
  never drops a child from a set for sitting under a parent the graph does not
  allow. A first line's *form* — whether it is one the child's type offers — is
  reported, and decides only whether a writing consumer may act on a lone first
  line (point 5).
- **Not a DEC-005 supersession.** DEC-005's native ideal and the upstream MET-004
  ideal stand; DEC-039 *refined* DEC-005 to native-*where-available* and this ADR
  pins how that refined rule resolves. Native-wins is DEC-005's rule, lifted to a
  mixed-mode invariant, not replaced.

## Rationale

**Why one read seam, not per-consumer re-derivation.** Resolving a parent's
children is a cross-cutting concern — three consumers need it
(`show-tree`, the DEC-034 closure-fold, `close-issue`), and the *same* resolution
logic (native panel read + textual body-ref scan + native-wins dedup) must behave
identically across all of them. A concern that must be uniform across many
consumers belongs at one boundary, not copied into each. Three consumers all
parsing body parent-refs themselves would give native-wins three places to drift
and triplicate the native-panel read — the exact scatter ADR-026's one-reader
discipline exists to prevent, here on the containment axis. One seam is the COR-007
"extract the shared shape" move applied to containment resolution; the third
consumer arriving (the closure-fold, after `show-tree` and `close-issue`) is what
earns the extraction under COR-007's recurrence test rather than speculative
generality.

**Why an issue's parent is resolved behind the same seam.** The edge a parent's
child set is built from and the edge an upward walk follows are one edge, recorded
twice — a native link and a first line. A consumer that reads only one of the two,
or reads the first line by a rule of its own, answers a different question from the
seam's: a cascade that follows only a first line in a form the type allows, beside
a gate that counts any line naming the parent, leaves a child the gate waits for
whose own close never reports on that parent; a walk that follows the first line
where the native link names another parent writes state on a chain the tracker's
own panel does not show. Resolving the parent in the seam, through the reader the
child set's textual side uses, makes "the parents whose child sets hold this issue"
and "the parents this issue's close reports on" the same list by construction. It
adds no read a consumer was not already making: the record that carries the native
parent is the read each consumer makes of the issue, and the tree renderer has
every native parent in the child sets it resolved.

**Why a writer waits where a reader follows.** DEC-005 settles which parent an
issue has when its two records disagree — the native one — and how the
disagreement ends: the first line is rewritten to match. Until it is, a reader
loses nothing by following the native parent and counting the other, because its
output says which is which and a gate holding for a child under both parents can
only hold longer, never close early. A writer is placed differently. State written
on an ancestor outlives the command, and where the native link is the record that
was wrong — a link made by mistake, settled by moving it under the first line's
parent — a walk that had followed it leaves a chain of ancestors advanced by work
that was never under them. So the writer acts on agreement, or on a lone first line
in an allowed form, and otherwise leaves the chain as it stands and names the
command that settles it. It is point 5's read-labels / write-refuses asymmetry on a
second indeterminacy: stale beats confidently wrong.

**Why a child in another repository holds the gate, and is read by open/closed
alone.** The native panel is the canonical record of a container's children
(DEC-005), and the tracker lets it list an issue that lives elsewhere. Read by its
number alone, that child is this repository's issue of the same number — an
unrelated issue whose state then decides the gate; left out, it is open work the
panel shows under a container that closes anyway. Either is the silently short
child set of point 5, reached through identity instead of through a failed read, so
the child counts, under its own repository. What the gate needs of it is one fact
— whether it has reached the terminal — and that is the one reading every binding
of the state axis shares: closed is done (ADR-026 point 5). Anything finer is read
from labels and a milestone through this repository's substrate map, which declares
how *this* tracker encodes state; held to an issue elsewhere it is evidence about
nothing, and a label there that happens to spell this lifecycle's terminal would
release a gate here on a coincidence. Open/closed is the part of the reading that
means the same in every repository, and every finer reading agrees with it on a
closed issue, so the rule can only hold a gate longer, never open one early.
Nothing is written there because that repository's issues are under its own
governance (COR-039): a container here may wait on a child elsewhere, but closing,
moving or labelling that child is its own repository's act.

**Why native-wins as a seam invariant, and why mixed-mode reconciliation matters.**
DEC-039's selector is a forward switch, so a real repo can hold children under both
substrates at once — the migration is not atomic, and an instance can gain
sub-issue support mid-life. If native-wins were a per-consumer tie-break,
`show-tree` and the closure-fold could disagree about a parent's child set during
the mixed window, and the cascade fold could read a different membership than the
tree renders. Enforcing native-wins **once at the seam over the union** makes the
mixed-substrate repo resolve deterministically for every consumer — the property
that makes the forward switch safe. The union (not native-only, not textual-only)
is required because either substrate alone misses children the other holds during
the switch.

**Why one write construction point per substrate.** "Construct the containment
write in exactly one place" is the same architectural property ADR-031 made
load-bearing for field/milestone writes and ADR-026 for labels: a single auditable
point makes the invariant *structural* (there is no other way to build the write)
rather than *remembered* (do not string-build the wrong `gh api …/sub_issues` argv
at each parent-link site). With a parent link written at creation, after the fact
and on a re-parent (Context, site 6), and promote or a batch re-parent able to join
them, the un-converged world would have a
parent-link write buildable at every mutation site — N places for the guard to fail
to cover, N for a future author to mis-spell the API call. One constructor and one
guard collapse that. Giving containment its *own* construction point and guard
(rather than widening ADR-031's) keeps each substrate's invariant precise: a
containment write is `gh api …/sub_issues`, not the field/milestone verbs ADR-031
covers, and folding it into ADR-031's seam would overload that seam with an
operation its drivers never invoke and force its guard to allow a third API shape.

**Why render-on-demand over a stored block.** The only thing a stored parent-side
children block adds beyond the child-side ref + the read seam is *in-UI visibility
on a no-native instance*. A stored, auto-maintained block buys that at the cost of
parent-body write-amplification on every child-create (a read-modify-write of the
parent with its concurrency race) and a second source of truth that can drift from
what the seam already derives. Rendering the view on demand (overwrite a generated
comment) delivers the same visibility with none of those failure modes — the
visibility goal and the storage decision are separable, and only visibility is
wanted. This is DEC-039 D4's Rationale; recorded here because it is a
write-construction invariant (overwrite, never append) the single construction
point must honour.

**Why determinacy belongs to the seam, not to each consumer.** Whether an answer is
complete depends on how the corpus was acquired and on what the native panel did —
both of which the seam either performs or is handed. A consumer downstream of it
sees only rows, so it cannot reconstruct the difference between "these are the
children" and "these are the children I managed to see"; asking each consumer to
track its own completeness re-creates exactly the per-site divergence the one-reader
discipline removes, one level up. The asymmetry of the failure decides the posture:
an over-cautious indeterminate costs a retry or a manual override, while a
confidently short child set closes a container over open work and is invisible at
the moment it matters. A gate can only be as honest as the seam it asks, so the seam
carries the verdict.

**Why the unsupported verdict costs an extra call.** Every other outcome the seam
reports is free — it falls out of a response it already has. This one does not,
because the response is genuinely ambiguous: 404 names an absent endpoint and an
unseeable repository with the same status and the same words, and the second is what
a scope-poor credential produces. A seam that must vouch for its own answer cannot
build the one verdict that *grants* completeness out of evidence that does not
distinguish the two cases; the alternative is not a cheaper check but a confident
guess. So the seam pays for the distinction — one narrow request, on the failure path
only, once per parent — and the cost lands exactly where it is affordable, since the
call only happens when something is already wrong. Placing that classification behind
the seam rather than at the read and write call sites is the same one-reader move as
points 1 and 5: "unsupported" is one fact about the instance, and two definitions of
it would let the two paths disagree about the same repository while each looked
locally correct. The architectural shape to protect is that **the fail-open verdict
is the expensive one**. A future author optimising the probe away is left with a
predicate that is right on every well-credentialed repository and wrong in precisely
the case the gate exists for — a regression with no visible symptom, which is why the
mechanism is pinned here and not left as an implementation detail. The cheap
predicate fails the same way one status over: a 422 read as feature-absence reports
a child that already has a parent as a missing feature on every instance where
sub-issues work (#808), and GitHub documents no 422 that means the feature is absent
for the predicate to be right about.

### Alternatives considered

- **Each consumer re-derives children by parsing body parent-refs itself** (no read
  seam). Rejected — triplicates the native-panel read and the native-wins dedup,
  gives native-wins three places to drift, and lets consumers disagree about a
  parent's child set in a mixed-substrate repo. The one-reader discipline (ADR-026)
  on the containment axis is the fix.
- **Each consumer holds an issue's native parent to its first line itself**, or
  reads the first line by a pattern of its own (no upward seam). Rejected — the
  readings part on exactly the lines that matter (a form the type does not allow,
  a missing space, a milestone ref whose number is taken for an issue's), so the
  gate, its report, the forward walk and the tree come to name different parents
  for one issue. One resolver over one first-line reader makes them the same by
  construction.
- **Let a writing consumer follow the native parent through a disagreement**
  (native wins, so walk it). Rejected for a write — native-wins says which parent
  the issue has, not that the link was meant, and state written up a chain the
  operator then moves the issue out of stays written. The reader follows the
  native parent and labels it; the writer waits for the two records to agree.
- **Leave a native child in another repository out of the gate**, or **read its
  state through this lifecycle's labels.** Both rejected — the first closes a
  container over open work the tracker's own panel lists under it; the second
  reads another repository's labels through a map that declares only this
  tracker's encoding, so a gate here could open on a label that means nothing
  there. The child counts, and is read by the tracker's own open/closed, which
  means the same in every repository.
- **Native-wins as a per-consumer tie-break** rather than a seam invariant.
  Rejected — `show-tree` and the closure-fold could resolve different child sets
  during the forward-switch mixed window; the cascade fold would read a membership
  the tree disagrees with. Enforcing native-wins once at the seam over the union
  makes the repo resolve deterministically for every consumer.
- **Resolve native-only (ignore textual once native is supported)** or
  **textual-only (ignore the native panel).** Both rejected — either substrate alone
  misses children the other holds during a forward switch; the union with
  native-wins dedup is what reconciles the mixed-mode repo.
- **Inline `gh api …/sub_issues` construction at each parent-link site** (no
  sole-constructor). Rejected — re-grows the scatter ADR-031 converges for
  field/milestone writes; gives the invariant N places to drift and the guard N
  shapes to chase. One construction point behind one guard is the structural
  property.
- **Widen ADR-031's substrate-write seam to cover containment** (one seam for all
  non-label writes). Rejected — a containment write is a distinct operation (`gh api
  …/sub_issues`, not `item-edit` / `--milestone`); folding it in overloads that
  seam with an operation its drivers never invoke and forces its guard to allow a
  third API shape. Containment gets its own construction point and guard; ADR-031's
  invariant stays field/milestone-scoped.
- **A stored, auto-appended parent-side `## Children` block as the textual
  fallback.** Rejected (DEC-039 D4) — parent-body write-amplification on every
  child-create plus a second source of truth that drifts from the read seam.
  Render-on-demand full-overwrite of a generated comment delivers the same
  visibility with none of those failure modes.
- **Treat an unreadable native panel as an unsupported one** (any failed native read
  degrades to textual-only). Rejected — the two are different facts: an unsupported
  instance has no native children to miss, while an unreadable panel may be hiding
  a child set that was simply not fetched. Collapsing them turns a transient auth or
  network failure into a confident, short child set at a close gate.
- **Classify the failure from its status or error text** (treat a 404 on
  `…/sub_issues` as unsupported). Rejected — it is the previous alternative wearing
  a status code: GitHub returns 404 both for an absent endpoint and for a repository
  the caller may not see, so the predicate silently collapses *unreadable* into
  *unsupported* for every scope-poor credential, and a fine-grained token missing
  issue read on a private repository lands there rather than on a 401 (#869). No
  richer text matching rescues it; the distinction is not in the response. The seam
  attributes the ambiguous case by probing the parent issue instead, and treats an
  unattributable failure as unreadable.
- **Read a 422 as unsupported** — on its status, or only when its message seems to
  say the feature is off. Rejected on both counts. On its status: GitHub answers 422
  for a request it refused, and the add does so for a child that already has a parent
  and for a malformed id on an instance where sub-issues work, so the status reports
  a working instance as lacking the feature (#808). On its message: GitHub documents
  the add's 422 as a failed validation or a spammed endpoint, and the list's failures
  as 404 and 410 only — no 422 that means the feature is absent — so a pattern for
  one is a guess at wording, and a guess that grants the fail-open verdict is the
  previous alternative
  again, with a phrase where the status code was. A refusal's words are quoted to
  the operator and may tell one refusal from another; an adopter whose GitHub offers
  no sub-issues in a way the seam cannot attribute declares it with the
  `containment: textual` write selector rather than having it inferred from a
  message.
- **Probe unconditionally, on every failed native read** rather than only on the
  ambiguous status. Rejected as needless — an invisible repository never yields a
  410, so that status already names feature-absence on its own, and every other
  failure — a 401, a 5xx, a 422 — names no absence at all, so a visible parent
  changes nothing about it. Probing them buys nothing and puts a second request on
  a path that is already answered.
- **Let the write path keep its own unsupported predicate** (the read probes, the
  write reads the status). Rejected — one fact about the instance with two
  definitions drifts, and the write's posture makes the wrong answer quiet: a
  credential fault reported as "unsupported" degrades to a silent no-op the operator
  has no reason to investigate, where `FAILED` names the fault. Both paths route
  through the one classification point and keep their own postures.
- **Resolve the textual half through the tracker's search index** rather than a full
  corpus enumeration. Rejected — the index is asynchronous and therefore stale in
  exactly the window after child activity when a close gate runs, the query cannot
  express the first-line-position constraint the parent-ref carries, and it offers no
  completeness guarantee at all. It converts a loud indeterminate into a quiet false
  negative.
- **One posture for every non-gate consumer — label the children-view write partial
  rather than refusing it.** Rejected — a render's caveat is read by the operator who
  chose the limit, in the same breath as the output it qualifies, and is discarded
  with the terminal. A comment's caveat is read, if at all, by someone arriving at the
  parent later with no idea a limit was involved, and the view it hedges is the only
  parent-side child list a no-native adopter has. Same verdict, different blast radius:
  leaving the previous render standing is stale, overwriting it with a short list under
  a heading that claims to be the parent's children is confidently wrong.

## Implications

- **One containment read seam** (`resolve_children` in `_lib/containment.py`) that
  `show-tree`, the DEC-034 closure-fold child-walk, `close-issue` and the waits seam
  (refinement per [ADR-109](ADR-109-issue-waits-read-write.md)) resolve through; no
  consumer re-parses body parent-refs directly. The *resolution* half is
  realized by the merged **#345**, the *acquisition + determinacy* half by **#865**,
  the *attributed unsupported verdict* by **#869**, and the last two consumers'
  convergence onto seam acquisition by **#863** (Context).
- **The seam resolves the edge from either end** — `resolve_parent` answers "what
  is this issue's parent" from one read of the issue's record, or from a record the
  caller holds (`compare_parents` where the caller has the native parent from child
  sets already resolved): the native parent is the parent wherever one was read,
  and how the two records stand — agreeing, native alone, first line alone,
  disagreeing, none, unread — comes back beside it. The forward cascade, the
  closure cascade's eligibility report, the fold's per-candidate step,
  `show-tree` and the waits seam resolve a parent only through it, and the first
  line is read in one place (`_lib/body_parent_ref`) for both directions. A
  grep/AST guard (`tests/test_pm_parent_reading_guard.py`) holds both halves: no
  script but the reader matches a parent-ref line — the body-shape checks of
  `validate-issue` and `edit-issue`, the Milestone axis's reader
  (`_lib/milestone`) and the capability's one section reader, which reads a typed
  line inside a section of a body, excepted (refinement per
  [ADR-109](ADR-109-issue-waits-read-write.md)) — and
  none but the seam compares a native parent — `link-parent` and `set-field`,
  which read where a child sits natively before they write the link, excepted. One
  parametrised suite (`tests/test_pm_parent_resolution_parity.py`) drives every
  consumer over the same pairs of records and pins that they name the same parents.
- **Native-wins is a seam invariant over the union of both substrates** — a child
  present both ways is NATIVE, a textual-only child is TEXTUAL, a native child the
  corpus scan missed is still NATIVE; native support is a property of the *read* (an
  *unsupported* substrate degrades to textual-only, an *unreadable* panel does not,
  and an empty native read is not a fallback trigger). This makes a
  **mixed-substrate (forward-switched) repo** resolve deterministically for every
  consumer. The dedup is among this repository's issues: a native child in
  another repository is carried with its repository, named `owner/repo#<n>`, and
  is never this repository's issue of the same number. A child whose first line
  names one parent under a native link to another is in both parents' child sets
  — NATIVE in one, TEXTUAL in the other — and a first line in a form the child's
  type does not allow counts the child all the same.
- **The seam reports determinacy, and an incomplete resolution is indeterminate** —
  the native read distinguishes *unsupported* (determinate; textual is the whole
  answer) from *unreadable* (indeterminate), the textual scan reports *complete* vs
  *truncated*, and either indeterminacy makes the whole resolution incomplete. A gate
  consumer maps an incomplete resolution to indeterminate, never to a child set and
  never to "no children". No second reading downstream removes a child the seam
  returned: the cascade's per-candidate membership test confirms a child in this
  repository can be read and does not ask whether it has a parent. The seam owns
  corpus acquisition so the ceiling semantics live in one place: `CORPUS_CEILING`
  is the default `limit` and the value a gate takes, a renderer may ask for less,
  and *truncated* is measured against whatever was requested.
- **A non-gate consumer's posture on that verdict turns on what it emits** — a
  consumer that only renders may proceed provided it marks the output partial in
  every format (and leaves a complete render unmarked, so the mark means something);
  a consumer that writes the child set somewhere durable refuses and leaves the
  previous state standing. Either way the wording is bounded by what the seam
  established: it may name no cause, but never one the seam did not establish, and
  a prescribed remedy (*raise the limit*) asserts one. `show-tree` labels
  (`[partial]` on stdout and stderr, a `> **Partial view**` note in markdown,
  `"complete": false` with an `incomplete_reason` beside it in JSON, so a machine
  consumer is not sent back to inferring the cause either); the textual
  children-view refresh refuses at both of its triggers, including on a corpus that
  could not be read at all — rendering that as an empty children list is
  indistinguishable from a parent with none.
- **A consumer's posture on two records that do not agree turns on whether it
  writes** — a consumer that writes on the resolved parent (the forward cascade)
  acts only where the native parent and the first line name the same issue, or
  where a first line in a form the issue's type allows is the only record, and
  otherwise writes nothing on the parent in doubt or above it and says what
  settles it; a consumer that only reads (the closure cascade's report, the fold,
  `show-tree`, the waits seam) follows the native parent, counts the first line's
  parent as well, and labels the disagreement (refinement per
  [ADR-109](ADR-109-issue-waits-read-write.md)). The closure cascade reports on
  exactly the parents
  in this repository the fold counts the issue under.
- **Across a repository boundary a consumer reads and never writes** — a native
  child in another repository that the container's sub-issue list names holds a
  close gate like any other child: its state
  is read from its record in its own repository, by the tracker's open/closed
  alone (closed is done, open holds), one that cannot be read there leaves the
  gate indeterminate, and nothing is written there. A sub-issue the hosting
  service does not list to this reader is not seen at all: the container can
  close over it, and nothing detects that (point 5's limit). A native parent in
  another repository is named, and neither checked for eligibility nor moved.
  `close-issue`'s refusal of a held container says what held it — open children,
  each named with what releases the container, a read that failed, or both —
  and claims no cause where it found neither; the advice to run again goes only
  with a failed read, and a child elsewhere that could not be read is given its
  two ways out instead. `show-tree` shows a child elsewhere as a labelled leaf,
  its state unread. One suite drives the engine and the shipped
  predicates over a child elsewhere (`tests/test_pm_closure_cascade_foreign_child.py`).
- **The *unsupported* verdict is attributed, never inferred from a failed call** —
  reached by a conclusive status (410, which an invisible repository cannot
  produce) or by a 404 that a probe of the parent issue pins on the sub-resource
  rather than on the repository; every failure the seam cannot attribute, including
  one it could not probe and any 422, is *unreadable*, and no wording in a response
  grants the verdict. This is the one fail-open surface among the seam's verdicts
  (an unsupported read still counts as complete), so it costs one extra request on
  the failure path rather than a status match. **Both the read and the write path
  route through that single classification point** — one definition of "unsupported",
  two postures on it: the read degrades to textual-only, the write degrades to a
  no-op, and a write that failed on credentials reports `FAILED` instead. A write
  GitHub refused with a 422 is reported as what the refusal says — a link already in
  place, a `CONFLICT`, or `FAILED` with GitHub's message quoted — and never as
  unsupported.
- **Both substrates are consulted on every resolution** — the
  `containment: native | textual` selector governs *writes* only and is not an input
  to the read seam, because the declared write mode makes no claim about what a
  pre-existing corpus contains.
- **One write construction point per containment substrate** — the native sub-issue
  link via `add_sub_issue_args` / `link_sub_issue` (realized by the merged
  **#344**) and its re-parenting sibling `move_sub_issue`, the same add posted with
  `replace_parent`; the render-on-demand textual children view via a single writer
  (`refresh_children_comment`). Each under its own grep/AST sole-constructor guard
  (`tests/test_pm_containment_write_seam.py` covers both), the same
  discipline as ADR-031 — **not a widening of ADR-031's covered set**. The
  containment write is `gh api …/sub_issues`; ADR-026's label invariant and
  ADR-031's field/milestone invariant stay scoped to their own substrates.
- **The construction point is failure-posture-neutral** (ADR-031 point 6 spirit):
  it records one of six outcomes (`LINKED` / `MOVED` / `ALREADY` / `CONFLICT` /
  `UNSUPPORTED` / `FAILED`) in a neutral `LinkResult`, each reported only on
  evidence of the fact it names; the caller decides what it means. Two postures
  read it: the caller that creates the child treats every outcome as non-fatal (the
  textual ref is the spine), degrading an UNSUPPORTED instance's native write to a
  no-op, and the caller that re-parents stops on a `CONFLICT` or a `FAILED` before
  its own second write. A native write never fails the create.
- **The textual parent-side view is a single-source full-overwrite, never an
  append** (DEC-039 D4) — render-on-demand of a generated do-not-edit comment the
  read path refreshes, because the seam already derives the children and a stored
  block would be a drift-prone second source of truth. The child-side textual ref
  remains the universal spine in both modes. This ADR pins the overwrite-not-append
  invariant and the refuse-on-incomplete posture, not the comment-format UX.
- **The selector schema and render-on-demand UX are Track-2 Feature work** (EPIC
  #343), citing DEC-039 — the `substrate-map.yaml` `containment: native | textual`
  axis (DEC-039 D2) and the generated-comment format/marker convention. This ADR
  pins the resolution + construction contract, not the schema field or the UX.
- **Relationship to records — no DEC-005 or DEC-039 amendment needed.** Records the
  containment-resolution contract DEC-039 named as its ADR follow-up (the third
  sibling to ADR-026 read-path / ADR-031 write-path). **DEC-005 is not superseded** —
  its native ideal stands; DEC-039 refined it to native-*where-available* and this
  ADR pins how that refined rule resolves; native-wins is DEC-005's rule lifted to a
  mixed-mode reconciliation invariant. Inherits ADR-026's one-reader discipline at a
  new boundary (the containment read seam) and ADR-031's sole-constructor + grep/AST
  guard discipline at a new substrate (the containment write), with both prior
  invariants staying scoped to their own substrates. Composes with DEC-034 (the
  closure-fold reads its membership through the seam) and with
  [project-management:DEC-006](../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)
  (the forward cascade follows each ancestor's parent as the seam resolves it, and
  the closure cascade reports on the parents the seam's child sets hold the issue
  under). Does not restate DEC-039; cites it as the decision.
- **Acceptance.** `accepted` — the maintainer sign-off on DEC-039 (refine DEC-005 +
  extend DEC-036) covers the direction, and this ADR is the architect-owned contract
  pinning how that accepted rule resolves (PRJ-005). It introduces no abstraction
  beyond the seam #344/#345 already established — the determinacy channel is a
  property that seam must carry, and the upward resolution is that seam asked from
  the child's end, not a new boundary — and supersedes nothing.
