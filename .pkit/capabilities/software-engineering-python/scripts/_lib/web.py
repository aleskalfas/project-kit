"""The command's interpreter: one JSON document read over HTTPS.

A source that cannot be reached is asked again twice, since a read may be repeated. After that,
and for an answer in no form it reads, there is no answer, and the command ends saying so.
"""

from __future__ import annotations

import http.client
import json
import time
import urllib.error
import urllib.request
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from typing import Any
from urllib.parse import urlsplit

#: How long one wait on a source may last, in seconds.
TIMEOUT = 30.0

#: The pause before each repeat, in seconds.
PAUSES = (1.0, 3.0)

_HEADERS = {
    "Accept": "application/json",
    "Content-Type": "application/json",
    "User-Agent": "software-engineering-python",
}


class SourceFailed(Exception):
    """A source could not be read: the command gives no answer."""


class _MayPass(Exception):
    """A failure that a repeat may not meet."""


class _SameHost(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only to the host the entry names, so no other answers in its place."""

    def redirect_request(
        self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> urllib.request.Request | None:
        if urlsplit(newurl)[:2] != urlsplit(req.full_url)[:2]:
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(_SameHost)


def read(url: str, body: Mapping[str, Any] | None = None) -> Any:
    """The JSON document at `url`, or None where the source holds nothing there. Given a
    `body`, it is the question the source answers, sent as JSON."""
    data = None if body is None else json.dumps(body).encode()
    for pause in PAUSES:
        try:
            return _once(url, data)
        except _MayPass:
            time.sleep(pause)
    try:
        return _once(url, data)
    except _MayPass as exc:
        raise SourceFailed(str(exc)) from exc


def _once(url: str, data: bytes | None) -> Any:
    request = urllib.request.Request(url, data=data, headers=_HEADERS)
    try:
        with OPENER.open(request, timeout=TIMEOUT) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        exc.close()
        if exc.code == 404:
            return None
        failure = _MayPass if exc.code == 429 or exc.code >= 500 else SourceFailed
        raise failure(f"{url} answered with the status {exc.code}") from exc
    except (OSError, http.client.HTTPException) as exc:
        raise _MayPass(f"{url} cannot be reached: {exc}") from exc
    try:
        return json.loads(raw)
    except ValueError as exc:
        raise SourceFailed(f"{url} answered something other than JSON") from exc


@contextmanager
def form_of(source: str) -> Iterator[None]:
    """Around code that takes a source's document apart: one that lacks what the code needs is
    in a form this command does not know, and never one that holds nothing."""
    try:
        yield
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        raise SourceFailed(f"{source} answered in a form this command does not read") from exc
