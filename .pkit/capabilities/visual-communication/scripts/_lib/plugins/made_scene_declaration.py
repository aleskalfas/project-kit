"""The declaration of the producer of made 3D scenes, plain data (visual-communication DEC-099
point 1, DEC-006 points 1 to 3).

Read with the standard library alone, so the check knows what the producer takes without
importing it.

- `version`: the producer's own version. It rises when the same 3D scene at the same pin could give
  another picture for a change made here. A new pin raises nothing: each 3D scene's file names its
  own, so a picture is stale only where its own file moved to another.
- `declared-by`: `component`: a component declares the output, by an image part that names the 3D
  scene's file, so no piece names this producer.
- `inputs`: none a piece writes. The image names each colour role the 3D scene reads.
- `values`: the kinds of value it uses: colours alone.
- `gives`: the kind of picture it writes: a flat JPEG, behind all parts.
- `programs`: the browser that draws, which the command finds and hands over.
"""

DECLARATION = {
    "name": "made-scene",
    "kind": "producer",
    "version": "1.0.0",
    "seam": 13,
    "module": "made_scene",
    "declared-by": "component",
    "inputs": {
        "type": "object",
        "description": "Nothing a piece writes: the component's image names its roles.",
        "properties": {},
        "additionalProperties": False,
    },
    "values": ["color"],
    "gives": ["jpeg"],
    "programs": ["chrome"],
    "services": [],
}
