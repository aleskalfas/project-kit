"""The product-development capability's library, which every command of the capability reuses
(product-development DEC-002): where the files live and how they are laid out (`root`, `location`,
`config`, `layout`, `listing`), how they are read (`reading`, `model`), the ids and their numbering
(`ids`, `numbering`), the canonical form and the fingerprints taken over it (`canonical`,
`fingerprint`), what a record rests on and the person's confirmation that it still holds (`resting`,
`confirmation`), what is worked out from the files (`support`, `uses`, `looks`, `risk`), the check
(`checks`, `findings`), and how a command writes, on the person's word where it records a judgement
(`emitting`, `writes`, `acting`, `backbone`). Each fact two readers share is worked out in one
module, so the check, the commands and the status never disagree, and none reads the clock: a
command takes its day from where its script starts."""

from pathlib import Path

#: The program that makes a picture anew, started on its own and never used as a module. It stays in
#: the capability's folder `pictures/`, since `uv` may keep its library by its path (ADR-129 point
#: 4), so it is found from here, whatever folder the module that starts it lies in.
REDRAW = Path(__file__).resolve().parents[2] / "pictures" / "redraw.py"
