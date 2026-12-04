---
id: DEC-085
title: A series lists pieces in reading order, and each one's place in it numbers its exported files
status: proposed
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a project may group some of its pieces into a *series*, such as several decks that tell one longer story in order. A series is one file in the location that lists its pieces in reading order. A piece's *place* is its position in that list, counted from 1, so nobody writes a number by hand: adding a piece, moving it or taking it out changes the places, and the capability derives them. A piece belongs to one series or to none. A piece in a series names its exported files and its current copy with its place in front, such as `01-pkit.v3.en.default.pdf`, so the files sort in reading order wherever they travel. A piece in no series keeps its names as they are. The piece's own name, its folder and everything that names it stay as they were.

## Context

A piece's exported files are named by the piece's name and the export's number ([visual-communication:DEC-006-work-outside-the-engine-and-outputs] point 7), and a published piece's current copy by its name alone. Nothing tells a reader in which order several pieces are meant to be read. A project that tells one story in several decks, because it is too long for one, numbers them by hand, in the piece's name or in a file renamed after the export. The maintainer of a project with two such decks asked for numbering such as `01-pkit-deck-en` and `02-capabilities-deck-en`, but not as "an adhoc action", and not for every deck that follows: "potentially I don't want to add all following decks under this series" ([project-kit#3763](https://github.com/aleskalfas/project-kit/issues/3763)).

A number written into a piece's name would change the name each time the order changes. The name is what a piece's folder, its record of exports and any page that anchors it use, as a library's name is what its locks use, which [visual-communication:DEC-084-libraries-by-owner-and-kind] point 4 keeps fixed for that reason.

## Decision

**A series is a file of the location that lists pieces in reading order. A piece's place is its position in the list, from 1, which the capability derives and no person writes. A piece lies in at most one series. Each exported file and each file of the current copy of a piece in a series carries its place before the piece's name; the piece's name stays as it is.**

### 1. A series is one file that lists its pieces in order

- **Where.** Each series is a file of its own in one folder of the location, beside the pieces, named by the series' name. The series is the project's visual work, as a piece is, so it lies in the location ([visual-communication:DEC-002-files-and-validation] point 1).
- **What it holds.** The pieces it groups, by their names, in the order they are read. It holds no number.
- **Made by commands.** A command makes a series, adds a piece to it at a place, moves a piece within it and takes a piece out. The file stays the project's own, and the check holds whatever it finds there (point 4).
- **Any piece.** A series may hold pieces of any top, a deck, a figure or a web page.

### 2. A piece's place is its position, and the capability derives it

- **The place** of a piece is its position in its series' list, counted from 1. Nobody writes it, so two pieces never share one and no number is skipped.
- **Written with a fixed width,** zero-padded to two digits, or to as many as the series' last place needs, so files sort in reading order: `01`, `02`, …, `10`.
- **A piece in no series has no place.** Joining a series is a choice made piece by piece, so later pieces stay outside unless a person adds them.
- **A piece lies in one series at most,** so a file carries one place.

### 3. The place reaches the names of the exported files and of the current copy

- **The exported file's name** is `<place>-<piece>.v<N>.<language>.<key>.<format>`, such as `01-pkit.v3.en.default.pdf`, and a page's number follows as it does today. A piece in no series is named as before.
- **The current copy** drops the export's number as before: `01-pkit.en.default.pdf`.
- **Read when the export runs.** An export takes the place the series gives at the time it runs, and the record of exports keeps, for each version, the series and the place it was made under. A version already exported keeps its names, and a final piece's files keep those they were handed out under, since no export writes them ([visual-communication:DEC-017-final-and-published-states]).
- **A place that changes** renames the current copy at the next export. The export writes the new files and names each file of the last current copy it did not write again, which stays where it lies until a person removes it ([visual-communication:DEC-017-final-and-published-states] point 7).
- **Only names.** The place is no input of the scene: it changes no page, no fingerprint and no version number, and each piece keeps numbering its own exports.

### 4. The check holds a series

These findings join the capability's check within validation, at the severities the record of files and validation allows ([visual-communication:DEC-002-files-and-validation] point 7):
- **They fail validation:** a series that names a piece the location lacks, a series that names one piece twice, and a piece that two series name.
- **They ask for attention:** a series with no piece, and a published piece whose current copy was written under another place than the one its series now gives, until the next export writes it again.

## Rationale

**Why a list, not a number in each piece.** A number each piece holds is written by hand, and two pieces can take the same one or leave a gap. A list's order is the reading order, written once, and a move is one edit of one file. This is the "not ad hoc" numbering the maintainer asked for.

**Why a file of its own, not a field of the piece.** The order is a fact about several pieces together. Held in each piece, it would be checked only across files, and a move would edit several pieces. One file also shows a reader the whole series at once.

**Why the place reaches file names only.** A piece's name is what its folder, its record of exports and the pages that anchor it use, so a name that changed with the order would break them, as a library's moved name would break its locks (DEC-084 point 4). An exported file travels alone, so it is the file's name that has to show the order (DEC-006 point 7).

**Why one series at most.** A file carries one place. Two series would need two names for one file, or a choice between them.

**Why a place may change.** The order is the author's to revise while a story grows, and the old copy left behind is already named to a person (DEC-017 point 7). Fixed places would leave gaps once a piece left, or stop a piece being put between two others.

### Alternatives considered

- **A number in the piece's name, such as a piece named `01-pkit`.** Rejected. The name changes whenever the order does, and every file that names the piece with it.
- **A `series` and a place field in each piece.** Rejected. The place is then written by hand, and nothing but the check keeps two pieces from one place.
- **Places fixed once a piece is exported.** Rejected. A series could only grow at its end, and a piece taken out would leave a gap in the numbers.

## Implications

- **This record refines, once accepted:**
  - DEC-002 point 1: the location also holds a folder of series, one file for each, beside the pieces.
  - DEC-006 point 7, "The name carries it": a piece in a series carries its place before its name in each exported file's name, and in its current copy's, and the record of exports keeps each version's series and place.
- **No edit to DEC-017.** Its point 7 already names a file of the current copy that an export does not write again, which covers a copy renamed by a change of place.
- **The build,** under Feature #3763: the series' schema and folder, the commands of point 1, the check of point 4, the export's names and record of point 3, and the capability's reference of files and its page on outputs. project-kit then declares its `pkit` and `capabilities` decks a series, in that order.
- **No migration.** A project with no series exports as before.
- **No rule set changes.** The capability's rules name no export's file.
