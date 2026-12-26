"""software-engineering-python capability — the code the bundle's scripts share, on the
standard library alone, on every Python from 3.9.

Two interpreters import it, and each module's docstring opens with the one that runs it:

- **the command's,** the bare `python3` that runs `check.py` from its own folder: `tools`,
  `plain_toml`, `limits`, `ruff_run`, `pyright_run`, `pyright_config`, `pyright_settings`,
  `search_paths`, `counter_run`, `pytest_settings`, `finder_run`, `formatting` and `program`,
  and, for the packages the project's files name, `dependencies`, `declared`, `locks`,
  `plugins`, `tables` and `names`; `search_paths` too in `interpreter.py`, which pyright
  runs as its interpreter; and, in `read-registry.py`, `web`, `pypi`, `licences`, `osv`,
  `downloads` and `names`;
- **the project's,** which runs the counter and the finder as `python -I <scripts> count`
  or `python -I <scripts> find`: `syntax`, `comments`, `forms`, `alike` and `stretches`; and
  `installed`, as `python -I <scripts> installed`.

The command's side shares three modules of this package with the project's: `answer`, the
vocabulary, and `pyright_rules`, pyright's rules of each mode, both data alone, and
`toml_texts`, which whichever of the two has a reader of TOML runs.

The scripts reach this package by its name, from the `scripts/` folder Python puts first on
the import path: the command as a script run from that folder, and the project's interpreter
by running the folder itself, whose `__main__.py` starts the counter or the finder. None of
them edits `sys.path`, which the bundle's own settings ban
([software-engineering-python:DEC-001-python-floor] point 6).
"""
