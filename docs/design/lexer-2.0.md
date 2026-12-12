# Robot Framework Pygments lexer – rewrite

Status: the design of the 2.0 rewrite, written 2026-12-07. Later decisions
changed some details, for example the permissive mode (named "localized mode"
here), snippets, which are now read as keyword bodies, and the license, now
BSD 2-Clause (ADR 0003); the code, the README, the ADRs and the release notes
are current.
Vocabulary: see [`GLOSSARY.md`](../../GLOSSARY.md).
Architecture decision: [`docs/adr/0001-rf-token-types-as-intermediate-format.md`](../adr/0001-rf-token-types-as-intermediate-format.md).
`TOKEN_MAP` below is now the private `_TOKEN_MAP`.

## Intent and why

The Robot Framework lexer for Pygments is outdated, and two copies have been
drifting apart since 2013:

- this repo (RF 3.1 level, release 1.1 from January 2019),
- `pygments/lexers/robotframework.py` (core at RF 2.7/2.9 level plus a few
  later patches: `&{dict}`, `[Tags]`, tasks, `But`, `*.resource`, fix #1921).

Neither knows `IF`/`ELSE`/inline `IF`, `TRY`/`EXCEPT`, `WHILE`, `GROUP`,
`VAR`, `RETURN`/`BREAK`/`CONTINUE`, `Test Tags`/`Keyword Tags`, `[Setup]` in
keywords, `AS` on imports, options (`limit=`, `type=`, `scope=` …) or
`${{ Python }}`. Some of these are even highlighted as `Error`.

Long-term vision: the lexer built into Pygments uses the **RF backend**
(`robot.api.get_tokens`) when Robot Framework is installed and the **native
backend** otherwise. Whether Pygments accepts that is to be clarified with the
Pygments team separately.

This project is the first step: **rewrite the native lexer in this plugin repo
— clean, fast, compact, robust and safe —** so that it

1. highlights all RF 6.x and 7.x (English) syntax correctly,
2. can be moved into Pygments with only the changes listed in
   [`docs/upstream-port.md`](../upstream-port.md) (module header,
   `__version__`, alias list, generated files and goldens),
3. is cut so that the RF backend can later replace the native backend's
   classification without touching anything else.

The old lexer is replaced, not evolved.

## Goals

- Full coverage of RF 6.x/7.x syntax (details below).
- The classifier emits **RF token types** (same names as RF's `Token` types),
  so both backends feed **one** mapping table to Pygments token types.
- Pygments-compliant: stdlib only (plus Pygments itself), Python ≥ 3.9,
  lossless round trip, no exceptions and no hangs on arbitrary input.
- Linear in input size; at least as fast as the 1.1 lexer of this repo.
- Code may follow or adapt RF's implementation where that keeps the lexer
  short: the Robot Framework Foundation holds the copyright of both projects
  and can license the lexer under BSD for Pygments (decision of 2026-12-10).
  Such code names its RF counterpart in a comment, so changes in RF are easy
  to carry over.
- Clean up the repo: modern packaging, tests, CI.

## Non-goals

- **Translations** (localized headers, settings, BDD prefixes). Later.
  The `Language:` line is recognized and highlighted, and there is a
  **localized mode** that avoids `Error` (see below).
  *Update:* done since. The names of all built-in RF languages are
  generated into `robotframeworklexer/_builtins.py`; see "Localized mode".
- **Validation** not needed for colouring: “setting allowed only once”,
  “only one value allowed”, missing `END`, deprecation notices.
- **Distinguishing suite / init / resource files**: Pygments does not reliably
  know the file name. The union of allowed headers and settings applies.
- **The RF backend inside the lexer** – only after agreement with Pygments.
  The cut is prepared, and the RF backend exists as a test adapter.
- The upstream PR to Pygments – separate plan after this project.

## Anti-goals (failure even if it “works”)

- Valid RF 6/7 English files in which anything shows as `Error`.
- Any input for which the lexer raises, hits the recursion limit, or takes
  disproportionately long.
- A structure in which switching to the RF backend means another rewrite.
- A runtime dependency on Robot Framework.

## Constraints (from Pygments)

- `get_tokens_unprocessed(text)` receives the whole text and yields
  `(index, token_type, value)`. Values must concatenate to exactly the input
  (Pygments' `test_random_input` checks this with random data).
- No runtime dependencies; no precedent for optional third-party imports in
  Pygments lexers. Using other Pygments lexers (e.g. `PythonLexer`) is fine.
- No regular expressions with catastrophic backtracking.
- Standard Pygments token types only.
- Do not override user lexer options (the old lexer forces `tabsize=2` and
  `encoding='UTF-8'` – dropped).
- Pygments normalizes line endings to `\n` and may append a final `\n`
  before lexing. Tabs stay tabs (no `tabsize`) and act as separators.
- Upstream tests: golden files `tests/examplefiles/robotframework/*.robot`
  + `.output`, snippets under `tests/snippets/robotframework/`.

## Approaches

| | Approach | Assessment |
|---|---|---|
| A | Extend the existing row-based lexer | Fast to do, but no context across lines; `...`, `AS` in `EXCEPT` vs. `Library`, inline `IF`, templates inside blocks all become special cases. Rejected. |
| **B** | **Rewrite in layers modelled on RF's architecture, RF token types as intermediate format** | **Chosen.** Only approach in which the RF backend later replaces layers 1+2 and nothing else. |
| C | `RegexLexer` with states | Idiomatic for Pygments, but statement continuation, assignment detection and templates map poorly onto regex states; harder to read than B. Rejected. |

Decision by the project owner: **B**; the old code may be ignored entirely.

## Design

### Overview

```
text ──► 1. splitter ──► statements (cells + separators, offsets)
                │
                ▼
         2. classifier ──► (offset, RF token type, value)   ◄── RF backend: robot.api.get_tokens
                │
                ▼
         3. renderer: refinement (variables, setting brackets, options,
                        Gherkin, escapes, Python expressions)
                │
                ▼
         4. TOKEN_MAP: RF token type / refined type ──► Pygments token type
```

Layers 1+2 form the **native backend**. Layers 3+4 together are the
**renderer** (`_render_statement`), shared by both backends.

One file, module `robotframeworklexer.py`; public API is only
`RobotFrameworkLexer` (`__all__`). Layers are private functions / small
classes in the same module.

### Layer 1: splitter

Behaves like RF's tokenizer:

- A line starting with `|` followed by whitespace or end of line
  (`line[:1] == '|' and line[:2].strip() == '|'`) uses the pipe-separated
  format; separators are `\s+|\s+`, and `|` at line start/end.
- Otherwise separators are two or more whitespace characters, or one tab.
- Leading whitespace is a separator; the first cell is then empty
  (indentation in tests/keywords).
- From the first cell starting with `#`, the rest of the line is a comment.
- `...` as the first data cell (after possibly empty cells) is a
  continuation: the line belongs to the previous statement.
- Empty and comment-only lines do not end a statement, but are emitted as
  separate lines after a statement (like RF's
  `_split_trailing_commented_and_empty_lines`).
- Trailing whitespace + `\n` is an `EOL`.

Every cell carries its offset in the text. Nothing is dropped – the round trip
holds by construction.

### Layer 2: classifier

Two passes over the statements (like RF's `_lex_with_priority`): first the
settings sections, so that `Test Template` / `Task Template` is known no matter
where the settings section is. Then everything in order.

State: current section, current test/keyword (template active?), stack of open
blocks (`FOR`, `WHILE`, `IF`, `TRY`, `GROUP`).

#### Snippet mode

If the text contains no section header at all (no statement starting with a
cell beginning with `*`), it is lexed as the body of a test/keyword – for code
blocks in documentation (Sphinx, MkDocs, READMEs):

- Every line is a body statement, indented or not; there are no test or
  keyword names (decision by the project owner: always body).
- The union of test and keyword context applies: all `[…]` settings of both,
  `RETURN` also outside blocks.
- No template context.
- `Library    Foo` and the like are deliberately highlighted as keyword calls.

Once any header exists, normal behaviour applies to the whole text.

#### Implicit comment section

Before the first header everything is `COMMENT`, except a line
`Language: <value>` (case-insensitive), which becomes `CONFIG`.

#### Built-in languages

*Added after this design.* A `Language:` line before the first header that
names a language built into RF (by code or name; case, whitespace and
hyphens ignored, like RF) makes that language's section headers, settings
and BDD prefixes valid in addition to English, exactly like in RF. Several
lines combine; a later language's name replaces the same name of an
earlier one. Names are compared title cased, like in RF. The names are
generated from RF (`_builtins.py`); the rules (where a setting is valid,
its values) stay in the lexer.

#### Localized mode

Decision by the project owner: if a `Language:` line with a value other than
`en`/`English` appears before the first header, the whole file is in
localized mode. *Update:* only if the value names no built-in RF language
(e.g. a custom language module); built-in languages are handled exactly,
see above. In localized mode:

- Unknown section headers are highlighted as headers (`Generic.Heading`),
  not as `INVALID HEADER`.
- The content of an unknown section is read like a test/keyword section:
  non-indented lines are names, indented lines are body. Control structures,
  variables, comments and keyword calls are language-independent and are
  recognized normally. (A translated settings section therefore shows
  setting names as names and their values as body – accepted.)
- Every body cell of the form `[…]` at statement start is a setting
  (brackets `Punctuation`, name `Keyword.Namespace`, values `ARGUMENT`), even
  if the name is unknown. No `ERROR` for unknown settings.
- In an English `*** Settings ***` section, an unknown (or repeated, or
  overfull) setting is `SETTING` (`Keyword.Namespace`) with `ARGUMENT`
  values, like `[…]` settings in bodies; never `ERROR` or `COMMENT`.
- English headers and settings keep working (RF always accepts English too).
- Templates set via translated settings are not detected (keyword calls
  instead of template arguments) – accepted.

Without a `Language:` line, unknown headers are `INVALID HEADER` (→ `Error`),
also for files whose language is configured via `robot.toml` or
`--language` (decision by the project owner).

#### Section headers

First cell starts with `*`: normalized (asterisks and whitespace stripped,
title case) and matched against `Settings`, `Variables`, `Test Cases`,
`Tasks`, `Keywords`, `Comments` and their singular forms (deprecated but
valid). Match → `… HEADER`; further cells of the header statement get the same
type (like RF). No match → `INVALID HEADER` (→ `Error`, except in localized
mode), further cells `COMMENT`.

#### Settings section

The first cell is normalized and matched against the union of file settings:

| Setting | Aliases | Values |
|---|---|---|
| Documentation | | arguments (documentation) |
| Metadata | | name + arguments |
| Name | | argument |
| Suite Setup, Suite Teardown | | name (keyword) + arguments |
| Test Setup, Test Teardown | Task Setup, Task Teardown | name (keyword) + arguments |
| Test Template | Task Template | name (keyword) + arguments |
| Test Timeout | Task Timeout | argument |
| Test Tags | Force Tags, Task Tags | tags |
| Default Tags, Keyword Tags | | tags |
| Library | | name + arguments + optional `AS`/`WITH NAME` + name at the end |
| Resource, Variables | | name + arguments |

Unknown → first cell `ERROR`, rest `COMMENT` (like RF).

#### Variables section

First cell `VARIABLE`, rest `ARGUMENT`; for a `$` variable a trailing
`separator=…` cell is an `OPTION`.

#### Test cases / tasks / keywords

A statement with a non-empty first cell starts a new test/keyword
(`TESTCASE NAME` / `KEYWORD NAME`); further cells on the same line are already
body. Body statements are recognized in this order (like RF's
`lexer_classes`):

1. `[Name]` → test/keyword setting.
   Tests: Documentation, Metadata, Tags, Setup, Teardown, Template, Timeout.
   Keywords: Documentation, Arguments, Setup, Teardown, Timeout, Tags, Return.
   Unknown or wrong context → `ERROR`, rest `COMMENT`.
   `[Template]` with a value other than empty/`NONE` activates a template for
   this test; empty or `NONE` disables a suite template.
2. `FOR` → `FOR`, then `VARIABLE` up to the separator (`IN`, `IN RANGE`,
   `IN ENUMERATE`, `IN ZIP`, whitespace-normalized) → `FOR SEPARATOR`, then
   `ARGUMENT`; trailing options `start=` (ENUMERATE), `mode=`, `fill=` (ZIP).
   Opens a block.
3. Inline `IF`: a statement with more than 2 cells where only assignment cells
   precede `IF`. Assignments → `ASSIGN`, `IF` → `INLINE IF`. The statement is
   split at `ELSE IF` / `ELSE`; in each branch the cells after the condition
   (or after `ELSE`) are classified like their own body statement (keyword
   call, `RETURN`, `BREAK`, `CONTINUE`, `VAR`, …). Does not open a block.
4. `IF` (≤ 2 cells) → `IF` + `ARGUMENT`. Opens a block. Inside:
   `ELSE IF` → `ELSE IF`, `ELSE` → `ELSE`.
5. `TRY` → opens a block. Inside: `EXCEPT` (arguments, option `type=` before
   `AS`, `AS` → `AS`, then `VARIABLE`), `ELSE`, `FINALLY`.
6. `WHILE` → `ARGUMENT`; options `limit=`, `on_limit=`, `on_limit_message=`.
   Opens a block.
7. `GROUP` → `ARGUMENT` (name). Opens a block.
8. `VAR` → next cell `VARIABLE`, rest `ARGUMENT`; options `scope=`, for `$`
   also `separator=`.
9. `RETURN` → `RETURN STATEMENT` (in keywords, or inside blocks).
10. `CONTINUE`, `BREAK` → only inside loops (block stack).
11. `END` → closes the innermost block.
12. `ELSE`, `ELSE IF`, `EXCEPT`, `FINALLY`, `BREAK`, `CONTINUE`, `RETURN`,
    `END` in a wrong place → `ERROR` (RF's `SyntaxErrorLexer`).
13. Otherwise a keyword call: leading assignment cells (`${x}`, `${x}=`,
    `@{x}`, `&{x}`, also with items `${d}[k]` and nested) → `ASSIGN`, first
    other cell → `KEYWORD`, rest → `ARGUMENT`. With an active template all
    cells are `ARGUMENT`.

Control words are case-sensitive (like RF). Old syntax such as `:FOR` and `\`
is treated exactly like RF does: as a keyword call, without error.

Options: from the end backwards, while the cell is `name=…` with an allowed,
not yet seen name → `OPTION`.

### Layer 3: renderer (refinement)

Applied per cell, depending on its RF token type:

- **Variables** in cells of type `ARGUMENT`, `NAME`, `KEYWORD`,
  `TESTCASE NAME`, `KEYWORD NAME`, `ASSIGN`, `VARIABLE`, and option values:
  recognized like RF's `search_variable`: `$`, `@`, `&`, `%` + `{…}` with brace
  counting and backslash escapes; then for `$@&` any number of `[item]`;
  content searched for inner variables. Special cases: `${{ expression }}`
  (inline Python), `${name: type}` (type hint, RF 7.3), `${name:pattern}` in
  keyword names (embedded arguments), `%{ENV=default}`. Incomplete variables
  stay plain text. **Iterative or depth-limited**, so that `${${${…}}}`
  cannot raise `RecursionError`.
- **Assignment**: trailing `=` (with optional space before it) separately.
- **Test/keyword settings**: `[` and `]` separately from the name.
- **Options**: `name`, `=`, value (value again searched for variables).
- **Gherkin**: prefix `Given`/`When`/`Then`/`And`/`But` + space
  (case-insensitive) at the start of a `KEYWORD`, separately.
- **Escapes** in arguments: `\` + character (`\n`, `\t`, `\${`, `\\`, `\ `,
  `\xhh`, `\uhhhh`, `\Uhhhhhhhh`) separately.
- **Python expressions** (decision by the project owner): the content of
  `${{ … }}` and the conditions of `IF`, `ELSE IF`, inline `IF` and `WHILE`
  are highlighted with Pygments' `PythonLexer`. Decisions by the project
  owner:
  - Only these syntax places. No detection by keyword name (`Evaluate`,
    `Should Be True`, …), since libraries may define same-named keywords.
  - RF variables inside the expression (`${x}`, `@{x}`, `&{x}`, `%{x}`,
    `$x`) are replaced by Python identifiers of the same length before
    lexing; afterwards their spans are overlaid with RF variable tokens.
    Python context (e.g. `'${name}'` inside a string) stays intact. A
    placeholder that splits a Python token splits that token at the
    variable's boundaries.
  - `Error` tokens from `PythonLexer` become `String`; an expression never
    shows `Error`.

### Layer 4: mapping to Pygments token types

One table, `TOKEN_MAP`. Proposal (the builder may refine it; breaking with the
old lexer's style is allowed where it is better):

| Source | Pygments token type |
|---|---|
| `… HEADER` | `Generic.Heading` |
| `INVALID HEADER`, `ERROR` | `Error` |
| `TESTCASE NAME`, `KEYWORD NAME` | `Generic.Subheading` |
| setting names (file & `[…]`) | `Keyword.Namespace` |
| `[` `]` | `Punctuation` |
| `NAME` of Library/Resource/Variables, name after `AS` | `Name.Namespace` |
| `NAME` of Setup/Teardown/Template (keyword) | `Name.Function` |
| `KEYWORD` | `Name.Function` |
| Gherkin prefix | `Generic.Emph` |
| `FOR`, `IF`, `INLINE IF`, `ELSE IF`, `ELSE`, `TRY`, `EXCEPT`, `FINALLY`, `WHILE`, `GROUP`, `END`, `VAR`, `RETURN STATEMENT`, `BREAK`, `CONTINUE` | `Keyword` |
| `FOR SEPARATOR`, `AS` | `Keyword` (or `Operator.Word`) |
| `OPTION` name / `=` | `Name.Attribute` / `Operator` |
| `ARGUMENT` | `String` |
| documentation values | `String.Doc` |
| tag values | `Name.Tag` |
| escape | `String.Escape` |
| variables: `${` `}` `[` `]` | `Punctuation` |
| variable name / item | `Name.Variable` |
| built-in constants as whole variable: `${EMPTY}`/`@{EMPTY}`/`&{EMPTY}`, `${SPACE}`, `${TRUE}`, `${FALSE}`, `${NONE}`, `${null}` (case-insensitive), numbers `${1}`, `${-1.5}`, `${1e3}`, `${0x1F}`, `${0o17}`, `${0b101}` | `Name.Constant` (name); braces stay `Punctuation` |
| type hint `: int` | `Keyword.Type` |
| Python expressions | tokens from `PythonLexer` |
| assignment `=` | `Operator` |
| `COMMENT` | `Comment` |
| `CONFIG` | `Comment.Preproc` |
| `SEPARATOR` (whitespace), `EOL` | `Whitespace` |
| `SEPARATOR` (pipe) | `Punctuation` (pipe), `Whitespace` (surrounding space) |
| `CONTINUATION` | `Punctuation` |

Rules for `TOKEN_MAP`:

- Keys are the **values** of RF's `Token` constants (e.g. `"TEST TAGS"`,
  `"RETURN"`, `"AS"`), not their attribute names. Aliases such as
  `FORCE_TAGS`, `RETURN_SETTING`, `WITH_NAME` have no value of their own.
- Complete for all RF 7 types, including `GROUP`, `SUITE NAME`,
  `INVALID HEADER`, `FATAL INVALID HEADER`, `CONFIG`.
- **No silent fallback**: an unknown type is a programming error; a test checks
  that every constant in `robot.api.Token` has an entry (in production:
  neutral `Text`, never `Error`).
- Ideas taken from the mapping in `robotframework-debug`
  (`RobotDebug/lexer.py`): constant highlighting, grouping of control words.
  Gaps found there (missing `TEST TAGS`, `RETURN`, `GROUP` etc., which fall
  back to `Generic.Error`) are closed here.

### Lexer class

```python
class RobotFrameworkLexer(Lexer):
    name = 'RobotFramework'
    url = 'https://robotframework.org'
    aliases = ['robot', 'robotframework']
    filenames = ['*.robot', '*.resource']
    mimetypes = ['text/x-robotframework']
    version_added = '1.6'
```

Plus `analyse_text`: 0.9 if a line is a `*** Settings/Variables/Test
Cases/Tasks/Keywords/Comments ***` header (the header cell ends the line or
is followed by a separator; pipe format too), 0.3 for old style `*Name*`
headers, 0.9 for a `Language:` line plus any `*** Name ***` header, else 0.
Markdown bullets like `* Tasks for today` score 0.

**Reachability before the upstream PR** (decision by the project owner):
Pygments' `get_lexer_by_name` finds built-in lexers before plugins, so
`robotframework` always yields the old built-in lexer. The plugin therefore
gets the additional alias **`robot`**, which is free in Pygments. The README
documents usage with `pygmentize -l robot`, Sphinx (`.. code-block:: robot`)
and MkDocs/Markdown (` ```robot `). A test checks that
`get_lexer_by_name('robot')` returns the plugin. For the upstream PR only the
alias list changes (whether `robot` goes along is to be agreed with Pygments).

## Tests and quality assurance

- **Golden files** in Pygments format (`tests/examplefiles/robotframework/`),
  so they can be copied upstream 1:1. One example file covering all features
  above, one for the pipe-separated format, one snippet, one localized file.
- **Unit tests** (pytest) per layer: splitter, classifier, variables,
  Python expressions.
- **Differential test against the RF backend** (dev dependency
  `robotframework>=7`): for every file in a corpus (RF's `atest/testdata`,
  743 `.robot`/`.resource` files, plus our own examples) compare the native
  backend's output with `robot.api.get_tokens(data_only=False)` (type and
  value per cell). Deliberate differences (non-goals: validation, file type,
  translations) are kept as an explicit, small exception list. Files with a
  `Language:` line naming only built-in languages are compared like English
  ones; files in localized mode are only checked for round trip and absence
  of `Error`.
- **End-to-end comparison through the RF backend**: a test adapter feeds
  `robot.api.get_tokens(text, data_only=False)` into **the same** layer 3 and
  `TOKEN_MAP` as the native backend and compares the Pygments token streams.
  Because the table is shared, every difference points to a bug in layers 1/2.
  The adapter is also the prototype of the future “use RF if installed” path.
  For snippet mode the adapter wraps the text in a fake test (idea from
  `RobotDebug/lexer.py`: header + test name + indentation, offsets mapped back
  afterwards).
- **Robustness**: round trip + no exception for random text, binary garbage,
  deeply nested variables, very long lines (property/fuzz tests, e.g.
  `hypothesis` as dev dependency); plus Pygments' `test_random_input` logic.
- **Performance**: benchmark over the corpus, old vs. new; linear behaviour on
  growing input.

## Repo cleanup

- `pyproject.toml` instead of `setup.py`, Python ≥ 3.9, version 2.0.0.dev.
  Entry point `pygments.lexers: robotframework = robotframeworklexer:RobotFrameworkLexer`
  stays.
- Replace old tests and test data; replace `example.robot` with the new
  feature example.
- Keep `generate.py` (modernized) as demo / HTML preview.
- Release tooling (`tasks.py`, rellu, `requirements-build.txt`): builder
  decides whether to modernize or drop it; release notes under `docs/` stay.
- GitHub Actions CI: tests on all supported Python versions (3.9–3.14) and
  against current Pygments.
- Update README (supported RF versions, pipe format, alias `robot`,
  relationship to Pygments).
- License header: new code without the Nokia header; repo license stays
  Apache-2.0. The Foundation can contribute it under BSD-2 in the upstream
  PR, including code adapted from RF.

## Decisions from review (by Claude, correctable)

- Reference is RF 7.x (locally 7.5.2.dev1). Where RF 6 and 7 lex differently,
  RF 7 wins.
- RF's `atest/testdata` is not in the pip package: CI clones RF at a fixed tag
  for the differential test; locally `../robotframework` can be used.
- “At least as fast” means: compared with this repo's 1.1 lexer, measured over
  the corpus.

## Left to the builder

- Internal data structures and split into functions/classes.
- Exact Pygments token type where the table says “or”, or where viewing with
  common styles shows a better choice.
- Whether escapes are refined in all cells or only in argument cells.
- Fuzz tool and benchmark form.
