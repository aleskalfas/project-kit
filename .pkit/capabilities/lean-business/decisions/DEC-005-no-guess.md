---
id: DEC-005
title: An experiment's estimate may be a deliberate "no guess", and is final once given
status: accepted
date: 2026-11-29
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** when asked for their estimate of an experiment, a person may answer that they have no guess. That answer is recorded as a deliberate skip, with who gave it and the day, so it can never be taken for an estimate someone forgot. The declaring gate accepts a guess or a skip from at least one person. Each person gives one estimate on an experiment, a guess or a skip, and it is final. Before a guess is saved, it is read back to the person ("Your guess: 5 of the 20 cafés sign up. Save it?"), and only their yes saves it.

## Context

Each experiment's estimate is a person's guess at the number its result is held against, made alone before the declaration ([lean-business:DEC-002-lean-business-data-model] point 9), and the declaring gate asks for at least one ([lean-business:DEC-003-lean-business-process] point 3). A person who holds no number is still asked for one, and a number they do not hold teaches nothing when the result comes in. Research findings may now reach the person while an experiment is drafted, and are held back only until the person's estimate is in ([lean-business:DEC-006-business-researcher] point 6).

## Decision

**A person asked for an experiment's estimate may answer "no guess". The answer is recorded as a deliberate skip, and the declaring gate accepts it as it accepts a guess. A guess or a skip, once recorded, is final for that person on that experiment.**

### 1. "No guess" is an answer

- **Recorded as a skip,** with who gave it and the day. A skip is the person's decision, so the experiment's file stores it as it stores any decision ([lean-business:DEC-002-lean-business-data-model] point 2).
- **Offered with no recommendation.** A guess and "no guess" are put to the person as they stand. No agent suggests either, since the estimate is the person's alone (core rule 17, RS-OPS-017).

### 2. The gate takes a guess or a skip

The declaring gate asks for at least one estimate, and a deliberate skip counts as one.

### 3. A guess or a skip is final

- **One estimate for each person.** A person who gave a guess or a skip on an experiment gives no other there. The command that records an estimate refuses a second from that person, whether a guess or a skip.
- **Read back before it is saved.** A guess is shown to the person as it will be saved, such as "Your guess: 5 of the 20 cafés sign up. Save it?", and is saved only on their yes. A typo is caught there, before it becomes final.

## Rationale

**Why a skip.** An estimate made with no clue is ritual: it records a number the person does not hold. Where the person has a guess, giving it keeps the habit of estimating alone before comparing.

**Why recorded.** An empty list of estimates cannot tell a deliberate skip from one forgotten. A recorded skip says which it was, and who decided it.

**Why final.** An estimate counts because it is made before the person sees anything that could anchor it. Findings are held back only until the person's estimate is in ([lean-business:DEC-006-business-researcher] point 6), so a later estimate could not be made alone, and a guess that could be replaced would let a number seen since stand in for the person's own.

**Why read back.** A final guess leaves no way to fix a typo afterwards. Showing the number before it is saved catches one at the only point it can be fixed.

**The cost accepted.** A draft that is never declared may be removed ([lean-business:DEC-003-lean-business-process] point 3), and the experiment drafted again takes a new estimate, which may have been anchored. Nothing shows that, since the removed draft leaves no record.

### Alternatives considered

- **The estimate required, with no skip.** Rejected: it asks for a number the person may not hold.
- **An empty list of estimates accepted.** Rejected: a skip and a forgotten estimate would read the same.
- **A guess replaceable by the same person, as before.** Rejected: once findings may reach the person, a replaced guess may be anchored, and nothing would show it.

## Implications

- **DEC-002 point 9 is refined in place.**
  - Its "Every experiment" bullet ends: "…its authors as a list; and its estimates as a list, one for each person who made one, each a guess at the number its result is held against, made alone before the declaration, or a deliberate skip, with its day, where the person had no guess to give. Each person gives one, and it is final (refinement per [lean-business:DEC-005-no-guess])."
  - Its "Why these fields" keeps its list of the book's habits, and gains a closing sentence: "A deliberate skip of the estimate is the capability's own allowance, not one of the book's habits (refinement per [lean-business:DEC-005-no-guess])."
- **DEC-003 point 3 is refined in place.** The declaring gate's "at least one estimate" reads "at least one estimate, a guess or a deliberate skip (refinement per [lean-business:DEC-005-no-guess])".
- **The experiment's schema:** an entry of `estimates` holds `by`, and either `value` or `skipped`, the day of the skip.
- **The command:** `pkit lean record-estimate <experiment> --no-guess` records a skip. `record-estimate` refuses a second entry by the same person, a guess or a skip, and its question before saving a guess reads the number back ("Your guess: <number>. Save it?"). The declaring gate reads a skip as an estimate.
- **The check** fails two estimates by one person on an experiment, since that breaks point 3 ([lean-business:DEC-002-lean-business-data-model] point 14), whether a command or a hand edit wrote them.
- **The skill's estimate step** ("Each author's estimate, made alone"):
  - Its "In a team" bullet's last sentence, "A second guess by the same person replaces their first.", reads: "Each person gives one estimate, and it is final: `record-estimate` refuses a second by the same person."
  - Its "Record their own number" bullet gains: "The command's question reads the guess back, such as “Your guess: 5 of the 20 cafés sign up. Save it?”; run it with `--person-decided` only on their yes."
  - It gains the bullet: "**No guess is an answer.** Where the person has no guess to give, record it: `pkit lean record-estimate <experiment> --no-guess --person-decided`. Offer the two answers with no recommendation."
- **The skill's main file:**
  - Its list of the person's judgements, "and an estimate, which records its maker alone", reads "and an estimate, which records its maker alone, and a skip its maker and day".
  - Its rule on an estimate, "until their guess is recorded", reads "until their guess or their "no guess" is recorded", and "Run `record-estimate` only with the number they gave" reads "Run `record-estimate` only with the number they gave, or with `--no-guess` where they said they have none".
- **The README and the CLI reference** document `--no-guess`.
- **Tests** hold the gate accepting a skip, `--no-guess` recording one, the refusal of a second entry by the same person (a guess after a guess or a skip, a skip after either), the read-back in the command's question, and the check failing two estimates by one person.
- **Accepted with [lean-business:DEC-006-business-researcher],** which it cites and which cites it.
