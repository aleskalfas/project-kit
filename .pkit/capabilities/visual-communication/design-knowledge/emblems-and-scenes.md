# Drawing an emblem or a scene

How to draw a thing, such as a crown, or a place, such as a harbour at dusk, as one SVG file, in a style the person names or in the brand's finish. What the file may hold is under [Drawings](../files.md#drawings).

## What the field teaches

- **The light comes before the form.** Andrew Loomis: decide first what light you work with, since its kind and its direction change the whole look of a form. The planes that face it most squarely are the lightest, those at a slant take the halftone, and those turned away lie in shadow. Keep all that is lit as one group of values and all that is in shadow as another, each in few values, or the form loses its solidity. *Creative Illustration*.
- **A clear silhouette.** Frank Thomas and Ollie Johnston, on Disney's animators: what is shown in silhouette is seen clearly. *The Illusion of Life*.
- **A drawing starts from a formula, and gets better by correction.** E. H. Gombrich: whoever draws starts from a familiar scheme, and adjusts it to the thing step by step. *Art and Illusion*. So a leaf drawn from a rule stays the rule until someone looks at a leaf.
- **A living form shows what made it.** John Ruskin: look for the lines that had power over a form's past and will have power over its future: the tree in its growth, the cloud in its course, the mountain in its wearing away. *The Elements of Drawing*.
- **A colour that darkens shifts in hue,** as the topic on light, depth and finish says.

## Drawing one

The steps are this topic's own.

1. **Write three things down first:** where the light comes from; the few colours, each a ramp from light to dark that shifts in hue, such as cream, gold, amber, rust and plum, and never through grey; and one idea of form that every drawing of the family shares, such as a ridge that parts a lit side from a shaded one.
2. **Build a made thing from simple solids.** A lantern is a six-sided prism under a pyramid, and a crown's points stand on a tilted ring. Work out in a script where the corners fall, and the far side comes out right by itself.
3. **Look at a living or irregular thing.** Leaves, rock, waves and hills come out dull where one rule is repeated. Look at pictures of the thing itself, and write down what the rule would miss, such as the one leaf that folds. With none to look at, ask the person for some, or choose another subject. Learn from a picture, and trace none.
4. **Check the silhouette at 48 px,** filled with one colour, before any detail. Thicken what vanishes, and part what runs together.
5. **Draw from back to front.** Give each plane its tone by how it faces the light. Where one part lies over another, cut its shadow to the shape of the part below.
6. **Add the edges and highlights as slivers,** filled shapes that swell and die away, since a line that simply stops looks cheap. Then add two or three exact details, and stop.
7. **Look large and small, on light and on dark.** List the faults you see, and mend each at its cause: a wrong plane, never a patch over it. Look again until the list is short and small.
8. **Add effects last, one at a time.** Keep one only where you would miss it. A soft shadow under a part and a glow round a light mostly earn their place, a shadow under the whole emblem mostly does not, and no effect rescues a weak drawing.

A scene has one focal point, its light, and a calm place for a title. Its small things, such as a town's houses, need step 3 as much as a tree does.

## A style in the person's words

With no style asked for, the brand's finish sets how far the light goes: at `flat`, each part is one even colour, and the silhouette does the work; at `quiet`, the planes shade gently, with no gloss; at `full`, they take ramps, highlights and a material.

With one, turn the person's words into answers to seven questions before you draw:

| | "An old woodcut, two or three inks" | "Shapes cut from coloured paper" | "Thin ink, loose watercolour" |
|---|---|---|---|
| Line | wood left between two cuts | none: a thin thing is a strip | one pen that swells, breaks and overshoots |
| Light | the width of the cuts | only the shadow a sheet drops on the next | the paper, left bare |
| Colour | each ink a block, printed over the others | one flat colour a sheet | up to three washes, light first |
| Edges | cut with a knife, a little angular | scissors: long snips, sharp corners | the wash misses the line and dries darker at its rim |
| Texture | missing ink, the plank's grain | a faint, even tooth | grain and pools of pigment |
| Simplifies by | a black shape, opened with cuts | fewer sheets, seen from the front | leaving out |
| Never | a gradient, a blur, a paler tint | an outline, a gloss, a gradient | white paint, an even outline, a smooth metal |

The light, the build, the silhouette and the looking hold in every style. The planes and the ramps do not: in cut paper they look like plastic. So a new style is drawn anew, and never laid over a finished drawing as a filter.

## Colours a brand can change

- **Name a colour for what it is in the drawing,** such as `sea` or `flame`, never for its value, so the name still fits once a brand changes it. A dozen names are plenty, and mixes of two give the steps between them.
- **An effect takes its colour from a name too,** with `flood-color`. A colour written into a filter's numbers stays as it is under every brand.
- **Darken with the ramp's own dark,** multiplied. A violet shadow over gold turns it grey.
- **A see-through edge must not go pale on a dark ground.** A paper texture blended with `feBlend` whitens each see-through pixel, such as a soft shadow's. Multiply it with `feComposite`, `operator="arithmetic" k1="1"`, which leaves a clear pixel clear (W3C, *Filter Effects Module Level 1*).
- **Ink that needs a light ground brings its own paper,** as a shape under it.

## The level to reach

[`lanterns/lanterns.jpg`](lanterns/lanterns.jpg) shows one subject, a lantern, in four styles, on light and on dark, large and at 48 px. From the left:

- [`planes.svg`](lanterns/planes.svg): no style asked for, at a full finish. Its comments name each part in the order it is drawn. Read it whole.
- [`woodcut.svg`](lanterns/woodcut.svg): each ink is a mask, white for wood and black for a cut. Its first 42 lines hold the filters.
- [`cut-paper.svg`](lanterns/cut-paper.svg): a filter for each height a sheet stands at. Read it whole.
- [`ink-and-watercolour.svg`](lanterns/ink-and-watercolour.svg): a filter for each kind of wash. Its first 75 lines hold them, and the rest is long outlines.

Take from them the care, the build and the finish, and how an effect is made. Copy none of their shapes or palettes: a lantern you are asked for is another lantern. At 48 px the woodcut and the ink lose their fine lines, so a use that small takes a simpler drawing of its own.

## Designing and judging by it

- Where does the light come from, and does each plane, shadow and highlight agree with it?
- Is the thing known at once by its silhouette, at 48 px? Which parts came from one rule repeated?
- Does any colour turn grey as it darkens? Does an edge go pale on a dark ground?
- Which effect could go, and the drawing lose nothing? Could a person name the style from the drawing alone, and does anything in it break what that style never does?
- Do drawings of one family share their light, their ramps and their idea of form? As with all this topic asks, what you find here is a matter of taste: a review makes it a note that names the practice, never a fault.

## Works

- E. H. Gombrich, *Art and Illusion: A Study in the Psychology of Pictorial Representation*, 1960.
- Andrew Loomis, *Creative Illustration*, Viking Press, 1947.
- John Ruskin, *The Elements of Drawing*, 1857.
- Frank Thomas and Ollie Johnston, *Disney Animation: The Illusion of Life*, Abbeville Press, 1981.
- W3C, *Filter Effects Module Level 1*.
