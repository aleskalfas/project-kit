---
id: ADR-115
title: The doc-check filler's first failure of its budget since the selection is met by computing three readings once
status: accepted
date: 2026-12-08
author: Aleš Kalfas <kalfas.ales@gmail.com>
nothing-to-carry-out:
  "2": "it leaves the budget test and its budget as they stand, and hands what grows to a follow-up."
---

## Summary

**In plain terms:** on 7 December the test that holds the doc-check filler to its budget failed for the first time since the filler came to read a selection of the check. The pull request that failed it keeps deferrals whose follow-ups are still open, and the filler walks each deferral's history. A profile found the filler repeating three computations with the same input. Doing each once brings the failing tree back under the budget, by about five units on a laptop. Two give exactly the results they gave; the third stops a broken backbone manifest from failing readings that do not need it. The budget stays where it is.

- **Why:** ADR-079 point 2 has the next step weighed in a record of its own once the budget test fails. This is that record.
- **What lasts:** the three readings computed once, and the budget unchanged. How the answers' growth is stopped is a follow-up's to decide.

## Context

**The failure.** On the lean-business pull request ([project-kit#3810](https://github.com/aleskalfas/project-kit/pull/3810)) the budget test counted 33.2 units on CI against its budget of 32. In process on a laptop it counted 34 to 38, and `main` 27 to 30.

**Its cause.** The pull request keeps 81 deferrals on 14 documents whose follow-ups are still open. Answers on `main` dropped the same deferrals with no reason given ([project-kit#3898](https://github.com/aleskalfas/project-kit/issues/3898)). Removed from the pull request in a scratch copy, they took it back to `main`'s count, so the pull request's own pages and their history cost almost nothing. Each deferral's point is found by walking back through the answers that carried it (COR-062 point 6), and the walk costs time for each deferral kept.

**Where the time went.** A profile of the filler on the pull request's tree found three computations made again and again with the same input:
- **An answer entry's hash.** An entry of an answer file is hashed at each lookup in the tables that say which entries read which, and its hash covers its `read` list, which names many files. The filler hashed entries about 3.5 million times.
- **The first carrying of a deferral.** Different deferrals of one anchor lead back to the same first deferral, so the walk from there ran again: 136 walks over 88 distinct starting points.
- **The overlay's error hint.** Each lookup of the architecture records' folder computed a hint used only in an error, by parsing the backbone's manifest: 152 times in one run.

**The measure.** In process on a laptop, the median of fresh runs, in the test's units, with another test run loading the machine:

| Tree | Runs | As it was | Walk alone | Walk and hash | All three |
|---|---|---|---|---|---|
| The pull request's head | 10 | 34 to 35 | about 32.5 | about 28 | about 27 |
| `main` at 9ea0c0a2f | 9 | 27.5 | 26.4 | | 24 |

So the hash saves about 4.8 units, the walk about 1.5 and the hint about 0.6. The filler's output, and the whole check's document, were byte for byte the same with and without them, on both trees. These are laptop figures; CI counted the pull request's head below the laptop.

**What follows from it.** The room left is about 5 units on the pull request's tree. `main` grew by about 1 to 3 units between 24 November and 7 December, so at that rate the room lasts one to three months, an estimate. Restoring the dropped deferrals on `main` (#3898) would add about 3 units after these changes, by the pull request's tree, which keeps them: an estimate too.

## Decision

**The doc-check filler's three repeated computations are made once each, and the budget stays at 32 units. Stopping the growth of what the filler reads is a follow-up's to decide.**

### 1. Three readings computed once

- **An answer entry's hash is computed once, when first asked,** with the value the entry's hash gives today. It plays no part in the entry's equality or its text. An entry that cannot be hashed fails where it fails today, at the lookup, and never when its file is read.
- **The first carrying of a deferral is kept for the run,** for each artefact, anchor and reason, on the answer history the check builds once for a run. Its key is the walk's whole input, so the result is the walk's own. The result is immutable, so sharing it is safe. The walk above it, which follows a deferral through the answers it replaces, is not kept: no two of its calls repeat.
- **The overlay's loader computes its error hint only when it errs,** as the other readers of the hint already do. The hint treats any failure to read the backbone manifest as the manifest not recorded. Today a manifest that is broken in a way other than its YAML, such as a component without a kind, fails every load of the overlay, even one that reads the overlay fine, and hides the overlay's own error where one is raised. Once the hint is lazy and forgiving, a sound load succeeds, a failing load reports its own error, and the manifest's validation reports the manifest at its path. That is the one result that changes.

The first two are caches on the whole input, and the third is the same reading made only when it is needed, so none is a fast path (ADR-079 point 1). Each stays in the home that computes it today, so no second home appears (ADR-057 point 2). Each is a choice inside its own change that binds nothing beyond it, so it needs no record of its own (COR-065 point 3); this record weighs them only because ADR-079 point 2 asks for the step. Each lands with tests that compare it with what it replaces, at its edges: for the kept carrying, two entries of one file deferring the same anchor with the same reason, one location seen another way, a missing reason and a result beyond a shallow clone. Should a test show the key leaves out part of the walk's input, the cache is a fast path, and ADR-079's rule binds it.

### 2. The budget stays, and what grows goes to a follow-up

- **The budget is not raised.** It is set again only to keep it at two-thirds of the filler's bound (ADR-079 point 2).
- **What still grows.** After these changes about a quarter of the filler's time is parsing the answer files at HEAD, and about a fifth is the deferral walks themselves. Both grow with revalidations, as ADR-079 says of answer bytes. This record does not shrink the answer files' `read` lists: that would reach only answers written from then on, since answer files the base holds are not rewritten (COR-062 point 3), and nothing it saves is needed to meet the budget now. How the growth is stopped is decided under an open follow-up ([project-kit#3901](https://github.com/aleskalfas/project-kit/issues/3901)), before the room left runs out.

## Rationale

**Why readings computed once first.** They change no interface and no record, and they recover more than the deferrals cost: the pull request's tree comes back below `main`'s count before them.

**Why accept the hint's one change.** The hint exists to explain an error, and only a load that errs needs it. A broken manifest is its own validation's to report. Failing every load of the overlay over it reports it in the wrong place, and hides the overlay's own error.

**Why a follow-up for the growth.** ADR-079 calls the growth postponed, not removed, and each failure met by faster readings postpones it again. A follow-up gives it an owner and a time, before the budget fails again.

**Why not drop the deferrals.** Their follow-ups are open and the pages are still behind. Dropping them would pass the test by reporting documents current that are not.

### Alternatives considered

- **Drop the open deferrals.** Rejected: it hides debt the answers exist to show.
- **Raise the budget.** Rejected by ADR-079 point 2.
- **Fix the lookups that hash, not the hash.** Keying the tables by an entry's file and its place in it, or finding the replacers once per judgement, would remove most hashing rather than make each hash cheap. It is the larger change, in the code that judges liveness, and left for when that code next changes.
- **Shrink the answer files' `read` lists now.** It would not reach the answers already written, and the budget is met without it. Weighed under the follow-up.
- **Leave the growth to the next failure's record.** Each such record would meet it with faster readings again, and nobody would own it in between.
- **Amend ADR-079 point 2,** so that a failure met only by faster readings needs no record. ADR-079 is kept as it is: a record at each failure keeps the cost seen, and the next one may need more.
- **A cache kept across runs.** Rejected for the reasons ADR-079 gives.
- **The walk's cache alone.** Not enough: it saved about 1.5 units and left the pull request's tree at the budget.

## Implications

- **The three readings** are computed once, each with its tests, in the change that adds this record.
- **The overlay's loader** fails on its own errors, never on a broken backbone manifest it does not need.
- **ADR-079 is not edited.** Its trigger and its rules stand, and this record is the step its point 2 asked for.
- **The answers' growth** is decided under [project-kit#3901](https://github.com/aleskalfas/project-kit/issues/3901).
