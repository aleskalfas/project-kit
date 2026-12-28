---
id: DEC-008
title: A hand-off to build the product says what its first build needs for each open assumption
status: accepted
date: 2026-12-11
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a hand-off may now say what it is for: one experiment, or the product itself. Before a variant is handed over to build the product, the person says of each open assumption what the product's first build needs to test it, that it is tested without building, or that it is a risk accepted untested. The coach suggests an answer for each and recommends one, and only what the person accepts, rewrites or gives instead is saved. A product hand-off refuses while an answer is missing; any other hand-off goes through and lists what is missing. Every file of the specification carries the answers, so whoever decides and builds the product knows what its first build must let them test.

## Context

A hand-off ([lean-business:DEC-007-hand-off]) lists the assumptions still unproven, riskiest first, and says that they bound what the first version should be built to test. It says nothing of what that means for any one of them. A builder reading "phone controls respond fast enough over wifi" must guess whether the build needs a lag measurement, a test on many phones, or nothing at all, and one reading "other leads feel the same problem" must guess that nothing is built for it. The method's advice to build only what an experiment needs rests on those answers, yet the idea's files never hold them.

DEC-007 lets a person hand a variant over at any point, for an experiment's mock-up as well as for the product, and keeps the method's advice in the skill, never as a refusal. A mock-up's builder needs only what its experiment tests. A product's builder needs an answer for every assumption still open, because the first build is where each is either tested, tested elsewhere, or left as a known risk.

## Decision

### 1. Terms

- **Open assumption:** one whose outcome ([lean-business:DEC-003-lean-business-process] point 8) reads neither supported nor refuted, so untested, being tested or inconclusive. The specification's list of what is still unproven is this list.
- **First build:** the first version of the product built from a product hand-off. It is not a hand-off's version number, which DEC-007 also calls a version.

### 2. What the first build needs, on the assumption

An assumption may hold what the first build needs to test it, in the person's words, as one of three kinds:
- **to build:** what the first build must hold to test it, such as "one mission played on four phones over an ordinary office wifi, with the delay of each press measured";
- **tested without building:** how it is tested instead, such as "talk to five to ten leads about their last team-building";
- **accepted risk:** it is left untested in the first build, and why.

The answer says what the first build must let the person test, never what the product is: deciding the product's choices is the work of whoever takes the hand-off. Nor does it give a bar to judge by: a bar belongs to an experiment's declaration, which is estimated alone ([lean-business:DEC-002-lean-business-data-model] point 9).

It is content the person writes, like the assumption's statement: written only through the capability's commands, from the person's own words in the agent's conversation ([lean-business:DEC-004-lean-business-coach] point 7), changed freely, with no fingerprint, since nothing rests on it. It is no state of the assumption, whose outcome still follows from its experiments. An answer stays when the assumption is settled, and the specification shows it only for open ones. Where the assumption's statement is edited, the command that edits it says that its answer may no longer fit.

### 3. A hand-off may say what it is for

`pkit lean hand-off` may name its purpose: `--for product`, or `--for experiment <id>`, an experiment of the variant, drafted or declared, that tests one of its assumptions. With no purpose named it hands over as before. The purpose is what the hand-off serves, never a stage the variant has reached nor a state of the method (DEC-007 point 1).
- **A product hand-off** refuses while an open assumption holds no answer, naming each such assumption, riskiest first, and writes nothing. It checks this before it works out whether the specification is current, so a current version is never reported as such while an answer is missing.
- **Any other hand-off** never refuses for a missing answer. The specification shows each open assumption with no answer as not yet said, and the command lists them.
- **The purpose is content.** The specification's fingerprint covers it, and the record of a hand-off holds it, with the experiment's id for an experiment, so a product hand-off of content unchanged since an experiment's hand-off is a new version, and the status works out whether the latest hand-off differs under the purpose it was made with.
- A shelved or split variant keeps DEC-007's warning in every case.

### 4. Any agent that follows the skill suggests, the person decides

Before a product hand-off, and whenever the person asks, an agent that follows the skill goes through the open assumptions with no answer, riskiest first. For each it suggests an answer of any kind, says which it recommends and why, and records only what the person accepts, rewrites or gives instead. A suggestion to build names the least the first build can hold and still test the assumption. It suggests no bar to judge by.

### 5. The specification carries it

Each open assumption in the specification carries its answer and its kind, or "not yet said", in every file, and the specification names its purpose. The `.json` file gains both as fields without raising its `schema_version`, since an added field breaks no reader. A missing `purpose` means none was named, or a file written before this record; only `purpose` of kind `product` guarantees that every open assumption is answered. A purpose of a kind a reader does not know is read as not `product`. A change of purpose is not listed in the "what changed" section, which names subjects; the purpose itself shows at the top of every file. The specification's fingerprint form takes a new version, so a hand-off written before this record is never refused or reported as current by a release alone (DEC-007 point 4).

### 6. The status and the check

The status counts the open assumptions with no answer on the variant's line. The status's structured form carries the count as an added field (DEC-002 point 15), and the answers themselves stay in the specification. The check makes no finding of a missing answer: an answer carries no date, so the files cannot show what was answered on a hand-off's day, and an assumption added after a hand-off is the method's normal course (DEC-007 point 4).

## Rationale

**Why on the assumption.** The answer is about one assumption and must change when the assumption does, so it lives beside it, where the person sees both. A section written on each hand-off would be lost from the idea, and an answer on the experiment would be missing for the many open assumptions that have none.

**Why only a product hand-off refuses.** DEC-007 keeps advice out of refusals and lets a variant be handed over at any point and for any reason, so a hand-off for an experiment, or with no purpose named, is never held up by questions about a product nobody is building yet. A product hand-off is where someone starts building the product: an answer missing then is a guess the builder makes alone, which the method exists to prevent.

**Why three kinds.** Without "accepted risk", a person who means to leave an assumption untested writes "nothing to build: we'll see", which the builder cannot tell from a real test. Naming it keeps the risk visible.

**Why no bar.** A bar written beside an assumption can be read by whoever estimates an experiment on it, which DEC-002 point 9 and DEC-005 rule out. The experiment holds the bar; the answer holds what is built or done.

**Why the agent suggests.** Few people have thought about what a first build needs for an assumption like a renewal rate. A suggestion shows the kind of answer asked for, and a recommendation the person may rewrite keeps the answer theirs.

**Why no fingerprint.** No experiment, verdict or declaration rests on the answer, so a change to it makes nothing stale. The next hand-off carries the new answer, and the hand-off's own fingerprint shows that it differs.

**Why this is not the offer, nor the product's design.** DEC-001 point 2 leaves the offer and its gates to a record of their own: what is sold and when. Nor does the answer decide what the product is: it says what the first build must let the person test, an input that whoever decides the product's choices takes up.

**Why the purpose is optional.** DEC-007 point 3 lets a person run the command with nothing more than the variant, and scripts and the coach do. A required purpose would break them, and would force a hand-off made to brief a colleague to claim a purpose it does not have.

### Alternatives considered

- **Every hand-off refuses without answers.** Rejected: it blocks an experiment's hand-off on questions about the product, against DEC-007 point 1.
- **A closed list of stages as the purpose,** such as mock-up, prototype and launch. Rejected: the stages a product goes through are a later record's (DEC-001 point 2), and lean-business's purpose says only what the hand-off serves in its own terms.
- **Only the riskiest few, or only untested assumptions, need an answer.** Rejected: the builder learns nothing of the rest, and an inconclusive or being-tested assumption still bounds the first build.
- **No refusal, only a mark of what is not said.** Rejected for a product hand-off: a builder handed an unanswered assumption still guesses alone. Kept for any other hand-off.

## Implications

Edits to accepted records, made once this record is accepted:

- **[lean-business:DEC-002-lean-business-data-model] point 8,** first bullet, after the bold lead: "Each assumption has an id, its statement as a leap of faith, where it comes from (an entry of the canvas or an input of the estimate), its kind (desirability, viability or feasibility), its rank by risk, and what the first build needs to test it, where the person has said (refinement per [lean-business:DEC-008-first-build-needs])."
- **[lean-business:DEC-007-hand-off] point 1,** "Any variant, at any point" bullet, appended: "The hand-off may name its purpose, an experiment or the product, and a product hand-off refuses while an open assumption says nothing of what the first build needs (refinement per [lean-business:DEC-008-first-build-needs] point 3)."
- **[lean-business:DEC-007-hand-off] point 1,** "Nothing new, nothing written" bullet, appended: "A change of the hand-off's purpose is a change of its content (refinement per [lean-business:DEC-008-first-build-needs] point 3)."
- **[lean-business:DEC-007-hand-off] point 2,** "What it holds": "the assumptions in rank order with what tested them and their outcomes" becomes "the hand-off's purpose, where one is named, the assumptions in rank order with what tested them, their outcomes and, for each open one, what the first build needs (refinement per [lean-business:DEC-008-first-build-needs])"; and "which bounds what the first version should be built to test" becomes "which bounds what the first build should be built to test".
- **[lean-business:DEC-007-hand-off] point 3,** "A default folder" bullet: "A person runs `pkit lean hand-off <variant>` and nothing more" becomes "A person runs `pkit lean hand-off <variant>`, naming its purpose only where they choose (refinement per [lean-business:DEC-008-first-build-needs] point 3)".
- **[lean-business:DEC-007-hand-off] point 4,** "One file per version": "It holds who handed the variant over, when," becomes "It holds who handed the variant over, when, its purpose where one was named, with the experiment's id for an experiment (refinement per [lean-business:DEC-008-first-build-needs] point 3),".
- **[lean-business:DEC-002-lean-business-data-model] point 7,** the references that must resolve gain a hand-off record's experiment (refinement per [lean-business:DEC-008-first-build-needs] point 3).

Built in their own change:
- the field in the assumptions schema, and the command that writes and clears it; the edit command's word on an answer that may no longer fit;
- the hand-off's purpose and refusal; the field and the purpose in its three files under a new fingerprint form version; the hand-off record's schema gaining the purpose; the status's count, and its structured form's field;
- the README's `.json` field list: the purpose's shape, the answer's shape, and both rules for an absent field;
- the skill's step before a product hand-off, and the README;
- a changeset, `minor`: no command that runs today breaks, since the purpose is optional; the release notes say that the first hand-off after the upgrade lists every open assumption as changed, since its written form gained a field;
- tests: the open set; a settled assumption needing no answer; the refusal before the current check; an experiment's hand-off going through and listing what is missing; a pre-release hand-off not refused by the release alone; a product hand-off after an experiment's hand-off of unchanged content records a new version; the status working out a difference under the recorded purpose; an experiment's id that does not resolve.

No migration: the field is optional, no command may invent the person's words, and no migration takes a hand-off's fingerprint again (DEC-007 point 4).
