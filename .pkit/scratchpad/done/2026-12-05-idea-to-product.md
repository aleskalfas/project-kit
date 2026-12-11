---
authors:
  - Aleš Kalfas <kalfas.ales@gmail.com>
started: 2026-12-05
retired: 2026-12-08
produced:
  - product-development:DEC-001
---

# Idea to product

## The question

What carries a business idea from the point where lean-business finds a variant worth building to a product people use, and is that one capability, several, or an extension of ones that exist? Task #3817.

## What the person expects

The person who will use it stated these expectations, accepted on 2026-12-05. A neutral example runs through them: a habit-tracking app whose lean canvas says people give up on habits too soon.

1. **A guide to a live product.** Something leads the person from "this variant is worth building" to a product people use, by a plan they follow.
2. **A plan of two levels.** The upper level is a route any product takes: understand it, build a version, put it live, test it with users, learn, adapt. Under each step sit detailed steps that depend on the kind of product. For the habit app, "a clickable mock-up before a mobile app" is such a step; for a physical product it would be another.
3. **A plan that changes.** When the person learns something, the plan changes, and that is the normal course, not a failure of the plan.
4. **Know-how grounded in research.** Every design choice rests on researched foundations, not gut feeling. The chain:
   - the experience the product means to create, and why;
   - research behind it, with sources;
   - the principles that follow;
   - the product's design, built on those principles;
   - the same principles carried into other settings, each with the argument for why they carry over. The habit app's principle that a visible streak keeps people going might carry over to a language-learning app, with the argument for why it holds there too.
5. **No overfitting.** The capability ships no specialist for one field, such as a researcher of behaviour change. It tells the person when the product needs one, and helps them build it with the methodology's standard means of authoring agents, skills and records, so that it joins the process.

## What exists already

- **lean-business** covers testing whether the business model works, and deciding. "Which comes first, a mock-up or the app?" is its question where the mock-up tests a canvas assumption, such as "people come back each week": the cheapest test of the riskiest assumption comes first, as an experiment of a cycle. See "Two kinds of test" below for what it does not cover.
- **evidence** keeps each source with a quote, and notes cite it. It is the base of expectation 4's "research with sources".
- **lean-business's business researcher** is the pattern of a researcher for one field: it researches the questions it is given and saves notes that cite evidence, through a save command its shell is held to, which names only the idea, never a folder (lean-business DEC-006).
- **visual-communication's brief** holds the chain of expectation 4 in one field: each reason for a design choice names its `principle`, with a `name` and a `source`, "such as an author and a work", and "a reason that names no principle is taste, which nobody can judge" (`.pkit/capabilities/visual-communication/files.md`, the brief's reasons). Its sources are bibliographic, a work and its author, not quoted research.
- **software-analysis** covers understanding a software product: its actors and their needs, use cases, journeys and requirements.
- **visual-communication**, **software-engineering** and **project-management** cover designing, building, and holding a plan as milestones and issues.
- **The process substrate** lets a capability define a staged route with gates, and `pkit process hand-off` makes a seam between two processes checkable (`.pkit/process/README.md`).
- **Connection points** (COR-052, COR-053) let the side that needs something declare a point that accepts it, and anything, a project file included, fill it, without either side naming the other.
- **The authoring skills** (`agent-author`, `decision-author`, `capability-author`, `process`, the skills' own authoring) are the standard means expectation 5 names.

## What is missing

- **A. The guide and its living plan:** the route of any product, the detailed steps for a kind of product, and the plan's changes as the person learns.
- **B. The knowledge foundation:** the intended experience, the principles it rests on, design choices that cite those principles, a design flagged when a principle under it changes, and a principle carried into a new setting with its argument. Nothing links "this choice rests on this principle, which rests on these sources" as checked artefacts today.
- **C. Putting a product live and running it:** nothing covers it yet; later than A and B.

## Boundary map

### What this map rests on, and what that blocks

- **lean-business is not on main yet.** It exists on the branch of its pull request (#3810, Task #3426), with its records accepted there. Any record this note produces rests on lean-business's records, so it lands no earlier than #3426 (core rule 2).
- **The seam from lean-business is decided** by lean-business DEC-007, accepted on the branch of #3810: the person hands a variant over as a numbered, versioned specification exported into a folder, whose `.json` file is its only contract with a reader, and neither side names the other. Where this map says "the variant handed over", it means that specification. It rests on lean-business's records, so it lands no earlier than #3810.

### What lean-business already claims

lean-business carries the lean method "from the first canvas toward product/market fit", and growth after it extends the same capability (lean-business DEC-001 point 1). Its test of what belongs is the same point's: a part belongs there when it helps a person decide, on evidence, whether a business model works. It names as later parts of its own the offer, the stage gates (customer/problem, problem/solution and product/market fit) and the rollout plan (DEC-001 point 2).

So the method's own path of "build the smallest version, put it in front of people, learn" up to product/market fit is lean-business's ground, and "learn, adapt" is largely its cycle review (persevere, pivot or pause) and the decision each experiment leads to. That cuts against a new route that repeats it.

### Two kinds of test

The expectations' "test it with users" covers two kinds, and only one is lean-business's:
- **Does the business model work?** Will people come back each week, will they pay, is the problem real. The expectation is a canvas entry's or an input of the viability estimate, and lean-business holds it: an assumption must name a canvas entry or an input (`add-assumption` requires one), an experiment has a time box of fourteen days at most, and an idea runs one cycle at a time.
- **Does this design deliver the intended experience?** Does the streak screen make a slipped day feel less bad; can a new user start a habit in under a minute. The expectation is the intended experience's, or a principle's. It decides nothing about the business model, so by lean-business's own test it does not belong there, and its data model would refuse it anyway.

The second kind, a *design check*, has no home today. It belongs with the foundation (B), since what it tests is whether a principle holds for this product's people. A test of both kinds at once, say a streak design whose real question is "will they come back", is lean-business's, declared on the canvas entry it tests.

### A. The guide and its living plan

What A must hold:
- the route any product takes, at its upper level;
- the detailed steps for a kind of product, under each stage;
- the plan's changes, and the reason for each;
- a guide that walks the person through it.

**A1. A capability of its own:** the route as a process definition, the plan as data with a log of its changes, and a coach. Its costs, traced:
- **A second coach on the same idea.** Each "test with users" step of the route that tests the business model must go through the lean coach, which writes only through `pkit lean` on the person's word. So A's coach cannot complete its own route's steps, and the two coaches compete for the one agent a session starts as.
- **Its log of changes overlaps lean-business's.** A cycle's review and each experiment's decision already record a change of course with its reason.
- **It still leaves the detailed steps to the project** (expectation 5), so its gain over a project's own route is the fixed upper route alone, which a template could carry.

**A2. lean-business grows its own later parts.** The stage gates, the offer and the rollout plan are already its own later parts (DEC-001 point 2), each by a record of its own. They give the upper route's "is this ready to build, is it live enough to measure, has it reached fit" a home, with the coach that already guides the person. What does not belong there is the building itself: which screens first, which steps a physical product needs.

**A3. A project's own route, from existing means.** For its first product, the project holds:
- the detailed steps as a playbook: a process definition in a small capability the project owns, registered in place, since the process stamps refuse a capability that arrives as a synced copy and route a project with no capability of its own through capability authoring first (`.pkit/process/README.md`). Its gates may read `pkit lean status --json`, and `pkit process hand-off` can make the seam to lean-business's processes checkable. That call names lean-business by its command, not by a role (COR-053): fine for a process the project owns, and a reason it never moves unchanged into a shipped A;
- the work under each step as issues, sliced by project-management's batch planning;
- the guide as a project skill, written with the skill-authoring means, which reads the playbook's position and lean-business's status and proposes the next step.

Its cost: every product starts its route from nothing. That is the cost COR-007 asks a project to pay until the route recurs.

**Leaning: no shipped A now.** The route has run for no product yet, and the habit app is a made-up example. COR-007 calls extraction on a first occurrence likely premature, and A1's costs above are real. So:
- lean-business grows its stage gates and rollout plan when the first product reaches them (A2);
- the first product runs its own route (A3), with the guide as a project skill;
- A is extracted once two or three products have run a route, from what they share.

Expectation 1 is met by the project skill and lean-business's coach together during the trial, less smoothly than by one shipped guide. That is the trade.

### B. The knowledge foundation

**Its name: `product-development`,** the person's choice on 2026-12-06. B is no first phase: it runs the loop for the product's whole life. An idea comes in from lean-business, B sets what the product rests on, hands the work on to be built, tests the result with people and feeds what it learns back. The name says B is that hub, so its description must say plainly that it decides what is built and why, keeps that true for the product's life, and hands the building to the capabilities that build. Names weighed and set aside:
- `product-experience`, which names one thing B looks at, not the step it covers;
- `product-design`, which reads as a first phase;
- `product-foundations`, which reads as a guard of the principles alone;
- `product-management`, which would claim the market and pricing lean-business holds, and sit beside project-management, whose commands already start `pkit pm`.

"Design" stays visual-communication's word (its designer, its design loop, project-kit's project rule 5), and B's records settle it the way lean-business DEC-001 point 7 settles "actor" and "journey" with software-analysis.

What B must hold, walking the habit app through it:
- **the intended experience:** "people feel progress even on a day they slip", and why that matters to them;
- **principles,** each citing the research it rests on: "a visible streak keeps people going", with its sources and how strong they are;
- **design choices that cite their principles:** "the home screen shows the streak first";
- **a flag on a design choice when a principle under it changes;**
- **design checks:** whether a design delivers the intended experience for this product's people;
- **a principle carried into a new setting,** with the argument for why it holds there: the streak principle in a language-learning app.

**What earns B, honestly.** The chain "a choice rests on a principle, which rests on sources" has one shipped case: visual-communication's brief, whose sources are bibliographic. lean-business's research is "a claim cites evidence", which evidence already carries, so it is a thinner second case than it first looked. What earns B is that one case plus the person's stated need, with the person's first product as the place it is tried. That is close to extraction on a first occurrence, which is the person's decision E1 below.

**The intended experience is B's.** software-analysis is scoped to software systems (its DEC-001 point 1), and the intended experience sits above analysis in what rests on what (COR-050 point 11): analysis actors and journeys anchor on it. Holding it in B gives it one home, for a physical product too.

**What friction gives, and how B's data is laid out for it.** An artefact anchors on what it stands on, and a change there flags it (COR-050 points 2, 5 and 6). So:
- **a design anchored on a principle** is flagged when someone edits the principle;
- **new research flags a principle** when the principle's research notes live in a folder it anchors by a path glob: a new note file is a change to that anchor (COR-050 point 5). So B's data record puts each principle's research notes in a folder of its own and anchors the principle on it;
- **evidence is scoped per principle.** An anchor names files, and an evidence scope's records all sit in one `evidence.yaml`, so a principle anchored on a shared file is flagged by every unrelated record added there, and an anchor kind of B's own cannot fix that, since its resolver also answers with files. Three ways out:
  - (a) each principle's folder holds its own `evidence.yaml`, evidence being scoped per folder; a source two principles cite is copied into both. No other capability changes;
  - (b) evidence declares its files as places of collection entries, so a principle anchors on a record's id. That is evidence's change, by its own record, and every record becomes an artefact the measures count;
  - (c) accept whole-file flags.
  The leaning is (a), settled in B's data record;
- **a design check asks for a revisit of its principle.** As a component, B may declare a link (COR-050 point 16): a change to a design check's outcome asks for a revisit of the principle and the intended experience it anchors. "A principle no test bore out" becomes a checked signal. A project-side trial (B3) cannot declare one.

**Where the design side links to B.** A design choice stays where it is written. An analysis artefact or a page anchors on a principle as any artefact does. A visual brief is YAML holding many reasons, and visual-communication declares neither artefact places nor connection points today. Two ways, both visual-communication's to decide by its own record:
- **a checked reference.** visual-communication, the side that reads principles, declares a role of its own and a point that accepts principles (COR-053 points 2 and 3, COR-052); B contributes its principles to it as a filler, and the brief's `principle` may refer to one, the free text staying for a principle B does not hold. This buys a reference that validation checks. It buys no flag: a brief still is not flagged when a principle changes, since it is no anchored artefact;
- **an anchored brief.** A brief becomes an artefact with anchors, accepting that any principle change flags the whole brief. Only this way buys the flag.

**B1. A capability of its own, thin.** It owns:
- the intended experience and the principle, in places its package metadata declares, so friction tracks them; a principle names its field, cites evidence in evidence's form from its own folder's scope, and shows its support, which B derives and nobody writes (see "A principle's support", below);
- design checks: what is tried, against which use of a principle, declared before it runs (the person's choice on 2026-12-06): the expectation as a bar the result can miss, its "because" naming the use, and when the result is read. The declaration is kept as it was once the check runs, and the outcome is judged against it, which is what makes a derived support honest. Without lean-business's cycles. A check whose real question is whether the business model works goes to lean-business;
- its own research save, modelled on lean-business DEC-006: a save command bound to an object of B's own, a principle or its field, never to a folder, and a privilege beyond that save in its permission fragment;
- a point that accepts researchers (below);
- a skill that walks the chain in order and refuses to skip the research.

**B2. Extensions of a neighbour,** each weighed:
- **of evidence:** evidence keeps itself light and declines confidence tiers and anchored ratings (its README), so a principle with a strength would change what it is;
- **of software-analysis:** settled above: the intended experience sits above analysis, and a physical product finds no home there;
- **of visual-communication's brief:** generalising its `principle` field into a shared artefact is B under another owner, and a principle bearing on an analysis or a physical product would then live in a visual capability.

**B3. A project-side trial.** Principles as project pages citing evidence, designs anchored on them, a researcher authored by the project. It works today for pages and analysis, not for briefs, and gives no research check, no save command a researcher's shell can be held to, no point-16 link, and no guide through the chain.

**No shared researcher frame.** An earlier draft had B ship a field-neutral researcher frame that lean-business's researcher might later move onto. Dropped, for two reasons:
- **the direction of dependency.** lean-business would then require B (COR-030), so validating a business model would depend on a foundation for design, beside its one required dependency, evidence (DEC-006 point 3);
- **what recurs is a pattern, not code.** DEC-006 bounds its researcher by a save that names only the idea, and rejected the general form outright: a researcher calling evidence's own add with a folder, since nothing tells it the idea's folder and that command writes into any scope. Any shared save needs a destination, which brings that rejected form back.
So B ships its own save, and once B's is the second instance, the pattern (web tools, one save bound to an object of the capability's own, a deny privilege, notes that cite evidence) is written up as authoring guidance, in the agent-authoring skill or the agents README, under COR-007.

**Leaning: B1, thin, as a capability of its own,** if the person accepts E1. It starts on the person's first product, and its artefacts' shapes are settled by what that product needs, not by the made-up example.

### A researcher of one field, and noticing that one is needed (expectation 5)

- **B ships one general researcher** (the person's choice on 2026-12-06), held to B's save like lean-business's, so research works from a product's first day. The project adds a researcher of one field only where the general one comes back thin; B's listing point holds the general one and any added beside it.
- **How a field's researcher is made.** B's skill authors it with the agent-authoring means: web tools, notes in B's note shape, its shell held to B's save. B ships the privilege beyond the save, and the project denies it to its own researcher with `pkit permissions grant` in the project's grants, since a shipped fragment cannot name an agent the project has not authored yet. That grant changes the project's permissions, so the skill writes it only on the person's word in its own conversation, and B's record says so.
- **How it is found.** B defines a point that accepts researchers, its entries combined as a union (COR-052, COR-053). The project fills it with a file listing its own researchers and the fields each covers, and a capability may contribute too: lean-business could contribute its business researcher for its field, without B ever naming lean-business. Finding "a researcher for this field" stays swappable.
- **How B notices one is needed.** Each principle names its field. When the person states an intended experience or a principle in a field no listed researcher covers, or a principle cites no research, the skill says so and offers to author a researcher for that field.

### A principle's support

The person's choice on 2026-12-06: **B derives a principle's support from what is attached to it, and nobody writes it.** No research and no test: *assumed*. Research cited: *researched*. A decided design check with this product's own people: *borne out here* or *contradicted here*, the latest decided check winning over research. The person's judgement stays in deciding a check's outcome and whether a study applies. A feature resting on an *assumed* or *contradicted here* principle is shown as at risk. Set aside:
- a support the person writes by hand, in words or as a number: it drifts from the evidence, and a number claims more precision than a judgement has;
- a certainty grade of research quality (GRADE): it rates studies alone and does not tell research elsewhere from a test with the product's own people. It may later refine *researched*.

### A principle used in a product

The person's choice on 2026-12-06: **each use of a principle in a product is an artefact of its own,** "this principle, in this product". It holds the argument that the principle works in this setting, in context–mechanism–outcome form (what in this setting lets the mechanism work, and the outcome expected), and the design checks run in this product. Its support is derived as a principle's is, from its own checks, so a check that fails in one product contradicts the principle *there* and leaves another product's use borne out. It anchors on its principle and on the product's intended experience, so new research that weakens the principle flags every product using it. A product's features name the use, not the bare principle. Set aside: the argument as a note on the principle itself, which would give one support for every setting at once.

### Carrying a principle into another setting, across repositories

- **Both products in one repository** (an ideas repository holding the foundation and both products' designs): the carry-over anchors on the principle, and the principle on its evidence; a change flags both.
- **Each product in its own repository:** anchors are relative to their repository's root, so nothing flags a copy, and a session changes only its own repository (core rule 19).
- **A shared repository of principles that products draw on:** a product's design cannot anchor into it.
- **New research weakening a principle two products use:** only the repository holding the principle is flagged.

**The limit is structural.** A resolver must need no network (COR-050 point 2), and a synced tree is never a place (COR-050 point 14). project-management's link between repositories (its DEC-022) is a networked drift check that only warns, so at most it could warn that two repositories hold different copies of a principle; it can never make a change in one flag work in another. So **the foundation's checks hold within one repository**, under today's core, and lifting that would mean superseding one of those two COR-050 rules. Projects that want the checks keep the foundation where the products' design work lives. That is the person's decision E3.

### The seams, both ways

- **lean-business to the product's route:** the variant handed over, as lean-business DEC-007 decides.
- **lean-business to B:** the intended experience overlaps the canvas's value proposition. B reads the specification's `.json` file: who the variant is for, its value proposition, and the assumptions still unproven, which a design must still bear out (DEC-007 point 5).
- **The route to lean-business:** a step that tests the business model is a lean-business experiment, declared there; the route reads its result through `pkit lean status --json` and writes nothing of lean-business's.
- **The route to the work tracker:** a step's work becomes issues, sliced by batch planning.
- **B to evidence:** each principle cites evidence records in evidence's own form; B requires evidence, as lean-business does (DEC-006 point 3).
- **The designs to B:** analysis artefacts and pages anchor on principles; visual-communication's brief by its own choice, above. B names none of them.
- **B to lean-business:** a principle no test with this product's own people has borne out is still an assumption. Research informs and never validates, as lean-business DEC-006 point 1 holds for its own research. Where the principle bears on the business model ("people come back each week because of the streak"), the person may write it into a canvas entry and test it there; where it bears on the experience alone, it gets a design check. A principle may cite a decided lean-business experiment as bearing it out; without places in lean-business, that is a plain reference, not friction.

## The person's decisions, from the architectural side

**E1. Build B before its pattern has recurred?** B rests on one shipped case and the person's need, not on two or three products, while this note defers A for exactly that reason. Accepting it knowingly is the person's call, and two ways lower the risk:
- **(a) B as a provisional 0.x capability in project-kit,** its data shapes declared provisional. It ships to any adopter from its first version, and every change of shape while the first product shapes it costs a migration.
- **(b) B built first as a capability in the person's own ideas repository,** registered in place there (COR-031). It has the checks B3 lacks: places, a save command and a privilege. It is shaped by the real product in private, and the foundation then lives where that product's design work lives, which the one-repository limit (E3) asks for anyway. Moving it into project-kit later is a graduation COR-031 leaves deferred, so it would need a record, or a move by hand.

**The person chose (a) on 2026-12-05, the way lean-business was built:** B is developed in project-kit, registered in place, and tried on the person's real product from a release candidate before it ships. Until its first release, a change of shape costs no adopter a migration, as lean-business's many changes before its release cost none. The person's product uses it from the release candidate in its own repository, so the one-repository limit (E3) holds there.

**E2. No move of lean-business's researcher onto a shared frame.** Dropped from the leaning above. If it is ever wanted, it supersedes lean-business DEC-006 points 3 and 4, and is the person's to authorise then.

**E3. Checks hold within one repository.** The person accepted it on 2026-12-06 as a design constraint, not a gap to be closed later: each product keeps the principles it uses in its own repository, and a principle reused in another product is copied there with a use of its own, the copies not flagging each other. Lifting it would mean superseding COR-050's no-network rule for resolvers or its rule that a synced tree is never a place, a decision for when several products want flags across repositories.

## B's method and its sources

**The person chose on 2026-12-05:**
- ***Vision in Design* (ViP),** Paul Hekkert and Matthijs van Dijk (BIS Publishers, 2011; 2nd edition 2014), as B's main source, the way *Running Lean* is lean-business's. It is field-neutral, built for products, services and interactions alike. It gives B:
  - principles as a kind of fact of their own, stable patterns in how people behave, kept apart from trends and passing states;
  - the intended experience stated before any product idea, then the interaction, then the product's qualities;
  - every design choice explainable from that vision;
  - taking an existing product apart to see why it works, and borrowing an interaction by analogy from another situation.
- ***Lean UX*,** Jeff Gothelf and Josh Seiden, for testing a design with people: each design choice as a hypothesis with how it will be known, to which B adds a "because" naming the principle, so a test checks the reason as well as the result.
- ***Lean Customer Development*,** Cindy Alvarez, for interviewing people without leading them.

**What B adds, since ViP lacks it:**
1. **Testing with people.** ViP lets people judge only the final proposal, and is sceptical of what they say, since they reason from what exists today. B's design checks come from Lean UX, with the "because".
2. **Sources.** In ViP a fact may simply be true for the designer. B's principles cite research, as lean-business's research cites evidence.
3. **A trace from each design choice to its principles.** ViP traces a choice to the vision only.
4. **An argument for carrying a principle over:** a principle names its setting, the mechanism by which it works and the outcome, the form of realist evaluation (Pawson and Tilley, 1997) and of design propositions (Denyer, Tranfield and van Aken, 2008). It carries into a new setting where its mechanism still holds there.
5. **Principles kept across products.** ViP builds each project's context afresh.

**The order differs.** ViP derives the intended experience from a researched picture of the future context, and warns against starting from a fixed idea. The person starts from the experience. So B treats a stated experience as a hypothesis, and checks it against the researched context.

**The books' wording and examples stay out of B,** as *Running Lean*'s stay out of lean-business: B states the method in its own words.

## What each trial release is checked against

The person's product tries B from a release candidate (E1). Each candidate is checked against these, not against an author's word:
1. **General.** B's records and commands speak of a product and its people, never of software or one field. The habit app and a physical product walk through it alike.
2. **In from lean-business.** B reads a variant handed over (DEC-007): who it is for, its value proposition and its unproven assumptions.
3. **Out to visual-communication.** B hands a design over in a form a designer turns into a brief, each reason naming its principle.
4. **Out to software-engineering.** The same hand-off becomes Features and Tasks through project-management, since that is how software-engineering takes work. To be checked when the hand-off is designed.
5. **Principles.** Each cites its sources, names its setting, mechanism and outcome, and the design choices that rest on it.
6. **Testing.** A design check states its hypothesis and its "because" before it runs, and its outcome strengthens or weakens the principle.
7. **Carrying over.** A principle moved to another product carries the argument that its mechanism holds there.
8. **Its shape.** Where a trial shows B should be two capabilities, such as the method and the knowledge it keeps, that is a finding of the trial, not a failure.

## Records it would need

- **B, as capability decisions:**
  - the discipline and its boundary: a design check against a lean-business experiment, and who owns the word "design";
  - the data model: places for the intended experience, principles and design checks; evidence scoped per principle; each principle's research folder anchored by a glob; the point-16 link from a check to its principle;
  - the researcher's save, modelled on lean-business DEC-006: one save bound to a principle or its field, a privilege, the project's deny grant written on the person's word;
  - the point that accepts researchers;
  - the dependency on evidence, required as in lean-business DEC-006 point 3.
- **visual-communication, by its own record:** a role and a point that accepts principles, or the brief as an anchored artefact.
- **lean-business:** none for the seam, which DEC-007 decides without naming a reader; the stage gates and the rollout plan each by their own record later (DEC-001 point 2).
- **evidence:** only if way (b) of scoping evidence is chosen.
- **Core:** none on the leaning as it stands; a COR-031 graduation record only if E1(b) is chosen and B later moves; a COR-050 supersession only if E3 is overturned.
- **Architecture records of project-kit:** none; nothing here changes how the backbone is built.

## Leaning, in short

1. **B first, thin, as a capability of its own, if the person accepts E1,** and in which of E1's two ways. It ships the intended experience, the principle, design checks, its own research save and a guide through the chain, and starts on the person's first product.
2. **No shipped A now.** The first product runs its own route: a playbook in a small capability the project owns, issues by batch planning, a project skill as the guide. A is extracted after two or three products.
3. **lean-business grows its stage gates and rollout plan** when the first product reaches them, by its own records.
4. **Every record here lands after lean-business (#3426, with its hand-off, DEC-007).**
5. **C, putting a product live and running it,** waits until a product nears it.

## Open questions


## Critic findings and how each was handled

| Finding | Handled |
|---|---|
| 1. lean-business and the hand-off are unmerged and open | "What this map rests on": records land after #3426; the seam waits on #3806's record, and the map no longer states its form. |
| 2. "No second loop of testing" contradicts lean-business's test of what belongs | "Two kinds of test": business-model tests are lean-business's; design checks go to B. |
| 3. Carrying a principle across repositories was not traced | Four cases traced; the limit named, and since the architect's review, held structural (E3). |
| 4. The brief already holds principle and source | Corrected under "What exists already"; weighed as B's one shipped case; two ways for the brief to link, visual-communication's to choose. |
| 5. COR-050 overstated and point 16 miscited | Plain anchors (points 2, 5, 6); what friction flags with a glob-anchored research folder; point 16 used in the right direction, from a check to its principle. |
| 6. A project-authored researcher has no finding or saving mechanism | B ships its own save and privilege; the project denies it by its own grants; researchers are found through a point B defines. |
| 7. A playbook process needs a capability the project owns | A3 names it: a small capability the project owns, registered in place. |
| 8. Noticing a specialist is needed was uncovered | A principle names its field; the skill flags a field no researcher covers, or a principle with no research. |
| 9. Rejecting A2 miscited DEC-001 point 8 | Dropped; A2 reweighed on point 1 and point 2: the stage gates and rollout plan are lean-business's own. |
| 10. A3's fault applies to A1 too | Agreed; A1's costs traced; the leaning on A changed to no shipped A now. |
| 11. Universal applicability misapplied; the person's ranking unsourced | The COR-014 argument dropped; the ranking cited to the conversation of 2026-12-05. |
| 12. The leaning contradicted COR-007 | A deferred until two or three products; B's thinner recurrence stated honestly and put to the person as E1. |
| Counter: no A | Taken as the leaning on A. |
| Counter: a generic researcher | Weighed and dropped after the architect's review: B ships its own save, and the pattern becomes authoring guidance. |
| Counter: generalise the brief's field | Weighed under B2; the brief instead refers to B's principle through a point visual-communication declares. |
| Counter: the intended experience in software-analysis | Settled: B's, above analysis. |

## Architect findings and how each was handled

| Finding | Handled |
|---|---|
| F1. The brief-to-principle link ran the wrong way | visual-communication, the reading side, declares a role and a point that accepts principles, and B fills it; the note says this buys a checked reference and no flag, and only an anchored brief buys the flag. |
| F2. The researcher frame placed in B, and moving lean-business onto it | Dropped: B ships its own save modelled on DEC-006; the pattern becomes authoring guidance after B's second instance; moving lean-business is E2. |
| F3. An anchor kind cannot name single evidence records | Replaced by evidence scoped per principle (way a), with ways (b) and (c) named; settled in B's data record. |
| F4. Researchers as B's own configuration | A point B defines that accepts researchers, filled by a project file or a capability's contribution. |
| New research can flag a principle | Each principle's research folder anchored by a glob. |
| A design check can ask to revisit its principle | The point-16 link from a check's outcome to its principle and intended experience. |
| Across repositories | Closed as structural (COR-050 points 2 and 14; DEC-022 only warns); E3. |
| The intended experience | Settled as B's, above analysis. |
| The seam with lean-business at the intended experience | #3806's record names what B reads; a principle may cite a decided experiment, as a plain reference. |
| A3's gates call `pkit lean status --json` | Noted as fine for a project's own process, never moved unchanged into a shipped A. |
| The word "design" | B named `product-development` by the person; the word's owner settled in B's record. |
| B's skill writing grants | Written only on the person's word in its own conversation, stated in B's record. |
| E1, E2, E3 | Put to the person as decisions, E1 first, with both risk-lowering ways. |
| Records it would need | Listed under "Records it would need". |
