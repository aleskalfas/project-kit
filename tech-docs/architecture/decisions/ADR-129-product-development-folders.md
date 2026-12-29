---
id: ADR-129
title: Sort product-development's code into folders by what it is for
status: accepted
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
design-brief: true
nothing-to-carry-out:
  "8": "It names what is left out and commits nothing to build."
---

**In plain terms:** product-development's commands help a person shape a product. The code they share is 200 files in one folder, and the looks of its pages lie in others. This work sorts it all into folders by what it is for. It is for whoever builds or reviews the capability. Nothing changes for the person who uses it.

![Eight boxes in a stack, each using only those below it: pages on top, the last in the order, then application, sketches, real_use, pictures, research and records, and common, the first, at the bottom. Beside six of them stand the names of the folders inside.](ADR-129-product-development-folders-system.svg)

Blue marks the pages, whose place matters most (point 3).

- **Eight main folders in one order,** by two known strategies: package by feature, and layered architecture, where each layer uses only those below it. So a change to a page cannot break how a sketch is saved.
- **Folders inside them, by what each group of files does,** such as asking for a sketch or saving it. They are for finding things: they may need each other, except in `pages/`.
- **Code that joins two parts lies in the later folder,** so no two main folders need each other.
- **A page's code lies in `pages/`, last,** since pages show things from every other folder. It only draws, so a page can be drawn anew elsewhere.
- **A page's style lies beside its code,** and so does whatever else one part alone reads, so both are found together.
- **Files keep their names, and commands their place,** so each is found as today.
- **A test holds the order,** since a habit fades.
- **Two steps,** eleven repairs and then one move, so a fault is easy to place.

Accepted by the person alone ([software-engineering:DEC-020] point 5).

## Context

A *module* is one file of code, and it *uses* another when it calls on it. Two things are wrong today:

- **One part lies in several places.** Pictures have their code in one folder, the look of their page in a second and their limits in a third.
- **Nothing says what may use what.** So basic parts already lean on later ones: the code that saves any record knows every check there is.

## Decision

**The code product-development's commands share lies in eight main folders, by what it is for. They stand in one order, and each uses only itself and those before it.**

### How it works

Say the page of real use should tell when a café's espresso machine was last repaired.

1. Reading that from the person's files goes in `real_use/places/`.
2. Writing it on the page goes in `pages/places/`, and so does its look.
3. Should the code in `real_use/` ask the page for words, the test fails and names both files.
4. Later the page of pictures tells it too. Then that piece moves to `pages/blocks/` (ADR-128 point 4).

### 1. Eight main folders in one order

| Main folder | What it holds | Folders inside |
| --- | --- | --- |
| `common/` | reading, writing and numbering files, and where each file lies | |
| `records/` | what a person writes down, such as principles and choices, and how each is saved and confirmed | `shaping/`, `elements/` |
| `research/` | research notes and reports | |
| `pictures/` | finding a picture, looking at it, and its rights | `taking/`, `looking/` |
| `real_use/` | places where things are used, and the models found there | `places/`, `models/` |
| `sketches/` | asking for a sketch, checking and saving it, and the drawings kept from it | `requests/`, `saving/`, `kept_views/`, `checks/`, `opening/` |
| `application/` | what combines several parts, sketches among them, to do one job, such as the full check, and builds no page a person opens | `status/`, `second_look/`, `explorer/` |
| `pages/` | each page a person opens | `base/`, `blocks/`, `pictures/`, `places/`, `explorer/` |

`pages/` is the presentation layer, `application/` the application layer, the features between are the domain, and `common/` what all share.

**Inside a main folder,** files that do one job together get a folder, and what all its folders need lies directly in it. So does a single file until a second joins. Inner folders may use each other, as shaping and elements do, except in `pages/`.

**`common/` knows only a record's name, its place and which others it names.** Help that knows more lies in the first folder that needs it.

Chosen over folders by kind of code, such as all checks, where one change crosses every folder.

### 2. Code that joins two parts lies in the later folder

- **Which models a picture shows** joins pictures and models, so it lies in `real_use/`, as does reading back a report's pictures.
- **Which pictures may be looked at again** asks the sketches too, since one may rest on a picture. So it lies in `application/`.
- **Whether a record changed since a person judged it** is worked out in one place, which reads shaping and elements too. So both lie in `records/`.

Chosen over letting two folders use each other, where a change to either may break both.

### 3. Pages come last

`pages/` holds ADR-128's three layers: `base/`, `blocks/` and a folder for each page. A page never uses another page's folder. A saved sketch's page is part of the sketch, so its code stays in `sketches/`.

**A page only draws.** It reads none of the person's files and works out nothing about the product.

Chosen over a page beside its subject. The page of pictures says what a lever was for in a café, and the page of real use shows pictures, so `pictures/` and `real_use/` would need each other.

### 4. What belongs together lies together

**A style, a script, a list of limits or a sample drawing lies beside the module it serves.** So the capability's top folders `pages/`, `explorer/` and `sketching/` go. What is found from outside by its place stays: the commands, data shapes, skills, agents and permissions.

- **One exception:** `base/` reads the style of every block in `blocks/`, a later folder, so that no page forgets one (ADR-128).
- **`redraw.py` stays in the top folder `pictures/`.** Moving it could ask a person to install its library again.

Chosen over folders of the same names beside the code, which keep each part in two places.

### 5. Names and commands stay

- **A module keeps its name,** so `sketches/checks/` holds `sketch_checks.py`. Several files called `checks.py` would be hard to tell apart.
- **The commands stay in one folder,** since each is started alone.

### 6. A test holds the order

It fails where a module uses a later main folder or another page's, lies in no folder, or shares a name, and where a page reads the person's files. The commands may use every folder.

Chosen over a written rule alone, which nobody notices breaking.

### 7. Two steps

1. **Eleven repairs, nothing moved yet.** Most turn round a wrong use. For one, the command will hand the full check to the code that saves a record, and nothing is saved without one.
2. **One move,** by a small program that changes only the lines naming a module or a file.

Both wait until the changes already open to these files have landed.

Chosen over one folder at a time, which edits the same lines repeatedly, and over moving first, which must excuse wrong uses meanwhile.

### 8. What is left out

- **What the code does.** No large file is split, and no page changes.
- **Other capabilities,** which keep one flat folder.
- **A hub or menu.** pkit may later offer a shared one, and these pages would then be drawn anew for it.

## Rationale

**The risks:**

- **The move breaks something unseen.** All tests run before and after, and each page built from samples must stay the same.
- **`common/` or `application/` becomes a new heap.** Point 1 says what may enter each, and a reviewer judges it.
- **A new part fits no place in the order.** Then this record is edited first.

## Implications

- **It lands no earlier than ADR-128,** whose folders it moves.
- **No accepted record asks for one flat folder.**
- **It edits one accepted record, ADR-128,** whose design stands: its three layers, its names of styles, how a page's style reaches the base, and its steps. Only where files lie changes, in its Implications, each with *(refinement per ADR-129)*:
  - "Where the parts live" says: the base's module and style lie in `pages/base/`, each subject block's module and style in `pages/blocks/`, and each page's own in that page's folder, the explorer's among them. A saved sketch's style, `page.css`, stays as it is and lies in `sketches/saving/`.
  - The bullet on point 5 says that `sketch_view_names.py` lies in `sketches/checks/`, in place of "where it stands".
  - The bullet on the capability's README says that it names the folders of the shared code, in place of the folder `pages/`.
- **All eight main folders lie in the capability's `scripts/_lib/`.** Directly in it stay only its `__init__.py`, which names the folders in their order, and `backbone.py`. The test helpers all capabilities share find that module by its exact name, so point 6's test lets these two lie outside a folder.
- **Each folder has an `__init__.py` of its own,** which the test does not count as a shared name. A folder may carry a module's name, as `sketches/` holds `sketches.py`, `kept_views/` holds `kept_views.py`, and `application/checks.py` stands beside `sketches/checks/`.
- **What lies where, beyond the table:**
  - What the check finds broken in a record lies with that record, as `sketch_request_checks.py` in `requests/`, `kept_view_checks.py` in `kept_views/` and `sketch_saved_checks.py` in `saving/`. The folder `sketches/checks/` holds one job, judging a page a sketcher hands in, and `opening/` opens that page in a browser.
  - `pictures/taking/` gets a picture from the web, and `pictures/looking/` has an agent look at it. The limits of both lie directly in `pictures/`.
  - `application/status/` works out where a person stands and what needs a look: `looks.py` and `record_lines.py`. `application/second_look/` says which pictures may be looked at once more, and keeps their new words until the person's yes: `second_looks.py` and `waiting_descriptions.py`. Directly in `application/` lie `checks.py`, `splitting.py`, which works out what a variation takes along as it becomes a product of its own, and the new module that starts each command.
  - `application/explorer/` collects what the explorer shows and hands it over as one document: `explorer_document.py`, `explorer_sketches.py`, `explorer_history.py`, `explorer_views.py`, `explorer_names.py` and `explorer_frames.py`. It lies in `application/`, since it also tells what needs a look anywhere. The small page a view plays in is of a sketch's kind, so it is made here and handed over with the rest. Only `explorer_page.py` and `explorer_parts.py`, which draw, lie in `pages/explorer/`.
  - A new kind of record adds its name and its place in `common/`, so such a change always edits `ids.py` and `layout.py`.
- **The eleven repairs,** each with what settles it:
  - *Saving a record knows the full check.* What a command runs with, `Context`, gains the check as a field that is required and has no default. So a command that lacks it fails as it starts, and no write skips the check, as none can today. A new module in `application/` starts each command and hands the check in. This is the widest repair: it changes the last line of every command but the check's own. It also changes `models_draft.py` and `place_draft.py`, which hold a draft to the check with no context today, and the two test files that build a context by hand, `product_development_world.py` and `test_product_development_check.py`. A test shows that a write without the check is refused.
  - *Saving a record knows the readable copy of a report.* That half moves to the copies in `research/`, and the half for shaping stays in `records/`.
  - *A fingerprint, which tells that a record changed, knows kept drawings.* What it covers of one moves beside what it covers of the other records.
  - *The check of shaping asks the research notes* whether a report answers one of the product's explorations. That question is only about which record names which, so it moves to `model.py` in `common/`, which reads the person's files.
  - *The lines on a shaping point ask what needs a look anywhere.* The half that concerns a written record moves to `records/`, and the half on drawings stays in `application/`.
  - *Seven modules take one counting helper from the lists of everything.* It moves to `common/`.
  - *Three modules take the helpers that tidy a line of text from the copies of reports.* They move to `common/`, beside the counting one.
  - *The lines on an element list its sketch requests.* Those lines move to `sketches/`, and the command that shows an element puts them in the same place.
  - *The copies of reports take one name from the pictures.* It moves to `research/`, beside the other names of what a report keeps.
  - *What collects for the explorer takes a script, `relay.js`, through the explorer's page.* `explorer_frames.py`, the only one that uses the script, reads it itself, and the move lays the script beside it.
  - *Two pages work something out.* Which sentences of a report cite a picture's page moves from `pictures_page.py` to `kept_pictures.py`, and which ties between models stand moves from `model_section.py` to `field_models.py`. The command of the page of real use asks `things_at_places.py` which pictures to collect, no longer the page.
- **Inside `pages/`** the order is `base/`, then `blocks/`, then the pages, and the test holds it. The module that writes any page to the computer and opens it, `person_page.py`, lies directly in `pages/`.
- **That a page only draws** is tested in two ways. No module in `pages/` but `person_page.py` may use `model.py`, which reads the person's files, or `acting.py`, which knows where they lie. And each page is drawn from samples once more after the files its data came from are gone, and must be the same. Neither test sees a page work something out, so a reviewer judges that.
- **A file read by its place** is found from the module beside it, never by counting folders upwards.
  - A page reads its own style from beside itself and hands the text to the base. Today it gives the base a path from the capability's top.
  - The base reads all of `blocks/` without knowing any block's name. The test reads only what modules use, so it does not see this exception, and a comment beside that line names point 4.
- **`redraw.py`** is found by one path from `_lib/__init__.py`, and is still started as a program of its own, never used as a module. `uv` installs its library on the person's yes and later runs it with no network. Whether `uv` keeps that library by the program's path was not measured. The file stays where it is, so nothing depends on the answer.
- **What names these files changes with the move:**
  - the capability's README, whose anchors take one pattern for all of the shared code in place of five and keep the one for `redraw.py`'s folder, and whose list of folders and mentions of single files follow
  - the sketcher's definition and its deployed copy, since that agent reads the limits of a sketch by their path
  - the help texts in `package.yaml` and the description in `pictures-yes.schema.json` that name the limits of a picture
  - no permission, since those name commands and never files
- **The tests stay in the project's folder of tests,** with every other capability's, and go on asking for a module by its bare name. One helper of product-development's tests turns that name into its folder. It serves the tests' shared list of modules and each test file that loads a module itself, such as those of the browser, of fetching and of redrawing. The loader all capabilities share stays as it is. The few tests that read a style or a script by its place follow the move.
- **A migration comes with the move,** as every move of shipped files needs one (COR-010). The refresh that brings a new version already removes what the capability no longer ships, so the migration normally finds nothing. It is kept small: from a fixed list, it removes each old file whose new place holds the module or file, and then the old folders that are empty. Running it again does nothing.
- **Papers:** the first step is an inner change with no changeset. The second takes one, since shipped files move. It says that no command behaves differently and no page changes, and that some help texts name a new path.
- **The list of which module goes where,** its inner folder included, comes with the first step, and so does the program. The test reads the list until the move, and the folders themselves after.
- **A branch still open at the move** first takes in the first step, which brings it the program and the list. It adds its own new modules to the list, runs the program on itself, and then takes in the move. The program and the list stay until the last such branch has landed, and a small change then removes both. The Task of the move lists the changes both steps wait for, and the program runs on the newest code just before the move lands.
