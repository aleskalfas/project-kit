---
id: DEC-084
title: The library folder keeps libraries by owner and kind, and a nested owner's brand builds on its parent's
status: proposed
date: 2026-12-03
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the library folder holds one folder for each *owner*, and each owner's folder holds its libraries under fixed names for their *kind*: `foundations`, `brand`, `notation` and `parts`. So a person opening the folder sees who owns what, and inside any owner the same word means the same kind. The capability's own libraries are the owner `standard`. An owner may hold owners, to any depth, such as a platform holding each of its games, and a nested owner's brand builds on the brand above it, by where it lies alone. A library's name is its place, such as `pkit/parts`, and a piece names a component by that place and the component's name, such as `standard/parts/card` or `boardgame/chess/parts/piece`. Each library keeps its own versions and its own entry in a lock. The capability's commands alone make, move and list the folder, and its check refuses anything that does not fit it. A moved library keeps its former name as an alias, so no released version is rewritten.

## Context

The library folder holds one folder for each library, under a name its owner chooses ([visual-communication:DEC-003-change-over-time] point 4). The names say nothing of what a library holds. A brand, a component library and a notation sit side by side, and a reader learns that `starter` holds components, or that `neutral` is a brand, only from the capability's documentation. A project that keeps a brand, a notation and a component library of its own gives them three unrelated names, or makes up a prefix to keep them together. The maintainer of a project that did so said of the folder: "If something came to the libraries folder first time I think that he should be able to understand what is what and the same when he open own brand folder" ([project-kit#3764](https://github.com/aleskalfas/project-kit/issues/3764)).

The kinds themselves stand. A brand holds values, a component library structure and a notation meaning, so a piece can take parts of one owner in the brand of another ([visual-communication:DEC-001-visual-communication-discipline] point 5). What is missing is a layout that shows them.

A family of brands is missing from the folder too. The founding record tested the design on a platform whose games each restyle the platform's look within its limits (DEC-001, Context). A brand builds on one base, which it names, and the base says which of its values the brand may change ([visual-communication:DEC-004-brands-and-notations] point 6, [visual-communication:DEC-044-brand-own-component-tokens] point 2). Nothing in the folder shows that a game's brand belongs to the platform's. The same maintainer asked how a platform's brand relates to the brand of "each board game", where the games "use some general brand UI for controls when the game itself will not have overrides for them" (#3764).

Last, a person keeps the folder by hand today: they make a library's folder, name it and rename it, and the check reads what they made. The maintainer asked that "the libraries folder should be well managed by scripts of visual capability", so that a person does "not do anything manually" (#3764).

## Decision

**The library folder holds one folder for each owner, and an owner's folder holds its libraries under the names of their kinds and the owners it holds. A library's name is its place. A nested owner's brand builds on the nearest brand above it. The capability's commands alone make and move the folder, and its check refuses what does not fit.**

### 1. An owner's folder holds its libraries by kind

- **An owner** is a folder of the library folder that holds libraries or other owners. Its name takes the shape every name takes in a token path (DEC-004 point 4).
- **A kind** is one of four fixed words, each the kind of one library: `foundations` for the shared roles and the top components' layouts, `brand` for values, `notation` for meaning and `parts` for a component library's structure (DEC-001 point 5).
- **One library of each kind** lies in an owner's folder, under its kind's word, and the owner holds only the kinds it needs. Each library's folder holds a folder for each of its versions, as the library folder holds them today (DEC-003 point 4).
- **The kind words are reserved.** No owner takes one as its name, so a place's owners end at its first kind word.
- **`foundations` lies only under the owner `standard`,** since the foundations declare the roles every library shares (DEC-001 point 5). A library that adds a top component is a `parts` library, and declares that component's layouts.

### 2. The capability's own libraries are the owner `standard`

- **`standard/foundations`, `standard/brand` and `standard/parts`** are the libraries the capability ships, the foundations, the neutral brand and the starter, under the places of their kinds.
- **`standard` is reserved** for the capability. No project takes it as the name of an owner of its own.
- **In the capability's own folder,** the version being built of each lies under the same place, and each released version at that place under the folder of released versions ([visual-communication:DEC-013-shipped-library-releases] point 2).

### 3. Owners nest, and a nested owner's brand builds on the brand above it

- **An owner may hold owners,** to any depth, with no folder between: `boardgame/chess` is the owner `chess` in the owner `boardgame`.
- **A nested owner's brand builds on the nearest brand above it,** the brand of its parent owner or, where that owner holds none, of the nearest owner above that does. Where it lies decides its base. Its file names only the major of that base it fits (DEC-004 point 6).
- **So the folders and the chain of bases agree.** A brand's chain of bases (DEC-044 point 2) is the brands above it in the folder, and a brand builds on no brand of another branch.
- **The base keeps its say.** What a nested brand may change is what the brand above it opens to it, as for any base (DEC-004 point 6, DEC-044 point 2). A value it does not change, such as a platform's controls, is the base's.
- **A brand with no brand above it** builds on `standard/brand`, where its file names it as its base, or on none.

### 4. A library's name is its place, and a component is named by its place

- **A library's name is its place:** its owners, then its kind, joined by `/`, such as `standard/parts` or `boardgame/chess/brand`. It is unique in the location, as one name holds one library (DEC-003 point 4).
- **A component is named by its library's place and its own name,** such as `standard/parts/card` or `pkit/parts/bar`. A piece's `use`, its brand and its notations, and a library's names of the libraries it builds on, all name a library by its place ([visual-communication:DEC-002-files-and-validation] point 4).
- **In a token path,** a place is spelled as its segments: each owner, then the kind. So a component token lies at `component.<owners>.<kind>.<component>.<name>`, and a library's own roles under the group of its place (DEC-004 point 7). The first kind word ends the place, so no two places spell the same.
- **A piece mixes libraries of any owners,** and draws every component in its one brand, since a component names roles and never values (DEC-001 point 5).

### 5. Each library keeps its own versions and its own entry in a lock

- **Versions stay a library's own.** A brand's new version moves no other library of its owner.
- **A lock names each library by its place,** with its version, the libraries it builds on included (DEC-001 point 7).
- **The location's list** names each library by its place, with its source, its versions and the hash of each released one (DEC-003 point 4).

### 6. The capability's commands alone make and move the folder

- **A person writes no folder of the layout by hand.** A command brings in the capability's own libraries under `standard` (DEC-003 point 5), another starts a library of a kind under an owner, making the owner where it is new, and the release and prune commands keep the versions (DEC-019 points 9 and 10).
- **A move is a command.** It moves a library to another place, rewrites every piece and every version not yet released in the location that names it, and records the former name in the list as an *alias* of the new place.
- **An alias keeps released files whole.** A released version that names a library by a former name reads it through the alias, so a move rewrites no released version and leaves every hash as it was (DEC-003 point 6). A former name stays reserved while an alias holds it.
- **A command lists the owners as a tree,** each owner with its libraries, their versions and the brand each brand builds on.
- **The check refuses what does not fit:** a folder of an owner that is neither a kind word nor a valid owner, an owner named after a kind or `standard`, a second library of a kind in one owner, `foundations` outside `standard`, a file outside a version's folder, a version the list does not name, or a brand that names a base other than its place gives it.

### 7. An installed project moves to the layout once

- **The migration that brings the layout** moves each library of the location to its place, and records each former name as an alias. A shipped library goes to its place under `standard`. A library of the project's own goes to an owner of its former name, under its kind's word, so `pkit-brand`, a brand, goes to `pkit-brand/brand`.
- **It moves and rewrites only names.** It rewrites the names that pieces, locks, the list and versions not yet released give a library. It writes no byte of a released version, brings in no new version, and changes how no piece draws.
- **The project then gathers its own libraries** under the owners it chooses, with the move command (point 6).

## Rationale

**Why owners and kinds.** The folder answers two questions a reader brings to it: whose is this, and what is it. An owner's folder answers the first, and a kind's fixed word the second, the same in every owner. The kinds were already the capability's (DEC-001 point 5), so the layout adds no concept, and only shows those it has.

**Why one library of a kind in an owner.** A second library of one kind in an owner would need a name of its own, and the folder would again hold names that say nothing. Work that needs two notations has two owners, such as a nested owner for each subject.

**Why nesting, and the base by the folder.** A platform's games belong to the platform, and the folder shows it where a nested owner lies under its parent. The base each nested brand needs is the brand above it, so the folder can decide it, and the two cannot disagree. The maintainer weighed the other layout, each game an owner beside the platform and naming the platform's brand as its base, which keeps places short and lets a game change its base without moving. They chose nesting: "I want B" (#3764).

**Why a name is a place.** A place says the owner and the kind wherever the library is named, so a reader of a piece knows from `boardgame/chess/parts/piece` whose part it is and what kind of library holds it. The kind words end the owners, so `/` keeps its job of joining a library to its component (DEC-002 point 4).

**Why commands alone, and an alias for a move.** Made by hand, the folder drifts from the layout, and nothing says so until a piece fails. Made by commands and refused by the check, it holds its shape. A move under nesting changes a library's name, and a released version never changes (DEC-003 point 6). An alias lets every released file keep the name it was written with.

**Why a migration that moves names only.** A version transition may not write a library copy (DEC-003 point 5), since an upgrade restyles nothing. Moving a library and renaming its references writes no value and no form, so no piece draws otherwise, and every released copy keeps its hash.

### Alternatives considered

- **Each nested brand an owner beside its parent, naming its base.** Places stay short, such as `chess/parts/piece`, and a brand changes its base without a move. Declined by the maintainer, who chose nesting (Rationale, "Why nesting").
- **A set with one version for all its libraries.** One lock line for an owner. Rejected: a change of a brand's colours would move its notation and parts too, against the separate change of values, structure and meaning (DEC-001 point 5).
- **A prefix in a flat folder,** such as `pkit-brand` and `pkit-parts`. Needs no change. Rejected: the kind lies in a name a project chooses, so nothing makes it the same in every owner, and the check cannot hold it.
- **Owners as a mark in the list only, with the folder flat.** The list could group libraries without moving a file. Rejected: a reader of the folder sees nothing of it.
- **A move that writes a new version under the new place.** Needs no alias. Rejected: a released version moved would come back unreleased, and every final piece that locks it would lose its lock.

## Implications

- **This record overturns in part,** and each record's top line then reads *Partially superseded by [visual-communication:DEC-084-libraries-by-owner-and-kind]*, naming what is overturned:
  - DEC-003 point 4, "One library to a name": a library's name is its place, which no owner chooses whole (point 4).
  - DEC-004 point 6, "One base, by major version": a nested owner's brand does not mark its base, which where it lies decides, and names only the major (point 3).
- **This record refines, once accepted:**
  - DEC-001 point 5: the three kinds lie in the library folder under the fixed words `brand`, `parts` and `notation`, with `foundations` under `standard`, and an owner's folder holds them (points 1 and 2).
  - DEC-002 point 1, "Libraries": the library folder holds owners, and its layout is this record's.
  - DEC-002 point 4, "Names hold no path marks": a library's name is its place, whose segments `/` joins, and the first kind word ends its owners. Each segment holds no path mark.
  - DEC-003 point 4, "A folder for each version": each version's folder lies in its library's folder, under its owner (point 1). "One list": the list names a library by its place and records its aliases (points 5 and 6).
  - DEC-003 point 5, "Never by a version transition": the migration of point 7 moves a library copy and its names, and writes none of its bytes.
  - DEC-004 point 4: a place enters a token path as its segments (point 4).
  - DEC-004 point 7: a library's own roles and its components' tokens lie under the group of its place.
  - DEC-007: the starter is `standard/parts`.
  - DEC-013 point 2: the capability's folder keeps each shipped library, being built and released, under its place in `standard`.
  - DEC-044 point 2: a brand's chain of bases is the brands above it in the folder, for a nested owner's brand.
- **The build,** under Feature #3764: the commands of point 6, the reading of places, aliases and the base by folder in every command that reads a library, the check of point 6, the migration of point 7, the capability's own libraries moved to `standard`, and the reference of files and the README.
- **Code writers spell a brand's names by its place.** A brand moved changes the names it exports, which code outside the capability reads, so a move of a brand that code reads is breaking for that code (DEC-004 point 5), and the move names each declaration that writes it out.
- **No rule set changes.** The capability's rules name no library's folder.
