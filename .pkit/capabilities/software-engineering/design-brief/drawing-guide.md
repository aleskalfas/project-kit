# Drawing a design brief's picture

How to draw a picture of a design brief by hand, as SVG ([software-engineering:DEC-020-design-brief] point 3). You write the shapes without seeing them, so this guide gives the sizes that keep a label inside its box.

## Which picture

- **The main picture** shows the system: its main parts and what they talk to. Start it from [`examples/system.svg`](examples/system.svg).
- **Another picture** is added only where it shows something the words explain poorly. For what happens in what order, or how data moves, start from [`examples/steps.svg`](examples/steps.svg). For a layout before and after, start from the system, drawn once for each.
- **No formal notation.** A reader needs no key to it: boxes, arrows and plain words.
- **It costs 200 words** of the brief's 1,450, so a picture that repeats another goes.

## How to draw it

- **Few boxes.** Up to about seven. Leave out what the reader does not need for this decision, or join it into one box.
- **Big labels.** A box has a name of one to three words, and one short line that says what it does.
- **Short arrows, each with a word or two on it** that say what passes, such as "asks" or "new titles, each night". An arrow runs straight, or turns once.
- **One box stands out,** in colour: the part this work builds, or the part whose choice matters most. Say in the text what the colour marks.
- **A dashed box** is run by someone else.
- **Numbered steps** take the numbers of the steps in the brief's text.

## Sizes that fit

The canvas is 760 wide, as wide as a page shows it, and as high as the picture needs.

| What | Size |
| --- | --- |
| A box's name | 18 pixels, bold: allow 10 a character |
| Every other label | 15 pixels: allow 8 a character |
| A box | 24 wider than its longest line, and 64 to 90 high |
| The two lines in a box | 22 to 25 apart |
| A gap an arrow crosses with a label beside it | the label's width and 20 more |
| A label above its arrow | its baseline 9 above the line |

So a box whose line is "decides who gets a book", 23 characters, is at least 23 × 8 + 24 = 208 wide.

## Before you hand it over

Work through the numbers, since you cannot look:

1. Each label's width fits its box, or the gap beside its arrow.
2. No two boxes share any ground, and no label lies on a box, a line or another label.
3. Each arrow starts at one box's edge and ends 4 short of another's.
4. Nothing lies outside the canvas that `viewBox` gives.
5. The `<title>` says in words what the picture shows, and nothing of the example's own story is left, in the shapes, the title or the comments.

Keep the white ground, so the picture reads on a dark page too. Keep the fonts and colours in the file's own `<style>`, since a page that shows the picture loads nothing else for it.
