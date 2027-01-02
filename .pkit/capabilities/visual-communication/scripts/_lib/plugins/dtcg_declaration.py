"""The DTCG code writer's declaration, plain data (visual-communication DEC-005 points 7 to 9,
DEC-091).

Read with the standard library alone, so the check knows what the writer takes, and which
losses a declaration of written code meets, without importing the writer.

- `version`: the writer's own version. It rises when the same layers could give other
  files; the reference output pinned to it in the capability's tests catches a change made
  without one.
- `forms`: the versions of its spelling it writes (DEC-005 point 8): form 1, the layout of
  DEC-091 point 1. A declaration of written code names one; the writer keeps writing every
  form it shipped.
- `kinds`: the types DTCG has: every type the brand's files take but a picture role's,
  which DTCG has no type for, and a shadow's, left out for now (DEC-098 point 5), so the
  command reports each as a loss known before the writer runs (DEC-091 point 5).
- `axis-kinds`: every kind of axis, since the Resolver document gives each axis a modifier
  of its own, value and size axes alike.
- `prefix`: False, since a token keeps the path the brand exports. The command refuses a
  declaration of written code that names one (DEC-091 point 7).
- `layers`: True: the writer writes the brand's layers, which the engine hands it through
  the seam, checked to resolve to exactly the document of values (DEC-091 point 4).
- `folder`: what `out` ends in, the Resolver document's own name ending; the writer's
  token files lie in a folder beside it, named as `out` without it (DEC-091 point 1).
- `files-left-out`: each type whose files the writer leaves out, while it writes its value:
  a font family gives its names, and its files go nowhere (DEC-091 point 5).
- `programs`, `services`: what it needs beyond the project's files: none.
"""

DECLARATION = {
    "name": "dtcg",
    "kind": "code-writer",
    "version": "1.0.0",
    "seam": 13,
    "module": "dtcg",
    "forms": [1],
    "kinds": ["color", "dimension", "fontFamily", "fontWeight", "number", "typography"],
    "axis-kinds": ["value", "size"],
    "prefix": False,
    "layers": True,
    "folder": ".resolver.json",
    "files-left-out": ["fontFamily"],
    "programs": [],
    "services": [],
}
