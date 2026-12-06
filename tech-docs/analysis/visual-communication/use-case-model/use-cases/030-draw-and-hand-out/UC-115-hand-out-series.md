---
id: UC-115
title: Hand out several pieces as a series read in order
status: active
actor: core:ACT-developer
other-actors:
  - core:ACT-ai-agent
requirements: []
after:
  - [UC-093, UC-094, UC-095, UC-104]
shortfalls:
  - at: 1
    issue: "#3857"
    record: visual-communication:DEC-085#1
  - at: 2
    issue: "#3856"
    record: visual-communication:DEC-085#2
  - at: 4
    issue: "#3858"
    record: visual-communication:DEC-085#3
  - at: "1a"
    issue: "#3856"
    record: visual-communication:DEC-085#5
  - at: "4a"
    issue: "#3859"
    record: visual-communication:DEC-085#3
  - at: "5a"
    issue: "#3857"
    record: visual-communication:DEC-085#1
  - at: "5b"
    issue: "#3861"
    record: visual-communication:DEC-085#4
  - at: "5c"
    issue: "#3857"
    record: visual-communication:DEC-085#4
pkit:
  friction:
    anchors:
      record:
        - visual-communication:DEC-085#1
        - visual-communication:DEC-085#2
        - visual-communication:DEC-085#3
        - visual-communication:DEC-085#4
        - visual-communication:DEC-085#5
        - COR-017
        - COR-013
---

# UC-115 — Hand out several pieces as a series read in order

**Goal:** Hand out several pieces as one series, so their files sort in the order they are read when I put them in one folder.

**Other actors:**

- **AI agent** (`core:ACT-ai-agent`): does the work for the developer, and may run any step the developer runs.

**Preconditions:** **From [UC-093](../010-make/UC-093-build-presentation.md), [UC-094](../010-make/UC-094-put-figure-in-page.md), [UC-095](../010-make/UC-095-draw-views-of-system.md), or [UC-104](../020-build-libraries/UC-104-add-kind-of-piece.md):** The pieces exist.

**Assumptions:**

- The project has visual-communication installed ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md)).

**Trigger:** One story is too long for one piece, such as a talk told in two decks, and its readers must meet the pieces in order.

**Main path:**

1. The developer makes a series, such as `pkit`, and puts the pieces in it in the order they are read: the `pkit` deck, then the `capabilities` deck.

> [!WARNING]
> **Not built yet:** the system keeps no series, and no command makes one or puts a piece in it. [DEC-085 point 1](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#1-a-series-is-one-file-that-lists-its-pieces-in-order) decides that a series is one file that lists its pieces in order, which commands write, and #3857 tracks it.

2. The system gives each piece its position, counted from 1 along the series: the `pkit` deck is `01` and the `capabilities` deck `02`. No person writes a position.

> [!WARNING]
> **Not built yet:** no piece has a position. [DEC-085 point 2](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#2-a-pieces-position-is-derived) decides that the system derives each piece's position from its series, and #3856 tracks it.

3. The developer asks for each piece's exports.
4. The system names each numbered export of a piece with its position before the piece's name, and writes the series' exports into one folder named by the series, `exports/<series>/`, such as `exports/pkit/01-pkit.v3.en.default.pdf` beside `exports/pkit/02-capabilities.v1.en.default.pdf`. So the files lie together in reading order where they are made. Each piece keeps its own name and the folder that holds it, and numbers its own exports as before.

> [!WARNING]
> **Not built yet:** an export's name opens with its piece's name, never a position, and each piece writes its exports into a folder of its own. [DEC-085 point 3](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#3-the-position-reaches-the-names-of-the-numbered-exports) decides that the position comes before the piece's name in each numbered export's name, and that a series' pieces export into one folder named by the series, and #3858 tracks it.

5. The developer puts the files to hand out in one folder, such as a shared drive, and hands them out. They sort in the order the pieces are read.

**Variants:**

- **1a.** The developer edits the series by hand, and names a piece the project lacks, names one piece twice, or names a piece that another series names. The system's check fails the series and names the piece. A piece lies in one series at most, so each file carries one position.

> [!WARNING]
> **Not built yet:** the check reads no series. [DEC-085 point 5](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#5-the-check-holds-a-series) decides what fails a series, and #3856 tracks it.

- **4a.** The `pkit` deck is published, and its top declares that its current copy carries its position, as the foundations' deck does. Its current copy carries the position too, such as `01-pkit.en.default.pdf`, so a folder of decks sorts in reading order. A figure's or a web page's current copy keeps its plain name, such as `flow.en.default.svg`, since other pages link or embed it.

> [!WARNING]
> **Not built yet:** no top declares whether its current copy carries a position, and no current copy carries one. [DEC-085 point 3](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#3-the-position-reaches-the-names-of-the-numbered-exports) decides that the piece's top declares it, and #3859 tracks it.

- **5a.** Later, the story changes, and the `capabilities` deck is to be read first. The developer moves it to the start of the series. The system gives it the position `01`, and the `pkit` deck `02`. The order changes no page, and no export takes a new number for it. Each deck's next export carries its new position, and each export already made keeps its name. The path rejoins at step 3.

> [!WARNING]
> **Not built yet:** no command moves a piece within a series. [DEC-085 point 1](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#1-a-series-is-one-file-that-lists-its-pieces-in-order) decides that one does, and #3857 tracks it.

- **5b.** The `capabilities` deck's talk was given, and the developer marks the deck final, naming its version handed out, as in [UC-102](UC-102-hand-out-pdf.md)'s variant 4a. The system writes the deck's position, `02`, into the series as its pin. Later, the developer moves the `pkit` deck after it. The `capabilities` deck keeps `02`, the `pkit` deck takes `03`, and `01` stays free for a piece put before it. So the files handed out keep the number they carry.

> [!WARNING]
> **Not built yet:** marking a piece final writes nothing into a series. [DEC-085 point 4](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#4-a-final-pieces-position-is-pinned) decides that it pins the piece's position, and #3861 tracks it.

- **5c.** The developer tries to take a final piece out of its series, or to put a piece between two pinned positions with no number free between them. The system refuses, and changes nothing. Where no number is free, it names putting the piece after the later pin.

> [!WARNING]
> **Not built yet:** no command takes a piece out of a series, or puts one in. [DEC-085 point 4](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#4-a-final-pieces-position-is-pinned) decides what such a command refuses, and #3857 tracks it.

**Postconditions:** The files handed out sort in the order the pieces are read, each name opening with its piece's position, and each piece keeps its own name.

**Minimal guarantees:**

- A final piece's position never moves, so a file handed out never carries a number its series no longer gives that piece ([DEC-085 point 4](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#4-a-final-pieces-position-is-pinned)).
- A change of the series' order never changes a page or a file already exported ([DEC-085 point 3](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#3-the-position-reaches-the-names-of-the-numbered-exports)).

## Sources

- **The goal:** drawn from Feature #3763. The maintainer of project-kit asked, in the conversation that filed it, for numbering such as `01-pkit-deck-en` and `02-capabilities-deck-en`, kept by the capability rather than by hand. The goal rests on a series listing its pieces in reading order, and on each piece's position reaching the names of its numbered exports (DEC-085 points [1](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#1-a-series-is-one-file-that-lists-its-pieces-in-order) and [3](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#3-the-position-reaches-the-names-of-the-numbered-exports)).
- **The steps and the guarantees:**
  - **Step 1 and variant 5a:** a series is one file that lists its pieces in reading order, and commands make it, add a piece at a position and move one ([DEC-085 point 1](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#1-a-series-is-one-file-that-lists-its-pieces-in-order)).
  - **Step 2:** a piece's position is counted from 1 along its series, and no person writes it ([DEC-085 point 2](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#2-a-pieces-position-is-derived)).
  - **Steps 4 and 5, variant 4a and the second guarantee:** each numbered export carries the position before the piece's name, so the files sort in reading order wherever they travel. A series' pieces export into one folder named by the series, so their files lie together in reading order. A published piece's current copy carries the position where the piece's top declares so. The series file is no input of an export, so a change of order changes no page and takes no export number ([DEC-085 point 3](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#3-the-position-reaches-the-names-of-the-numbered-exports)).
  - **Variant 1a:** the check fails a series that names a piece the project lacks, names one twice, or names one another series names ([DEC-085 point 5](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#5-the-check-holds-a-series)).
  - **Variants 5b and 5c and the first guarantee:** marking a piece final pins its position. The other pieces' positions go around the pin, an edit that takes a final piece out is refused, and a put with no number free between two pins is refused ([DEC-085 point 4](../../../../../../.pkit/capabilities/visual-communication/decisions/DEC-085-series-of-pieces.md#4-a-final-pieces-position-is-pinned)).
