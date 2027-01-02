"""The files of asset folders among a fingerprint's inputs (visual-communication DEC-101 point 5).

- **Read again** (`recorded`): the files a fingerprint names, as they lie now, by the names it
  gives. Which files a piece shows follows from its own files, which are inputs too, so the kept
  names serve until one of those changes.
- **Stale by them alone** (`alone`): a current copy that verifies once each is taken as it was asks
  for attention, and never fails the change that altered the file, which may be the app's.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from _lib import fingerprint
from _lib.asset_files import AssetFiles


def _kept(recorded: Mapping[str, Any]) -> dict[str, str]:
    """The hash the fingerprint `recorded` keeps of each asset it names, by the name."""
    return {
        entry["asset"]: entry["sha256"]
        for entry in recorded.get("inputs") or []
        if isinstance(entry, Mapping)
        and isinstance(entry.get("asset"), str)
        and isinstance(entry.get("sha256"), str)
    }


def recorded(root: Path, location: str, kept: Mapping[str, Any]) -> dict[str, str]:
    """The hash now of each asset the fingerprint `kept` names, by the name."""
    return AssetFiles(root, location).hashes(_kept(kept))


def alone(kept: Mapping[str, Any], sources: Mapping[str, Any]) -> bool:
    """Whether an export's fingerprint `kept`, which does not verify over `sources`, does once
    each asset it names is taken as it was: so nothing else it read changed."""
    as_it_was = {**sources, "assets": _kept(kept)}
    return not fingerprint.verify(kept, "export", **as_it_was)
