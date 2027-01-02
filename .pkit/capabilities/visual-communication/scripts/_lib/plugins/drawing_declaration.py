"""The declaration of the producer of drawings, plain data (visual-communication DEC-097 point 4,
DEC-006 points 1 to 3).

Read with the standard library alone, so the check knows what the producer takes without
importing it.

- `version`: the producer's own version. It rises when the same drawing in the same colours
  could give other pixels; the browser's version is only recorded (DEC-006 point 5).
- `declared-by`: `component`: a component declares the output, by an image part that names the
  drawing's file, so no piece names this producer.
- `inputs`: none a piece writes. The component gives its colours, each under its name in the
  drawing's file, as the component token the brand may give a value.
- `values`: the kinds of value it uses: colours alone.
- `gives`: the kinds of picture it writes: a JPEG where the whole picture is solid, else a PNG.
- `programs`: the browser that draws, which the command finds and hands over.
"""

DECLARATION = {
    "name": "drawing",
    "kind": "producer",
    "version": "1.0.0",
    "seam": 12,
    "module": "drawing",
    "declared-by": "component",
    "inputs": {
        "type": "object",
        "description": "Nothing a piece writes: the component's drawing names its colours.",
        "properties": {},
        "additionalProperties": False,
    },
    "values": ["color"],
    "gives": ["png", "jpeg"],
    "programs": ["chrome"],
    "services": [],
}
