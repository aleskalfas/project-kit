"""What is worked out from a principle or a factor and its research file each time it is read,
never stored (DEC-002 points 7, 8 and 10): for each study, the person's verdict and whether it
judged the record as it now stands, and the record's support, *researched* where a study the person
found applies judged it as it now stands, else *assumed* (DEC-001 point 5). This is the one
computation of what was taken against an earlier version: such a verdict counts for nothing until
the person gives it again or confirms that it still holds, and `show` and `status` keep it apart."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib.common.model import Record
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.records import confirmation, fingerprint
from _lib.records.confirmation import Confirmation

#: The person's verdicts on a study (DEC-002 point 5).
APPLIES = "applies"
DOES_NOT_APPLY = "does-not-apply"
GOES_AGAINST = "goes-against"
VERDICTS = (APPLIES, DOES_NOT_APPLY, GOES_AGAINST)

#: Each verdict in the words a question uses, before the record it judges.
SAID = {
    APPLIES: "applies to",
    DOES_NOT_APPLY: "does not apply to",
    GOES_AGAINST: "goes against",
}

#: A principle's or a factor's support (DEC-001 point 5).
ASSUMED = "assumed"
RESEARCHED = "researched"


@dataclass(frozen=True)
class Verdict:
    """A study's verdict as the research file keeps it, and how its fingerprint stands against the
    record it judged now: `fingerprint.MATCHES` where it judged the record as it now stands; and
    the person's confirmation that it still holds, where they gave one."""

    study: str
    verdict: str
    by: str
    on: str
    standing: str
    confirmed: Confirmation | None = None

    @property
    def current(self) -> bool:
        """Whether the verdict judged the record as it now stands, and so counts."""
        return self.standing == fingerprint.MATCHES


def verdicts(of: str, judged: Mapping[str, Any], research: Record | None) -> list[Verdict]:
    """Each study's verdict in `research`, in its order, against the record `judged`, of the kind
    `of`, as it now stands."""
    if research is None:
        return []
    found: list[Verdict] = []
    for entry in as_list(research.data.get("studies")):
        study = as_mapping(entry)
        standing = fingerprint.compare(
            study.get("judged"), lambda form: fingerprint.of_record(of, judged, form)
        )
        found.append(
            Verdict(
                study=as_text(study.get("study")) or "",
                verdict=as_text(study.get("verdict")) or "",
                by=as_text(study.get("by")) or "",
                on=as_text(study.get("on")) or "",
                standing=standing,
                confirmed=confirmation.of(study),
            )
        )
    return found


def support(found: Sequence[Verdict]) -> str:
    """The record's support, from its verdicts."""
    if any(each.current and each.verdict == APPLIES for each in found):
        return RESEARCHED
    return ASSUMED


def against(found: Sequence[Verdict]) -> list[Verdict]:
    """The studies the person found go against the record as it now stands, which `show` and
    `status` put beside it."""
    return [each for each in found if each.current and each.verdict == GOES_AGAINST]


def earlier(found: Sequence[Verdict]) -> list[Verdict]:
    """The verdicts taken against an earlier version of the record, or whose fingerprint cannot be
    checked, which count for nothing."""
    return [each for each in found if not each.current]
