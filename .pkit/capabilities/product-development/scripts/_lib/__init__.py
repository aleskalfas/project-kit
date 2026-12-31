"""The product-development capability's library, which its commands share, in folders by what each
is for (ADR-129). They stand in one order, and each uses only itself and those before it:

- `common/`: Reading, writing and numbering files, where each file lies, and starting an agent that
  can only open files. It knows of a record only its name, its place and which others it names.
- `records/`: What a person writes down, such as principles and choices, and how each is saved and
  confirmed.
- `research/`: Research notes and reports.
- `pictures/`: Finding a picture, looking at it, and its rights.
- `real_use/`: Places where things are used, the models found there, what joins them to the
  pictures of a report, and what a product's elements take after there.
- `sketches/`: Asking for a sketch, checking and saving it, and the drawings kept from it.
- `application/`: What combines several parts, sketches among them, to do one job, such as the full
  check, and builds no page a person opens.
- `pages/`: Each page a person opens. A page only draws: it reads none of the person's files.
"""

from pathlib import Path

#: The program that makes a picture anew, started on its own and never used as a module. It stays in
#: the capability's folder `pictures/`, since `uv` may keep its library by its path (ADR-129 point
#: 4), so it is found from here, whatever folder the module that starts it lies in.
REDRAW = Path(__file__).resolve().parents[2] / "pictures" / "redraw.py"

#: The questions to ask of a thing, which the skill holds, and which the capability's fact reviewer
#: is asked too, so that they stand in one place.
QUESTIONS = (
    Path(__file__).resolve().parents[2] / "skills/product-development/questions-of-a-thing.md"
)

#: The folders, in their order. The test of the order reads it.
FOLDERS = (
    "common",
    "records",
    "research",
    "pictures",
    "real_use",
    "sketches",
    "application",
    "pages",
)
