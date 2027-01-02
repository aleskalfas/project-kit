"""Whether a run's own denies refuse a call the harness reports as refused (ADR-134 point 3).

The harness reports a refused call by its tool and its input, and not by the rule that
refused it. This module judges the call again, by the denies of one run alone: the
recognizers a capability declares for the runs of its command, lists of what they refuse
with no exception. It reads a shell call through the decision core's reading that minds
quotes (`decide.py`, `_called_commands`), which its caller loads and passes, so the core
and the denies come from one tree, the one the run ran under.

Three answers:

- `REFUSED`: the tool, or a command the call runs, is one the denies refuse;
- `NOT_REFUSED`: every command can be read and none is one they refuse, or a part cannot
  be read and no deny's words stand in the call;
- `CANNOT_TELL`: a part cannot be read and a deny's words stand in the call in order, or
  the call came with no input.

Standard library only, as the decision core is.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any

REFUSED = "refused"
NOT_REFUSED = "not-refused"
CANNOT_TELL = "cannot-tell"

#: The methodology's command, which the core also reads through its runners.
METHODOLOGY = "pkit"

#: Git's options before its subcommand, in the core's five parts: short flags, short
#: options with a value, short options whose value is attached, long flags, and long
#: options with a value.
GIT_OPTIONS = (
    "pPvh",
    "Cc",
    "",
    frozenset(
        {
            "paginate",
            "no-pager",
            "no-replace-objects",
            "no-lazy-fetch",
            "no-optional-locks",
            "no-advice",
            "bare",
            "literal-pathspecs",
            "glob-pathspecs",
            "noglob-pathspecs",
            "icase-pathspecs",
            "version",
            "help",
            "html-path",
            "man-path",
            "info-path",
            "exec-path",
        }
    ),
    frozenset({"git-dir", "work-tree", "namespace", "config-env", "super-prefix", "attr-source"}),
)

#: The shells. One that reads its commands from its input, as in `echo … | sh`, is a command
#: the core's reading leaves out, so a call that names one is in doubt.
SHELLS = frozenset({"sh", "bash", "dash", "zsh", "ksh", "fish", "pwsh"})

#: The programs that run text among their words, which the core reads as plain words.
CODE_RUNNERS = frozenset({"eval", "python", "python3", "node", "perl", "ruby"})

#: What separates the words of a call that is in doubt.
_BETWEEN_WORDS = re.compile(r"[\s;|&()<>{}=`'\"$\\\x00]+")


def mark(core: Any, denies: Iterable[Mapping[str, Any]], tool: str, given: object) -> str:
    """Whether *denies*, each a recognizer of whole tools (`tool`) and of commands
    (`bash`, each a `cmd` and the `args` it starts with), refuse the call of *tool* with
    the input *given*, read through the decision core *core*."""
    recognizers = list(denies)
    if any(tool in (recognizer.get("tool") or ()) for recognizer in recognizers):
        return REFUSED
    if not isinstance(given, Mapping) or not given:
        return CANNOT_TELL
    reading = core._SHELL_TOOLS.get(tool)
    if reading is None:
        return NOT_REFUSED
    command = given.get("command")
    if not isinstance(command, str) or not command.strip():
        return CANNOT_TELL
    rules = [rule for recognizer in recognizers for rule in recognizer.get("bash") or ()]
    return _shell_mark(core, rules, command, reading == "powershell")


def _shell_mark(core: Any, rules: list[Any], command: str, powershell: bool) -> str:
    """The answer for one shell call, read into the commands it runs."""
    read = core._called_commands(command, powershell)
    commands, unread = ([], [command]) if read is None else read
    in_doubt = bool(unread) or any(word in SHELLS for word in _words_of(core, command))
    for words in commands:
        verdicts = [_runs(core, rule, words) for rule in rules]
        if True in verdicts:
            return REFUSED
        in_doubt |= None in verdicts or core._program_name(words[0][1]) in CODE_RUNNERS
    return CANNOT_TELL if in_doubt and _words_stand(core, rules, command) else NOT_REFUSED


def _runs(core: Any, rule: Mapping[str, Any], words: list[Any]) -> bool | None:
    """Whether the command *words* is one *rule* names: its program, and the rule's words
    as the command's leading ones, its options passed over. None where a word that decides
    it is one the shell expands, or where the core cannot read the runner's options."""
    wanted = [str(word) for word in rule.get("args") or ()]
    if rule["cmd"] == METHODOLOGY:
        found, unread = core._methodology_form(words)
        if found is None:
            return None if unread else False
        rest = [(word, word) for word in found]
    elif core._program_name(words[0][1]) == rule["cmd"]:
        rest = words[1:]
    else:
        return False
    if rule["cmd"] == "git":
        start = core._skip_options(rest, GIT_OPTIONS)
        rest = rest if start is None else rest[start:]
    for word in wanted:
        places = core._subcommand_candidates(rest)
        found_at = next((place for place in places if rest[place][1] == word), None)
        if found_at is None:
            last = places[-1] + 1 if places else len(rest)
            return None if any(core._expands(text) for text, _ in rest[:last]) else False
        rest = rest[found_at + 1 :]
    return True


def _words_of(core: Any, command: str) -> list[str]:
    """Each word of the call, a program's without the folders before it."""
    return [core._program_name(word) for word in _BETWEEN_WORDS.split(command) if word]


def _words_stand(core: Any, rules: list[Any], command: str) -> bool:
    """Whether the words of one of *rules*, its program first, stand in the call in their
    order, not necessarily together."""
    words = _words_of(core, command)
    for rule in rules:
        needles = [str(rule["cmd"]), *(str(word) for word in rule.get("args") or ())]
        for index, word in enumerate(words):
            if word == needles[0] and core._in_order(needles[1:], words[index + 1 :]):
                return True
    return False
