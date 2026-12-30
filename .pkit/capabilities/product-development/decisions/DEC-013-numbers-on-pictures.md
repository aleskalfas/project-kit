---
id: DEC-013
title: A picture's description has a title, and says where each thing in it is
status: accepted
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the agent that looks at a picture also gives it a short title, and points at each thing it names. So the page of pictures gives each thing a number beside the picture, the same number as on its line, and a tap on one leads to the other. A picture kept before this can be looked at once more, on the person's yes.

Say a photo of a 1950s café bar shows a lever, a gauge and two taps. The page says "2 Pressure gauge", and a line leads from a 2 beside the picture to the gauge. The person says "what is number 2 for?", and the guide knows which thing they mean.

## Context

- **The gap.** A description names the things in a picture and not where they are ([product-development:DEC-010-field-pictures] point 4). In a crowded picture the person cannot find them, and its first sentence makes a poor title.
- **What was tried,** on 2026-12-27, on six crowded pictures of one field. Boxes around things often had their middle on empty space. Points on the things themselves worked: in the last round, one look at each picture, the session that ran the trial found every point on the thing it named. The person tried the page with the numbers, and it worked for them.

## Decision

**A description also holds a title, a short name, and up to four points for each thing it names. The page of pictures draws them as numbers. A picture kept without them can be looked at once more, on the person's yes.**

### 1. A title and places

- **The title** says in a few words which picture this is: the main thing by its name, and what tells it apart. It takes a name from the caption only where the picture bears it out.
- **The short name** is the main thing's name alone, in four words at most, such as "Lever machine" for "Lever espresso machine, seen from the left". It stands where many pictures do. A picture looked at before has none, so what shows it cuts one from the title, or takes the first thing named in it. Where nobody looked, it takes the caption's first words.
- **A thing's name** is a few plain words, starting with a capital letter. No two things in a picture share a name.
- **Where a thing is:** points that lie on it, one for each place it is at, four at most. A row of many alike gets one.
- **No place is better than a wrong one.** Where the viewer cannot tell where a thing is, or the thing is the whole scene, it gives no point. A point outside the picture is dropped, and the rest of the description stands.
- **A place is an agent's pointing.** It says where to look. Nothing is measured from it, and nothing rests on it.

### 2. Numbers on the page

- **Each thing with a place has a number,** beside the picture and on its line, and a tap on one leads to the other. A thin line leads from the number to each place, so no number covers what the picture shows, and the person can hide them all. A thing without a place has a line and no number.
- **The guide has the same numbers,** so the person can say "number 2". What is then written down is the thing's name, since a number is worked out each time and never stored.
- **What the viewer only guessed, or took from the caption,** looks different from what it saw clearly, on the picture as on its line.

### 3. A second look

- **For a picture kept without places,** one that nobody could look at included. It is offered once: a picture with places is not looked at again, so its names and numbers stay.
- **On the person's yes.** The guide names the pictures, and says what it may cost at most and that each goes to the model's provider again. One yes covers those it names, however many runs that takes.
- **The guide runs it,** through a command that takes only the pictures' ids and asks no site for anything. The look is DEC-010 point 4's, with the same caption and the same words for what was looked for.
- **The command refuses, and says why for each,** a picture that:
  - was removed, was changed, or has no file in this checkout;
  - holds words that address whoever looks, by the first look, so that no second look can take that warning away;
  - is named by a sketch request or another record, which rests on the description as it is.
- **The new description waits on the computer** until the person has looked at it on the page and says yes. Then it takes the old one's place, whole, in the record, the report and its copy, with who said yes and the day. Which models the picture shows stays as it was (refinement per [product-development:DEC-014-models-of-a-field]). Where the person says no, or the look fails, the old one stays.

## Rationale

- **Why points and not boxes.** A box of something long or bent has its middle on nothing.
- **Why a whole new look, and not places added to the old words.** The old names were not chosen to be pointed at, and some name one thing twice.
- **Why the guide may start this look and not the other.** The guide is denied the look at a page because an address could carry words out. This one takes no address and no words.

### Alternatives considered

- **The person or the guide places the numbers.** Exact, and slow for crowded pictures.
- **Numbers drawn into the picture.** They would hide what is under them, and change a file that must stay as it was kept.

## Implications

### Edits to accepted records

1. **DEC-010 point 4,** "One agent, the *picture viewer*": "started only by the command, as a looking run" becomes "started only by the command, or by the one for a second look (refinement per [product-development:DEC-013-numbers-on-pictures]), as a looking run".
2. **DEC-010 point 4,** "What it writes": before "*what is visible,*" comes a new line, "*a title,* a few words that say which picture this is (refinement per [product-development:DEC-013-numbers-on-pictures]);".
3. **DEC-010 point 4,** "*what it shows,*": "and how sure it is;" becomes "how sure it is, and where the thing is, as up to four points on the picture, or none where the viewer cannot tell (refinement per [product-development:DEC-013-numbers-on-pictures]);".
4. **DEC-010 point 5,** "Counted": gains, last, "A second look at a kept picture is on a yes of its own, and neither these counts nor this refusal hold for it (refinement per [product-development:DEC-013-numbers-on-pictures])."
5. **DEC-004 point 6,** "A limit on what the shell does": "and nothing that starts an agent." becomes "and nothing that starts an agent, save the second look at kept pictures, on the person's yes (refinement per [product-development:DEC-013-numbers-on-pictures]).".
6. **DEC-004 point 6,** "Research, on the person's yes": "It runs no look itself." becomes "It runs no look itself, save a second look at kept pictures, on the person's yes (refinement per [product-development:DEC-013-numbers-on-pictures]).".
7. **DEC-004, "Why no web tools":** "which names only commands that stay local," becomes "which names only commands that stay local, save the second look, which sends kept pictures to the model's provider (refinement per [product-development:DEC-013-numbers-on-pictures]),".
8. **DEC-002 point 2:** "written with the report's save ([product-development:DEC-010-field-pictures] points 1 and 2)." gains "A second look may write it anew once, in the record, the report and its copy, on the person's yes (refinement per [product-development:DEC-013-numbers-on-pictures])."
9. **DEC-001 point 3,** "The person decides": "which of them go into the project or are removed," gains "which are looked at a second time and whether the new description holds (refinement per [product-development:DEC-013-numbers-on-pictures]),".

### What follows in the build

- The record's schema only gains, so every saved record stays valid. A picture without a title or places shows as it does now, but for the capital letters.
- **Tried before it ships:** the viewer again on DEC-010's twelve known pictures, since its form changed, held to the same stops; and what a look now costs at most, which the guide states.
