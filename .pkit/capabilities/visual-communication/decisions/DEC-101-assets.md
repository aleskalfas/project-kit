---
id: DEC-101
title: A piece may show an asset from a folder the project names, and a 3D model is one such file
status: proposed
date: 2027-01-02
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** an *asset* is a file a piece shows: a picture, a drawing or a 3D model. Say a bicycle maker's app shows a 3D model of a bicycle, in the app's own folder, `src/assets`. The project names that folder `product`. A web page then shows the same file as `product/bicycle.glb`, and so does a slide. Or the designer makes a model for a page, and the app uses it. When the file changes, each page that shows it is named, and the app's change still passes. A project that sets nothing keeps such files in `visual/assets`, named `shared`.

**Given up:**
- **A piece that travels alone.** In another project, it needs its assets too.
- **An older version of an asset.** A change reaches every piece that shows it, but one already handed out.
- **Colours made in code.** A saved model keeps only plain colours and pictures.
- **A picture or a drawing in a large-file store,** such as Git LFS, for now. A model may lie there.

## Context

[project-kit#4453](https://github.com/aleskalfas/project-kit/issues/4453) asks for pages with 3D scenes. The maintainer wants a product and its presentations to share files, whichever had them first.

Today a piece shows only its own pictures and drawings, or those of a library ([visual-communication:DEC-025-picture-files] points 2 and 3, [visual-communication:DEC-097-svg-drawings] point 1). So two pieces that show one photo hold two copies. A model has no place.

**A test** saved a lighthouse, written in three.js, as *glTF*, the common format for 3D models, and loaded it back beside models from Blender:
- **Kept:** shapes, plain colours, gloss and glass, alike to the eye.
- **Lost:** colours made in code, until given as plain ones.
- **The brand's colour,** given to a material by name, worked for a sail, but only darkened a card whose colour lies in a picture.
- **Its size:** 3.2 MB for 44,656 triangles, and 0.2 MB compressed by *meshopt*.

## Decision

**An asset is a plain file, in the piece or in a folder the project names. A piece names the second by the folder's name and the file's path in it. The capability writes only in the folder named `shared`.**

### 1. A project names its asset folders

In the capability's configuration:

```yaml
assets:
  product: src/assets
```

- **Each line** gives a name, shaped as every name is ([visual-communication:DEC-004-brands-and-notations] point 4), and a folder, from the repository's top.
- **`shared` is always there.** By default, it is the folder `assets` in the location. For one place for both, a project gives `shared` the product's folder.
- **Where a folder may lie.** Anywhere a location may ([visual-communication:DEC-002-files-and-validation] point 1), or in the location, but not in its folders for other files, such as `pieces/`. The check fails two that overlap, and one that holds the location.
- **Who writes there.** The designer writes only in `shared`, and never over a file that was there before its work, unless the person asks. Any other folder is only read.

### 2. One way to name an asset, whatever its kind

- **The folder's name, then the file's path in it,** as its owner named it, such as `product/Logo@2x.png` or `product/Sub_Main.glb`. The check refuses only what no path in content may hold: `\`, `*`, `?`, `[` or a control character ([visual-communication:DEC-056-paths-in-content] point 2).
- **A name with no `/`** is a picture or a drawing of the piece or the library. Where `cover.jpg` is not found but `shared/cover.jpg` is, or the reverse, the finding says so.
- **Found as a picture is:** by its exact name, among the files version control lists, and never through a link (DEC-025 point 2).

| Kind | File | Named by |
|---|---|---|
| Picture | PNG, JPEG | the content, or a component of the piece |
| Drawing | SVG | a component of the piece |
| 3D model, always in an asset folder | glTF, as `.glb` | the component that shows a 3D scene ([visual-communication:DEC-099-made-scenes] point 1), which may name pictures too, as textures |

- **Each kind keeps its own rules** (DEC-025 point 5, DEC-097 point 3).
- **A library's component** shows only files of its own version, since a released version must hold all it needs. So a font, released with its brand, is no asset.

### 3. A 3D model is one glTF file, whoever made it

- **One thing, kept for good.** A *model* is one thing, such as a ship: its shapes, named materials and textures. The page's 3D scene adds the camera, the arrangement, what only code makes, such as water, and the light, so a light in the file is not read.
- **All in one file.** Textures lie inside, and it names no outside address.
- **Compressed by meshopt or not at all.** three.js reads meshopt itself. Drawing refuses any other, for now, and the fix is a copy in `shared` without it.
- **The file is the truth,** made in three.js or in Blender. Its source may lie beside it, compared with nothing.
- **Saved from three.js** by a command, uncompressed, with Chrome started as for a 3D scene (DEC-099 point 2). It names each material whose colour is made in code, and so lost. The designer gives each a plain colour or a picture, and looks at the saved model.

### 4. An asset keeps its own colours

- **A picture's and a drawing's** stay, since no brand reaches a drawing a piece shows by itself (DEC-097 point 2).
- **A model's** stay too, unless the 3D scene gives one of its materials, by its name, a brand's role.
- **Where a colour lies in a texture,** a role only tints it.

### 5. What was made from an asset is stale when its file changes

- **Compared by its hash,** under the name the piece gives. So moving a folder changes one line, and makes nothing stale.
- **It asks for attention, and names the page,** whether a picture was made from it or a published page shows it. So a new photo never fails the app's own change. A page also stale by anything else fails as before ([visual-communication:DEC-006-work-outside-the-engine-and-outputs] point 8).
- **A name that finds no file fails,** in each piece that gives it but a final one.
- **A model in a large-file store** is compared by the hash its pointer holds, which is the file's own. So the check needs no download, and drawing stops where the file is absent. A picture or a drawing there fails, since the check reads what it holds.
- **No versions.** A piece that must keep an older file takes a copy under another name.

### 6. How the designer files what it keeps in `shared`

Its definition takes these, and no check does, since `shared` may be the product's own folder.

- **By the thing shown,** a folder for each: `bicycle/bicycle.glb`, `bicycle/bicycle-side.png`, `bicycle/bicycle-icon.svg`. A name says what the file is, never where it is used, in lower-case letters, digits and hyphens.
- **One density.** A drawing needs none, and of a picture only the largest version is kept. Of a product's several, a piece names the sharpest, and no tool chooses.
- **A lighter model,** once one is needed, lies beside the first, as `bicycle-light.glb`.
- **A file made elsewhere** is brought in by a person, who notes its maker, licence and source beside it, as [REUSE](https://reuse.software) does: in `bicycle.glb.license`, with a line such as `SPDX-License-Identifier: CC-BY-4.0`.

## Rationale

**Why names, and not one folder or a list.** One folder cannot keep a product's files apart. In a list, two files of one name would clash. Unlike a whole path, a name stands when the folder moves.

**Why plain files, and not versioned libraries.** A library's release never changes. But a product reads a path with no version in it, and each change would need a release.

**The risk:** a change for the product also changes pages. Point 5's reports are the only guard.

## Implications

- **Edits to accepted records,** made once this record is accepted. Each ends "(refinement per [visual-communication:DEC-101-assets])", with the point named here.
  - **[visual-communication:DEC-001-visual-communication-discipline] point 3,** "A picture made elsewhere is content": "under a name its content gives" gains "or in an asset folder the project names" (points 1 and 2).
  - **DEC-001 point 9,** "Making the art", adds: "It may also make a 3D model, kept as a glTF file" (point 3).
  - **DEC-002 point 1,** "A project's work lies in one location", adds: "An asset may lie outside it, in a folder the configuration names" (point 1). "Each piece's sources are one folder" adds: "An asset from an asset folder stays there" (point 2).
  - **DEC-002 point 2,** "What it holds", adds: "It holds the asset folders too" (point 1). "What it never holds" adds: "Such a piece needs its assets there too" (point 2).
  - **DEC-006 point 1,** "Who starts it", adds: "The code a model is saved from never gets the command's rights: Chrome runs it in its own sandbox, its network shut" (point 3).
  - **DEC-006 point 2,** "Art keeps its own", adds: "A model's material changes where a 3D scene gives it a brand's role" (point 4).
  - **DEC-006 point 6,** "An input", adds: "A file of an asset folder is an input under the name the piece gives it, and a large-file store's pointer gives a model's hash" (point 5).
  - **DEC-006 point 7,** "What is committed, in the piece's folder": "but for a copy at a place it names" gains "and the files it names from an asset folder" (point 2).
  - **DEC-006 point 8,** "a published piece's current copy, stale", adds: "but for such a copy stale only by a file of an asset folder" (point 5). "They ask for attention" adds: "So is a published piece's current copy stale only by a file of an asset folder" (point 5).
  - **[visual-communication:DEC-024-outside-programs-sandbox] point 8,** "No host for what it is handed", adds: "A start that saves a model from code also shuts Chrome's network and refuses downloads" (point 3).
  - **DEC-025's Terms and Decision:** "in a piece or in a library's version" gains "or in an asset folder". "by its bare name" gains "or one of an asset folder, by the folder's name and its path" (point 2).
  - **DEC-025 points 1 and 3,** "`content: <field>`" and "A local component's library is the piece", each adds: "A file of an asset folder may be named so too" (point 2).
  - **DEC-025 point 7,** "The scene's image names what it shows": "the piece or a library's version" gains "or an asset folder" (point 2).
  - **DEC-025 point 8,** "What it says, in each language", adds: "A picture from an asset folder is named too" (point 4).
  - **DEC-025 point 9,** "a picture's name not of point 2's shape", adds: "or, for an asset folder's, one that finds no file" (point 5). "An export refuses": "the piece's or a library's" gains "or an asset folder's" (point 2).
  - **[visual-communication:DEC-030-design-agents] point 2,** "What it makes", adds: "It may make a 3D model, and files it as a shared asset" (points 3 and 6).
  - **DEC-030 point 5,** "What people write", gains a bullet: "an asset in the folder named `shared`, and never over a file that was there before its work, unless the person asks" (point 1).
  - **DEC-097's Decision:** "of a library or a piece" gains "or an asset folder". **Point 1,** "Where it lies", adds: "A piece's own component may also show one from an asset folder" (point 2).
  - **DEC-097 point 2,** "A piece's own drawing", adds after its first sentence: "So is one from an asset folder" (point 4).
- **Read, and left as they stand:** DEC-006 point 4, though no 3D scene reads a library's model for now. [visual-communication:DEC-016-what-an-export-reads] point 1 already counts shared content, and DEC-025 point 2 binds a name with no `/`. DEC-030's grant lets a project add a folder, as `shared` where that lies outside the location. The seam's version stays, since a renderer is handed the file itself.
- **The Task that builds the first 3D scene builds this for models.** A later one does so for pictures and drawings, and counts them among an export's inputs, which the code does not yet. Each carries the capability's pages and a `minor` changeset.
- **Revisit this record** if two repositories must share assets, a piece often needs an older version of one, or a page grows too heavy with the sharpest pictures.
