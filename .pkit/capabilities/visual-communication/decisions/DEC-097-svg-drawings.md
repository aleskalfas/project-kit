---
id: DEC-097
title: A drawing is one SVG file whose colours a brand may change
status: accepted
date: 2026-12-31
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** an emblem or a cover scene is drawn once, as one SVG file, and any piece can show it. Two board games share a cover, a lantern over a harbour. It keeps the colours it was drawn in until a brand says otherwise. The game Harbour's brand gives it blues, and has the sea follow the brand's accent. The game Desert's gives it browns, darker in dark mode. One command has Chrome make the picture each piece shows, in that piece's brand. Asked for "like an old woodcut", the designer draws one lantern anew, and the rest once the person agrees.

**Given up:**
- **Lettered titles, for now.** Until reading tools are given a picture's text ([visual-communication:DEC-033-structure-for-readers] point 5), a title drawn as lettering would have to be shown again as text.
- **One scene for every page.** A picture is never cropped, so a cover is drawn once for each proportion, such as a slide and a poster.
- **Sharpness at any size.** The picture has a fixed number of pixels.
- **A machine without Chrome** cannot make the picture.
- **Free colour names.** Each goes into the code written from a brand. Dropping one breaks a brand that gives it a value, and a stable component, so a new style keeps the old names where it can.

## Context

[project-kit#4338](https://github.com/aleskalfas/project-kit/issues/4338) asks for pieces with a professional finish, steered by the person's own words. A trial by hand drew lanterns and covers as SVG at a level the person called great, then in three styles, each from one sentence.

Each style needs tools of SVG the engine lacks, such as noise for watercolour and masks for a woodcut. But a part already shows a picture file of its library ([visual-communication:DEC-025-picture-files] point 3), and a *producer*, a program of the capability's, may make a picture from the brand's values ([visual-communication:DEC-006-work-outside-the-engine-and-outputs]). None ships yet.

A *drawing* here is a picture an artist would draw, neither a brand's drawing of a layout ([visual-communication:DEC-034-brand-drawings]) nor a concept's sign.

## Decision

**A drawing is one SVG file of a library or a piece or an asset folder (refinement per [visual-communication:DEC-101-assets] point 2), with its colours named. It keeps them unless a brand gives one another value. The capability's first producer has Chrome make a picture of it for each set of colours, and every output shows that picture.**

### 1. A component shows a drawing by its file name

- **Named by an image part,** as `image: {file: cover.svg}`. For now, neither content nor a brand's logo names one.
- **Where it lies.** In the `pictures/` folder of a library's version, or of the piece. One drawn in a brand's style goes into that brand where it is the project's own, otherwise into the project's component library or the piece. No shipped library shows one for now, since its users would all need Chrome. A piece's own component may also show one from an asset folder (refinement per [visual-communication:DEC-101-assets] point 2).
- **Shown whole,** its height from the drawing's proportions.

### 2. A drawing keeps its own colours, unless a brand gives it others

- **The file names them.** One style rule gives each colour a name and a value, as CSS variables, and every paint uses a name, or a mix of two. Black, white and greys may stand unnamed, for masks and light, and no other colour may.
- **Each name is a component token** of the component that shows the drawing ([visual-communication:DEC-035-component-tokens]). So a brand gives it a value as it gives any such token one, and another in dark mode. The value may be an alias: with `component.games.cover.sea` at `{accent}`, the sea follows the accent.
- **A name the brand leaves out** keeps the file's colour, and never takes a page's role by itself. Of a colour with a gradient, the drawing takes the plain colour.
- **One rule bends.** A component token's default aliases a role, "never a value". Here it is the file's colour, which is no raw value.
- **Drawings of one component** that name one colour share its token, and must give it one value; two values fail.
- **A piece's own drawing** is out of a brand's reach (DEC-035 point 5). So is one from an asset folder (refinement per [visual-communication:DEC-101-assets] point 4). One that needs a palette for a brand or a mode moves into a library.

### 3. What the file may not hold

- **Nothing that runs, moves or reaches out of the file,** such as a script, an animation, a link or an outside address, and no embedded picture.
- **No text and no font.** The piece places its words, a title among them, over the drawing.
- **No media query.** A size that needs a simpler form takes a drawing of its own.
- **No more than 1 MB** at first.

### 4. A producer has Chrome make the picture, and the piece keeps it

- **One picture for each distinct set of colours,** on a clear ground. A mode gets its own only where a colour the drawing uses changes.
- **The component declares it,** so a piece writes nothing to show a library's drawing. The output is named by library, component and part, as `games.cover.scene`, or `piece.cover.scene` for a piece's own component, and by the layout too where there are several. It counts wherever an output the piece declares does.
- **Its width** is twice the widest frame the piece shows it in, rounded up to a multiple of 256 pixels, so a small move of the layout leaves it fresh. Where the piece exports a PDF and its top has a physical size, it takes 300 pixels for each inch it prints at, if that is more. No side passes 5632 pixels, about 170 an inch on an A1 poster.
- **Its file** is a JPEG where the whole picture is solid, and otherwise a PNG.
- **Made on purpose,** by one command for every picture the piece lacks or holds stale, without the graphics card, which changes the bytes. It is committed with its record (DEC-006 points 4 and 5). Another machine's Chrome may draw other bytes, which nothing compares. The same command makes a 3D scene's picture, which Chrome draws on the graphics card, in a start of its own (refinement per [visual-communication:DEC-099-made-scenes] points 1 and 2).

### 5. A page holds each picture once

However many places show a picture, the SVG and HTML files hold it once, as the PDF does today, and a small showing uses the large picture. An HTML page that switches modes switches its pictures too, a brand's logo among them.

### 6. What the checks say, and what they leave to the eye

- **A drawing that breaks point 2 or 3** fails where the project can correct the file, and asks for attention elsewhere.
- **Its picture** is judged as any produced picture is: a missing one fails, and a stale one asks for attention (DEC-006 point 8). A render keeps, in the piece's findings record, each drawing shown and the size its picture needs, and the check reads them there.
- **No check sees** a colour that a filter or a blend makes, nor judges a text over a drawing, which is the reviewer's. So a drawing keeps a calm place for a text.

### 7. The person's words steer the style, and without them the brand's finish does

- **A style is a wish,** such as "like cut paper". The way of drawing holds how it is drawn: its line, light, edges and texture ([visual-communication:DEC-096-finish-and-wishes] points 3 and 5).
- **With no wish on style,** the drawing shows as much light and depth as the finish: none in a flat brand, gentle in a quiet one, and an imitated material in a full one. With a brand's first drawing, the designer says that a sentence changes the style.
- **A new drawing is set beside those the person accepted,** and looks like one of them.
- **A new style is drawn anew,** never laid over the old as a filter: one drawing first, then the rest once the person agrees.
- **No living artist is imitated,** and no work is copied or traced.

### 8. The designer draws, sees the drawing alone, then in the piece

- **Alone first.** A command has Chrome draw it large and small, on light and on dark, in the clone's local folder, and says what breaks point 2 or 3. It stands on any ground, or brings its own paper as a shape.
- **Then in the piece.** The designer renders the piece, which measures the drawing's frame, has its pictures made, and renders again to look.
- **Where Chrome cannot start,** as in some sandboxes, the command stops. The designer asks the person to run it, and reads the pictures that run leaves ([visual-communication:DEC-024-outside-programs-sandbox] point 6). Until then a missing picture fails the check, and no export runs.
- **Its own looks are no rounds** of [visual-communication:DEC-083-variants-and-rounds], which count from the first reading of the piece.
- **How good is good enough** is the person's to say. The design knowledge holds the method, with pictures of the level it aims at.
- **The script that wrote a drawing** is no helper. A project may keep it among its own files, and the way of drawing may say where.

## Rationale

**The numbers,** from one Mac and Chrome 159:
- **A lantern** at 1024 by 1024 pixels took 1.1 to 1.4 s and 1.0 to 1.7 MB, from an SVG of 31 to 122 KB. **A cover** at 3200 by 1280 took 2.3 to 4.2 s and 1.0 to 2.3 MB. At 6000 pixels a lantern took up to 23 s and 13 MB.
- **A page** with a lantern at 900 px and on ten cards weighs 43 to 62 MB as built today, and a few MB with each picture held once.
- **In a PDF** a see-through picture's pixels lie uncompressed today: 4.2 MB for a lantern at 1024 pixels, 25 MB at 2480. The PDF renderer refuses one of more than 128 MiB, and a square of 5632 pixels takes 121.
- **300 an inch:** twice the frame gives 192 in a PDF, enough for a deck, but 55 on an A1 poster drawn 640 px wide.

**Why no name takes a role by itself.** A page's roles turn from dark to light in dark mode. With every colour taken from a role, the trial's flame went black.

**Why a colour name is a component token.** Brands already give such values, by mode, with rules on who reaches them, what a base opens and what a misspelt name does. A palette in a place of its own would bend no rule, but settle all that again.

**Why a picture, and not the SVG in the page.** The SVG is lighter, for a lantern about a thirtieth to a fourteenth of its picture, and sharp at any size. But a PDF needs the picture anyway, so there would be two ways to test. Each reader's browser would draw the filters anew, seconds of work for a cover. And the review's tool for SVG pages misplaced the watercolour's washes.

### Alternatives considered

- **The engine learns masks, noise, blur and blending,** in three renderers. Rejected: the largest build, and the next style needs more. A box's shadow, its blur included, stays the engine's. So does glass (refinement per [visual-communication:DEC-100-glass-role] point 3).
- **The component ties a colour to a role.** Rejected: it would bind every brand, and a brand that wants it writes the alias.

## Implications

- **Edits to accepted records,** made and accepted with this one, each pointing to a point here:
  - **[visual-communication:DEC-001-visual-communication-discipline] point 5:** a colour a drawing's file names is no raw value.
  - **DEC-001 point 8, and DEC-006's plain terms, Decision and point 2, "Values from the brand":** a picture takes its values from the brand, save a drawing's own colours.
  - **DEC-001 point 9:** the designer may draw an emblem or a scene, an exception to art made outside.
  - **[visual-communication:DEC-004-brands-and-notations] point 7, and DEC-035 point 4:** a drawing's colour has the one in its file as its default.
  - **[visual-communication:DEC-005-engine-and-plugins] point 5:** an image shows a drawing by the picture made of it.
  - **DEC-005 point 9:** a loss of an output a component declares is accepted in the piece that shows it.
  - **DEC-005 point 13:** the findings record holds each drawing shown and its picture's size.
  - **DEC-006 point 1:** the component that shows a drawing declares it, and a script that wrote one is no helper.
  - **DEC-006 point 2, its bullets on roles and on art:** a drawing's file holds its colours, and a brand gives others as component tokens.
  - **DEC-006 point 3:** an HTML page holds each key's variant once, and a drawing's size comes from its widest frame and its printed size.
  - **DEC-006's and DEC-024's Implications:** the first producer draws drawings, and a later one 3D scenes.
  - **[visual-communication:DEC-014-own-library-needed-release] point 1:** a release checks each drawing.
  - **[visual-communication:DEC-023-html-page-modes]'s plain terms, points 4 and 8 and Implications:** a page holds the pictures of all its modes, and a switch changes them with the colours.
  - **DEC-025 point 2 and Implications:** a part's `file` may name an SVG file, and content and a picture role may not yet.
  - **DEC-025 point 3:** a drawing's picture takes the colours a brand gives in each mode.
  - **DEC-025's alternatives:** a content field that names a produced output waits until a piece needs one.
  - **[visual-communication:DEC-030-design-agents] point 2:** the designer also draws drawings, and has their pictures made.
  - **DEC-030 point 4, and DEC-096 point 4 and Implications:** only a finish neither the engine nor a drawing can draw is drawn plain.
  - **DEC-035 points 1 and 9:** each colour a library's drawing names is a token of the component that shows it, which need neither read it nor give its default.
  - **[visual-communication:DEC-091-written-token-files] point 2:** such a token's default is written as its value.
  - **[visual-communication:DEC-095-brand-gradients]'s Implications:** blur, grain and ornament lie in a drawing, save a box's shadow, and a default may hold a drawing's plain colour.
  - **DEC-096 points 2 and 6:** a drawing follows the finish unless a wish gives it a style, and a new one is set beside those accepted.
  - **DEC-096's Implications:** quiet gains from gradients, a box's shadow and drawings.
- **Read, and left as they stand:** [visual-communication:DEC-008-library-role-defaults] point 3, [visual-communication:DEC-018-copy-follows-reader-mode], DEC-035 point 6, [visual-communication:DEC-044-brand-own-component-tokens] and [visual-communication:DEC-074-supports-chrome-alone].
- **Two Tasks build it:** points 1 to 6 with the commands, and the designer's part. The first draws one drawing on two machines and records the difference, as DEC-006 asks. It lets a producer take a component token, an SVG file and a measured size, and give a JPEG. The seam's version stays (DEC-005 point 8), since no existing plugin reads anything differently.
- **Left to a later record:** what a drawing cannot do, such as a wave behind a section whose text grows, or a chart's outlines.
- **Revisit this record** if pictures make pages or repositories too heavy, a page must show a drawing sharp at any size, a second machine draws a visibly different picture, or drawings of one style drift apart.
