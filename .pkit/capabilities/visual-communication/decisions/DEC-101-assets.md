---
id: DEC-101
title: A piece may show an asset from a folder the project names, and a 3D model is one such file
status: proposed
date: 2027-01-02
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** an *asset* is a file a piece shows: a picture, a drawing or a 3D model. Say a bicycle maker's app shows a 3D model of a bicycle, which lies in the app's own folder, `src/assets`. The project gives that folder the name `product`. A web page then shows the same file as `product/bicycle.glb`, and so does a slide. It works the other way too: the designer makes a model for a page, and the app uses that file. When the file changes, each picture made from it is reported stale. A project that sets nothing keeps such files in `visual/assets`, under the name `shared`.

**Given up:**
- **A piece that travels alone.** Copied to another project, it needs its assets there too.
- **An older version of an asset.** A change reaches every piece that shows it, but for one already handed out.
- **Files in a large-file store,** such as Git LFS, for now, as with pictures today.

## Context

[project-kit#4453](https://github.com/aleskalfas/project-kit/issues/4453) asks for pages with 3D scenes. The maintainer wants a product and its presentations to share files, whichever had them first, in one way for every kind and in places a project configures.

Today a piece shows only its own pictures and drawings, or those of a library ([visual-communication:DEC-025-picture-files] points 2 and 3, [visual-communication:DEC-097-svg-drawings] point 1). So two pieces that show one photo hold two copies. A model has no place at all.

**A test** saved a lighthouse, written in three.js, as a *glTF* file, the common format for 3D models, and loaded it back. It also placed models from Blender beside it.

| | What happened |
|---|---|
| Shapes, plain colours, gloss, glass, glowing windows | the same to the eye |
| Colours made in code | lost, until each material was given a plain colour |
| The lamp | kept, but for the softness of its light |
| A sail's colour taken from the brand, by the name of its material | worked |
| A card's colour, which lies in its picture | the brand's colour only darkened it |
| The lighthouse, 44,656 triangles | 3.2 MB, and 0.2 MB once compressed |

## Decision

**An asset is a plain file, in the piece or in a folder the project names. A piece names the second by the folder's name and the file's path in it. The capability writes only in the one named `shared`.**

### 1. A project names its asset folders

In the capability's configuration:

```yaml
assets:
  shared: assets
  product: src/assets
```

- **Each line** gives a name the project chooses, and a folder of the repository, from its top. The name takes the shape every name takes ([visual-communication:DEC-004-brands-and-notations] point 4).
- **`shared` is always there.** With no line of its own, it is the folder `assets` in the location, as `visual/assets`.
- **One place for both:** the project gives `shared` the product's folder, or gives two names one folder.
- **Where a folder may lie.** Anywhere a location may ([visual-communication:DEC-002-files-and-validation] point 1), outside the location too, but never in the location's folders for other files, such as `pieces/`.
- **Who writes there.** The designer writes only in `shared`, and never over a file it did not make unless the person asks. Any other folder belongs to another part of the project, and is only read.

### 2. One way to name an asset, whatever its kind

- **The folder's name, then the file's path in it,** as `product/bicycle.glb`.
- **A name with no `/`** is a file of the piece or of the library, as today. So nothing moves.
- **Found as a picture is:** by its exact name, among the files version control lists, and never through a link (DEC-025 point 2).

| Kind | File | Named by |
|---|---|---|
| Picture, such as a photo or a screen | PNG, JPEG | the content, or a component of the piece |
| Drawing | SVG | a component of the piece |
| 3D model | glTF, as `.glb` | the component that shows a 3D scene ([visual-communication:DEC-099-made-scenes] point 1), which may name pictures too, as textures |

- **Each kind keeps its own rules,** such as which pictures are read (DEC-025 point 5), and what a drawing may not hold (DEC-097 point 3).
- **A library's component** shows only files of its own version, since a released version must hold all it needs.
- **A font is no asset.** Texts are measured in it, so it is released with its brand.

### 3. A 3D model is one glTF file, whoever made it

- **One thing, kept for good.** A *model* is one thing, such as a ship: its shapes, named materials and textures. The 3D scene belongs to a page, and adds the camera, the light, the arrangement, and what only code makes, such as water. So a light in a model's file is not read.
- **All in one file.** Textures lie inside, and it names no outside address. It may be compressed by *meshopt*, which three.js reads itself. Any other compression is refused, with its fix.
- **The file is the truth,** whether the designer made it in three.js or an artist in Blender. Its maker may keep the source beside it, which nothing compares with it.
- **Saved from three.js** by a command, with Chrome started as for a 3D scene (DEC-099 point 2). It keeps what comes back only where that reads as such a file. Since colours made in code are lost, the designer gives each material a plain colour or a picture.

### 4. An asset keeps its own colours

- **A picture's and a drawing's** stay, since no brand reaches a drawing a piece shows by itself (DEC-097 point 2).
- **A model's** stay too, unless the 3D scene gives one of its materials, by its name, a brand's role. So the bicycle's frame can take the brand's accent.
- **Where a colour lies in a texture,** a role can only tint it, or replace the texture whole. So a part that should follow the brand gets a plain colour.

### 5. What was made from an asset is stale when its file changes

- **Compared by its hash,** under the name the piece gives. So moving a folder changes one line, and makes nothing stale.
- **As for any file a piece reads.** A picture made from a model or a drawing asks for attention until it is made again. A published page that shows a shared photo itself fails until it is exported again ([visual-communication:DEC-006-work-outside-the-engine-and-outputs] point 8).
- **A name that finds no file fails,** in each piece that gives it.
- **No versions.** Git keeps the older ones. A piece that must keep one takes a copy under a name of its own.

### 6. An asset made elsewhere carries a note

- **Beside the file,** under its name with `.license` added, as in the [REUSE](https://reuse.software) convention. It says who made the file, its licence, and where it came from:

  ```
  SPDX-FileCopyrightText: 2026 Jane Doe
  SPDX-License-Identifier: CC-BY-4.0
  From https://example.com/bicycle
  ```

- **Whoever brings the file in writes it.** That is a person: the designer brings in none. In a folder of another part of the project, that part's own way stands.
- **No check asks for it,** since none can tell that a file came from elsewhere.
- **Another repository's asset** is copied in by a person, with its note. The copy does not follow its changes.

## Rationale

**Why names, and not one folder or a list.** One folder cannot hold a product's files and a presentation's apart. In a list, two files of one name would clash, and a new folder could change which one a page shows. A name says which, and unlike a whole path it stands when the folder moves.

**Why plain files, and not versioned libraries.** A library's release never changes, which protects a shared look. But a product reads a plain path, not one with a version in it, and each small change would need a release. A library's own pictures and drawings stay as they are, released with its components.

**Why `shared` lies in the location unless told otherwise.** A project that sets nothing then still has all its visual work in one folder.

**The risk:** a change made for the product also changes pages. Point 5's reports are the guard.

## Implications

- **Edits to accepted records,** made once this record is accepted. Each ends "(refinement per [visual-communication:DEC-101-assets])", with the point named here.
  - **[visual-communication:DEC-001-visual-communication-discipline] point 3,** "A picture made elsewhere is content": "under a name its content gives" gains "or in an asset folder the project names" (points 1 and 2).
  - **DEC-001 point 9,** "Making the art", adds: "It may also make a 3D model, kept as a glTF file" (point 3).
  - **DEC-002 point 1,** "A project's work lies in one location", adds: "An asset a piece shows may lie outside it, in a folder the configuration names" (point 1).
  - **DEC-002 point 1,** "Each piece's sources are one folder", adds: "An asset it names from an asset folder stays there, and is not copied with it" (point 2).
  - **DEC-002 point 2,** "What it holds", adds: "It holds the names of the asset folders too" (point 1).
  - **DEC-002 point 2,** "What it never holds", adds: "Such a piece needs its assets there too, under the same names" (point 2).
  - **DEC-006 point 1,** "Who starts it", adds: "The three.js code a model is saved from never gets the command's rights: Chrome runs it in its own sandbox, its network shut" (point 3).
  - **DEC-006 point 2,** "Art keeps its own", adds: "A model's material changes where a 3D scene gives it a brand's role" (point 4).
  - **DEC-006 point 6,** "An input", adds: "A file of an asset folder is an input under the name the piece gives it" (point 5).
  - **[visual-communication:DEC-024-outside-programs-sandbox] point 8,** "No host for what it is handed", adds: "A start that saves a model from three.js code also shuts Chrome's network and refuses downloads" (point 3).
  - **DEC-025 point 1,** "`content: <field>`", adds: "The value may also name a picture of an asset folder, by the folder's name and the file's path in it" (point 2).
  - **DEC-025 point 3,** "A local component's library is the piece", adds: "It may name one of an asset folder too" (point 2).
  - **DEC-025 point 8,** "What it says, in each language", adds: "A picture from an asset folder is named too" (point 4).
  - **DEC-025 point 9,** "a picture's name not of point 2's shape", adds: "or, for an asset folder's, one that names no folder of the configuration or no file there" (point 5).
  - **[visual-communication:DEC-030-design-agents] point 2,** "What it makes", adds: "It may make a 3D model, and keeps it as a shared asset" (point 3).
  - **DEC-030 point 5,** "What people write", gains a bullet: "an asset in the folder named `shared`, and never over a file it did not make unless the person asks" (point 1).
  - **DEC-097 point 1,** "Where it lies", adds: "A piece's own component may also show one from an asset folder" (point 2).
  - **DEC-097 point 2,** "A piece's own drawing", adds after its first sentence: "So is one from an asset folder" (point 4).
- **Read, and left as they stand:** DEC-006 point 4, since a library may still hold a model, which no 3D scene reads for now. Its point 8, and [visual-communication:DEC-016-what-an-export-reads] point 1, already count the shared content a piece reads. DEC-025 point 2 binds a name with no `/`. So are [visual-communication:DEC-003-change-over-time] point 4, [visual-communication:DEC-084-libraries-by-owner-and-kind] and [visual-communication:DEC-088-designer-stages-fonts], since libraries and fonts stay where they are. So is DEC-030's grant, which already lets a project add a folder: it adds `shared` where that lies outside the location.
- **The Task that builds the first 3D scene builds points 1 to 5 for models.** A later one lets content and a piece's component name pictures and drawings so. Each carries the capability's pages and a `minor` changeset, and the configuration's format number stays, since the key may be left out.
- **Left out for now:** movement, lighter versions of a model, a bound on a file's size, and files in a large-file store, which a product with many models may need first.
- **Revisit this record** if two repositories must share assets, or a piece often needs an older version of one.
