# Light, depth and finish

How light, shadow, shifts of colour, see-through layers and material finish a page, and when an effect is better left out. What a colour means is the topic on colour's.

## What the field teaches

- **One light for the page.** Josh Comeau: decide on a single light source for every element of a page, so that all its shadows fall one way. "Designing Beautiful Shadows in CSS". Vilayanur Ramachandran: when the eye reads shape from shading, it assumes one light over the whole image. "Perception of Shape from Shading". Google's *Material Design 1* uses two, a key light and an ambient one. That edges and gradients follow the page's light too is this topic's own reading.
- **A light the viewer can account for.** James Gurney: a light is motivated where the viewer understands its source. "Motivated Light".
- **A colour that darkens shifts in hue too.** Erik Kennedy: for a darker variation of a colour, move its hue as well, towards red, green or blue, whichever is closest. "Color in UI Design". NASA's Earth Observatory builds a palette by changing hue and saturation along with a steady change in lightness. "The 'Perfect' Palette".
- **How two colours are mixed decides what lies between them.** The W3C's *CSS Color 4* warns that a blend mixed in sRGB can come out too dark or greyish. It names the colour space OKLab for an even blend, and OkLCh for one that should not grey. Björn Ottosson made OKLab so that a blend runs in even steps. "A Perceptual Color Space for Image Processing".
- **A shadow says what lies over what.** *Material Design 1*: a shadow shows how far apart two surfaces lie. Microsoft: a shadow is there for a purpose, not for looks. "Shadows in Windows Apps". Comeau differs in part: he also draws shadows to make a page feel tactile. He gives a shadow the hue of the ground it falls on, darker and less saturated.
- **What makes a layer read as see-through.** Manish Singh and Barton Anderson, on Fabio Metelli's model: the lighter side of the ground stays the lighter side under the layer, the two sides differ less there than outside it, and the outlines of ground and layer run on unbroken where they cross. What people see departs from the model in places, they found, so it is a guide. "Toward a Perceptual Theory of Transparency".
- **Mostly flat, with a little depth.** Kate Moran's middle way for interfaces is mostly flat, with subtle shadows, highlights and layers. "Flat Design". Apple asks that its own glass effects be used sparingly. *Human Interface Guidelines*, "Materials".
- **What does not serve the point goes.** Dieter Rams: a good design is not burdened with non-essentials. "Good Design". Moran: a long shadow drawn only for looks tells its reader nothing. Mayer's coherence principle, in the topic on the message, asks the same of a lesson.

## Designing and judging by it

- Where does the page's light come from? Could its viewer say? Does each shadow, lit edge and gradient agree with it?
- Where a colour steps darker or lighter, does its hue move too? Does a blend turn grey or muddy on its way?
- What does each shadow say lies over what? Does one fall where nothing lies over anything?
- What would a reader told nothing about an effect take it for? In one drawing, see-through bands ran down through the lower layers, and the person who saw them took them for stray shadows.
- Which effect could go, and the page lose nothing?
- Where a part is glossy, bevelled or made to look like a material, did the person or the brand ask for it? As with all this topic asks, what you find here is a matter of taste: a review makes it a note that names the practice, never a fault.

## Works

- Apple, *Human Interface Guidelines*, "Materials".
- Josh W. Comeau, "Designing Beautiful Shadows in CSS", joshwcomeau.com, 2021.
- Google, *Material Design 1*, "Elevation & Shadows", no longer maintained.
- James Gurney, "Motivated Light", gurneyjourney.blogspot.com, 2009.
- Erik D. Kennedy, "Color in UI Design: A (Practical) Framework", learnui.design, updated 2024.
- Microsoft, "Shadows in Windows Apps", learn.microsoft.com.
- Kate Moran, "Flat Design: Its Origins, Its Problems, and Why Flat 2.0 Is Better for Users", Nielsen Norman Group, 2015.
- NASA Earth Observatory, "The 'Perfect' Palette", 2013.
- Björn Ottosson, "A Perceptual Color Space for Image Processing", bottosson.github.io, 2020.
- Vilayanur S. Ramachandran, "Perception of Shape from Shading", *Nature* 331, 1988, read in its published abstract alone.
- Dieter Rams, "Good Design", Vitsœ.
- Manish Singh and Barton L. Anderson, "Toward a Perceptual Theory of Transparency", 2002, the work Metelli's model is read through.
- W3C, *CSS Color Module Level 4*, draft of 17 December 2026.
