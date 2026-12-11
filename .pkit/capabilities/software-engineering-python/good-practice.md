# Good practice in Python

**The bar.** Python code meets the bar of software-engineering's page of good practice in the forms Python gives it: what a value means is said in a type the type checker can hold, what the code acquires or starts is held in a scope that ends it, and only the program's entry point decides how the process ends.

This page holds only what Python adds to software-engineering's page: the form one of that page's lines takes in Python, where no tool of the floor holds it. Its lines speak to Python code alone. What it holds, and what each line's mark means, is [software-engineering:DEC-007-page-of-good-practice]'s and [software-engineering:DEC-008-senior-engineer-method]'s. A practice named in brackets is the established practice of software-engineering's page whose form the line gives.

## Modules and boundaries

- `[advisory]` Code that more than one program uses lives in a package the project declares in its `pyproject.toml` and installs in its environment, so each program imports it by name wherever it runs, never through a folder added to `PYTHONPATH`.
- `[advisory]` A module holds no state that changes once it is imported, such as a dict its functions fill as a cache: state that lasts across calls belongs to an object its callers make and pass on, and a pure function's results may be kept by `functools.cache` (no hidden shared state).

## Data and errors

- `[advisory]` A record that crosses a function's boundary is a dataclass or a `NamedTuple`, or a `TypedDict` where it must stay a dict, such as JSON read from outside, never a bare `dict` or `tuple` whose keys or positions each reader must know (parse, don't validate).
- `[advisory]` A value drawn from a fixed set is an `enum.Enum` or a `typing.Literal`, never a bare string or number, and a value that must not change once made is a frozen dataclass (make illegal states unrepresentable).
- `[advisory]` Only the program's entry point ends the process, by `sys.exit` or `raise SystemExit`: other code raises an exception that says what went wrong, and the entry point turns it into the exit status and the message (fail fast).

## Resources, calls and concurrency

- `[advisory]` A class that holds a resource, such as a connection or a lock, is a context manager whose `__exit__` releases it, and its callers hold it in a `with` block, or in a `contextlib.ExitStack` where how many they hold is known only at run time (release what you acquire).
- `[advisory]` Coroutines started to run at once are started in an `asyncio.TaskGroup` where the project's Python has one, and threads or processes in an executor of `concurrent.futures` held in a `with` block (structured concurrency).

## Interfaces, compatibility and dependencies

- `[advisory]` A public function, class or parameter on its way out issues a `DeprecationWarning` when it is used, through `warnings.warn` or the `deprecated` decorator of `warnings` or `typing_extensions`, its message naming the replacement and the release it leaves in (semantic versioning).

## Explanations

- `[advisory]` The tool that generates interface documentation is `pydoc`: `python -m pydoc <module>` prints it, and `python -m pydoc -w <module>` writes it as HTML.
