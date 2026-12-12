=========================
Robot Framework Lexer 2.0
=========================

.. default-role:: code

Robot Framework Lexer 2.0 is a complete rewrite of the Pygments_ lexer for
Robot Framework test data. It is faster than the 1.1 lexer, never fails on
invalid input and is designed so that it can be moved to Pygments itself.

Supported features
==================

- Robot Framework 6.x and 7.x syntax in English, including `IF`/`ELSE`,
  inline `IF`, `TRY`/`EXCEPT`, `WHILE`, `GROUP`, `VAR`, `RETURN`, `BREAK`,
  `CONTINUE`, `Test Tags`, `Keyword Tags`, `AS` in imports, keyword and
  control structure options, and `${{ Python }}` expressions.
- Both the space separated and the pipe separated formats.
- Snippet mode for documentation snippets without section headers.
- Files in any language built into Robot Framework: a `Language:` line
  (`Language: Finnish`, `Language: pt-BR`, ...) makes that language's
  section headers, settings and BDD prefixes like `Oletetaan` valid, in
  addition to English, exactly as in Robot Framework. The names come from
  Robot Framework 7.5.1. Several `Language:` lines combine.
- Permissive mode for files whose `Language:` line names a custom language:
  nothing is shown as an error. Sections with unknown headers are guessed
  line by line: variables, names with arguments (which also suits
  translated settings) and keyword bodies.
- `*.robot` and `*.resource` files are recognized automatically and the new
  alias `robot` can be used with `pygmentize -l robot`, Sphinx, MkDocs, etc.
- If Robot Framework 7.2 or newer is installed, its own lexer decides what
  each part of the data is, so highlighting matches Robot Framework exactly.
  The new `backend` option selects this: `auto` (default), `robot` or
  `native` (never use Robot Framework), for example
  `pygmentize -l robot -O backend=native`. Without Robot Framework, or if
  it cannot be used for a text, the lexer's own classification is used.
  Robot Framework is imported only when it is used, never when the plugin
  is imported.
- Highlighting never imports or runs code from the highlighted text: a
  `Language:` line naming a custom language module is never passed to
  Robot Framework, and the text is never read as a file path.
- The lexer is written so that it can be copied unchanged into Pygments;
  the plugin adds only the Robot Framework backend.

Backwards incompatible changes
==============================

- The license is now the BSD 2-Clause License, the same as Pygments', instead
  of the Apache License 2.0.
- Python 3.9 or newer and Pygments 2.13 or newer are required.
- `*.resource` files are now recognized in addition to `*.robot`. `*.txt`
  files are still not supported.
- The new alias `robot` was added. The alias `robotframework` is kept, but
  Pygments' built-in lexer takes precedence with it.
- Pygments token types for control words and separators have changed, so
  custom styles may need small adjustments.

.. _Pygments: https://pygments.org
