---
id: DEC-085
title: A series lists pieces in reading order, and each one's position in it numbers its exported files
status: accepted
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a project may group some of its pieces into a *series*, such as several decks that tell one longer story in order. A series is one file in the location that lists its pieces in reading order. A piece's *position* is where it stands in that list, counted from 1, so nobody writes a number by hand: adding a piece, moving it or taking it out changes the positions, and the capability derives them. A piece belongs to one series or to none. A piece in a series names its numbered exports with its position in front, such as `01-pkit.v3.en.default.pdf`, so the files sort in reading order wherever they travel. A piece in no series keeps its names as they are, and the piece's own name and folder never change. A published deck's current copy, the file people open from its folder, carries the position too. A figure's or a web page's current copy keeps its plain name, since other pages link or embed it. A final piece's position is pinned: the series keeps its number, the other pieces' positions go around it, and it never moves.

## Context

A piece's exported files are named by the piece's name and the export's number, and a published piece's current copy by its name alone, since a page links it and a link cannot follow a number ([visual-communication:DEC-006-work-outside-the-engine-and-outputs] point 7; [visual-communication:DEC-018-copy-follows-reader-mode] point 2). Nothing tells a reader in which order several pieces are meant to be read. A project that tells one story in several decks, because it is too long for one, numbers them by hand, in the piece's name or in a file renamed after the export.

The maintainer of a project with two such decks asked the coordinating agent, in the conversation that filed [project-kit#3763](https://github.com/aleskalfas/project-kit/issues/3763), for numbering such as `01-pkit-deck-en` and `02-capabilities-deck-en`. A number kept by hand sounded to them like "an adhoc action", and they may not add every later deck to the series.

A number written into a piece's name would change the name each time the order changes. The name is what a piece's folder, its record of exports and any page that anchors it use, as a library's name is what its locks use, which [visual-communication:DEC-084-libraries-by-owner-and-kind] point 4 keeps fixed for that reason.

## Decision

**A series is a file of the location that lists pieces in reading order. A piece's position is where it stands in the list, from 1, which the capability derives and no person writes. A piece lies in at most one series. Each numbered export of a piece in a series, and the version handed out, carries the position before the piece's name; the piece's name stays as it is. A published deck's current copy carries it too, and a figure's or a web page's keeps its plain name. A final piece's position is pinned.**

### 1. A series is one file that lists its pieces in order

- **Where.** Each series is a file of its own in one folder of the location, beside the pieces, named by the series' name. It is the project's visual work, as a piece is, so it lies in the location ([visual-communication:DEC-002-files-and-validation] point 1), as a brand's declaration to be written out as code does.
- **What it holds.** The pieces it groups, by their names, in the order they are read. It holds no number but a final piece's pin (point 4).
- **Which side it lies on.** It holds a person's choice of order, and the pins that marking a piece final writes. No render, export, release or move of a lock rewrites it. It is neither a content file nor what a program writes, and its own folder tells it apart from both (DEC-002 point 5).
- **Its schema.** It names its schema and its format number at its top, as every file of the capability's format does, and the check's finding on a missing binding covers the series folder (DEC-002 point 3). A series' name takes the shape a piece's name takes (DEC-002 point 4).
- **Its writers.** Commands make a series, add a piece to it at a position, move a piece within it, take a piece out and follow a piece's rename, each saying that it writes (DEC-002 point 9). A person may also edit the file by hand, and the check holds whatever it finds (point 5).
- **Any piece.** A series may hold pieces of any top, a deck, a figure or a web page.

### 2. A piece's position is derived

- **The position** of a piece is counted from 1 along its series' list, each piece taking the next number after the one before it that no final piece pins (point 4). Nobody writes it, so two pieces never share one. A number skipped is a final piece's pin, or one a removed final piece left reserved.
- **Written with a fixed width,** zero-padded to two digits, or to as many as the series' last position needs, so files sort in reading order: `01`, `02`, …, `10`. A series that grows past 99 widens the positions of its members' next exports, and every published deck's current copy is renamed at its next export, asking for attention until then (point 5). A final piece's files keep the width they were handed out with, since its pin holds the number, not its digits. That cost is accepted, since so long a series is rare.
- **A piece in no series has no position.** Joining a series is a choice made piece by piece, so later pieces stay outside unless a person adds them. A copy of a final piece, made for new work ([visual-communication:DEC-017-final-and-published-states] point 3), stays outside too until a person adds it.
- **A piece lies in one series at most,** so a file carries one position.

### 3. The position reaches the names of the numbered exports

- **The exported file's name** is `<position>-<piece>.v<N>.<language>.<key>.<format>`, such as `01-pkit.v3.en.default.pdf`, and a page's number follows as it does today. A piece in no series is named as before.
- **An export of several files** gives each file the position. Where its files name one another, as an HTML export's may, each set names its own: the numbered files the names with the position, and a current copy the names its own files carry, so a copy that leaves the position out leaves it out inside too. No change of position reaches inside a file already written.
- **A published deck's current copy carries it too,** whatever its format: `01-pkit.en.default.pdf`, `01-pkit.en.default.html`. A figure's or a web page's current copy leaves out the position along with the number, such as `flow.en.default.svg` for `03-flow.v2.en.default.svg`. The piece's top decides, never the format. A change of order renames a deck's copy at its next export. In the piece's folder the export replaces the copy whole, so the old name is gone; at a place the piece names, the old file is left behind and the export names it (DEC-017 point 7).
- **Read when the export runs.** An export takes the position the series gives at the time it runs, and the record of exports keeps, for each version, the series and the position it was made under. A version already exported keeps its names. So does a final piece's version handed out, since no export writes it again.
- **Only names.** The series file is never an input of an export's fingerprint ([visual-communication:DEC-016-what-an-export-reads] point 1). So a change of order changes no page, makes no copy stale and takes no version number, and each piece keeps numbering its own exports.
- **The check reads paths, not positions.** Where it asks whether a published piece's current copy is whole ([visual-communication:DEC-017-final-and-published-states] point 6), it reads the paths the record of exports holds, never a name worked out from today's position.

### 4. A final piece's position is pinned

- **Marking final pins it.** The command that marks a piece final ([visual-communication:DEC-017-final-and-published-states] point 1) writes into its series, as that piece's pin, the position its version handed out carries. The other pieces' positions go around the pin (point 2), so putting a piece in or taking one out before it leaves a gap or fills one, and never moves it.
- **Marking final refuses a mismatch.** Where the series and the position the record of exports keeps for the version differ from what the series gives today, the version made in no series included, the command refuses and names the export that makes the version anew. So a pin is always the number the files handed out carry.
- **A final piece stays in its series.** An edit that takes it out is refused, so no other piece takes its number. Where a person removes a final piece's folder, its pin stays as a reserved number.
- **No free number, no edit.** A command that would put a piece between two pins with no number free between them refuses, and names putting it after the later pin.
- **A hand edit** that breaks a pin fails validation (point 5), and writing the pin back from the record of exports mends it.

### 5. The check holds a series

These findings join the capability's check within validation, at the severities the record of files and validation allows ([visual-communication:DEC-002-files-and-validation] point 7):
- **They fail validation:** a series that names, other than as a reserved pin, a piece the location lacks; a series that names one piece twice; a piece that two series name; a final piece whose pin differs from the position its version handed out carries, or that has no pin while its files handed out carry a position; and an order that leaves a piece no free number before a later pin. On a missing piece, the fix names the command that takes the piece out of the series and, where the piece was renamed, the command that follows the rename. On a broken pin, it names writing the pin back from the record of exports.
- **They ask for attention:** a published deck whose current copy was written under another position than its series now gives, until its next export; a series with no piece; a number a removed final piece left reserved; and a piece, in a series or not, whose own name begins with digits and a hyphen, such as `01-pkit`, since its files could not be told apart from a numbered piece's.

## Rationale

**Why a list, not a number in each piece.** A number each piece holds is written by hand, and two pieces can take the same one or leave a gap. A list's order is the reading order, written once, and a move is one edit of one file. This is the numbering kept by the capability that the maintainer asked for.

**Why a file of its own, not a field of the piece.** The order is a fact about several pieces together. Held in each piece, it would be checked only across files, and a move would edit several pieces. One file also shows a reader the whole series at once.

**Why the position reaches file names only.** A piece's name is what its folder, its record of exports and the pages that anchor it use, so a name that changed with the order would break them, as a library's moved name would break its locks (DEC-084 point 4). A numbered export travels alone, so it is the file's name that has to show the order.

**Why a deck's current copy carries the position, and a figure's or a web page's does not.** A deck is opened from its folder and read in order, and nothing embeds it, so its copies should sort as its numbered exports do. A figure or a web page is what other pages link or embed, and a link cannot follow a name that moves: a page linking the old name would find no file, or go on showing an old copy, with no finding, since no check follows a page's link (DEC-017 point 7). The cost for a deck: a page that links its current copy breaks on a change of order. In the deck's folder the export replaces the copy, so the link finds no file; at a place the deck names, the old file stays, named by the export, and the person who reorders removes it and mends the page.

**Why the position alone, not the series' name too.** Feature #3763 asked for names that include the series and the position. The maintainer's own example, `01-pkit-deck-en`, carries the number only, and the series' name would lengthen every file name to say what the folder or the place the files are handed out in already groups. The cost is that a piece named `01-pkit` in no series could take the name a numbered piece takes, which point 5 flags.

**Why one series at most.** A file's name carries one position, so two series would need two names for one file, or a choice between them. Should a later need put a piece in two series, the series' name would have to enter the file's name, and this point would be revisited.

**Why a position may change, but not a final piece's.** The order is the author's to revise while a story grows. Fixed positions for every piece would leave gaps once a piece left, or stop a piece being put between two others. A final piece's files are handed out under their position, and nothing may rename them, so its position is pinned (point 4). A pin, not a refusal of every edit that would move it, since a refusal alone could leave a series no edit mends: a piece removed before a final one would shift it, and keeping the removed piece listed would fail too.

### Alternatives considered

- **A number in the piece's name, such as a piece named `01-pkit`.** Rejected. The name changes whenever the order does, and every file that names the piece with it.
- **A `series` and a position field in each piece.** Rejected. The position is then written by hand, and nothing but the check keeps two pieces from one position.
- **Positions fixed once a piece is exported.** Rejected. A series could only grow at its end, and a piece taken out would leave a gap. Pinning only a final piece's position keeps what that would protect.
- **Refusing every edit that would move a final piece.** Rejected: removing a piece before it could then leave a series that fails validation whatever is done (Rationale).
- **The series' name and the position in each file's name.** Not taken (Rationale).
- **The position in no current copy.** Rejected for decks: a folder of decks would not sort in reading order, which is how a deck's reader finds it.
- **The position in every current copy.** Rejected for figures and web pages: each change of order would leave the pages that link or embed them showing an old copy, silently.

## Implications

- **This record refines, each in place with a pointer to it, once accepted:**
  - DEC-002 point 1: the location also holds a folder of series, one file for each, beside the pieces; point 3: the check's finding on a missing binding covers it; and point 5: a series lies in a folder of its own, apart from content files and from what a program writes.
  - DEC-006 point 7, "The name carries it": a piece in a series carries its position before its name in each numbered export's name and in the version handed out, and the record of exports keeps each version's series and position.
  - DEC-006 point 7, "A published piece's current copy": a published deck in a series carries its position in the copy's name too, and a figure's or a web page's copy leaves it out along with the number.
  - DEC-016 point 1: the series file is no input of an export.
  - DEC-017 point 2: marking final refuses a version made under another series or position than today's, and pins the position; point 6: the check on a whole current copy reads the record of exports' paths; and point 7: removing or renaming a piece in a series also takes it out of the series, or follows the rename there, and a final piece's pin stays.
  - DEC-017's Rationale, "Why no command removes a current copy": a change of a series' order renames a deck's current copy; in its folder the old name is gone, and at a place the deck names the old file is left behind, named, for the person who reorders.
  - DEC-018 point 2: a published deck in a series keeps its position in front of its copy's name, and a figure's or a web page's copy leaves out the position with the number.
- **The build,** under Feature #3763: the series' schema and folder, the commands of point 1, the pins and refusals of point 4, the check of point 5, the export's names and record of point 3, a deck's current copy among them, and the capability's reference of files and its page on outputs. Its tests include a piece whose name begins with digits.
- **No migration.** A project with no series exports as before.
- **No rule set changes.** The capability's rules name no export's file.
