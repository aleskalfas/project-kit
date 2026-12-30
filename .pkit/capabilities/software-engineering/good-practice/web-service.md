# Good practice for a web service

**The bar.** A web service answers each request in full, or says why it could not in a form its caller's code can act on: it keeps to an agreement its callers can read, does its work once when a request is sent twice, keeps what it saved through a restart and a release, and shows and does for each caller only what that caller may see and do.

This page holds only what a web service adds to software-engineering's general page: what those who send it requests, and those who run it, rely on in it. It binds on the files the project declares a web service's, whatever language they are written in. What it holds, and what each line's mark means, is [software-engineering:DEC-007-page-of-good-practice]'s, [software-engineering:DEC-008-senior-engineer-method]'s and [software-engineering:DEC-013-pages-by-kind-of-software]'s. Each line ends with its name in brackets, which no other line of this page uses.

## The agreement with callers

- `[advisory]` One description, in a form programs read, such as OpenAPI, states each request the service answers, what it takes, what it returns and how it can fail, and it cannot drift from the code: one is generated from the other, or a test holds the two in step (machine-readable API description).
- `[advisory]` A change that would break a caller is served under a new version beside the old one, which stays until no caller sends it, since some callers, such as a page left open, still send the old form after a release (side-by-side versions).
- `[advisory]` Each request uses the HTTP method, and each answer the status, whose standard meaning fits it: a request that only reads changes nothing, and a failure is never sent under a status that says success (HTTP semantics).

## Errors

- `[advisory]` Every error has one form across the service, such as RFC 9457's problem details: a code that stays the same, for programs to act on, a message for a person, and each part of the input that was wrong, while inner details, such as a stack trace or a query, go to the log alone (problem details).

## Requests

- `[advisory]` A request whose repeat would do its work twice, such as one that places an order, takes a key from its caller, and a second request with that key gets the first one's outcome and does nothing more (idempotency keys).
- `[advisory]` Each request has a time limit, which the calls and queries made for it share, and work that would outlast it is accepted at once, with an address where the caller can ask how it went (deadlines, asynchronous requests).
- `[advisory]` A list that can grow is returned in parts, in a fixed order, each no longer than a limit the service sets, with what the caller needs to ask for the next (pagination).

## Saved data

- `[advisory]` Changes that make sense only together are saved together or not at all, so a request that fails halfway leaves nothing half done (atomic transactions).
- `[advisory]` A change made from a copy the caller read earlier says which version it read, and is refused where the record has changed since, so no one's change is overwritten unseen (optimistic concurrency control).
- `[advisory]` The shape of saved data changes in steps that both the running release and the next can work with: the new part is added first, and the old one is removed only once no running release uses it (expand and contract).
- `[advisory]` What must last beyond a request is kept in a store, never only in the process's memory, so a restart loses nothing and two copies of the service give the same answer (stateless processes).

## Running

- `[advisory]` Each request has an id, written on every log line made for it, passed on to each service it calls and returned with the answer, so a caller's report leads to what happened (correlation ids).
- `[advisory]` One address says that the service is running, and another that it is ready, with its store reached; told to stop, the service says it is no longer ready and finishes the requests under way before it ends (health checks, graceful shutdown).

## Security

Every line here is marked `[block]`, so a builder sees which lines a reviewer blocks on. The mark changes no threshold: the security-reviewer's definition decides which breaks block, no block here rests on a judgement, and the `code-reviewer` leaves this section to that reviewer.

- `[block]` Where callers may see or change different records, each request is checked against the very record it names, not only against who is signed in (object-level authorisation).
- `[block]` The fields an answer shows, and those a request may set, are named in the code, never whatever the stored record or the request happens to hold (excessive data exposure, mass assignment).
- `[block]` A request let in by what a browser sends on its own, such as a cookie, or by coming from the person's own machine, changes nothing where a page of an origin the project does not list sent it, and only the origins listed may read the answers (cross-site request forgery, cross-origin resource sharing).
- `[block]` A service listens only on its own machine's address unless a setting opens it to the network, and one that relies on being reached only from there refuses a request that names a host other than its own (loopback by default, DNS rebinding).
- `[block]` A request larger than a set limit is refused before it is read whole, and repeated failed attempts to sign in are slowed or refused (request size limits, brute-force protection).
- `[block]` A password is stored only as the result of a slow, salted hash made for passwords, such as Argon2id, never in a form that can be read back nor under a fast hash (password hashing).
- `[block]` A session gets a new id when the person signs in, and ends on the server, not only in the browser, when they sign out and once a set time has passed (session fixation, session expiry).
