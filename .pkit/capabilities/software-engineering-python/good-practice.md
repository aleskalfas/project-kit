# Good practice in Python

**The bar.** Python code meets the bar of software-engineering's page of good practice in the forms Python gives it: what a value means is said in a type the type checker can hold, what the code acquires or starts is held in a scope that ends it, what varies reaches the code as a value passed in, and only the program's entry point decides how the process ends.

This page holds only what Python adds to software-engineering's page: the form one of that page's lines takes in Python, where no tool of the floor holds it, and a fault of Python's own that no line of that page covers. Its lines speak to Python code alone. What it holds, and what each line's mark means, is [software-engineering:DEC-007-page-of-good-practice]'s and [software-engineering:DEC-008-senior-engineer-method]'s.

Its sections are that page's, in that page's order, leaving out each where Python adds nothing. Each line ends with the line of that page whose form it gives, in brackets: by the practice that line names, spelled as that page spells it; by that line's opening words in quotes, where it names no practice; or, for a fault no line of that page covers, by `Python's own:` and the fault's name.

## Modules and boundaries

- `[advisory]` A name used only inside its module starts with an underscore, and a module whose public names are not simply all those without one lists them in `__all__`, so a reader sees its interface without reading its code (information hiding, you aren't gonna need it).
- `[advisory]` A module holds no state that changes once it is imported, such as a dict its functions fill as a cache: state that lasts across calls belongs to an object its callers make and pass on, and a pure function's results may be kept by `functools.cache` (no hidden shared state).
- `[advisory]` Code that more than one program uses lives in a package the project declares in its `pyproject.toml` and installs in its environment, so each program imports it by name wherever it runs, never through a folder added to `PYTHONPATH` ("A module reaches another by its name").

## Abstraction and change

- `[advisory]` Cases of one behaviour that differ only in their inputs and expected results are one test under `pytest.mark.parametrize`, each case given an id, never the test copied for each case (don't repeat yourself, avoid hasty abstractions, rule of three).
- `[advisory]` A `@property` answers a question and changes nothing its caller can see, so work that changes state is a method its caller calls by name (command–query separation).

## Data and errors

- `[advisory]` A record that crosses a function's boundary is a dataclass or a `NamedTuple`, or a `TypedDict` where it must stay a dict, such as JSON read from outside, never a bare `dict` or `tuple` whose keys or positions each reader must know (parse, don't validate).
- `[advisory]` A value drawn from a fixed set is an `enum.Enum` or a `typing.Literal`, never a bare string or number, and a value that must not change once made is a frozen dataclass (make illegal states unrepresentable).
- `[advisory]` Only the program's entry point ends the process, by `sys.exit` or `raise SystemExit`: other code raises an exception that says what went wrong, and the entry point turns it into the exit status and the message (fail fast).

## Resources, calls and concurrency

- `[advisory]` A class that holds a resource, such as a connection or a lock, is a context manager whose `__exit__` releases it, and its callers hold it in a `with` block, or in a `contextlib.ExitStack` where how many they hold is known only at run time (release what you acquire).
- `[advisory]` Coroutines started to run at once are started in an `asyncio.TaskGroup` where the project's Python has one, and threads or processes in an executor of `concurrent.futures` held in a `with` block (structured concurrency).
- `[advisory]` An `async` function calls nothing that holds up the event loop, such as a synchronous database driver or a long computation, and hands such a call to a thread by `asyncio.to_thread` or to an executor by `loop.run_in_executor` (Python's own: blocking the event loop).

## Configuration and logging

- `[advisory]` Settings are read once, at the program's entry point, into a frozen dataclass whose fields carry their types and are checked there, and passed to the code that needs them, never read from `os.environ` by a module as it is imported (configuration apart from code).
- `[advisory]` Only the program's entry point configures logging, its handlers, levels and format, and every other module logs through its own logger, `logging.getLogger(__name__)`, so the project's log form is set in one place (observability).

## Interfaces, compatibility and dependencies

- `[advisory]` A parameter that needs only some of an object's methods is typed as a `typing.Protocol` that names those methods, so any object that has them serves, without inheriting from a class (interface segregation).
- `[advisory]` A public function, class or parameter on its way out issues a `DeprecationWarning` when it is used, through `warnings.warn` or the `deprecated` decorator of `warnings` or `typing_extensions`, its message naming the replacement and the release it leaves in (semantic versioning).

## Explanations

- `[advisory]` The tool that generates interface documentation is `pydoc`: `python -m pydoc <module>` prints it, and `python -m pydoc -w <module>` writes it as HTML ("Interface documentation is generated").

## Tests

- `[advisory]` A service the code calls is replaced in a test by a fake that answers from fixtures committed with the test, passed in or set by pytest's `monkeypatch`, so no test opens a network connection ("A test runs on fixtures committed with it").
- `[advisory]` A test fixes the clock and random draws by passing the code a clock and a `random.Random` it seeded, or by setting them with pytest's `monkeypatch`, which undoes what it sets when the test ends (test isolation, deterministic tests).
- `[advisory]` A test writes files only under pytest's `tmp_path`, and gets what it shares with other tests from a fixture, never from state at a module's top level that a test may change (test isolation, deterministic tests).
