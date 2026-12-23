# zepor

zepor checks Python packages for circular imports: a small Python CLI tool with no dependencies that exits non-zero when it finds any.

Builds the import graph of the folder a Python file sits in and reports each import in that file that leads back to it.

## Install

Clone `https://github.com/gomyx/zepor` and run the tool from that folder. It needs Python 3.10 or newer and nothing else: the whole tool is `main.py`.

## Usage

```sh
python3 main.py sample.py
```

Pass several files at once, or `-` to read standard input. To call it from your own code, import `check` from `main.py`: `check(text)` returns a list of `(line, message)` pairs.

## What it checks

- An import in the file you pass that starts a chain of module-level imports leading back to the same file.
- Plain, from and relative imports are followed; the cycle is printed module by module.
- Imports inside functions and under `if TYPE_CHECKING:` are skipped, since they do not run at import time.

## Options

| Option | Effect |
|---|---|
| `--json` | print one JSON object per finding |
| `--quiet` | print nothing; only set the exit status |
| `--max N` | stop after N findings |

## Example

Running it on the `sample.py` file in this repository prints:

- `sample.py:3: circular import: sample -> store -> sample`

## Exit status

`0` when nothing is found, `1` when there are findings, `2` when a file cannot be read.

## Use in CI

Run `python3 main.py <files>` as a build step. The job fails when zepor finds circular imports in your Python packages, and the log shows each file and line. Add `--json` if another tool reads the output.

## Design

- Findings are sorted by line, so two runs over the same input print the same report.
- Findings go to standard output and errors to standard error.
- No network access, no configuration file and no dependencies; flags only.

## FAQ

**Does it change my files?**
No. zepor only reads its input and never writes to it.

**Can it check many files at once?**
Yes. Pass them all on the command line; the exit status covers the whole run.

## Background

A circular import often fails with ImportError: cannot import name, or a partially initialized module. Python runs a module's top-level code once, on first import, so the order of imports matters. Moving an import into the function that uses it is a common way to break a cycle. Only modules found under the folder are followed; the standard library and installed packages are ignored.

## Limitations

It follows imports it can see in the source; imports built at runtime with importlib are not tracked.

## License

MIT. See [LICENSE](LICENSE).
