---
name: visual-author
description: Draw a piece of visual work with the visual-communication capability. Start a figure, a presentation or a web page by bringing its libraries with `pkit visual add`, or starting the project's own under an owner with `pkit visual start`, and stamping its `piece.yaml`, its content and its brief with `pkit visual new`, choosing the top, the brand, the notation, the languages, the modes and the exports, each library by its place, such as `standard/parts/card`, then filling in what each page shows, what it must show and why it is designed so. Then work the build loop until the piece reads, through `pkit visual render`, `pkit visual check`, `pkit visual look` and `pkit visual pages`, mending the content first, then a local component, then a library. Composite skill per COR-020, with one sub-procedure for starting a piece and one for the build loop. Use when starting a piece, or when building, mending or reading one the project holds.
metadata:
  wraps_commands:
    - pkit visual add
    - pkit visual start
    - pkit visual owners
    - pkit visual move
    - pkit visual new
    - pkit visual status
    - pkit visual render
    - pkit visual check
    - pkit visual look
    - pkit visual pages
    - pkit visual intent
    - pkit visual release
    - pkit validate
composes:
  - piece.md
  - build-loop.md
gates:
  - COR-020
  - COR-055
reads:
  paths:
    - .pkit/capabilities/visual-communication/decisions/DEC-001-visual-communication-discipline.md
    - .pkit/capabilities/visual-communication/decisions/DEC-002-files-and-validation.md
    - .pkit/capabilities/visual-communication/decisions/DEC-003-change-over-time.md
    - .pkit/capabilities/visual-communication/decisions/DEC-005-engine-and-plugins.md
    - .pkit/capabilities/visual-communication/decisions/DEC-015-viewing-step-and-reviewer.md
    - .pkit/capabilities/visual-communication/decisions/DEC-020-html-page-drawing.md
    - .pkit/capabilities/visual-communication/decisions/DEC-024-outside-programs-sandbox.md
    - .pkit/capabilities/visual-communication/decisions/DEC-029-piece-brief.md
    - .pkit/capabilities/visual-communication/decisions/DEC-030-design-agents.md
    - .pkit/capabilities/visual-communication/decisions/DEC-045-svg-reads-cover-and-cut.md
    - .pkit/capabilities/visual-communication/decisions/DEC-054-html-reads-islands.md
    - .pkit/capabilities/visual-communication/decisions/DEC-070-ship-call-and-one-round.md
    - .pkit/capabilities/visual-communication/decisions/DEC-071-sketch-and-rebuild.md
    - .pkit/capabilities/visual-communication/decisions/DEC-083-variants-and-rounds.md
    - .pkit/capabilities/visual-communication/decisions/DEC-089-hand-off-to-code.md
    - .pkit/capabilities/visual-communication/decisions/DEC-090-new-piece-to-designer.md
    - .pkit/capabilities/visual-communication/decisions/DEC-092-catalogue-of-cases.md
    - .pkit/capabilities/visual-communication/decisions/DEC-096-finish-and-wishes.md
    - .pkit/capabilities/visual-communication/README.md
    - .pkit/capabilities/visual-communication/files.md
    - .pkit/capabilities/visual-communication/components.md
    - .pkit/capabilities/visual-communication/outputs.md
    - .pkit/capabilities/visual-communication/checks.md
    - .pkit/capabilities/visual-communication/libraries/starter/README.md
---

# Drawing a piece

This is the **visual-communication** capability's skill for whoever draws a piece: a person, or an agent working for one, such as the capability's designer, `graphic-designer`. A *piece* is one finished item of visual work, such as a figure or a presentation.

- **The commands own what they write:** a copy of a library, the location, a new piece's first files, the lock, the findings record, the previews and the images.
- **This skill owns the choices:** which top, which brand, what the content says, what the brief asks, what to read, what to mend, and when to stop.

`pkit visual new` stamps a piece's first files, from the choices you give it. From then on, you write its `piece.yaml`, its content and its brief, and the commands read them: no command changes its content or what its brief says.

The rule is [visual-communication:DEC-001-visual-communication-discipline]: content and look are data, and renderers only project them. How the files are kept and judged is [visual-communication:DEC-002-files-and-validation], how a lock moves is [visual-communication:DEC-003-change-over-time], and what a component may hold is [visual-communication:DEC-005-engine-and-plugins]. What a piece's brief holds is [visual-communication:DEC-029-piece-brief]. How the designer turns a brief into a piece, and how the reviewer judges drawn pages against faults, rules and the brief, is [visual-communication:DEC-030-design-agents]. That the person makes the call on whether a piece ships is [visual-communication:DEC-070-ship-call-and-one-round]. That the designer starts a new presentation, or one redesigned whole, from a sketch drawn unguided outside the engine, and rebuilds it as the piece, is [visual-communication:DEC-071-sketch-and-rebuild]. That the designer draws variants of an open choice for the person to choose among, two or three sketches among them, and that the person steers its rounds of mends until the ship call, is [visual-communication:DEC-083-variants-and-rounds]. That an agent drawing a piece hands a new piece, or a page or part in a new form, to the designer before it builds anything is [visual-communication:DEC-090-new-piece-to-designer]. How drawn pages are seen is [visual-communication:DEC-015-viewing-step-and-reviewer]. Where a sandbox stops the browser that draws them, [visual-communication:DEC-024-outside-programs-sandbox] says how you go on.

Every command is under [Commands](../../README.md#commands) in the capability's README. Each file is in [The files of the visual work](../../files.md), each finding in [What the check reports](../../checks.md).

## Acceptance gate

Verify each record in `gates:` is `accepted`. Halt if any is `proposed` or `superseded`.

- **COR-020**: the composite folder form this skill follows.
- **COR-055**: validation is one check that installed components join. The capability's check is one of its members.

## Pick the operation

| You want to | Sub-procedure | Commands |
|---|---|---|
| As an agent drawing for a person, have a new piece, or a page or part in a new form, designed: hand it to `graphic-designer` before you build anything, save the cases `piece.md` lists as needing no hand-off | `piece.md`, its opening | None: you start the designer, or ask whoever dispatched you to |
| Start a piece: bring its libraries, stamp its files, fill its content and its brief, draw it once | `piece.md` | `pkit visual add <library>`, `pkit visual new <piece>`, `pkit visual render <piece>` |
| Build a piece that holds a lock: draw it, judge it, read it and mend it, until it can stop | `build-loop.md` | `pkit visual render <piece>`, `pkit visual check <piece>`, `pkit visual pages <piece>`, `pkit visual look <piece>` |

Open the matching sub-procedure in this folder and follow it. The framing below applies to both.

## Shared framing

- **Where the work lies.** `pkit visual status` shows the location and each piece, with its state and its lock. It writes nothing. Run it first in a project you do not know.
- **Where to run a command.** Every command runs from anywhere in the project.
- **Where the libraries lie.** The library folder keeps them by owner and kind: each owner's folder holds its libraries under the words `foundations`, `brand`, `notation` and `parts`, and may hold owners. The capability's own lie under `standard`. A library's *place* is its owners, then its kind word, such as `standard/parts` for the starter. `pkit visual owners` lists the owners as a tree, each library with its place and its name. `pkit visual start <place>` starts a library of the project's own, and `pkit visual move <source> <target>` moves a library or an owner, keeping its name ([The library folder](../../files.md#the-library-folder)).
- **A part by its place.** A piece names a part by its place, such as `standard/parts/card`, and its top, brand and notations so too. A two-segment reference, such as `starter/card`, still reads by the library's name. The lock keeps the library's name, and every message names both ([A part by its place](../../components.md#a-part-by-its-place)).
- **The house style first.** Before you mend a piece, or add a page that reuses a layout, read `house-style.yaml` in the folder of the brand the piece draws in: its finish, the person's wishes and how the brand draws. `build-loop.md` opens by saying how you follow it.
- **A refused command** prints `error: …` and exits 1, and it has written nothing. Mend what it names, and run it again.
- **What stays local.** The previews and the images lie in the clone's local folder, and no commit holds them ([The clone's local folder](../../files.md#the-clones-local-folder)).
- **Who designs.** This skill walks the commands, for anyone. An agent drawing a piece for a person hands a new piece, or a page or part in a new form, to `graphic-designer` first, as `piece.md` opens by saying, save the cases it lists as needing no hand-off, such as a new catalogue under a brand whose values go to code as tokens. `graphic-designer` follows the skill as a person does, and adds a designer's method: it names the content's structure before it chooses a form, and writes the reason for each choice into the brief. Where a choice of form or of a brand is open, it draws two or three variants for you to choose among ([Variants](../../README.md#variants)). `build-loop.md` says when to hand it a page already built ([The designer](../../README.md#the-designer)).
- **Sketches first, where the designer starts a presentation.** A new presentation the designer designs, or one it redesigns whole, starts with two or three sketches of every page, unless you have it skip them. `graphic-sketcher` draws them outside the engine, from the piece's words, its takeaways and where it is shown alone. You choose one, and the designer rebuilds it as the piece, by these steps. A piece of another kind starts with sketches only where you ask for them. `piece.md` says what the rebuild takes from the sketch, and `build-loop.md` what you are handed with it ([The sketch](../../README.md#the-sketch)).
- **What this skill leaves out.** A piece that is drawn and read goes on to `pkit visual export`, under [Commands](../../README.md#commands). A brand of the project's own is under [Brands](../../files.md#brands).
