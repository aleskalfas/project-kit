# Good practice for a command-line tool

**The bar.** A command does what its caller asked or says why it could not, in a form both a person at a terminal and a script can act on: its exit status tells the two apart, its results can be piped on untouched, and run with nobody watching, it never waits for an answer.

This page holds only what a command-line tool adds to software-engineering's general page: what those who run a command, people and scripts, rely on in it. It binds on the files the project declares a command-line tool's, whatever language they are written in. What it holds, and what each line's mark means, is [software-engineering:DEC-007-page-of-good-practice]'s, [software-engineering:DEC-008-senior-engineer-method]'s and [software-engineering:DEC-013-pages-by-kind-of-software]'s. Each line ends with its name in brackets, which no other line of this page uses.

## Exit status

- `[advisory]` A command exits zero only where it did all it was asked, and non-zero where any part failed, so a run that skips a file it could not read does not report success (exit status).
- `[advisory]` Endings a script must tell apart, such as a usage error, a failed run and an answer of no, have exit codes of their own, which the command's help lists (distinct exit codes).

## Output

- `[advisory]` Results go to standard output, and everything else, such as errors, warnings and progress, goes to standard error, so piping or redirecting the results carries nothing but them (results apart from messages).
- `[advisory]` A command whose results a program may read offers them in a machine-readable form by an option, such as `--json`, and prints nothing but that form on standard output when asked for it (machine-readable output).
- `[advisory]` Colour, a progress bar and any other terminal control are written only to a stream that is a terminal, and colour is left out where `NO_COLOR` is set (terminal detection).
- `[advisory]` A command that changes something says what it changed, and one that found nothing to do says so (report what changed).
- `[advisory]` A reader that closes the pipe early, such as `head`, ends the command quietly, never with a stack trace (broken pipe).

## Errors

- `[advisory]` A failure the author could foresee, such as a missing file, is reported in a line or two that name what failed, on what, and what to do about it, and a stack trace is shown only where the caller asks for one (errors for the caller).

## Arguments and input

- `[advisory]` Every command and subcommand answers `--help` with what it does, its arguments and an example, and does nothing else (help everywhere).
- `[advisory]` Arguments follow the conventions of the platform's own tools: each option has a long name, a short one is for the options used most, `--` ends the options, and `-` stands for standard input or output (argument conventions).
- `[advisory]` All arguments are checked, together where they depend on each other, before the command changes anything (check before acting).
- `[advisory]` A command asks a question only where standard input is a terminal, and each question has an option that answers it: elsewhere, the command fails at once, naming that option (no prompt without a terminal).
- `[advisory]` A setting that can be given in several places is taken from the option first, then the environment, then the project's file, then the user's (configuration precedence).

## Changes and interruption

- `[advisory]` A command that destroys something, or changes much at once, offers a dry run that shows what it would do, and asks before it acts unless an option has already agreed (dry run, confirm before destroying).
- `[advisory]` An interrupt stops the command promptly, with a non-zero exit and no file left half written, and running it again completes the work (safe to interrupt, safe to rerun).

## Compatibility

- `[advisory]` The names of commands and options, the exit codes and the machine-readable output are the tool's public interface, and the wording of its messages is not (the command line is an interface).

## Security

Every line here is marked `[block]`, so a builder sees which lines a reviewer blocks on. The mark changes no threshold: the security-reviewer's definition decides which breaks block, no block here rests on a judgement, and the `code-reviewer` leaves this section to that reviewer.

- `[block]` No command offers an option or an argument that takes a secret's value: it reads the secret from the environment, from a file or standard input the caller names, or from a prompt that does not show it (no secret-taking options).
