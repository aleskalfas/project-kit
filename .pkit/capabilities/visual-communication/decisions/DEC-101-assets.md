---
id: DEC-101
title: A piece may show an asset from a folder the project names, and a 3D model is one such file
status: accepted
date: 2027-01-02
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** an *asset* is a file a piece shows: a picture, a drawing or a 3D model. Say a bicycle maker's app keeps a 3D model of a bicycle in its folder `src/assets`. The project names that folder `product`, and a web page shows the same file as `product/bicycle.glb`. Or the designer makes a model for a page, and the app uses it. When the file changes, each page that shows it is named, and the app's change still passes while those pages draw right. A project that sets nothing keeps such files in `visual/assets`, named `shared`.

**Given up:**
- **A piece that travels alone:** it needs its assets too.
- **An older version of an asset,** but in a piece already handed out.
- **Colours made in code,** in a saved model.

## Context

[project-kit#4453](https://github.com/aleskalfas/project-kit/issues/4453) asks for pages with 3D scenes. The maintainer wants a product and its presentations to share files, whichever had them first.

Today a piece shows only its own pictures and drawings, or those of a library ([visual-communication:DEC-025-picture-files] points 2 and 3, [visual-communication:DEC-097-svg-drawings] point 1). So two pieces that show one photo hold two copies. A model has no place.

**A test** saved a lighthouse, written in three.js, as *glTF*, the common format for 3D models:
- **It looked alike,** but for colours made in code, which were lost.
- **A brand's colour** worked on a plain material, but only darkened one coloured by a picture.
- **Its size:** 3.2 MB, or 0.2 MB compressed by *meshopt*.

## Decision

**An asset is a plain file, in the piece or in a folder the project names, and then named by that folder's name and its path there. Of such folders, the designer and the command that saves a model write only in the one named `shared`.**

### 1. A project names its asset folders

In the capability's configuration:

```yaml
assets:
  product: src/assets
```

- **Each line** gives a name, shaped as every name is ([visual-communication:DEC-004-brands-and-notations] point 4), and a folder, from the repository's top.
- **`shared` is always there.** Given no folder, it is `assets` in the location, which no release changes. Where the project puts it outside the location, the designer's grant must name it ([visual-communication:DEC-030-design-agents] point 5). Until it does, the check says so, with the line to add, and does not fail.
- **One place for both.** Two names may give the same folder.
- **Where a folder may lie.** Anywhere a location may ([visual-communication:DEC-002-files-and-validation] point 1), or in the location, but not in its folders for other files, such as `pieces/`. The check fails one inside another, and one that holds the location.
- **Who writes there.** The designer writes only in the folder of `shared`, even where another name gives it too, and never over a file that was there before its work, unless the person asks. Any other is only read.

### 2. One way to name an asset, whatever its kind

- **The folder's name, then the file's path in it,** as its owner named it, such as `product/Logo@2x.png`. The check refuses only what no path in content may hold: `\`, `*`, `?`, `[` or a control character ([visual-communication:DEC-056-paths-in-content] point 2).
- **A name with no `/`** is a picture or a drawing of the piece or the library.
- **Found as a picture is:** by its exact name, among the files version control lists, and never through a link (DEC-025 point 2).

| Kind | File | Named by |
|---|---|---|
| Picture | PNG, JPEG | the content, or a component of the piece |
| Drawing | SVG | a component of the piece |
| 3D model, always in an asset folder | glTF, as `.glb` | the component that shows a 3D scene ([visual-communication:DEC-099-made-scenes] point 1) |

- **Each kind keeps its own rules** (DEC-025 point 5, DEC-097 point 3).
- **A library's component** names only files of its own version, since a released version must hold all it needs.

### 3. A 3D model is one glTF file, whoever made it

- **One thing,** such as a ship: its shapes, named materials and textures. The page's 3D scene adds the camera, the arrangement, what only code makes, such as water, and the light, so a light in the file is not read.
- **All in one file.** Its textures lie inside, for now never loose, and it names no outside address.
- **Compressed by meshopt or not at all.** Drawing refuses any other, for now, and the fix is a copy in `shared` without it.
- **The file is the truth,** made in three.js or in Blender. It is art, as a drawing's file is, and owes no record (DEC-097 point 8). Its source may lie beside it, compared with nothing.
- **Saved from three.js** by a command, uncompressed, with Chrome started as for a 3D scene (DEC-099 point 2). It names each material whose colour is made in code, and so lost. The designer gives each a plain colour or a picture, and looks at the result.

### 4. An asset keeps its own colours

- **A picture's and a drawing's** stay, as a piece's own do (DEC-097 point 2).
- **A model's** stay too, unless the 3D scene gives a material, by its name, a brand's role. Where the colour lies in a texture, the role only tints it.

### 5. What was made from an asset is stale when its file changes

- **Compared by its hash,** under the name the piece gives. So moving a folder makes nothing stale.
- **It asks for attention, and names the page,** whether a picture was made from it or a published page shows it. So being stale by an asset never fails the app's change. A page stale by anything else too fails as before ([visual-communication:DEC-006-work-outside-the-engine-and-outputs] point 8).
- **A page that no longer draws right still fails.** A photo of other proportions may push a text out of its box, or have an encoding DEC-025 point 5 refuses.
- **A name that finds no file fails,** as after a renaming, in each piece that gives it but a final one.
- **A model in a large-file store,** such as Git LFS, is compared by the hash its pointer holds, which is the file's own. So the check needs no download, and drawing stops where the file is absent. A picture or a drawing there fails, for now.
- **No versions.** A piece that needs an older file takes a copy.

### 6. How a project arranges its files is its own

- **No rule on folders, names, densities or lighter versions.** A piece shows the file it names, and no tool chooses between two.
- **The designer follows what it finds** in `shared`. Where nothing lies there yet, it picks a plain arrangement and tells the person.
- **A file made elsewhere** is brought in by a person, who notes its maker, licence and source beside it. No check asks for the note.

## Rationale

**Why names, and not one folder or a list.** One folder cannot keep a product's files apart. In a list, two files of one name would clash. A whole path breaks when the folder moves.

**Why plain files, and not versioned libraries.** A product reads a path with no version in it, and each change would need a release.

**Why a page stale by an asset does not fail.** It misleads readers, but a failure would stop the other work the file serves. So a report is the only guard.

## Implications

- **Edits to accepted records,** made once this record is accepted. Each ends "(refinement per [visual-communication:DEC-101-assets])", with the point named here.
  - **[visual-communication:DEC-001-visual-communication-discipline] point 3,** "A picture made elsewhere is content": "under a name its content gives" gains "or in an asset folder the project names" (points 1 and 2).
  - **DEC-001 point 9,** "Making the art", adds: "It may also make a 3D model, kept as a glTF file" (point 3).
  - **DEC-002 point 1,** "A project's work lies in one location", adds: "An asset may lie outside it, in a folder the configuration names" (point 1). "Each piece's sources are one folder" adds: "An asset from an asset folder stays there" (point 2).
  - **DEC-002 point 2,** "What it holds", adds: "It holds the asset folders too" (point 1). "What it never holds" adds: "Such a piece needs its assets there too" (point 2).
  - **Where a file may lie:** [visual-communication:DEC-005-engine-and-plugins] point 5's image, for a picture and for a drawing, DEC-025's Terms, point 7, "The scene's image names what it shows", and point 9, "An export refuses", and DEC-097's Decision each gain "or an asset folder" (point 2).
  - **DEC-006 point 1,** "A helper stays the project's code" adds: "A saved 3D model is such art too" (point 3).
  - **DEC-006 point 2,** "Art keeps its own", adds: "A model's material changes where a 3D scene gives it a brand's role" (point 4).
  - **DEC-006 point 6,** "An input", adds: "An asset folder's file is an input under the name the piece gives it, and a large-file store's pointer gives a model's hash" (point 5).
  - **DEC-006 point 7,** "What is committed, in the piece's folder": "but for a copy at a place it names" gains "and the files it names from an asset folder" (point 2).
  - **DEC-006 point 8:** its second sentence and "a published piece's current copy, stale" each gain "but for a published piece's current copy stale only by an asset folder's file" (point 5). "They ask for attention" adds: "So is a published piece's current copy stale only by an asset folder's file" (point 5).
  - **DEC-006's Rationale,** "Why a stale picture asks for attention", adds after its first sentence: "Failing a copy stale only by an asset folder's file would stop other work" (point 5).
  - **[visual-communication:DEC-018-copy-follows-reader-mode] point 7,** "Here": "A published piece's stale current copy fails" gains "or asks for attention where only an asset folder's file changed" (point 5).
  - **[visual-communication:DEC-024-outside-programs-sandbox] point 8,** "No host for what it is handed", adds: "A start that saves a model from code also shuts Chrome's network and refuses downloads" (point 3).
  - **DEC-025's Decision:** "by its bare name" gains "or one of an asset folder, by the folder's name and its path" (point 2).
  - **DEC-025 points 1 and 3,** "`content: <field>`" and "A local component's library is the piece", each add: "An asset folder's file may be named so too" (point 2).
  - **DEC-025 point 8,** "What it says, in each language", adds: "A picture from an asset folder is named too" (point 4).
  - **DEC-025 point 9:** "a picture's name not of point 2's shape" becomes "a picture's bare name not of point 2's shape" (point 2). "Fails validation" gains a bullet: "a name with a `/` that names no asset folder, or holds what no path in content may" (point 2).
  - **DEC-030 point 2,** "What it makes", adds: "It may make a 3D model, and files it as a shared asset" (points 3 and 6).
  - **DEC-030 point 5,** "What people write", gains a bullet: "an asset in the folder named `shared`" (point 1).
  - **DEC-097 point 1,** "Where it lies", adds: "A piece's own component may also show one from an asset folder" (point 2).
  - **DEC-097 point 2,** "A piece's own drawing", adds after its first sentence: "So is one from an asset folder" (point 4).
- **Read, and left as they stand:** [visual-communication:DEC-016-what-an-export-reads] point 1 already counts shared content, and its Context tells what stood before. By [visual-communication:DEC-019-lock-moves-and-pruning] point 3, a changed asset stops a lock's move. The seam's version stays, since a renderer is handed the file. No migration is owed: the key `assets` is optional, and no kept fingerprint holds such a file, so form 1 stands.
- **The Task that builds the first 3D scene builds this for models.** A later one does so for pictures and drawings, in all the code that reads, fingerprints and compares a piece's files. Each carries the capability's pages and a `minor` changeset.
- **Revisit this record** if two repositories must share assets, or a piece often needs an older version of one.
