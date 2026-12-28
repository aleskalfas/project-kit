"""The removal of an integration branch's marker from a child issue.

Each issue under the owner of an integration branch carries the owner's
`Integration: integration/<slug>` marker, and removing it from such a child is a
change of scope the person authorises (`git-conventions.yaml`'s
`integration_branches.propagation_rule`), at the severity `body-format.yaml`'s
`integration_marker.removal_authorisation_severity` gives it. `edit-issue`
checks it, and its bypass flag overrides it
([project-management:DEC-103-comments-read-alike] point 5).

The owner is the topmost issue at or above the child whose body names the
branch, as the waits reader finds it. The owner's own marker is no child's, so
removing it draws nothing here. An issue whose owner cannot be told is taken for
a child, so the doubt refuses, and the bypass stays open.

Where the checks of waits are on and the branch has not merged, `edit-issue`
refuses any removal of the marker as a hard reject first (DEC-085 point 8).
"""

from __future__ import annotations

from collections.abc import Callable

from _lib.lifecycle_inference import integration_slug

#: The label of the finding on a child's marker removed.
REMOVED = "body.integration-marker.removed"


def removal(
    number: int,
    *,
    before: str,
    after: str,
    owner_of: Callable[[int, str], int | str],
    severity: str,
) -> tuple[str, str, str] | None:
    """The finding, at ``severity``, on an edit of issue ``number`` from ``before``
    to ``after`` that removes the marker of the branch ``before`` names from a child
    of the branch's owner; None where it removes none, or the issue is the owner.
    ``owner_of`` gives the owner of a branch above an issue, or why it cannot be
    told."""
    slug = integration_slug(before)
    if slug is None or integration_slug(after) == slug:
        return None
    owner = owner_of(number, slug)
    if owner == number:
        return None
    if isinstance(owner, str):
        whose = f"#{number}, taken for a child of the branch's owner since {owner}"
    else:
        whose = f"#{number}, a child of #{owner}, the branch's owner"
    return (
        severity,
        REMOVED,
        f"the edit removes the marker `Integration: integration/{slug}` from {whose}; a "
        "child leaves the branch's scope only on the person's word (git-conventions.yaml, "
        "integration_branches.propagation_rule)",
    )
