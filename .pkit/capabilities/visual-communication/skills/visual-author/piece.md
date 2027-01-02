# Starting a piece

A piece is a folder under the location's `pieces/`. It holds `piece.yaml`, which says what the piece is, and a content file for each language, which says what it shows ([A piece](../../files.md#a-piece)). It may keep a brief too, which says what the piece must show and why its design is as it is ([The brief](../../files.md#the-brief)). You bring its libraries first, stamp its files with `pkit visual new`, fill them, and let the first render write the lock.

**An agent hands a new piece to the designer first.** Where you are an agent drawing a piece for a person, and not `graphic-designer` itself, start `graphic-designer` before you build anything, and take none of the steps below yourself ([visual-communication:DEC-090-new-piece-to-designer] point 1; [The designer](../../README.md#the-designer)). A person drawing by hand builds as they choose.
- **When.** A new piece; a new page or part that is not another use of a layout or a component the piece already draws; a page or part the person asks to have drawn again rather than mended; a piece redesigned whole. Until the hand-off, choose nothing of its design, such as its brand or a page's form, and write none of its files.
- **Not when.** A mend, which leaves the form as it stands; a change to words, facts or translations that leaves the layout as it is; a new page that reuses a layout the piece draws; a new catalogue under the brand whose values go to code as tokens, since its top gives its form ([visual-communication:DEC-089-hand-off-to-code] point 3; [visual-communication:DEC-092-catalogue-of-cases] point 6). Build these yourself, by these steps and the build loop.
- **What you hand it.** The request as it reached you, the person's words quoted where you have them, the facts you were given, and the piece where it exists. Between the person and the designer, relay each side's words whole, and add no choice of your own.
- **The ways out.** Build it yourself only where the project switched the designer off with an empty grant, or the person asks you to draw it yourself, in their own message or quoted word for word.
- **Where you cannot start it,** ask whoever dispatched you to, or the person where they started you, handing them the same. A builder dispatched on one task of a batch hands its task back with the piece unbuilt, naming the designer as needed. Build nothing meanwhile (DEC-090 point 2).

**A piece rebuilt from a sketch** starts by these steps too, once `graphic-sketcher` has drawn two or three sketches and the person has chosen one ([The sketch](../../README.md#the-sketch)):
- **Its words** come from the asker's text, or from the content of a piece redesigned whole, and never from the sketch. They go into the content in step 5, then into every language.
- **Its form is the sketch's.** The designer keeps each page's structure, its form and the visual variables that carry it, its hierarchy and its arrangement, unless the sketch's form bends the content's meaning. It takes type, colour and space from the brand's roles that do the sketch's choices' job where the piece is shown, and writes no raw value.
- **A stand-in.** Where the brand, the engine or a library cannot draw a part as the sketch does, the designer draws the nearest that keeps the part's meaning, and sends the lack, as a request or a need, to whoever can meet it. The brief's reason for that part names the lack and who can meet it, in step 4.

## 1. Bring the libraries

`pkit visual add <library>` copies a library the capability ships into the location's library folder, at its place under the owner `standard`, and lists it in `libraries/libraries.yaml`. A piece reads a library from that folder alone, so bring each one it needs.

| Library | Its place | Bring it when |
|---|---|---|
| `foundations` | `standard/foundations` | Always, first. Every piece's lock names it, and it holds the tops. |
| `neutral` | `standard/brand` | The piece needs a brand, and the library folder holds none. |
| `starter` | `standard/parts` | The content will draw a pattern or a block of the starter. |

```
pkit visual add foundations
pkit visual add neutral
pkit visual add starter
```

- **The location.** The first command that writes records the location in the capability's configuration. With none recorded, it takes `visual/` at the repository's top.
- **Another folder.** `--location <path>` names it, on that first command. Once a location is recorded, a command refuses a `--location` that names another folder ([How a command finds it](../../files.md#how-a-command-finds-it)).
- **A folder in the way.** Where `visual/` already holds other files, the command refuses and names it. Name another folder.

A copy is the project's file, and you never edit it ([What the location holds](../../files.md#what-the-location-holds)).

**A library of the project's own,** such as its brand, is started with `pkit visual start <place>`, under an owner of the project's, such as `acme/brand`. It makes the owner where it is new, writes the library's first version, not released, and lists it. `pkit visual owners` lists the owners the library folder holds, as a tree, so start under the one the project keeps its libraries under. `pkit visual move <source> <target>` moves a library or an owner to another place, and keeps its name, so no lock changes ([The library folder](../../files.md#the-library-folder)).

**A brand of the project's own starts from the brand's brief.** Before a brand you start is drawn, or one is changed as a whole, the person who will choose among its variants gives the brand's brief: who the pieces it dresses are for, a few words for how it should feel, and any brands they admire or dislike. Write their words, as they said them, with no sample words offered first, into `brand-brief.yaml` in the brand's version folder, beside its `library.yaml`. Then draw two or three variants of the brand to answer them, each another character, and write the person's choice into the same file once they choose. The person may decline any part, in their own words, which the file keeps. No command writes it, and no review reads it ([A brand's brief](../../files.md#a-brands-brief); [Variants](../../README.md#variants)).

**Then the person chooses its finish,** before the variants are drawn: `flat`, `quiet` or `full`. It goes into the brand's *house style*, `house-style.yaml` in the brand's folder, beside its version folders, with the person's wishes about the look and how the brand draws. Where they choose none, the brand takes the finish of the nearest brand above it, and otherwise `quiet` ([A brand's house style](../../files.md#a-brands-house-style)).

## 2. Choose what the piece is

Name the piece first. Its name takes the name shape, such as `first-talk`, and its folder is `pieces/<piece>/` ([Shapes](../../files.md#shapes)).

Then choose each field of `piece.yaml`. Each is a flag of `pkit visual new` in step 3. Name a library by its place, such as `standard/foundations`. A reference by name, such as `foundations/deck`, still reads ([A part by its place](../../components.md#a-part-by-its-place)).

| Field | How to choose |
|---|---|
| `top` | `standard/foundations/deck` for a presentation, one page for each slide. `standard/foundations/figure` for a figure in a documentation page, one page alone. `standard/foundations/site` for a web page, or a portal of several pages. |
| `brand` | `standard/brand`, the neutral brand, or the place of a brand the library folder already holds, such as `acme/brand`. A brand gives every value the piece draws in. |
| `notations` | Leave it out unless the content names concepts. No notation ships, so name only one the library folder holds, by its place, such as `acme/notation` ([Notations](../../files.md#notations)). |
| `languages` | The first is the source language, such as `[en]`. Each language needs its content file. |
| `audience` | Who the piece is for, in one sentence. Name the reader and what they already know, since the build loop reads the pages as that reader does. |
| `shown` | Where the piece is shown, in words: the place and the medium. |
| `media` | The media it is shown in, beside `shown`, from three words: `screen`, a screen at hand; `room`, a screen read from across a room; `paper`, a printed page. A check fails a text smaller than its top allows in a medium that shows it, and states as a fact where it measured none, such as for a piece that names no medium. Name them alone, such as `[room]`, where each medium shows every size the piece is drawn at. Or name the sizes each shows, such as `{screen: [desktop], room: [projector]}` for a deck read on a laptop and projected, so each size is held to the medium it is shown in ([`piece.yaml`](../../files.md#pieceyaml)). Keep it in agreement with `shown`. |
| `explains` | `true` where the piece explains, rather than only shows. A figure of how parts relate explains. A title page only shows. |
| `exports` | The formats an export makes. `pdf` makes one file for each language and combination of modes, which suits a presentation. `svg` makes one file for each page, which suits a figure. `html` makes a page file a browser opens, which suits a web page. `[]` makes none yet. |
| `state` | `draft`. A draft's lock moves at each render. |
| `modes` | Leave it out to draw each axis in its default. Name an axis to draw more, such as `colour-scheme: [light, dark]` ([Axes and modes](../../files.md#axes-and-modes)). A web page names the sizes it is shown at, such as `device: [desktop, tablet, phone]`, and the brand gives each size. Each combination adds a drawing to read, so name only what the piece is shown in. |

**A web page** is a site of one page, and a portal is a site of several. Its content holds its pages under `pages`, each naming the layout `standard` and filling its slot `main`. The site's `header` and `footer` are optional. Each is written once, and every page takes it. Each page is as wide as its size, and as tall as its content. The site and the axis `device` come with the foundations' version 1.1.0 ([The foundations](../../files.md#the-foundations)).

The command writes `state: draft`, and no `lock`: the first render writes it. Add no `pinned` either, since a pinned draft with no lock is refused.

## 3. Stamp the piece

`pkit visual new <piece>` writes the piece's folder, `pieces/<piece>/`, from your choices. For the piece `first-talk`:

```
pkit visual new first-talk --top standard/foundations/deck --brand standard/brand --language en --audience "New members of the team, who have not seen the project yet." --shown "On a screen seen from across the room, at the team's weekly meeting." --medium room --explains --export pdf --mode colour-scheme=light,dark
```

| Field | Flag |
|---|---|
| `top`, `brand` | `--top <place>/<component>`, `--brand <place>` |
| `notations` | `--notation <place>`, once for each |
| `languages` | `--language <language>`, once for each, the source language first |
| `audience`, `shown` | `--audience <text>`, `--shown <text>` |
| `media` | `--medium <medium>`, once for each; or `--medium <medium>=<size>,<size>`, once for each, to name the sizes each shows |
| `explains` | `--explains` for `true`. Leave it out for `false`. |
| `exports` | `--export <format>`, once for each. Leave it out for `[]`. |
| `modes` | `--mode <axis>=<mode>,<mode>`, once for each axis |

It writes three kinds of file, and never writes over one ([A piece](../../files.md#a-piece)):

- **`piece.yaml`,** opening with the binding that every file of the capability's format carries ([The binding](../../files.md#the-binding)). For `first-talk`:

```yaml
pkit_schema: visual-communication:piece
schema_version: 1
top: standard/foundations/deck
brand: standard/brand
languages: [en]
audience: "New members of the team, who have not seen the project yet."
shown: "On a screen seen from across the room, at the team's weekly meeting."
media: [room]
explains: true
exports: [pdf]
state: draft
modes:
  colour-scheme: [light, dark]
```

- **A content file for each language,** holding each field of the top it can leave empty, empty; a field of another type, such as a number, is left out. A deck's or a site's pages are one page, in the top's first layout, with each of its slots empty. You fill it in step 5.
- **`brief.yaml`,** holding its binding and nothing else. You fill it in step 4.

It refuses, and writes nothing, where:

| It says | Do |
|---|---|
| The name is taken | Name the piece another. |
| A name is not a piece's name | Name it with the name shape, such as `first-talk`. |
| The location holds no version of a library | Run `pkit visual add <library>`, or name a library the location holds. |
| A file would not hold its schema | Mend the flag it names. |

## 4. Fill the brief

The brief, `pieces/<piece>/brief.yaml`, is written for whoever makes or reviews the piece, and no reader sees it ([The brief](../../files.md#the-brief)). It keeps what the content does not: what each picture must make visible, and why the design is as it is. So a reviewer can fail a page that loses the point, and a later designer can change one choice without breaking another.

- **When to fill it.** Fill it for a piece that explains, or whose pictures carry an order, a flow or a grouping a reader must see. A quick figure needs none: leave the brief as stamped, or remove it. Nothing that draws or checks a piece needs one.
- **The intent first, from whoever asks.** Before you design, write the `goals` and the `relations` from what whoever asked for the piece says, and show them to that person. A relation says in words what a picture must make visible between its parts, such as levels that each rest on the one below. A goal says what the audience must be able to do after the piece. Where the relations give no order in which a page explains, you may propose one from the page's lead or its takeaway, and write it as a relation once whoever asked confirms it.
- **A part for each page.** `piece` holds what concerns the whole piece, and `pages` a part for each page, keyed by the page's id in the content. A page's part names a page the content holds. Until you start a page in step 5, write its intent under `piece`, and move it under `pages` once the page has its id. A figure keeps all of its brief under `piece`.
- **A takeaway only where the page has no lead.** Where the page's content states its point, such as a slide's `lead`, that is its takeaway, and the brief does not repeat it. A cover often has none.
- **The reasons as you design.** Write each reason as you make the choice it explains, in step 5 and in the build loop. List them in the order the choices are made: `structure`, `form`, `hierarchy`, `type`, `colour`, `space`. Each names the principle it rests on, by its name and its source. A reason with no principle is taste, which nobody can judge. In a piece rebuilt from a sketch, the reasons cover the choices kept from the sketch too, and the reason for a part drawn as a stand-in names besides what lacks it and who can meet that lack.
- **Words, ids and key paths alone.** A key path names a part of the content as a tie's end does, by the keys and ids that lead to it, each item of a list by its id: from the page in a page's part, as `lead`, and from the content's top in the piece's part, as `slides[parts].visual.items[brand]`. Write no value, no layout and no text the content shows. A brand's values and a component's look are theirs, and a requirement for more than this piece is a rule.
- **Its binding,** `pkit_schema: visual-communication:brief` and `schema_version: 1`, opens it, as every file of the capability's format.

The brief of the deck in step 5, once its pages hold their ids:

```yaml
pkit_schema: visual-communication:brief
schema_version: 1
piece:
  goals:
    - A new member of the team can name the three parts of a piece, and what each is for.
pages:
  parts:
    relations:
      - text: The three parts are kinds of one thing side by side, none ranked above the others.
        relates: [visual.items]
    reasons:
      - aspect: structure
        about: visual.items
        text: The parts are three kinds of one thing, with no order among them.
        principle:
          name: Categorical and ordered attributes
          source: Tamara Munzner, Visualization Analysis and Design
      - aspect: form
        about: visual.items
        text: Items of one size and one colour, so that no part reads as more than another.
        principle:
          name: Ordered visual variables
          source: Jacques Bertin, Semiology of Graphics
```

The slide `parts` states its point in its `lead`, so its part holds no takeaway.

No command changes what the brief says, and nothing that draws the piece reads it. The check fails a page or a key path it names that the content does not hold: an id you renamed in the content leaves it naming what is gone ([The brief](../../checks.md#the-brief)).

## 5. Fill the content

Fill `pieces/<piece>/content.<language>.yaml` for each language. The command wrote each with the top's fields, empty. The content says what the piece shows, and names no position, size, colour or font ([Content files](../../files.md#content-files)).

- **What it may hold.** Open the top's file in the location, at the foundations' place, under `libraries/standard/foundations/<version>/components/`. A figure takes the fields `body`, `caption` and `source`. A deck takes `slides`, and a site takes `pages`. Each slide or page names a `layout`, whose `slots` are what it may fill, or the component that draws it, with `use`.
- **A figure's source.** Where `explains` is `true`, ask whoever asked for the piece for the source of the figure's facts, or whether they are made up. Put the answer in the figure's `source`, in each language's own words: it names the source, or marks the figure as an example. The figure adds no word to it, and stands it under the caption. Guess no source. The field comes with the foundations' version 1.2.0 ([The foundations](../../files.md#the-foundations)). Where the piece draws on an earlier one, put the answer in `caption`.
- **What draws a visual.** A mapping with `use` places a component. Choose a pattern by the question the visual answers, never by its look ([The patterns, by the question they answer](../../libraries/starter/README.md#the-patterns-by-the-question-they-answer)). Its page says which fields and options it takes.
- **Ids.** Give each slide and each item an `id`, unique in its list. A second language is a second file of the same shape, with the same ids.
- **Concepts.** Where the piece names a notation, `concept: <notation>/<concept>` gives a component its colour family.
- **A picture of the piece's own,** such as a photo, is a PNG or a JPEG in `pieces/<piece>/pictures/`. In each language, the field of the image that shows it gives the file's bare name, with no folder before it ([Picture files](../../files.md#picture-files)).
- **A picture the product uses too,** such as its logo, stays in the product's folder. The configuration names that folder under `assets`, and the field gives the folder's name, then the file's path in it, such as `product/Logo@2x.png` ([Asset folders](../../files.md#asset-folders)).

The content of a deck, one cover and one slide:

```yaml
pkit_schema: visual-communication:content
schema_version: 1
slides:
  - id: cover
    layout: cover
    title: How a piece is built
    subtitle: Three parts, and what each is for
  - id: parts
    layout: slide
    title: A piece has three parts
    lead: Each part does one job, and none depends on the others' look.
    visual:
      use: standard/parts/list
      items:
        - id: content
          head: Content
          text: What the piece says.
        - id: components
          head: Components
          text: How the piece is arranged.
        - id: brand
          head: Brand
          text: How the piece looks.
```

The same list as a figure, stamped with `--top standard/foundations/figure` and `--export svg`:

```yaml
pkit_schema: visual-communication:content
schema_version: 1
body:
  use: standard/parts/list
  items:
    - id: content
      head: Content
      text: What the piece says.
    - id: brand
      head: Brand
      text: How the piece looks.
caption: Two of the parts of a piece.
```

Where no library component fits, write the rest first, then write a local component ([A local component](build-loop.md#a-local-component)).

## 6. Draw it once

`pkit visual render <piece>` draws the piece. For a piece with no lock yet, it also writes the lock.

- **What it writes.** It takes the newest version the location holds of each library the piece uses, and of each library those build on. It adds them to `piece.yaml` as a `lock:` block, and keeps every other byte of the file ([The lock](../../files.md#the-lock)).
- **Before this render,** the check reports `lock-missing`, and `pkit visual look` and `pkit visual pages` refuse.
- **Where it refuses,** its message names what to mend:

| It says | Do |
|---|---|
| The project holds no version of a library | Run `pkit visual add <library>`, or name a library the project holds. |
| A content file does not exist | Write it, or take the language out of `languages`. |
| A value is not a mode of an axis | Name a mode the axis has. |
| A file names no schema | Write the binding at its top. |
| No font family measures a character | Take the character out of the content. |

Then go on to `build-loop.md`.
