# Drawing an emblem or a scene

How to draw a thing, such as a crown, or a place, such as a harbour at dusk, as one SVG file, in a style the person names or in the brand's finish. What the file may hold is under [Drawings](../files.md#drawings).

## What the field teaches

- **The light comes before the form.** Andrew Loomis: decide first what light you work with. The planes that face it most squarely are the lightest, those at a slant take the halftone, and those turned away lie in shadow. Keep what is lit as one group of few values and what is in shadow as another, or the form loses its solidity. *Creative Illustration*.
- **A clear silhouette, and one thing said.** Frank Thomas and Ollie Johnston, on Disney's animators: what is shown in silhouette is seen clearly, and only one thing is shown at a time. *The Illusion of Life*.
- **A figure starts from its action and its weight.** Preston Blair: draw first the line of action, through the figure's main action, and build the body over it. *Cartoon Animation*. Loomis: ask how the weight is carried. A body that leans one way puts out an arm or a leg on the other. *Figure Drawing for All It's Worth*.
- **A living form shows what made it.** John Ruskin: look for the lines that had power over a form's past and will have it over its future, such as a tree's growth. *The Elements of Drawing*.

## Drawing one

The steps are this topic's own.

1. **Write three things down first:** where the light comes from; the few colours, each a ramp from light to dark that shifts in hue, never through grey, as the topic on light, depth and finish says; and one idea of form that every drawing of the family shares, such as a ridge between a lit side and a shaded one.
2. **Build a made thing from simple solids.** A lantern is a six-sided prism under a pyramid, and a crown's points stand on a tilted ring. Work out in a script where the corners fall.
3. **Look at a living or irregular thing.** Leaves, rock and waves come out dull where one rule is repeated. Look at pictures of the thing, and trace none. Write down what the rule would miss, such as the one leaf that folds. With no picture, ask the person for some, or choose another subject.
4. **Check the silhouette at 64 px,** before any detail. In a copy of the file, group the thing without its ground or its glow, give the group a filter that turns it black, `<feFlood/><feComposite in2="SourceAlpha" operator="in"/>`, and show the copy with `pkit visual produce --drawing`. Thicken what vanishes, and part what runs together.
5. **Draw from back to front.** Give each plane its tone by how it faces the light. Where one part lies over another, cut its shadow to the shape of the part below. Where two shapes meet along one edge, run the lower on under the upper, or a hairline shows.
6. **Add the edges and highlights as slivers,** filled shapes that swell and die away, since a line that simply stops looks cheap. Then add two or three exact details to each object, and stop. A group of things, such as fruit in a bowl, reads as one mass first, with one outline and one range of values.
7. **Look large and small, on light and on dark.** List the faults, and mend each at its cause, never with a patch over it, until the list is short and small.
8. **Add effects last, one at a time.** Keep one only where you would miss it: mostly a soft shadow under a part or a glow round a light, and seldom a shadow under the whole emblem.

A scene has one focal point, its light, and its small things, such as a town's houses, need step 3 too. A cover's scene keeps a calm place for the title; one inside an emblem needs none.

## A figure, and a frame

- **Settle the pose before the solids.** A load is seen to pull where the body leans against it, and the feet stand under both.
- **Give it one intent,** such as "listening for a step". The pose says it first, and the eyes and the mouth agree.
- **Build hands and feet as simple solids too,** such as a block for the palm and a wedge for the foot. Look at each enlarged, in a copy with a smaller `viewBox`.
- **Part the figure from its ground by value,** light on dark or dark on light, and never by hue alone.
- **Overlap two shapes clearly, or keep them apart.** Where they only touch, a far tree seems to grow out of a head.
- **What breaks out of a frame takes an edge of the paper with it,** a slightly larger shape under it, so that it stands on dark. Ink that needs a light ground brings its whole paper.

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

The light, the build, the silhouette and the looking hold in every style. The planes and the ramps do not: in cut paper they look like plastic. So a new style is drawn anew, never laid over a finished drawing as a filter.

A grain is noise that cuts holes in a shape: `feTurbulence`, its contrast raised by `feColorMatrix`, then `feComposite` with `operator="in"`. For crayon, a coarse noise cuts the whole shape. For an airbrush, a fine one is taken from the shape's blurred alpha, so its edge breaks into dots.

## Colours a brand can change

- **Name a colour for what it is in the drawing,** such as `sea` or `flame`, never for its value. A dozen are plenty, and mixes of two give the steps between.
- **An effect takes its colour from a name too,** with `flood-color`. One written into a filter's numbers never changes.
- **Darken with the ramp's own dark,** multiplied. Violet over gold turns grey.
- **A see-through edge must not go pale on a dark ground.** A paper texture blended with `feBlend` whitens a soft shadow. Multiply it with `feComposite`, `operator="arithmetic" k1="1"`, which leaves a clear pixel clear.

## The level to reach

[`lanterns/lanterns.jpg`](lanterns/lanterns.jpg) shows one subject, a lantern, in four styles. From the left:

- [`planes.svg`](lanterns/planes.svg): no style asked for, at a full finish. Its comments name each part.
- [`woodcut.svg`](lanterns/woodcut.svg): each ink is a mask, white for wood and black for a cut. Its first 42 lines hold the filters.
- [`cut-paper.svg`](lanterns/cut-paper.svg): a filter for each height a sheet stands at.
- [`ink-and-watercolour.svg`](lanterns/ink-and-watercolour.svg): a filter for each kind of wash. Its first 75 lines hold them.

Read the first and the third whole. Take the care, the build and how an effect is made, and copy no shape or palette. At 48 px the woodcut and the ink lose their fine lines, so a use that small takes a simpler drawing.

## Designing and judging by it

- Where does the light come from, and does each plane, shadow and highlight agree with it?
- Is the thing known at once by its silhouette, at 64 px? Which parts came from one rule repeated, and which shapes touch by accident?
- Do a figure's feet carry its weight, and do its pose and its face say one thing?
- Does any colour turn grey as it darkens, or an edge go pale on a dark ground?
- Which effect could go, and the drawing lose nothing? Could a person name the style from the drawing alone?
- Do drawings of one family share their light, their ramps and their idea of form? What you find here is a matter of taste: a review makes it a note that names the practice, never a fault.

## Works

- Preston Blair, *Cartoon Animation*, Walter Foster, 1994.
- Andrew Loomis, *Figure Drawing for All It's Worth*, Viking Press, 1943, and *Creative Illustration*, Viking Press, 1947.
- John Ruskin, *The Elements of Drawing*, 1857.
- Frank Thomas and Ollie Johnston, *Disney Animation: The Illusion of Life*, Abbeville Press, 1981.
- W3C, *Filter Effects Module Level 1*.
