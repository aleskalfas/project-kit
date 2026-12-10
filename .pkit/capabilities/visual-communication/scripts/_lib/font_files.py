"""Which files are fonts, and which of a folder's fonts no commit holds (visual-communication
DEC-088 point 5).

- **A font file** is told by its first four bytes, the tag of each format a font's file
  takes: a TrueType or OpenType font, a collection of them, and WOFF and WOFF2. Its name is
  never asked, so a font under any name is one, and a text named `.ttf` is not.
- **A font not committed** is one under the folder whose bytes HEAD does not hold at its
  path: untracked, only added to the index, or changed since HEAD, as git's short status
  shows it. Outside a git repository no commit holds any file, so every font there is one.
"""

from __future__ import annotations

from pathlib import Path

from _lib import location, shipped

#: The first four bytes of each format a font's file takes: TrueType (twice), OpenType with
#: CFF outlines, a collection, WOFF and WOFF2.
FONT_TAGS = (b"\x00\x01\x00\x00", b"true", b"OTTO", b"ttcf", b"wOFF", b"wOF2")


def is_font(data: bytes) -> bool:
    """Whether `data` is a font's file, by its first four bytes."""
    return data[:4] in FONT_TAGS


def is_font_file(path: Path) -> bool:
    """Whether the plain file at `path` is a font's file; a link or a folder is none."""
    if not path.is_file() or path.is_symlink():
        return False
    with path.open("rb") as stream:
        return is_font(stream.read(4))


def not_committed(root: Path, folder: str) -> list[str]:
    """Each font file under `folder`, relative to `root`, whose bytes no commit holds at its
    path, in path order. Raises shipped.HistoryMissing where git cannot read the
    repository."""
    if location.in_repository(root):
        changed = shipped.uncommitted(root, folder)
    else:
        changed = location.walked(root, folder)
    return sorted(rel for rel in changed if is_font_file(root / rel))
