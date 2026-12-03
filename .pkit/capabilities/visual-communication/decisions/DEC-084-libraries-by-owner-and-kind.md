---
id: DEC-084
title: The library folder keeps libraries by owner and kind, and a nested owner's brand builds on its parent's
status: proposed
date: 2026-12-03
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the library folder holds one folder for each *owner*, and each owner's folder holds its libraries under fixed words for their *kind*: `foundations`, `brand`, `notation` and `parts`. So a person opening the folder sees whose each library is, and inside any owner the same word means the same kind. The capability's own libraries lie under the owner `standard`. An owner may hold owners, to any depth, such as a platform holding each of its games, and a nested owner's brand builds on the brand above it. Where a library lies is its *place*, such as `acme/parts`, and a piece names a component by that place, such as `standard/parts/card` or `boardgame/chess/parts/piece`. A library keeps the name it has, which its files, its tokens, the code written from it and every lock go on using, so moving it breaks none of them. Each library keeps its own versions. The capability's commands alone make and move the folder, its check refuses what does not fit, and a migration moves an installed project's libraries into place without changing a byte of them.

## Context

The library folder holds one folder for each library, under the library's name ([visual-communication:DEC-003-change-over-time] point 4). The names say nothing of what a library holds. A brand, a component library and a notation sit side by side, and a reader learns that `starter` holds components, or that `neutral` is a brand, only from the capability's documentation. A project that keeps a brand, a notation and a component library of its own gives them three unrelated names, or makes up a prefix to keep them together. The maintainer of a project that did so said of the folder: "If something came to the libraries folder first time I think that he should be able to understand what is what and the same when he open own brand folder" ([project-kit#3764](https://github.com/aleskalfas/project-kit/issues/3764)).

The kinds themselves stand. A brand holds values, a component library structure and a notation meaning, so a piece can take parts of one owner in the brand of another ([visual-communication:DEC-001-visual-communication-discipline] point 5). What is missing is a layout that shows them.

A family of brands is missing from the folder too. The founding record tested the design on a platform whose games each restyle the platform's look within its limits (DEC-001, Context). A brand builds on one base, which it names, and the base says which of its values the brand may change ([visual-communication:DEC-004-brands-and-notations] point 6, [visual-communication:DEC-044-brand-own-component-tokens] point 2). Nothing in the folder shows that a game's brand belongs to the platform's. The same maintainer asked how a platform's brand relates to the brand of "each board game", where the games "use some general brand UI for controls when the game itself will not have overrides for them" (#3764).

Last, a person keeps the folder by hand today: they make a library's folder and name it, and the check reads what they made. The maintainer asked that "the libraries folder should be well managed by scripts of visual capability", so that a person does "not do anything manually" (#3764).

A library's name already does two jobs besides naming its folder. It enters every token path of the library's own roles and component tokens, and so the names that code written from a brand reads (DEC-004 points 4, 5 and 7). And a released version names the libraries it builds on and uses by their names, and never changes (DEC-003 point 6). So the folder can change only where no name does.

## Decision

**The library folder holds one folder for each owner, and an owner's folder holds its libraries under the words of their kinds and the owners it holds. Where a library lies is its place, which a piece writes to name it. A library's name stays as it is, in its files, its tokens, the code written from it, every lock and every released version. A nested owner's brand builds on the nearest brand above it, which its file names and the check holds. The capability's commands alone make and move the folder, its check refuses what does not fit, and one migration moves an installed project into the layout.**

### 1. An owner's folder holds its libraries by kind

- **An owner** is a folder of the library folder that holds libraries, other owners, or both. It says whose the libraries are in the project's eyes. The *owner that releases* a library (DEC-001 point 5) is often the one its folder names, and need not be: a game's team may release the brand that lies under its platform's owner.
- **A kind word** is one of four fixed words: `foundations`, `brand`, `notation` or `parts`. Each holds one library of the matching kind (DEC-001 point 5): `brand` a brand, `notation` a notation, and `parts` and `foundations` a component library, `foundations` the one that declares the shared roles and the capability's top components. The kind a library's own file declares stays as it is, `components` for a component library, and the check holds it equal to the word's, so the format does not change.
- **A brand that holds a top or a part** lies under `brand` all the same ([visual-communication:DEC-034-brand-drawings] point 4). The word follows the kind the file declares, not what the library adds.
- **At most one library of each kind** lies in an owner's folder, and the owner holds only the kinds it needs. Each library's folder holds a folder for each of its versions, as the library folder holds them today (DEC-003 point 4).
- **Reserved words.** No owner takes a kind word as its name, so a place's owners end at its first kind word. Nor does one take `piece`, the word by which `use` names the piece itself ([visual-communication:DEC-002-files-and-validation] point 4). A project's owner never takes `standard` (point 2). An owner's name takes the shape every name takes (DEC-004 point 4).

### 2. The capability's own libraries lie under the owner `standard`

- **In a project's library folder,** the foundations lie at `standard/foundations`, the neutral brand at `standard/brand` and the starter at `standard/parts`. The command that brings a shipped library in copies it to that place (DEC-003 point 5).
- **`standard` is the capability's.** It holds only the libraries the capability ships, and only `standard` holds `foundations`.
- **The capability's own folder keeps its layout.** The versions it ships keep their places there, which nothing renames ([visual-communication:DEC-013-shipped-library-releases] point 2). Only the copy in a project's library folder lies at the place.

### 3. Owners nest, and a nested owner's brand builds on the brand above it

- **An owner may hold owners,** to any depth, with no folder between: `boardgame/chess` is the owner `chess` in the owner `boardgame`.
- **The base of a nested owner's brand is the nearest brand above it:** the brand of its parent owner or, where that owner holds none, of the nearest owner above it that does. The command that starts the brand writes that base into the brand's file, by its name and the major it fits (DEC-004 point 6), and the check holds that the base its file names is the one the folders give it. So the folders decide the base, and a released brand's file still says what it was released on.
- **A brand under a top owner** builds on `standard/brand`, where its file names that brand as its base, or on no brand.
- **So the folders and the chain of bases agree.** A brand's chain of bases (DEC-044 point 2) is the brands above it in the folder, then `standard/brand` where the top one builds on it.
- **The base keeps its say.** What a nested brand may change is what the brand above it opens to it, as for any base (DEC-004 point 6, DEC-044 point 2). A value it does not change, such as a platform's controls, is the base's.

### 4. A piece names a library by its place, and a library's name stays

- **A library's place** is its owners, then its kind word, joined by `/`, such as `standard/parts` or `boardgame/chess/brand`. One place holds one library.
- **A piece names a component by place,** such as `standard/parts/card` or `boardgame/chess/parts/piece`, in its `use`, and its brand and notations by their places. A reference whose segments hold a kind word reads as a place up to that word. One whose segments hold none reads its first segment as a library's name, so a piece written before still reads. No component takes a kind word as its name.
- **A library's name stays the name its file gives it,** unique in the location (DEC-003 point 4). Its own roles and its component tokens lie under it in every token path, and code written from a brand reads it (DEC-004 points 4, 5 and 7). A lock names each library by it (DEC-001 point 7), and so do a library's files, where they name the libraries they build on and use. A place depends on the location, and a library travels to other repositories whole (DEC-003 point 4), where its place may differ, while its name goes with it.
- **The command that starts a library** proposes its name from its place, such as `boardgame-chess-brand`, and the person may choose another. It is fixed there, and no move changes it.
- **A piece mixes libraries of any owners,** and draws every component in its one brand, since a component names roles and never values (DEC-001 point 5).

### 5. Each library keeps its own versions

- **Versions stay a library's own.** A brand's new version moves no other library of its owner.
- **The location's list** names each library by its name, with its place, its source, its versions and the hash of each released one (DEC-003 point 4).
- **A library pulled from another repository** keeps its name. Its place is the place the project gives it, where the command that fetches it puts it.

### 6. The capability's commands alone make and move the folder

- **A person makes no folder of the layout by hand.** A command brings in the capability's own libraries under `standard` (DEC-003 point 5). Another starts a library of a kind under an owner, making the owner where it is new. The release and prune commands keep the versions ([visual-communication:DEC-019-lock-moves-and-pruning] points 9 and 10).
- **A move is a command a person runs.** It moves a library, or an owner with all it holds, to another place. A library's name does not change, so no lock, no library version and no written code changes. It rewrites the places that pieces give the moved libraries, as a diff the person reviews, as any rewrite of what people wrote is (DEC-003 point 2).
- **A move keeps every released brand's base.** It refuses where a brand it moves would come under a brand other than the base its released versions name. A brand with no released version has its base rewritten in the move's diff.
- **A command lists the owners as a tree,** each with its libraries, their names and versions, and the base each brand builds on.
- **The check refuses what the project can correct** (DEC-002 point 7): in an owner's folder, a folder that is neither a kind word nor an owner; an owner named with a reserved word; a second library of one kind in an owner; `foundations` outside `standard`, or anything but a shipped library under `standard`; a library whose file declares another kind than its word; a file outside a version's folder; a version the list does not name; and a brand whose file names a base other than the one the folders give it. A fault inside a released version, which only its owner corrects, never fails.

### 7. An installed project moves to the layout once

- **The migration moves folders, and records places.** It moves each library's folder, whole and unchanged, to its place, and writes the place into the location's list. It writes no byte of any library version, no piece, no content, no lock and no name. A piece goes on reading each library by its name (point 4), and draws as before.
- **It acts only on a positive sign:** a folder at the top of the library folder that the list names as a library, that holds version folders and no kind word. It finds a library already in place, and leaves it. It deletes nothing: a folder it cannot place stays where it lies, and the check asks for attention to it.
- **Where each goes.** A shipped library goes to its place under `standard`, told from the list's source and name. A project's library of name `<n>` goes to `<n>/<kind>`, but for a brand built on a brand of the project's, which goes under that brand's owner, so `<base owner>/<n>/brand`, and an existing chain of bases comes out valid. A library whose name is a reserved word stays where it lies, for a person to move.
- **The project then gathers its own libraries** under the owners it chooses, with the move command (point 6), and rewrites its pieces to places on request.

## Rationale

**Why owners and kinds.** The folder answers two questions a reader brings to it: whose is this, and what is it. An owner's folder answers the first, and a kind's fixed word the second, the same in every owner. The layout adds the owner, the place and the kind word, and keeps the three kinds of content as they were (DEC-001 point 5).

**Why one library of a kind in an owner.** A second library of one kind in an owner would need a name to tell it apart in the folder, and the folder would again hold names that say nothing. The cost: work that needs two notations, or two component libraries, puts one under a nested owner, such as one for each subject.

**Why nesting, and the base by the folder.** A platform's games belong to the platform, and the folder shows it where a nested owner lies under its parent. Two layouts were weighed: each game an owner beside the platform, naming the platform's brand as its base, with short places and a base a game changes without moving; or each game nested under the platform. The maintainer weighed that under nesting a moved game changes its place and the places pieces write, and chose nesting: "I want B" (#3764). That cost is bounded here: a move changes only places in pieces, in a diff a person reviews, never a name. And the base the folders give a nested brand, which the maintainer chose to follow from the folders alone ("yes", #3764), is written into its file, so a released brand never changes what it builds on by a move.

**Why a place for pieces and a name for everything else.** A person reads a piece, and a place tells them whose part it is and what kind of library holds it. A name does three jobs a place cannot: it travels with a library to another repository, where the folder differs; it lies in released files, which never change (DEC-003 point 6); and it enters the names code reads, which a move must not break (DEC-004 point 5). Kept, the name keeps every released version and every exported token as it was, with no alias to keep and no record to rewrite.

**Why commands alone.** Made by hand, the folder drifts from the layout, and nothing says so until a piece fails. Made by commands and refused by the check, it holds its shape.

**Why a migration that moves folders only.** A version transition may write no library copy (DEC-003 point 5), since an upgrade restyles nothing. Moving a copy's folder whole writes none of its bytes, keeps its hash and changes no name, so no piece draws otherwise, and the protection a copy has, that no transition changes what it holds, stands. Without the move, every installed project would keep a flat folder the layout's commands and check do not read.

### Alternatives considered

- **Each nested brand an owner beside its parent, naming its base.** Places stay short, such as `chess/parts/piece`, and a brand changes its base without a move. Declined by the maintainer, who chose nesting (Rationale, "Why nesting").
- **A brand under a top owner may build on the brand of another top owner,** such as a platform's brand pulled from another repository. A game's project could keep the platform beside it. Not taken: the folders would no longer show every chain of bases, and the same project can put the game under the platform's owner instead.
- **A library's name is its place, with an alias for a former name.** One spelling everywhere. Rejected: a move would change the names in token paths and so in code written from a brand, and a released version's own names; aliases would have to map token groups, live for ever and follow chains of moves, and a library pulled into another repository would have to keep its source's place.
- **A set with one version for all its libraries.** One lock line for an owner. Rejected: a change of a brand's colours would move its notation and parts too, against the separate change of values, structure and meaning (DEC-001 point 5).
- **A prefix in a flat folder,** such as `acme-brand` and `acme-parts`. Needs no change. Rejected: the kind lies in a name a project chooses, so nothing makes it the same in every owner, and the check cannot hold it.
- **No migration: the capability reads both layouts, and a person moves each library by command.** Leaves every copy where it lies. Rejected: every command and the check would read two layouts for good, and a project that never moved would never see the layout.
- **The capability's own folder in the same layout.** Would put its shipped versions at their `standard` places too. Rejected: it renames released places, which nothing may (DEC-013 point 2), and no reader of a project's folder sees the capability's.

## Implications

- **This record overturns in part** [visual-communication:DEC-003-change-over-time] point 5, "Never by a version transition": the migration of point 7 moves each library copy's folder whole, which that point lets no migration do. DEC-003's top line then reads *Partially superseded by [visual-communication:DEC-084-libraries-by-owner-and-kind]*, naming that sentence.
- **This record refines, once accepted:**
  - DEC-001 point 5: a library lies in the library folder under an owner and the word of its kind, `foundations` and `parts` both for component libraries (point 1).
  - DEC-002 point 1, "Libraries": the library folder holds owners, and its layout is this record's.
  - DEC-002 point 4, "Names hold no path marks" and "`use` is read with its library": `/` also joins a place's owners and kind word, so `use` may name a library by its place; a library's name still holds no `/`. No owner takes `piece`, and no component a kind word (points 1 and 4).
  - DEC-003 point 4: each version's folder lies at its library's place (point 1); the list records each library's place (point 5); a library pulled from another repository keeps its name and takes the place the project gives it (point 5).
  - DEC-004 point 6, "One base, by major version": a nested owner's brand names as its base the brand the folders give it, and a brand under a top owner builds on `standard/brand` or on none, so no brand builds on a brand of another owner beside it (point 3). This narrows which brand a base may be, and keeps how a base is named and what it opens.
  - DEC-007: the starter lies at `standard/parts` in a project's library folder, under its name `starter`.
  - DEC-013 point 5: the command copies a shipped version to its place under `standard`.
  - DEC-044 point 2: a brand's chain of bases is the brands above it in the folder (point 3).
- **No edit to the records that name a library in a token path** — DEC-004 points 4, 5 and 7, [visual-communication:DEC-008-library-role-defaults] points 1 and 4, [visual-communication:DEC-035-component-tokens], DEC-044 points 1, 4 and 5, [visual-communication:DEC-072-shared-type-roles] point 3 — nor to [visual-communication:DEC-005-engine-and-plugins] point 8's versioned spellings: a library's name, and every token path and spelling made from it, stays as it was. DEC-034's open question, whether a brand may name a brand other than its base, stays open.
- **The build,** under Feature #3764: the commands of point 6, reading places in pieces beside names, the check of point 6, the migration of point 7, and the reference of files and the README.
- **No rule set changes.** The capability's rules name no library's folder.
