"""A stand-in for the model's service on the loopback, for a probe of Claude Code itself.

A session whose `ANTHROPIC_BASE_URL` names it makes the tool calls the probe lists, in order,
and then ends. So a probe of what the harness does with a call needs no account, sends nothing
off the machine, and makes the same calls on every run. The stand-in keeps what the harness
sent, the instructions it loaded among it, in memory alone.
"""

from __future__ import annotations

import http.server
import json
import threading
from typing import Any, NamedTuple

#: How the stand-in names its calls, so it finds their results in what the harness sends back.
CALL = "toolu_pkit_{}"


class Step(NamedTuple):
    """One tool call for the session to make."""

    tool: str
    input: dict[str, Any]


class ScriptedModel:
    """The stand-in, which plays `steps` to one session. Use it in a `with`. A resumed
    session sends its earlier calls again, so each of its runs names its own by `call`."""

    def __init__(self, steps: list[Step], call: str = CALL) -> None:
        self.steps = steps
        self.call = call
        self.requests: list[dict[str, Any]] = []
        self._server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _handler(self))
        self._server.daemon_threads = True
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def __enter__(self) -> ScriptedModel:
        self._thread.start()
        return self

    def __exit__(self, *_exc: object) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join()

    @property
    def url(self) -> str:
        host, port = self._server.server_address[:2]
        return f"http://{host!s}:{port}"

    def results(self) -> dict[int, str]:
        """The text the harness gave back for each step it answered, by the step's place."""
        found: dict[int, str] = {}
        for request in list(self.requests):
            found.update(_results(request, self.call, len(self.steps)))
        return found

    def sent(self) -> str:
        """All the harness sent, as text to search for what it loaded."""
        return json.dumps(list(self.requests), ensure_ascii=False)

    def answer(self, request: dict[str, Any]) -> list[dict[str, Any]]:
        """The next step, told from the results the request carries, so a request the
        harness repeats gets the same answer. One with no tools is none of the session's
        turns, such as a title's, and gets words alone."""
        self.requests.append(request)
        done = len(_results(request, self.call, len(self.steps)))
        if request.get("tools") and done < len(self.steps):
            return _calls(self.call.format(done), self.steps[done])
        return _says("done")


def _results(request: dict[str, Any], call: str, count: int) -> dict[int, str]:
    places = {call.format(place): place for place in range(count)}
    found: dict[int, str] = {}
    for message in request.get("messages") or []:
        content = message.get("content") if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else []:
            if isinstance(block, dict) and block.get("type") == "tool_result":
                place = places.get(str(block.get("tool_use_id")))
                if place is not None:
                    found[place] = _text(block.get("content"))
    return found


def _text(content: Any) -> str:
    if isinstance(content, list):
        return "\n".join(str(block.get("text", "")) for block in content if isinstance(block, dict))
    return str(content or "")


def _calls(name: str, step: Step) -> list[dict[str, Any]]:
    block = {"type": "tool_use", "id": name, "name": step.tool, "input": {}}
    delta = {"type": "input_json_delta", "partial_json": json.dumps(step.input)}
    return _message(block, delta, "tool_use")


def _says(text: str) -> list[dict[str, Any]]:
    return _message({"type": "text", "text": ""}, {"type": "text_delta", "text": text}, "end_turn")


def _message(block: dict[str, Any], delta: dict[str, Any], stop: str) -> list[dict[str, Any]]:
    """One whole message, as the events of the service's stream."""
    start = {
        "id": "msg_pkit",
        "type": "message",
        "role": "assistant",
        "model": "stand-in",
        "content": [],
        "stop_reason": None,
        "stop_sequence": None,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }
    return [
        {"type": "message_start", "message": start},
        {"type": "content_block_start", "index": 0, "content_block": block},
        {"type": "content_block_delta", "index": 0, "delta": delta},
        {"type": "content_block_stop", "index": 0},
        {
            "type": "message_delta",
            "delta": {"stop_reason": stop, "stop_sequence": None},
            "usage": {"output_tokens": 1},
        },
        {"type": "message_stop"},
    ]


def _handler(model: ScriptedModel) -> type[http.server.BaseHTTPRequestHandler]:
    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:
            pass

        def do_GET(self) -> None:
            self._reply(404, "application/json", b"{}")

        def do_HEAD(self) -> None:
            self._reply(404, "application/json", b"")

        def do_POST(self) -> None:
            body = self.rfile.read(int(self.headers.get("content-length") or 0))
            if self.path.partition("?")[0] != "/v1/messages":
                self._reply(404, "application/json", b"{}")
                return
            events = model.answer(json.loads(body))
            text = "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)
            self._reply(200, "text/event-stream", text.encode())

        def _reply(self, status: int, kind: str, body: bytes) -> None:
            self.send_response(status)
            self.send_header("content-type", kind)
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return Handler
