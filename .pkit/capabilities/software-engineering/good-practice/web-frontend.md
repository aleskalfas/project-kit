# Good practice for a web frontend

**The bar.** A web frontend lets a person do what they came for in the browser they have, by pointer, keyboard or screen reader, on a small screen or a slow network: it always shows what it is doing and what went wrong, keeps what they typed and where they were, looks alike from page to page, and is built knowing that whoever holds the browser can read and change everything sent to it.

This page holds only what a web frontend adds to software-engineering's general page: what those who use a page in a browser rely on in it, and how its pages are put together. It binds on the files the project declares a web frontend's, whatever language they are written in. What it holds, and what each line's mark means, is [software-engineering:DEC-007-page-of-good-practice]'s, [software-engineering:DEC-008-senior-engineer-method]'s and [software-engineering:DEC-013-pages-by-kind-of-software]'s. Each line ends with its name in brackets, which no other line of this page uses. The questions are no lines, so they carry neither a mark nor a name.

## Questions the short design answers

The short design of a piece that adds or changes a page answers each question for that page in a sentence or two, if only with "does not apply" and the reason ([software-engineering:DEC-022-page-looked-at-in-browser] point 8).

- Who opens this page, and what must they see first?
- How does it fit a phone, held upright and sideways, and what does a finger press there?
- What does the person see while it loads, when there is nothing to show, and when something fails?
- What does the project already have that looks or works like this, and what will the two share?

## How pages are put together

- `[advisory]` What several pages show alike, such as the outer frame, the colours, the text sizes and lists, lives in one shared base that says nothing of the subject, each kind of thing shown is a component of its own, and a page only chooses and arranges them (component-based design).
- `[advisory]` A style outside the shared base applies to one component only, or to how one page arranges its components, and lies beside that code, so no page restyles a component and no style is written to undo another (scoped styles).

## Elements and access

- `[advisory]` Each part of a page is the HTML element made for its job, such as a button for an action, a link for a place to go and a heading for a title, and an ARIA role is added only where no element does the job (semantic HTML).
- `[advisory]` Everything a pointer can do, the keyboard can do too, in the order the page reads, with the element that has the focus always visible (keyboard access).
- `[advisory]` Each control, field and image that carries meaning has a name in text that a screen reader can read, such as a label tied to its field, and an image that only decorates is hidden from it (accessible names).
- `[advisory]` Focus moves into a dialog when it opens, stays there while it is open and returns to where it was when it closes, and moves to the new content when a script changes the view (focus management).
- `[advisory]` A change the person did not move to, such as an error or a result that has loaded, is announced to a screen reader through a live region (status messages).
- `[advisory]` Nothing is told by colour alone, text keeps the contrast WCAG's level AA asks, and animation is cut down where the person's system asks for reduced motion (perceivable content).

## What the person sees happen

- `[advisory]` A view that loads its data has a form for each state it can be in, loading, empty, failed and loaded, and the failed one says what the person can do next (loading, empty and error states).
- `[advisory]` An action shows at once that it was taken, cannot be sent twice while it runs, and where the page shows its result before the server has agreed, is undone, and said to be, when the server refuses (immediate feedback, optimistic update).
- `[advisory]` An answer that arrives after the person has moved on, such as to another search, is cancelled or dropped, never shown in place of the newer one (stale responses).
- `[advisory]` A form names each error beside its field, keeps what the person typed when sending it fails, and lets the browser fill fields in and the person paste into them (forgiving forms).

## State and address

- `[advisory]` What a person would share, bookmark or come back to, such as the item open or the filter set, is in the page's address, and the browser's back, forward and reload do what they do on any page (state in the address).
- `[advisory]` A copy of data the server owns is kept in one place, with a rule for when it is fetched again, apart from the state of the view, and a value that can be worked out from other state is worked out, never stored beside it (server state apart from view state, derived state).

## Loading and speed

- `[advisory]` The first view loads only the code and the images it needs, and the rest is loaded when it is needed (lazy loading).
- `[advisory]` Space is held for what loads later, such as an image or a banner, so nothing moves under a person who is reading or about to press (layout stability).
- `[advisory]` Work long enough to be felt is split up or moved off the browser's main thread, so the page goes on answering the person (responsive main thread).

## Browsers, screens and places

- `[advisory]` The project states which browsers it supports, and code that needs a feature some of them lack checks for the feature, never for the browser's name (supported browsers, feature detection).
- `[advisory]` The layout follows the width it is given, and stays usable on a small screen, by touch and with the text enlarged to twice its size (responsive design).
- `[advisory]` Dates, times, numbers and sums of money are shown in the form of the person's own language and region, by the browser's own means, and a time says or follows a known time zone (locale-aware formatting).

## Releases

- `[advisory]` A page left open across a release goes on working: the files it may still load stay served, or a load that fails asks the person to reload, keeping what they typed (version skew).

## Security

Every line here is marked `[block]`, so a builder sees which lines a reviewer blocks on. The mark changes no threshold: the security-reviewer's definition decides which breaks block, no block here rests on a judgement, and the `code-reviewer` leaves this section to that reviewer.

- `[block]` Anything from outside, such as a person's text, a part of the address or a service's answer, enters the page as text, never as markup, script or style: markup that must be shown goes through a maintained sanitiser first, and an address from outside becomes a link or a source only where its scheme is one allowed, such as `https` (cross-site scripting).
- `[block]` A page sends the person on to an address taken from outside, such as one in a query parameter, only where it is one of the site's own or on a list the project keeps (open redirect).
- `[block]` A message from another window or frame is acted on only once its origin is checked against those expected, and a message sent names the one origin that may read it (cross-origin messages).
- `[block]` Nothing sent to the browser holds a secret, such as a service's private key: not the code, not a setting built into it, not a source map (no secrets in the browser's files).
- `[block]` A credential that signs a person in is never kept where any script on the page can read it later, such as the browser's local storage, nor put in an address: a cookie closed to scripts holds it, or the page's memory alone (session credentials out of reach of scripts).
- `[block]` A script or a style from a host the project does not run is loaded only at a fixed version, with the hash the browser checks it against (subresource integrity).
