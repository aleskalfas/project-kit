"""software-engineering-python capability — the code the bundle's scripts share, on the
standard library alone, on every Python from 3.9.

Two interpreters import it, and each module's docstring opens with the one that runs it:

- **the command's,** the bare `python3` that runs `check.py` from its own folder: `tools`,
  `plain_toml`, `limits`, `ruff_run`, `pyright_run`, `pyright_config`, `pyright_settings`,
  `search_paths`, `counter_run`, `finder_run`, `formatting` and `program`; and
  `search_paths` too in `interpreter.py`, which pyright runs as its interpreter;
- **the project's,** which runs the counter and the finder as `python -I <scripts> count`
  or `python -I <scripts> find`: `syntax`, `comments`, `forms`, `alike` and `stretches`.

`answer`, the vocabulary both sides share, and `pyright_rules`, pyright's rules of each
mode, are the only modules of this package that the command's side shares with the
project's. Both are data alone.

The scripts reach this package by its name, from the `scripts/` folder Python puts first on
the import path: the command as a script run from that folder, and the project's interpreter
by running the folder itself, whose `__main__.py` starts the counter or the finder. None of
them edits `sys.path`, which the bundle's own settings ban
([software-engineering-python:DEC-001-python-floor] point 6).
"""
