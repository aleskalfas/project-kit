---
id: DEC-001
title: product-development decides what a product is and why it works for its people, and keeps that true for the product's life
status: accepted
date: 2026-12-06
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the capability carries a product from an idea that holds up as a business to what gets built, and keeps it honest for as long as the product lives. The person states the experience the product means to give its people. The capability helps them ground it in principles of how people behave, each backed by research. Each choice about the product names the principles it rests on, and each principle used in a product is tested with that product's own people, the expectation written down before the test runs. How sure the product can be of a principle is worked out from that research and those tests, never written by hand. The capability decides what is built and why. The drawing, the code and the making are left to the capabilities that build. A sketch, which draws an idea to argue about and runs only staged behaviour, stays here. Its method comes from *Vision in Design* (Hekkert and van Dijk), with testing from *Lean UX* (Gothelf and Seiden) and interviewing from *Lean Customer Development* (Alvarez), all credited and told in its own words. It needs the evidence capability, and meets the others only at seams it names.

## Context

A person whose business idea holds up still has to decide what to build, and why it will work for the people it is for. Those choices are often made by taste, and when a product changes years later, nobody remembers which belief a part of it rested on.

*Vision in Design* (Paul Hekkert and Matthijs van Dijk, BIS Publishers, 2011) gives a method for products, services and interactions alike. It builds a picture of the world the product will live in, takes a position on what the product should offer people, defines the interaction that offers it, and only then the qualities the product needs, so that every part of the product can be explained from that vision. Among what shapes that world, it keeps stable patterns apart from things that change.

The method leaves out what this capability needs:
- **Sources are optional.** What shapes the picture of the world need cite no research, and may rest on the designer's own conviction.
- **People judge little.** The method is wary of what people say about a future product, since they reason from what exists today, and involves them mainly in judging the finished proposal.
- **A part of the product is traced to the vision,** not to the patterns under it.
- **Nothing carries over.** Each project builds its picture of the world afresh, and the method gives no form of argument for carrying a pattern into another setting.

Other sources fill these gaps. *Lean UX* (Jeff Gothelf and Josh Seiden) treats each choice about a product as a hypothesis, stated with how it will be known before it is tested. *Lean Customer Development* (Cindy Alvarez) gives a way to interview people without leading them. Design propositions (David Denyer, David Tranfield and Joan Ernst van Aken, 2008), built on realist evaluation (Ray Pawson and Nick Tilley, 1997), give the form of an argument that something carries over: in this setting, this intervention works through this mechanism to bring this outcome.

The neighbours hold the rest. lean-business decides, on evidence, whether a business model works, and hands a variant over as a specification in a folder ([lean-business:DEC-007-hand-off]). The evidence capability keeps each source with a quote ([evidence:DEC-001-citation-discipline]). visual-communication designs how pieces look, software-engineering builds software, software-analysis analyses a software system, and project-management holds the work as issues.

The core layer supplies the capability itself (COR-017), shipped from an origin (COR-031), the dependencies it declares (COR-030), connection points addressed by role (COR-052, COR-053), and the anchors that ask for an artefact to be looked at again when what it rests on changes (COR-050).

This record decides what the capability carries and leaves out, who decides in it, its name, its sources and its words, how sure a product can be of a principle, how a principle is used in a product, how it tests with people, its research, and its seams. Later records decide its data, its research save and how it hands work on.

## Decision

**The product-development capability carries a product from an idea that holds up as a business to what is built, and keeps it true for the product's life. It grounds each choice about the product in principles backed by research and tested with the product's own people, keeps every judgement the person's, tells its method in its own words and credits its sources, and leaves the building to the capabilities that build.**

### 1. What the capability carries

- **The chain, for each product:**
  - the product's *context*: what in the world bears on it, its principles among them;
  - the *intended experience*: what the product means its people to feel, understand or be able to do, and the interaction between them and the product that brings it about;
  - the *qualities* the product must have for that interaction;
  - the product's *shaping*: its basic questions settled one at a time, over a skeleton its variations share (refinement per [product-development:DEC-006-shaping-a-product]);
  - each *product choice*, naming the qualities it serves, the principle uses it rests on and the factors it answers (refinement per [product-development:DEC-002-product-data-model]);
  - *experience tests* with the product's own people, which test whether a principle use holds for them.
- **For the product's whole life.** A change to the product goes through the same chain: a new product choice names what it rests on, and a product choice whose principle use loses its support shows as at risk (point 5). The chain is no first phase that ends when building starts.
- **Beside the chain, research,** which informs and never validates (point 8).
- **What belongs here.** A part belongs when it helps a person decide what the product is and why it works for its people, or keep that true as the product changes. The building does not: how a piece looks, the code, the making of a physical product. A sketch decides neither how a piece looks nor its code: it shows an idea, with staged behaviour, and a question that needs the product's rules running goes on as a prototype (refinement per [product-development:DEC-007-sketching-elements]).
- **Any kind of product.** Its records and commands speak of a product and its people, never of software or of one field. A habit app, a café and a bicycle walk through it alike.
- **What its first release does not do yet.** It hands no work on in a fixed form, and guides no route of stages (point 2). Until a later record decides the form, the person carries its product choices to the capabilities that build.

### 2. What it leaves for later

Some parts may join once a real product needs them (COR-007), each by a record of its own, which also decides where the part belongs:
- **the form in which work is handed on** to the capabilities that build, and how that work reaches the work tracker;
- **the route:** the stages a product goes through, from a first mock-up (a sketch is not this mock-up: it belongs to the product's shaping, and is no stage of building; refinement per [product-development:DEC-007-sketching-elements]) to a version people use, and the steps under each stage for a kind of product. lean-business's own stage gates and rollout plan stay lean-business's ([lean-business:DEC-001-lean-business-discipline] point 2);
- **putting a product live and running it;**
- **a page beyond the terminal.**

Until then a project runs its route by its own means, and this capability holds the chain each stage rests on.

### 3. The person judges, the skill guides, the commands hold what data can

- **The person decides** each question the method leaves to judgement: the intended experience, which factors and principles bear on the product, whether a study applies, each principle use's argument (point 6), each experience test's declaration and what it measured (point 7), what each product choice rests on, and each shaping point's state, and each variation's state, fold-in and split (refinement per [product-development:DEC-006-shaping-a-product]), and each element's words, name, mark, what it stands for, what it takes after (refinement per [product-development:DEC-016-elements-take-after]), what it acts on, whether it is invented, and what was left out on purpose (refinement per [product-development:DEC-020-two-linked-models]), container and retirement, what it is a kind of, stands in place of or leaves out (refinement per [product-development:DEC-021-levels-of-both-models]), which elements a shaping point or a product choice names, each sketch request, whether it shows how a real thing worked, which elements are real, and why to go on against a fact review (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]), its behaviour notes and its withdrawal, the product's drawing style, each sketch's and note's setting aside, and whether a sketch still holds (refinement per [product-development:DEC-007-sketching-elements]), and which views of an element are kept, retired or confirmed, and which drawings a change broke (refinement per [product-development:DEC-008-element-views]), and how many pictures a report may keep, which of them go into the project or are removed, which are looked at a second time and whether the new description holds (refinement per [product-development:DEC-013-numbers-on-pictures]), whether others can read the project, and an owner or a licence the person states (refinement per [product-development:DEC-010-field-pictures]), and of each field place, which of its things are one, what its review left open, and whether the rest is kept (refinement per [product-development:DEC-012-field-places] and [product-development:DEC-017-field-places-reviewed]), and a field's models, their ties, which of them are compared, and which a picture shows (refinement per [product-development:DEC-014-models-of-a-field]). An agent explains, proposes and drafts, and the person decides.
- **The skill carries the judgements.** A composite skill, paired with the commands, guides the person through the chain. Where a principle cites no research, it proposes research and says plainly what is skipped, and the person may go on with the principle *assumed*.
- **The commands hold what data can.** They write each record, give it the ids it needs, and refuse at once what the data shows is wrong. What can be worked out from the records, such as support (point 5), is worked out and never written.
- **The order may start anywhere.** *Vision in Design* builds the context first and takes a position from it, and warns against starting from a fixed idea. A person often starts from the experience they want. So the capability takes a stated experience as a hypothesis, and checks it against the context once the context is built, the person changing either. A shaping brought in before the context is taken as a hypothesis the same way (refinement per [product-development:DEC-006-shaping-a-product]).

### 4. The name and its words

- **The name.** The capability is named `product-development`, and its commands also answer to the short alias `product`. It names the work of deciding what a product is and keeping that true for the product's life. Its README says that it decides and leaves the building to others, and what its first release does not do yet (point 1).
- **Its words:**
  - **a product:** what a person offers people, of any kind: an app, a service, a place or a physical thing;
  - **its people:** those the product is for. In a business with several sides, they may be more than those who pay;
  - **the context:** what in the world bears on the product, each part a *factor*: a principle, a change under way in technology, the economy or society, a shift in what people do, or a condition true today that may not last;
  - **a principle:** a factor that is a stable pattern in how people behave, such as "people keep a habit going if one missed day does not wipe out their progress". It names its field, such as the psychology of habits, and is kept across products. *Vision in Design* counts stable patterns of nature too; this capability keeps those of people;
  - **the intended experience:** what the product means its people to feel, understand or be able to do, and the interaction that brings it about;
  - **a quality:** a character or way of acting the product must have for that interaction, such as calm, or forgiving;
  - **the shaping:** what the product is and does in the large, its basic questions answered, before any product choice (refinement per [product-development:DEC-006-shaping-a-product]);
  - **a shaping point:** one question about the shaping, with its options and a state (refinement per [product-development:DEC-006-shaping-a-product]);
  - **the skeleton:** the shaping points of no variation, and of a variation folded in (refinement per [product-development:DEC-006-shaping-a-product]);
  - **a variation:** one way of carrying the product's idea out, sharing its skeleton (refinement per [product-development:DEC-006-shaping-a-product]);
  - **an element:** one thing the product's ideas are made of, in a tree of what contains what, marked product or scene, referred to by text and sketches alike (refinement per [product-development:DEC-007-sketching-elements]), which may *take after* used things of the field (refinement per [product-development:DEC-016-elements-take-after]); those marked product and not retired are the *product model* (refinement per [product-development:DEC-020-two-linked-models]);
  - **a scene element:** an element shown around the product to set the moment it is used, or drawn only to see how a real thing was (refinement per [product-development:DEC-020-two-linked-models]), such as a person, a place, a device or another product, as the person marks it, which may name the factor of the product's context it stands for, or a group of the product's people in words (refinement per [product-development:DEC-007-sketching-elements]); an element of either mark may be *a kind of* one other (refinement per [product-development:DEC-021-levels-of-both-models]);
  - **a sketch:** a page that draws elements of the tree, made of named parts, each showing an element, and annotations, which show none, with the person's behaviour notes (refinement per [product-development:DEC-007-sketching-elements]);
  - **a view:** one drawing of one element, with nothing around it, that a sketch places (refinement per [product-development:DEC-008-element-views]);
  - **an element's collection:** its views the person kept and has not retired (refinement per [product-development:DEC-008-element-views]);
  - **an annotation:** a mark on a sketch that helps it read and shows no element, such as an arrow or a stamp of time (refinement per [product-development:DEC-007-sketching-elements]);
  - **a layer:** what the page a command builds shows over a sketch, apart from its drawing: what each thing does, the evidence, or where it comes from (refinement per [product-development:DEC-018-layers-of-a-sketch]);
  - **a storyboard:** a sketch of numbered frames (refinement per [product-development:DEC-007-sketching-elements]);
  - **a behaviour note:** how something in a sketch should work, in the person's words, naming the elements it involves (refinement per [product-development:DEC-007-sketching-elements]);
  - **a sketch request:** the person's yes to a sketch, written down (refinement per [product-development:DEC-007-sketching-elements]);
  - **a fact review:** what an agent found when it held a sketch of how a real thing worked against the research's passages (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]), or a field place (refinement per [product-development:DEC-017-field-places-reviewed]);
  - **a field picture:** a picture the researcher found, had looked at and kept in a report, to study the field (refinement per [product-development:DEC-010-field-pictures]);
  - **a field place:** a place or a role in a field the product explored, with how the work there ran and the *used things* people worked with or went by, a whole and something done among them (refinement per [product-development:DEC-020-two-linked-models]), or, as a piece of one, that nobody touched (refinement per [product-development:DEC-014-models-of-a-field]), each statement citing its source; a used thing is not a thing the viewer named in a picture, which cites none (refinement per [product-development:DEC-012-field-places]); a product's field places are its *research model* (refinement per [product-development:DEC-020-two-linked-models]);
  - **a model:** a type of thing from a field the product explored, a group of types, one single thing, or a device built into others, which statements and field pictures are said to be of (refinement per [product-development:DEC-014-models-of-a-field]);
  - **a description:** what the capability's picture viewer, an agent, saw in a field picture, and how sure it is (refinement per [product-development:DEC-010-field-pictures]);
  - **a product choice:** one thing the product is or does, such as the home screen showing progress first, or a café's tables standing far apart;
  - **a principle use:** a principle in one product, with the argument that it works there (point 6);
  - **an experience test:** a test with the product's own people of whether a principle use holds for them, declared before it runs (point 7);
  - **support:** how sure the product can be of a principle or a principle use, worked out from research and tests (point 5).
- **Words it does not use for its own.** *Design* stays the word of the capabilities that design how a piece looks. *Experiment* stays lean-business's, for a test of a business model, and *check* stays the word of the checks that validate files. *Actor*, *journey*, *use case* and *quality requirement* stay software-analysis's; *use* alone never names a principle use, since it reads as how people use the product. *Feature*, as a kind of work item, stays project-management's. *Decision* stays the word of the records that decide how a project works, so a choice about the product is a product choice. *Form* stays visual-communication's, for how a piece looks. A field's *model* is neither lean-business's *business model* nor software-analysis's *domain model*, which keep their full names, nor the AI model an agent runs on (refinement per [product-development:DEC-014-models-of-a-field]). The *research model* and the *product model* keep their full names too (refinement per [product-development:DEC-020-two-linked-models]). *Variant* stays lean-business's, for a variant of a business model, and visual-communication's, for the designs a person chooses among (refinement per [product-development:DEC-006-shaping-a-product]). *Storyboard*, in the methodology's own files, is a scripted conversation with an agent; here it is a sketch of frames. visual-communication's sketches are a designer's drafts of a piece, never committed; this capability's are kept in the product's folder, each with its data. visual-communication's *parts* are pieces of its libraries, its *element* and *frame* are a piece of a layout and that piece's place and size, and its *scene* is what its engine computes from a piece and a renderer draws (visual-communication DEC-001); here a part is a named group of a sketch's drawing, an element is always the product's, a frame is a moment of a storyboard, and *scene* is only the mark of an element shown around the product. None of the capability's parts or elements is a piece of a web page's markup. The product's *context* stays the factors that bear on it; what a sketch draws around the product is its *scene*. A *note* stays a research note or a behaviour note; a mark that helps a sketch read is an *annotation*. A *prototype* is building, and stays with the capabilities that build (refinement per [product-development:DEC-007-sketching-elements]). A *view* here is one drawing of an element. software-analysis's is a view of its domain model, visual-communication's a technical drawing's view of its object, and what a command shows is, for this capability, a list or a page (refinement per [product-development:DEC-008-element-views]).
- **Where a word meets another's.** visual-communication's brief names a *principle* for each reason of a design. That principle is visual-communication's own, and how a brief refers to one of this capability's principles is visual-communication's to decide, by a record of its own. A *quality* of a product may be what a quality requirement of software-analysis rests on, never the reverse.

### 5. Support is worked out, never written

Support is worked out from what is attached, and nobody writes it. A verdict, a test or an experiment taken against an earlier version of what it judged counts for nothing until the person confirms that it still holds, so the latest that judged what it serves as it now stands is the one that counts (refinement per [product-development:DEC-002-product-data-model] point 7).
- **A principle's support** comes from research alone, since it is kept across products:
  - **assumed:** no research cited for it;
  - **researched:** research the person accepted as applying to it. A note a researcher saved waits on the person, and research the person found against the principle is shown beside it, for them to judge.
- **A principle use's support** starts from its principle's and adds what was tested in this product:
  - **borne out here** or **contradicted here:** an experience test with this product's own people whose result worked out as meeting or missing its bar (point 7), or a lean-business experiment the person linked to it, whose outcome, pass or fail, a handed-over specification in this repository states (point 9). Where several are decided, the latest counts, since the product they tested is the latest. A test or an experiment that works out to neither counts for nothing.
- **At risk.** A product choice that rests on a principle use that is *assumed* or *contradicted here* shows as at risk in the capability's status, never as a finding of its check, since every new product starts with its principle uses *assumed*.

The person's judgement stays where it is needed: whether a study applies, what a test measured, and which lean-business experiment bears on a principle use. An experiment decided after the variant was last handed over counts once the person hands it over again.

### 6. A principle use is a record of its own

Each principle use is a record of its own, "this principle, in this product":
- **its argument:** in this product's setting, the mechanism through which its product choices work on people, and the outcome expected. Which product choices act on people through it is worked out from the choices that name the principle use, never written in the argument (refinement per [product-development:DEC-002-product-data-model] point 9);
- **its tests:** the experience tests run in this product, and the lean-business experiments linked to it, so its support is this product's. A test that fails in one product contradicts the principle *there*, and leaves another product's principle use as it was;
- **what it rests on:** its principle and the product's intended experience, each kept as a fingerprint, so a change to either asks for the principle use to be looked at again (refinement per [product-development:DEC-002-product-data-model] point 7);
- **what rests on it:** a product's choices name the principle use, never the bare principle.

A principle carried into a new product is a new principle use, with the argument that its mechanism holds there.

### 7. An experience test is declared before it runs

Before an experience test runs, the person declares:
- **the expectation,** as a bar the result can miss, such as "at least fifteen of twenty first-time users start a habit within a minute";
- **the reason,** naming the principle use it tests: "because a short first step makes starting feel easy";
- **when the result is read.**

The declaration is kept as it was once the test runs. The person says what the test measured, and an agent records it on their word; whether it met the bar is worked out from the declaration and that record, never written. A result that cannot be held against the bar counts for nothing.
- **A test of the business model is lean-business's.** A test whose real question is whether the business model works, such as whether people come back each week or will pay, is a lean-business experiment, declared there, which the person may link to a principle use (point 5). Late in a product's life too, such a question goes to a lean-business cycle.
- **Interviews.** An interview within an experience test follows *Lean Customer Development*: questions about what people did, never leading them to an answer. Interviews to learn what problem people have are lean-business's problem discovery.

### 8. Research informs and never validates

- **Research backs a factor.** A principle, and any other factor of a product's context, cites evidence records in the evidence capability's own form, so the capability requires that capability (COR-030). Research also explores a field a product draws on, from an exploration the person writes, and informs without backing anything (refinement per [product-development:DEC-005-field-exploration]).
- **It never validates.** Research makes a principle *researched*, never *borne out here*: only a test with the product's own people does.
- **A general researcher ships with it.** One researcher, for any field, saves its findings through a save command its shell is held to, which names the principle, the factor or the exploration it serves (refinement per [product-development:DEC-005-field-exploration]), never a folder, as lean-business's researcher's save names only the idea ([lean-business:DEC-006-business-researcher]).
- **A field's pictures** are found by the researcher and looked at, through a command, by a helper that can open that one picture and nothing else (refinement per [product-development:DEC-010-field-pictures]).
- **A field's places** are drafted from the passages reports cite, back nothing, and move no support (refinement per [product-development:DEC-012-field-places]). The same holds for a field's models and their ties (refinement per [product-development:DEC-014-models-of-a-field]).
- **A field's own researcher is added where the general one comes back thin,** authored by the project with the methodology's means, and found through a point the capability defines that accepts researchers (COR-052, COR-053). Where a principle's field has none and its research is thin, the skill says so and offers to author one. A grant that changes the project's permissions is written only on the person's word in their own conversation.

A later record decides the save, the researcher and the point.

### 9. Seams with the capabilities around it

- **In from lean-business.** The capability reads a variant handed over as lean-business's specification: who it is for, its value proposition and its assumptions still unproven, which a product must still bear out ([lean-business:DEC-007-hand-off]). It reads only fields the specification's structured file promises, the experiments among them, each with its outcome and the day it was decided. It reads a version of that file it knows and refuses one it does not, so the file's own version, not a declared dependency, catches a change of contract, and lean-business need not be installed where the file is read. It runs none of lean-business's commands, and lean-business never names it.
- **Back to lean-business.** A principle that bears on the business model may be written into a canvas entry by the person and tested there. The capability writes nothing of lean-business's. A variation that differs in how the business works is carried to lean-business by the person, as a variant of their own; neither a variation nor a split creates one (refinement per [product-development:DEC-006-shaping-a-product]).
- **Out to the capabilities that build.** By a later record (point 2). How a visual brief refers to a principle is visual-communication's to decide.
- **Work tracking.** Where a work tracker is installed, the capability meets it only through the work-tracking role, never by a capability's name (COR-053). The form is a later record's (point 2).
- **Others rest on it.** A page or an analysis artefact may anchor on a principle or a principle use through the anchor kind the capability registers (COR-050 point 2; refinement per [product-development:DEC-002-product-data-model] point 12). The capability names none of them.
- **Within one repository, by the person's choice.** A product keeps the principles it uses in its own repository, and a principle use names its principle there by its id, since the check resolves a reference only within the folder it validates (COR-029 point 3). A principle reaches another repository only as a copy, copied by hand or pulled whole from a component pinned to the repository that keeps it (COR-041). Whether to share principles that way is open, by a record of its own; a principle's id carries its origin, so a copy keeps its id (refinement per [product-development:DEC-002-product-data-model] point 6).

### 10. Shipped with the methodology, and a project's knowledge stays the project's

- **Shipped by the methodology** (COR-031), installed by a project only when it asks for it (COR-017).
- **Provisional until it is tried.** The chain rests on one shipped case, visual-communication's brief naming a principle for each reason, and on the person's need, not on two or three products. So its data shapes are provisional until its first release that is not a candidate, and it is tried on a real product from release candidates before that release. A change of shape between candidates ships no migration: a project trying a candidate moves its files by the change's notes.
- **A project's principles and products are the project's.** They live in its own files, outside the capability's folder, so none ships with the capability, and uninstalling it removes none of them.

### 11. Its sources, credited, and their text kept out

- **The credit.** The capability's README credits *Vision in Design* (2011) as the source of its method, *Lean UX* and *Lean Customer Development* for testing and interviewing, and the design-proposition and realist-evaluation literature for the form of a principle use's argument.
- **In its own words.** Every description, question, message and example the capability ships is in its own words, and none of its examples is a source's. The capability rests on the reading that copyright protects how a book expresses a method, not the method itself, nor the kinds of thing it names, such as the kinds of factor and the order of context, interaction and qualities. That is the reading this record rests on, not legal advice.
- **No passage shipped.** No passage of a source ships in the capability's records, schemas, skill, tests or messages, and its skill writes none into a project's files.

## Rationale

**Why this method.** *Vision in Design* serves any kind of product, explains each part of a product from a vision of what it offers people, and keeps stable patterns apart from passing ones, which is what a principle kept for a product's life needs. Its gaps, sources, testing, a trace to principles and an argument for carrying over, are each filled by a source made for that gap.

**Why the person's experience is a hypothesis.** The method's warning against a fixed starting idea is sound, and so is a person's wish to start from the experience they want. Checking the stated experience against the context once it is built keeps both.

**Why a capability of its own.** The chain runs for every change to a product, of any kind, so it needs a home that does not belong to one way of building. Folding it into a neighbour would put a principle about a physical product inside a visual or a software capability, or put tests of an experience inside the test of a business model.

**Why support is worked out.** A mark written by hand drifts from the evidence, and a number claims more precision than a judgement has. Working it out keeps it true to the research and tests, and leaves the person the judgements that matter.

**Why a principle's support stops at research.** A principle is kept across products, and a test is run in one. Counting a test on the principle itself would let a failed test in one product contradict a principle that holds in another. So a test counts on the principle use it tested.

**Why a linked lean-business experiment counts.** The principles that matter most to a business, such as what brings people back, are tested as lean-business experiments. If only experience tests counted, those principle uses could never be borne out. The experiment is read from the handed-over specification, the one file lean-business promises a reader, so its outcome is lean-business's own working out, never a copy of it, and never a mark the person writes.

**Why a file's version, not a dependency.** The capability depending on another records that it needs it installed (COR-030), which guards against a provider whose interface drifted. A handed-over specification is read where lean-business may not be installed, such as a product's repository it was copied into, and carries its own version, so the reader sees a drift directly.

**Why research counts only once the person accepts it.** A researcher's note is an agent's output. Letting a saved note move a principle to *researched* would let an agent's output move a reading, and leave the person's judgement of whether a study applies deciding nothing.

**Why the latest decided test counts.** A product changes, and the latest test is of the product as it now is. An earlier test that disagrees stays in the record for the person to read.

**Why a test is declared first, and its result worked out.** A bar set after the result can be read into any result, and a pass written by hand is a mark at one remove. Declaring the bar first and working out the result against it is what makes a worked-out support honest, as lean-business works out an experiment's pass or fail.

**Why one general researcher.** It makes research work from a product's first day. A researcher of one field is sharper, and is added where the general one is not enough.

**Why within one repository.** It is the simplest arrangement the check resolves with no further record, and the person's first product needs no more. Sharing principles across repositories as a synced library is open, by a record of its own, when several products want it (refinement per [product-development:DEC-002-product-data-model]).

**Why the later parts wait.** The route, the hand-on and running a product have run for no product yet, and building them before a real product needs them guesses at what it will need (COR-007).

### Alternatives considered

- **`product-experience`, `product-design`, `product-foundations`, `product-management`.** Not taken. The first names one thing the capability looks at, the second reads as a first phase, the third as a guard of the principles alone, and the fourth would claim the market and pricing lean-business holds.
- **Tests with people as a new kind of lean-business experiment.** Not taken. lean-business keeps only what decides whether a business model works ([lean-business:DEC-001-lean-business-discipline] point 1), and whether a product brings its intended experience decides nothing about the model. lean-business's experiments still count where they bear on a principle use (point 5).
- **An extension of another neighbour:** of evidence, of software-analysis, or of visual-communication's brief. Not taken. Evidence keeps itself light, software-analysis is for software systems, and a principle that bears on a physical product would live in a visual capability.
- **Two capabilities, one for the method and one for the principles it keeps.** Not taken now. One product shows too little to draw that line, and a trial that shows it is a finding, met by a record of its own.
- **Principles as a project's own pages, with no capability.** Not taken. It gives no save a researcher can be held to, no worked-out support and no guide through the chain.
- **Support written by hand,** in words or as a number. Not taken, for the drift above.
- **Tests counted on the principle, or the argument for carrying over kept as a note on it.** Not taken. Either gives one support for every product at once.
- **A test recorded after it runs, without a declaration.** Not taken. Any result could be read as a success.
- **Only the means to author researchers, none shipped.** Not taken. Research would wait until a project authored one.

## Implications

- **The capability is stamped** through the capability-author skill, on a base that holds lean-business, so that this record's references to lean-business's records resolve. Its package declares the alias `product` and requires the evidence capability.
- **This record lands no earlier than lean-business's records,** which it rests on (core rule 2).
- **Its README** credits its sources (point 11), says what the name means, that the capability builds nothing and what its first release does not do, and gives the chain in order.
- **[product-development:DEC-002-product-data-model] decides its data:** the places of the context, factors, principles, principle uses, the intended experience, qualities, product choices and experience tests; how evidence is kept for a factor; what rests on what, and whether research against a principle reaches its principle uses; a principle's identity, which depends neither on its path nor on its repository; and whether only a committed specification counts toward a principle use (refinement per [product-development:DEC-002-product-data-model]). Later records decide its research save, its researcher and the point that accepts researchers, and each part point 2 leaves for later, each before it is built.
- **No accepted record is edited.** This record decides nothing against a record the project receives from elsewhere.
