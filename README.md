# Pygments lexer for Robot Framework

[Pygments](https://pygments.org) lexer plugin for
[Robot Framework](https://robotframework.org) test data and resource files.

Pygments has a built-in Robot Framework lexer, but it is old and does not know
most syntax added in Robot Framework 4 and newer. This plugin is a complete
rewrite that supports current syntax and is intended to be contributed to
Pygments. Until that happens, install it to get up-to-date highlighting.

## Supported syntax

- Robot Framework 6.x and 7.x in English, including `IF`, `TRY`, `WHILE`,
  `GROUP`, `VAR`, `RETURN`, variables, and inline Python expressions like
  `${{ 1 + 2 }}`.
- Space separated and pipe separated formats.
- *Snippet mode* for header-less snippets, such as the ones in documentation,
  which are read as the body of a keyword.
- Section headers, settings and BDD prefixes in all languages built into
  Robot Framework, for files with a `Language:` line.
- *Permissive mode* for files whose `Language:` line names a custom language:
  nothing is shown as an error.

## Installation

```bash
pip install robotframeworklexer
```

Python 3.9 or newer and Pygments 2.13 or newer are required.

## Usage

The plugin registers the alias `robot`:

```bash
pygmentize -l robot tests.robot
```

In Sphinx:

```rst
.. code-block:: robot

    *** Test Cases ***
    Example
        Log    Hello!
```

In MkDocs and other Markdown tools:

````text
```robot
*** Test Cases ***
Example
    Log    Hello!
```
````

Programmatically:

```python
from pygments.lexers import get_lexer_by_name

lexer = get_lexer_by_name('robot')
```

Files `*.robot` and `*.resource` are resolved to this plugin automatically.
Note that `-l robotframework` and the MIME type `text/x-robotframework` still
select the lexer built into Pygments, so use `robot` to get this one. The
`*.txt` extension is not supported.

See [`generate.py`](generate.py) for a small example that creates an HTML page.

## Backends

If Robot Framework 7.2 or newer is installed in the same environment, the
plugin lets Robot Framework's own lexer decide what each part of the data is,
and highlights exactly what Robot Framework sees. Without it, the plugin's own
classification is used, which follows Robot Framework's rules and gives the
same result on all of Robot Framework's own test data. The `backend` option
selects this:

| Backend | What it uses |
|---|---|
| `auto` (default) | Robot Framework's lexer if it can be used, the plugin's own otherwise. |
| `robot` | The same as `auto`: Robot Framework's lexer is asked for, but a lexer never fails, so the plugin's own classification is still used where Robot Framework cannot be. |
| `native` | Never Robot Framework. This is the lexer that is meant for Pygments. |

```bash
pygmentize -l robot -O backend=native tests.robot
```

```python
lexer = get_lexer_by_name('robot', backend='native')
```

Highlighting never runs code from the highlighted text. The plugin's own
classification is always used for a text whose `Language:` line names a
language that is not built into Robot Framework, which Robot Framework would
import as a module. Importing the plugin does not import Robot Framework; it is
imported when it is used first.

## This repository

| Path | Content |
|---|---|
| `robotframeworklexer/robotframework.py`, `_robotframework_builtins.py` | The lexer meant for Pygments and its language data |
| `robotframeworklexer/__init__.py`, `_rf_backend.py` | The plugin and its Robot Framework backend |
| `tests/` | Tests and golden files |
| `docs/` | Release notes, design, ADRs, code walkthrough, upstream port checklist |

Contributions are welcome: see [`CONTRIBUTING.md`](CONTRIBUTING.md) and
[`AI_POLICY.md`](AI_POLICY.md). Changes per version are in the release notes,
for example [`docs/robotframeworklexer-2.0.rst`](docs/robotframeworklexer-2.0.rst).

## License

[BSD 2-Clause License](LICENSE.txt), the same as Pygments'.
