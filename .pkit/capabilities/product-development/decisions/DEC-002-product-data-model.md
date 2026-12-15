---
id: DEC-002
title: A product's records are data files, one for each thing something else rests on
status: accepted
date: 2026-12-11
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** one file holds each thing that something else rests on: a principle, a principle use's argument, the intended experience, a quality, a factor, a product choice. What someone argues and what was found later lie in separate files, so a new research verdict or test result never touches a file that others rest on. Every file is YAML, bound to a schema of the capability and written by its commands, each judgement on the person's word, as lean-business keeps an idea; the one file no person's word writes is a research note, which judges nothing. The files live under `product-development/` at the repository's root: principles in `principles/`, shared by every product, and each product in a folder of its own under `products/`, even where the repository holds only one. Each judgement keeps a fingerprint of what it rested on, so when a principle's meaning, an argument or the intended experience changes, exactly what rests on it needs a look, and a finding taken against the earlier version stops counting until the person says it still holds. Support, *at risk*, a test's pass or miss and what needs a look are worked out each time, never stored. A principle is known by the id written in its file, never by its path.

## Context

product-development's first record decides what the capability carries and how sure a product can be of what it rests on ([product-development:DEC-001-product-development-discipline]). It leaves its data to later records: where the context, the factors, the principles, the principle uses, the intended experience, the qualities, the product choices and the experience tests are kept; how evidence is kept for a factor; what rests on what, and whether research against a principle reaches its principle uses; a principle's identity, which must not depend on its path or its repository; and whether only a committed specification counts toward a principle use. This record decides them. Research, its notes and the researcher are [product-development:DEC-003-product-research]'s, accepted with this one (DEC-001 point 8).

lean-business gives the nearest model. An idea is a folder of data files, each bound to a schema, its location recorded on first use, and a judgement keeps a fingerprint of what it judged instead of an anchor ([lean-business:DEC-002-lean-business-data-model] points 1, 2, 7 and 13).

The core layer supplies data files that name their schema and are checked against it (COR-023), references between them, resolved across the folder validated (COR-029), one validation a capability joins, with findings of a shared set of severities (COR-055), the recording of a location a component derives (COR-049 point 5), and anchors with friction (COR-050). An artefact friction reads is a document with front matter, or an entry of a collection file whose front matter maps entries by id (COR-050 point 1), its data in its file or in a sidecar beside it (COR-063). A plain data file is neither. Friction reads a data file only as what an anchor stands on: a path, or an anchor of a kind a capability registers, whose resolver names the files it stands on, compared as stored (COR-050 point 2).

## Decision

**A product's records and the principles it uses are data files in one folder of the repository, each bound to a schema of the capability and written by its commands. One file holds each thing that something else rests on, and what is argued lies apart from what is found. Every judgement keeps a fingerprint of what it rested on, so a change shows only on what rests on the changed thing, and a finding taken against an earlier version stops counting. What can be worked out is worked out, never stored.**

### 1. Where the files live

- **The default.** A project keeps the capability's files in one folder at the repository's root, `product-development/`, its *location*.
- **Recorded once, moved on purpose,** as lean-business records its location ([lean-business:DEC-002-lean-business-data-model] point 1): the first command a person runs that writes there records the location in the capability's own configuration and says what it recorded and where to change it (COR-049 point 5). Where the default folder already holds files of another kind, it records nothing and asks for a path. A project that wants another folder records it before its first principle or product. The research save records no location: it refuses while none is recorded ([product-development:DEC-003-product-research] point 2).
- **A working folder, apart from the documentation.** The documentation roots place documentation, so they do not place these files (COR-049).
- **Inside the repository,** outside the methodology's own folder and any hidden folder, where the core's data validation reads. A file outside the location that names a schema of the capability's data is an error (point 11).
- **The project's files,** outside the capability's folder, so uninstalling the capability removes none (DEC-001 point 10). They are as public as the repository.

### 2. YAML files, each bound to a schema, written by commands

- **Every record is a YAML file** that names a schema the capability ships (COR-023). The core's data validation checks its shape and the references it holds (COR-029). Prose, such as a principle's mechanism, is a text field.
- **The commands write them.** Each command writes the records of its step, gives each the id it needs, and refuses at once what the data shows is wrong (DEC-001 point 3). A judgement is written only on the person's word. A research note is the exception that holds no judgement: the save command a researcher runs writes it with nobody present ([product-development:DEC-003-product-research] point 2). Nothing refuses a hand edit; the check finds what it breaks (point 11).
- **People read them through the commands,** such as one that shows a principle or a product's choices, and through drawn views, and through the Markdown copy written beside each research report and exploration (refinement per [product-development:DEC-005-field-exploration]), and through the Markdown copy of each product's shaping (refinement per [product-development:DEC-006-shaping-a-product]), never by opening the files.

### 3. The layout: principles shared, a folder for each product

- **`principles/`** holds every principle, shared by every product in the repository. A principle is written once, and each product that uses it has a principle use of its own (point 9).
- **`products/<product>/`** holds one product: its intended experience, its qualities, its factors other than principles, its product choices, its principle uses, its experience tests, its explorations (refinement per [product-development:DEC-005-field-exploration]), and its shaping points and variations (refinement per [product-development:DEC-006-shaping-a-product]).
- **Research notes** lie beside what they serve, where [product-development:DEC-003-product-research] point 1 places them.
- **The same layout for one product.** A repository that holds a single product has one folder under `products/`. There is no single-product layout, so a second product moves nothing.
- **A product stands alone.** No file of one product refers to another product's records; a product split off from a variation records where it came from as text, never as a reference (refinement per [product-development:DEC-006-shaping-a-product]). Principles are the only records products share.
- **A folder appears when the person creates what it holds:** `principles/` with the first principle, a product's folder when the product is created, each with its evidence file from then on (point 8). Within them, a folder appears only when something goes into it. The file and folder names below this level are the README's.

### 4. One file for each thing that something else rests on

- **The rule.** A record that something else rests on is a file of its own, so a change to it flags what rests on it and nothing else (point 7).
- **What is argued lies apart from what is found.** Where a record has both, its argument and its findings are two files side by side, sharing a name. A finding changes support and flags nothing. Only an edit to the argument flags what rests on it.
- **A record nothing rests on keeps its parts in one file.** An experience test is such a record (point 9).
- **Each is a file:** the intended experience, each quality, each factor, each product choice, each principle use's argument, each shaping point, each variation (refinement per [product-development:DEC-006-shaping-a-product]). A product's list of its choices, or of its qualities, is a command's view, never a file; a generated Markdown copy, which no command reads, is no such list (refinement per [product-development:DEC-006-shaping-a-product]).

### 5. A principle and its research

- **The principle's file** holds what the principle says: its id, its title, the principle in one sentence, its field, such as the psychology of habits, the principle stated in full, why it works (the mechanism through which it acts on people), and where it holds and where it does not (the people, settings and times it is known to hold for). It holds no product's example, since a principle is kept across products, and no list of studies.
- **Its research file,** beside it and sharing its name, holds each study cited for the principle and the person's verdict on it: *applies*, *does not apply* or *goes against*, each with who gave it and when, and the fingerprint of the principle it judged (point 7). A *study* is a source cited for a principle or a factor, such as a paper, a survey or a published statistic, kept as an evidence record in the evidence file (point 8). The research file also holds each research note the person set aside ([product-development:DEC-003-product-research] point 3).
- **The principle's file changes only when its meaning changes.** A new study or a new verdict changes the research file alone. So it moves the principle's support (DEC-001 point 5), and asks for no look at the principle uses that rest on it.
- **No status is written.** Whether a principle is *assumed* or *researched* is worked out from the verdicts in its research file that judged its present meaning (point 10).

### 6. Ids, and a principle's identity

- **A principle's id is written in its file.** Its file's name repeats the id for the reader, and the check fails a file whose name and id differ. Every reference names a principle by its id, never by its path, so moving or renaming its file changes nothing that refers to it.
- **Ids are lower case.** Every id is lower-case words joined by single hyphens, its parts by two hyphens, so each is safe in a path and fits the core's reference token form, which takes only such ids (COR-019; [lean-business:DEC-002-lean-business-data-model] point 7).
- **A principle's id is stamped with its origin.** The origin is a short name for the repository's principles, which the person gives when the first principle is written and the capability records once, as the location is recorded (COR-049 point 5). A principle's id is that name and a number within it, such as `habits-lab--pri-007`. So its identity depends neither on its path nor on its repository: a copy keeps its id, and a later shared library needs no change of ids, as DEC-001 asks. Two origins never collide while their names differ, and two that chose the same name are a duplicate id the core's validation of references reports (COR-029 points 4 and 6), never a silent clash. The form holds for good, since every reference and every fingerprint covers ids.
- **A product's id** is a slug the person gives when the product is created. The product's folder carries it as its name, and each of the product's records carries it in its own id. Changing it is an operation a person runs on purpose, which rewrites every id and reference in the product, as moving the location is, and takes again each fingerprint that matched before it, as point 13's migration does, so a rename makes nothing need a look.
- **A product's records** each have an id of their kind, numbered within the product and qualified by the product's id, such as `habit-app--ch-012` for a product choice. So ids never repeat across products, and the core's validation of references finds a duplicate across the folder validated (COR-029 points 3 and 6). The README gives each kind's prefix. An exploration's id, and its reports', add a slug after the number, which names its subject ([product-development:DEC-005-field-exploration] points 1 and 2). So do a shaping point's and a variation's ids (refinement per [product-development:DEC-006-shaping-a-product]).
- **An id is never given again.** A deleted record leaves no file, so the files cannot tell which numbers were given. The capability keeps, for each kind and each numbering, the highest number it has given, in a file of the location the README names, and gives only higher numbers.
- **References that must resolve,** each marked as a reference in its schema (COR-029 point 1): a principle use's principle, the experience's factors and principles, a product choice's principle uses, qualities and factors, a test's principle use, a report's exploration, an exploration's report and lead (refinement per [product-development:DEC-005-field-exploration]), a shaping point's variations, the shaping point it replaces, and the explorations and reports that inform it (refinement per [product-development:DEC-006-shaping-a-product]). One that names nothing is an error. A study is cited by the evidence capability's own rule (point 8).

### 7. What rests on what, and fingerprints

A *fingerprint* is a digest of the content a judgement rested on, kept with the judgement.
- **What rests on what:**
  - the intended experience rests on the factors and principles the person says it answers, so a stated experience is checked against the context once it is built (DEC-001 point 3);
  - a quality rests on the intended experience;
  - a principle use's argument rests on its principle's file and on the product's intended experience (DEC-001 point 6);
  - a product choice rests on the principle uses, the qualities and the factors it names;
  - a settled shaping point rests on the intended experience and the qualities it answers; a replacing shaping point rests on the shaping point it replaces (refinement per [product-development:DEC-006-shaping-a-product]).
- **What each finding judged:**
  - a research verdict judged the principle's or the factor's file;
  - an experience test, and each lean-business experiment linked to a principle use, tested that principle use's argument.
- **Over the content alone.** A fingerprint covers the content of the record it fingerprints: what the person wrote, and never the fingerprints, the confirmations, the who and when kept beside it, nor the file's schema binding. It is taken over a canonical form of that content, so a change of layout, key order or comments makes nothing need a look. The form carries a version, and the version fixes what each fingerprint covers. A shaping point's fingerprint covers its question, its latest state and that state's answer (refinement per [product-development:DEC-006-shaping-a-product]).
- **Where the canonical form lives.** The canonical form is the capability's own, its code kept in one place. It follows the JSON canonicalization standard (RFC 8785), with the capability's own normalisation of the content, such as dropping empty fields, kept as a step apart before it. Other capabilities keep canonical forms of their own, and whether the backbone offers one they share is a record of its own. While the shapes are provisional (point 13), changing to such a form ships no migration.
- **Needs a look.** A judgement whose fingerprint no longer matches what it rested on *needs a look*. The person looks and either edits the record, which writes its content and its fingerprints again, or confirms that it still holds, with a short reason, which the command records with who and when and the fingerprints taken again. Since a fingerprint never covers confirmations, only an edit makes what rests on the record need a look in turn.
- **A finding taken against an earlier version.** A verdict, a test or a linked experiment whose fingerprint no longer matches the record it judged counts for nothing toward support, and the status shows it apart, as taken against an earlier version. So of a principle use's tests and experiments, the latest that judged its argument as it now stands is the one that counts (DEC-001 point 5). The person may confirm that such a finding still holds, with a short reason, which takes its fingerprint again. A test's declaration stays locked: the fingerprint of the argument it tested is kept beside the declaration, not in it. Nothing rests on a finding, so this asks for no look at anything else.
- **Never on a findings file.** No judgement fingerprints a research file or a principle use's findings, so a new finding moves support and asks for no look.
- **Research against a principle reaches no principle use as a flag.** A study the person found against a principle changes only its research file. The status shows it beside each principle use of that principle for the person to judge (DEC-001 point 5), and no principle use is asked to be looked at again for it.

### 8. The product's context, its experience and its evidence

- **The intended experience** holds what the product means its people to feel, understand or be able to do, the interaction that brings it about, and the factors and principles it answers.
- **Each quality** holds one character or way of acting the product must have for that interaction.
- **Each factor other than a principle,** a change under way, a shift in what people do, or a condition that may not last, is judged for this product at this time, with a research file beside it holding the person's verdict on each study, as a principle's does (point 5). A factor that proves stable and general across products is a principle, and is recorded as one.
- **A factor's support** is worked out as a principle's is, *assumed* or *researched* (DEC-001 point 5), and shown by the status beside the choices that rest on it. It makes no choice *at risk*, which stays as DEC-001 point 5 defines it.
- **Evidence.** A study's record is kept in the evidence capability's own form (DEC-001 point 8): one evidence file in `principles/` for the principles' studies, and one in each product's folder for its factors' studies. Each folder is then its own scope, so its studies are added and resolved there, whatever evidence files a project keeps above the location ([evidence:DEC-002-evidence-record-schema]). A research file, and a research note, cites a study by its slug in the evidence file of the folder that holds what it serves, and a slug that names nothing there is an error.

### 9. A principle use and an experience test

- **A principle use** is two files sharing a name:
  - **its argument:** the principle it uses, and in this product's setting the mechanism through which its product choices work on people and the outcome expected (DEC-001 point 6). Which product choices act on people through it is worked out from the choices that name the principle use, never written in the argument, so adding a choice changes no argument;
  - **its findings:** the lean-business experiments the person linked to it, each named by the specification and the experiment's id there, with the fingerprint of the argument it tested. An experience test names the principle use it tests in its own file, so it is found from there and never listed twice.
- **An experience test** is one file, holding its declaration, the bar, the reason naming its principle use, and when the result is read (DEC-001 point 7), and, once it has run, what it measured. Once the person declares the test started, the command locks the declaration with a fingerprint of it, and an edit to it after is an error.
- **A linked experiment counts only from a committed specification.** The status reads a handed-over specification as the commit it runs on holds it, never from uncommitted files, and only in a version of the specification's structured file it knows (DEC-001 point 9). An experiment whose specification is uncommitted, missing or of an unknown version counts for nothing, and the status says why.

### 10. Stored, or worked out

- **A file stores what a person wrote or decided:** a principle, a verdict on a study, an argument, a link, the experience, a quality, a factor, a product choice and what it rests on, a declaration, what a test measured, a confirmation with its reason, a note set aside, an exploration (refinement per [product-development:DEC-005-field-exploration]), a shaping point and its states, a variation and its states, a split product's origin (refinement per [product-development:DEC-006-shaping-a-product]).
- **A research note stores what a researcher found** ([product-development:DEC-003-product-research] point 1). Nothing reads it as a judgement, and nothing is worked out from it but whether it waits.
- **Every judgement a command records says who made it and when,** so the data holds the order of judgements the readings rest on.
- **Worked out each time it is read, never stored:** a principle's, a factor's and a principle use's support, *at risk* (DEC-001 point 5), whether a test met its bar, which findings were taken against an earlier version, the choices that act through a principle use, what *needs a look* (point 7), whether a note waits ([product-development:DEC-003-product-research] point 3), the skeleton, and a variation's whole skeleton (refinement per [product-development:DEC-006-shaping-a-product]).

### 11. The check and the status

The capability's check is a member of validation (COR-055 point 3), each finding carrying a severity from the shared set (COR-055 point 4). It reads the files of the recorded location, and finds each file outside it that names a schema of the capability's data. This point holds every finding the check makes.
- **Errors:** a broken invariant the files can show, whether a command or a hand edit wrote them: a locked declaration edited, a file whose name and id differ, a reference that names nothing or reaches into another product, a research file or a research note citing a slug its folder's evidence file does not hold, a research note serving an id the location does not hold, an exploration naming a report or lead that does not resolve (refinement per [product-development:DEC-005-field-exploration]); a shaping point naming a variation, a shaping point it replaces, or an exploration or report the product does not hold; a shaping point of no variation naming one it replaces; a replacing shaping point naming itself or a point that is not the skeleton's; two replacing shaping points of one variation, not set aside, replacing the same point; a shaping point written to a variation after its fold-in or split (refinement per [product-development:DEC-006-shaping-a-product]).
- **Warnings:** a judgement that *needs a look*, a Markdown copy that differs from what it is generated from (refinement per [product-development:DEC-005-field-exploration]).
- **The status, never the check,** shows what is *at risk* (DEC-001 point 5), a factor's support, a study found against a principle beside its principle uses, findings taken against an earlier version, why a linked experiment counts for nothing, the research notes that wait, the reports that wait under their exploration (refinement per [product-development:DEC-005-field-exploration]), and the open shaping points of the skeleton and of each variation tried (refinement per [product-development:DEC-006-shaping-a-product]).

### 12. Others rest on a principle or a principle use through a kind of anchor

- **The files lie in no place of friction.** A data file is no artefact friction reads (COR-050 point 1), so the capability's records carry no anchors and owe no friction answers. Fingerprints keep their links among themselves (point 7).
- **A registered kind of anchor, for a principle and a principle use.** The capability registers an anchor kind (COR-050 point 2), as DEC-001 point 9 lets a page or an analysis artefact rest on a principle or a principle use. Its value is a principle's id, or a principle use's qualified id. Its resolver names the one file that holds the record's content: a principle's own file, never its research file, and a principle use's argument, never its findings. The resolver needs no network and changes nothing, as the kind's contract asks.
- **The commands write in one layout.** A command writes a file only when its content changes, and always in the same layout and key order, so running a command flags no page by itself.
- **What flags a page.** Friction compares the files the resolver names as stored, so any change of their bytes flags the pages on them: a principle's text, or a principle use's argument, and a confirmation that takes the argument's fingerprints again.
- **Where the capability is not installed,** a page's anchor of this kind has no resolver, and the checks report it so (COR-050 point 7).

### 13. Provisional shapes

These shapes are provisional until the capability's first release that is not a candidate (DEC-001 point 10). A change of shape, or of the canonical form, between candidates ships no migration, and a project trying a candidate moves its files by the change's notes. From that release on, a change of the canonical form, or a schema change that moves a covered field, takes the fingerprints again through the capability's migration, which first checks each under the form it was taken with and takes again only one that matches, as lean-business's does ([lean-business:DEC-002-lean-business-data-model] point 13).

## Rationale

**Why data files.** The capability works out support, *at risk* and what needs a look from its records, so they are data first. A schema can require each part, such as a principle's mechanism, where an empty section of a page would pass unnoticed. Commands that write every file keep each judgement on the person's word. And a product handed over from lean-business is read beside files of the same kind.

**Why one file for each thing that something else rests on.** A change shows only on what rests on the changed thing. Where twelve choices of a habit app lie in one file, rewriting why small wins work there would flag all twelve; with one file each, it flags the three that rest on it.

**Why argument apart from findings.** A finding moves support, and nothing built on the argument needs another look because of it. Kept together, each new verdict or test result would ask for a look at everything that rests on the record.

**Why fingerprints, not anchors.** Friction reads documents and collection entries, never a plain data file (COR-050 point 1). So the capability keeps what rests on what as lean-business does, by a fingerprint kept with each judgement. A fingerprint shows that something changed, and version control shows what. Like an anchor's revalidation, a confirmation records a short reason, so a look is never cleared blind. This is a mechanism of the capability's own, parallel to friction, pending a core answer for data files: its warnings come from validation of the files as they stand, and a person's confirmation in the data, where friction compares states at a change and a reviewer checks its answers.

**Why a finding stops counting when what it judged changes.** A verdict, a test or an experiment judged a principle or an argument as it then was. Support is worked out to stay true to the research and tests (DEC-001 point 5), so a finding about a meaning that no longer stands counts only once the person says it still holds.

**Why the choices of a principle use are worked out.** A choice already names the principle use it rests on. Storing the link again in the argument would make the two drift, or make each new choice an edit to the argument that flags every other choice.

**Why the experience rests on its context.** DEC-001 takes a stated experience as a hypothesis to check against the context once it is built. Resting the experience on the factors and principles it answers makes that check happen whenever one of them changes.

**Why shared principles and a folder for each product.** A principle holds across products, so writing it once keeps its research in one place for each product that uses it. A product's other factors are judged for its time and place: the café and the bicycle repair service may both rest on high rents in the city centre, and when rents fall, only the one still in the centre should be asked to look.

**Why the same layout for one product.** A second product moves nothing, and the commands, the check and the views work one way.

**Why an evidence file in each folder from its start.** The evidence capability adds a record to the scope the folder lies in, which may be a file above the location. An evidence file created with the folder, in a run the person is present for, fixes the scope from the start, so a principle's studies stay with the principles and a product's with its product.

**Why an id in the file.** A path changes when a file is moved or a library is shared. An id written in the file and referred to by every reference survives both.

**Why only a committed specification.** An uncommitted file can change without trace. A specification counts as the repository holds it, so two people reading the same commit work out the same support.

**What a page on a principle use costs.** A principle use's argument carries the fingerprints of what it rests on, so a page anchored on it is flagged when a confirmation takes those again, as well as when the argument's text changes. A confirmation follows a real change in what the principle use rests on, so such a flag is partly signal, and the page answers it as it answers any friction.

### Alternatives considered

- **Markdown files for principles and principle uses,** like decision records. Not taken. They read well, but the capability works out from them, and a schema checks a data file's parts where a page's sections go unchecked.
- **One file for a product, or one list of its choices.** Not taken. Any change would flag every choice in it.
- **A principle's verdicts, or a principle use's findings, in its own file.** Not taken. Each new verdict or result would ask for a look at everything resting on it.
- **A folder for each principle.** Not taken. A principle has two files, and a folder would add a level to every path for nothing. Folders may come if a principle gathers more files.
- **Factors other than principles shared at the top, like principles.** Not taken. A condition that changes would shift under every product at once, and one shared file would hold each product's own reading of it.
- **Principles inside each product's folder.** Not taken. The same principle would be copied with its research, and the copies would drift apart, against DEC-001's principle kept across products.
- **A single-product layout.** Not taken. A second product would move every file.
- **Two files for an experience test.** Not taken. Nothing rests on a test's declaration, and the lock already guards it.
- **The capability's records as artefacts with anchors,** through a document beside each data file holding its data in a sidecar (COR-063), or through a change to the core so a data file is an artefact. Not taken. The first would add a page beside each record that nobody reads, and the second changes what every component's artefacts are for one capability's needs.
- **An id worked out from the file's path.** Not taken. A move would change every reference.
- **A principle's id as a slug of its meaning,** such as `small-wins-build-habits`. Not taken. A principle's meaning is edited and its id never follows, so the slug drifts from what it names, and two repositories may choose the same slug for different principles.
- **A principle's id as an opaque code,** such as `pri-k3v9q2xa`. Not taken. It is unique everywhere with nothing to record, but tells a reader nothing, where an origin and a number read as a sequence from a named collection.
- **A plain number within the location,** such as `pri-007`, with no copy by hand until principles are shared. Not taken. A copy into a repository that holds its own `pri-007` is a duplicate, against DEC-001's requirement, and adding an origin later rewrites every reference and takes every fingerprint again.
- **A principle use's fingerprints and confirmations in a third file,** so the file a page anchors on holds content alone. Not taken. A third file for every principle use adds bookkeeping to every product, and a page flagged when a confirmation follows a change upstream is partly signal.
- **The canonical form taken from the backbone.** Not taken. The backbone offers none, and resting on a record not accepted would hold this one back; while the shapes are provisional, moving to a shared form costs nothing.
- **Findings that keep counting after what they judged changes.** Not taken. Support would stand on a meaning that is gone.
- **An evidence file started only by the first research save.** Not taken. A save with nobody present would fix the scope, and a project's evidence file above the location could take a product's studies before it.

## Implications

- **The capability ships** a schema for each kind of file, the commands that write them, the check, the status, the view that shows a record, the anchor kind and its resolver, each through its own change.
- **Its README** gives the layout, the file and folder names this record leaves to it, the ids' prefixes, and that each of `principles/` and a product's folder keeps an evidence file of its own.
- **Edits to DEC-001,** made in the same change as this record, on its acceptance:
  - **point 1,** in its first bullet, the line on a product choice, replaced by: "each *product choice*, naming the qualities it serves, the principle uses it rests on and the factors it answers (refinement per [product-development:DEC-002-product-data-model]);"
  - **point 5,** its opening line, "Support is worked out from what is attached, and nobody writes it.", replaced by: "Support is worked out from what is attached, and nobody writes it. A verdict, a test or an experiment taken against an earlier version of what it judged counts for nothing until the person confirms that it still holds, so the latest that judged what it serves as it now stands is the one that counts (refinement per [product-development:DEC-002-product-data-model] point 7)."
  - **point 6,** its first bullet, replaced by: "**its argument:** in this product's setting, the mechanism through which its product choices work on people, and the outcome expected. Which product choices act on people through it is worked out from the choices that name the principle use, never written in the argument (refinement per [product-development:DEC-002-product-data-model] point 9);"
  - **point 6,** its third bullet, replaced by: "**what it rests on:** its principle and the product's intended experience, each kept as a fingerprint, so a change to either asks for the principle use to be looked at again (refinement per [product-development:DEC-002-product-data-model] point 7);"
  - **point 9,** its fifth bullet, replaced by: "**Others rest on it.** A page or an analysis artefact may anchor on a principle or a principle use through the anchor kind the capability registers (COR-050 point 2; refinement per [product-development:DEC-002-product-data-model] point 12). The capability names none of them."
  - **point 9,** its sixth bullet, replaced by: "**Within one repository, by the person's choice.** A product keeps the principles it uses in its own repository, and a principle use names its principle there by its id, since the check resolves a reference only within the folder it validates (COR-029 point 3). A principle reaches another repository only as a copy, copied by hand or pulled whole from a component pinned to the repository that keeps it (COR-041). Whether to share principles that way is open, by a record of its own; a principle's id carries its origin, so a copy keeps its id (refinement per [product-development:DEC-002-product-data-model] point 6)."
  - **its rationale,** the paragraph "Why within one repository", replaced by: "**Why within one repository.** It is the simplest arrangement the check resolves with no further record, and the person's first product needs no more. Sharing principles across repositories as a synced library is open, by a record of its own, when several products want it (refinement per [product-development:DEC-002-product-data-model])."
  - **its Implications,** the bullet beginning "**Later records** decide its data", replaced by: "**[product-development:DEC-002-product-data-model] decides its data:** the places of the context, factors, principles, principle uses, the intended experience, qualities, product choices and experience tests; how evidence is kept for a factor; what rests on what, and whether research against a principle reaches its principle uses; a principle's identity, which depends neither on its path nor on its repository; and whether only a committed specification counts toward a principle use (refinement per [product-development:DEC-002-product-data-model]). Later records decide its research save, its researcher and the point that accepts researchers, and each part point 2 leaves for later, each before it is built."
- **No other accepted record is edited.**
