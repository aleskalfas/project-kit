---
id: DEC-011
title: The guide sends the person a page the commands built, into their conversation
status: accepted
date: 2026-12-27
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the person and the guide can look at the same thing when the person works from a phone. When they ask to see something, or said yes to a sketch, the guide sends the page a `pkit product` command built into their conversation. It sends nothing else. Two things stay out: a changed page arrives as a new file, not at one lasting link, and the guide cannot take back a page it sent.

Say a person shaping a café's espresso machine works with the guide from a phone, on a train. A report holds 14 pictures of brewing levers. They say "show me". The guide says what leaves the computer, and on their yes sends the page. They open it, say "look at pic-004", and both see the same lever.

## Context

- **What went wrong.** The commands open a page in the browser of the computer the session runs on. A person who follows the session from another device does not see it, while the guide does.
- **What stands in the way.** [product-development:DEC-004-product-guide] point 6 grants the guide no tool that sends anything, and [product-development:DEC-010-field-pictures] point 6 has the person look on the computer the pictures lie on.
- **What a harness may offer.** A tool that sends a file into the conversation the person follows. Claude Code's, tried on version 2.1.358, takes files and a caption, and no recipient. No permission rule narrows which files it takes. How long a sent file is kept, whether it can be removed, and who else could open it are not documented.
- **What was tried.** On 2026-12-27 three pages were sent this way into a conversation a person followed. A page of pictures opened for them and read well. How a sketch's page opens, which runs scripts, is not known yet.

## Decision

**The guide is granted one more tool, by name: the harness's that sends a file into the person's conversation. It sends only what a command of the capability built for the person to look at, unchanged, when they ask or said yes to a sketch, and once they said yes for the session. Sending puts nothing into the project.**

### 1. What it sends

- **A page a command made for the person to open,** such as a report's pictures, a sketch with its layers (refinement per [product-development:DEC-018-layers-of-a-sketch]) or the explorer; a field picture a report keeps, or a picture a command took of a kept drawing, where the person asks for one alone or a page does not open; and the pictures a command took of a sketch, beside its page or alone, with the layer that shows what it rests on (refinement per [product-development:DEC-018-layers-of-a-sketch]).
- **A sketch they asked for.** A yes to a sketch request counts as asking to see the sketch. Where the person has not yet said yes to sending in this session (point 2), the guide asks with the request. When it reports the sketch, it sends the page with its pictures. It also sends the explorer, once for all the sketches it reports. Where no picture could be made, it sends the page alone and says so. Without that yes, or where it cannot send, it says where the page lies (point 5).
- **Only from a path a `pkit product` command printed** for what the person asked, inside the product's folder or the capability's own folder of the agent workspace. It names the file as it sends it.
- **Only through a tool that takes no recipient.** Where a harness's tool lets the sender choose who receives the file, the guide does not use it, and point 5 holds.
- **Unchanged,** so its warnings and its words about whose each text is travel with it. With a picture sent alone, the guide gives its code, and its warning where it has one.

### 2. What the guide says before the first yes

- **What leaves, and where to:** the file passes through the harness's provider into this conversation. How long it is kept, whether it can be removed, and who else could open it, as where the conversation itself is shared, are not documented.
- **That the guide cannot take it back.**
- **For study:** most pictures name no licence, a sent copy is one more copy for study, laws treat that differently, and this is no legal advice (DEC-010 point 7). It is to look at, not to pass on.

One yes covers the session, for what the person then asks to see. The first time it sends another kind of page, the guide says in a sentence what that page holds. Where no person answers, it sends nothing.

### 3. Looking is not keeping

Sending is apart from the yes that takes pictures into the project (DEC-010 point 6): it takes none in, and nothing in the project records it. The person has looked once they say so, not once it was sent.

### 4. After a change

The guide sends the page again when asked, and says that this one holds. Whenever a picture is removed, it says that any page sent before still shows it, since it cannot know which were sent.

### 5. Where it cannot send, or a page does not open

It says so, then tries the pictures alone, then names where the page lies on the computer. The page of pictures is built to read on a phone. A sketch and the explorer need a viewer that runs scripts, and a sketch's small lettering needs zooming in. The page of all pictures opens without a script, and says that search then does not work.

## Rationale

- **Why this is enough of a limit.** Text from the web that misled the guide could have it hand a private file to the provider's storage. The definition, the named path and the person's yes stand against that, and none is a wall. That is accepted: the tool takes no recipient, so no text can choose who receives a file, and the person sees each one arrive. Whoever can open the conversation may be able to open the file.
- **What scripts leave open.** A page's own policy has the browser load, connect and send nothing. Moving the page to an outside address is the one way it does not close in every browser ([product-development:DEC-007-sketching-elements], "Why the policy, and what it leaves"). Sending a page adds one more viewer to that, and nothing else. The page of a report's pictures runs no script. The page of all of a product's pictures runs one, which its policy names.

### Alternatives considered

- **A private web page through the harness's tool for artifacts.** It keeps one link through every change and can be deleted, so it meets more of what was asked. Not taken now: it needs a paid plan, which a capability for everybody cannot assume, and its tool makes a web address that lasts and can later be shared, for pictures that mostly name no licence. Left for a later record.
- **A helper agent that only publishes.** What it is told to publish still comes from the guide.
- **A command that uploads.** The capability would hold a sign-in to a service of its choosing.
- **Links to the pictures' own sites.** The person would see other pictures than the guide.

## Implications

**Edits to accepted records**

- **DEC-004, "In plain terms":** "Its grant leaves that text no web tool to leave by;" becomes "Its grant leaves that text no web tool to leave by, and one tool that sends a file, into the person's own conversation alone (refinement per [product-development:DEC-011-pages-sent]);".
- **DEC-004 point 4:** "writes no sketch request and starts no sketcher (refinement per [product-development:DEC-007-sketching-elements])" gains ", and sends no page (refinement per [product-development:DEC-011-pages-sent])".
- **DEC-004 point 6, "A grant":** its list of tools gains, last, "and the tool that sends a file into the person's conversation, for what [product-development:DEC-011-pages-sent] names alone".
- **DEC-004, "Why no web tools":** "the ways out that need no command." becomes "the ways out that need no command, save the one that sends a page into the person's own conversation (refinement per [product-development:DEC-011-pages-sent])."
- **DEC-004, "Why commits, and no push":** "A push is the one channel out of the project the guide would otherwise hold" becomes "A push is a channel out of the project to others that the guide would otherwise hold".
- **DEC-010 point 6, "First on the computer":** gains "A page or a picture the person asked to see is also in the conversation it was sent to (refinement per [product-development:DEC-011-pages-sent])."
- **DEC-010 point 6, "Removal":** "on the person's word, takes any of them." gains "It does not reach a page or a picture sent to the conversation, and the guide says so (refinement per [product-development:DEC-011-pages-sent])."
- **DEC-010 point 7, "What this rests on":** "Copies reach the person's computer, the model's provider," gains "the conversation a page was sent to (refinement per [product-development:DEC-011-pages-sent]),".

**What follows in the build**

- The guide's definition and grant, its test, and the skill's research, sketching and removal steps.
- The words that say the pictures lie on the computer alone: on the page of pictures, in the question on allowing pictures, in the skill and in the README.
- The guide builds a page without opening a browser on the computer where the person is away from it, which the commands can do already.
- **Tried before it ships,** from a session opened as the guide with its new grant and followed on a phone: a page of pictures and a sketch's page. Where the guide does not get the tool, the change does not ship.
