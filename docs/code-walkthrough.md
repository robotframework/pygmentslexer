# Code walkthrough

A function by function tour of the lexer, in the order the functions are
called. Functions are in `robotframeworklexer/robotframework.py` unless a file
is named; search for their names, which do not drift as line numbers do.

The lexer works in three stages: the **splitter** cuts the text into cells,
the **classifier** gives each cell the RF token type Robot Framework would give
it, and the **renderer** turns the cells into Pygments tokens. The plugin can
replace the first two stages with Robot Framework's own lexer; the renderer is
the same for both.

Part 1 covers the splitter, part 2 the classifier, part 3 the renderer and
part 4 the plugin with its RF backend.

## Call tree

```
Pygments: Lexer.get_tokens(text)                  ← prepares the text
└─ RobotFrameworkLexer.get_tokens_unprocessed
   ├─ _statements                                 ← the plugin overrides it (part 4)
   │  ├─ _split_statements                        ← part 1: splitter
   │  │  ├─ _split_line
   │  │  │  └─ _split_pipe_line
   │  │  ├─ _handle_comments_and_continuation
   │  │  ├─ _remove_trailing_empty
   │  │  ├─ _remove_leading_empty
   │  │  └─ _ensure_data_after_continuation
   │  ├─ _Classifier.__init__                     ← part 2: classifier
   │  │  └─ _language_names → _bdd_prefix_pattern
   │  └─ _Classifier.classify
   │     ├─ _classify_bodies (a snippet)  or
   │     ├─ _classify_preamble → _language_code, _language_names
   │     └─ _classify_sections
   │        ├─ _classify_header
   │        ├─ _classify_setting → _lex_name_and_arguments, …
   │        ├─ _lex_variable → _lex_options
   │        ├─ _classify_unknown_section (permissive mode) → _lex_variable, _classify_body
   │        └─ _classify_bodies → _classify_body
   │           ├─ _classify_body_statement (recursive for inline IFs)
   │           │  ├─ _classify_setting
   │           │  ├─ _starts_inline_if → _is_assign → _find_variable
   │           │  ├─ _classify_inline_if → _split_inline_if
   │           │  └─ _classify_control → _lex_for_header, _lex_except_header,
   │           │                         _lex_var, _lex_options
   │           ├─ _template_set
   │           └─ _classify_call → _is_assign
   └─ _render                                     ← part 3: renderer
      ├─ _render_gap → _tokens
      └─ _render_statement
         ├─ _render_expression → _render_expression_at_zero
         │                       → _expression_variables, _lex_python, _render_value
         ├─ _render_argument_spec
         ├─ _render_value → _render_at_zero → _render_parts
         │                  → _find_variable, _render_variable → _render_base
         └─ _tokens
```

## Part 1: entry point and splitter

The examples in this part use this text:

```
T⏎
    Log    a    # c⏎
⏎
    ...    b⏎
# alone⏎
| K | x |  |⏎
```

### `Lexer.get_tokens` (Pygments)

Pygments does not pass the text to our code unchanged. Its base class first
turns `\r\n` and `\r` into `\n`, removes a BOM and, with the default option
`ensurenl`, appends a `\n` if the text does not end with one. Only then does it
call `get_tokens_unprocessed`. One exception: of bytes it decodes by guessing
the encoding, the default, Pygments keeps the BOM; `_split_statements` skips
it.

That is why the round trip tests compare with `ensure_nl(text)`: the lexer
returns exactly the text it is given, but Pygments may have changed that text
slightly before.

### `get_tokens_unprocessed`

Two lines: get the statements, render them. It returns a generator of
`(offset, token type, text)`, as Pygments requires of this method.

### `_statements`

Calls `_split_statements`, `_Classifier()` and `classifier.classify(statements)`
and returns the now typed statements and `classifier.bdd_prefix`, the pattern
of `Given`, `When` and so on. That is all the renderer needs.

It is a method of its own so that a subclass can type the pieces another way
and keep the renderer. The plugin overrides it (`__init__.py`) to use Robot
Framework's lexer.

### `analyse_text`

Guesses from the section headers whether a text is Robot Framework data:
`*** Name ***` gives 0.9, as does a `Language:` line with any `*** … ***`
header; old style `*Name*` gives 0.3. A lone `* Name` line is more likely a
Markdown bullet.

It has no `self` and no `@staticmethod`. Pygments' metaclass `LexerMeta`
replaces `analyse_text` with a wrapper from `make_analysator`, which calls the
function as `f(text)`, clamps the result to 0.0 to 1.0, turns any exception into
0.0 and returns the wrapper as a `staticmethod`. With `@staticmethod` the
wrapper would get a `staticmethod` object, which is callable only from Python
3.10 on: on 3.9 the call raises `TypeError`, the wrapper swallows it, and the
lexer would silently always score 0.0. `noqa: N805` silences ruff's rule that a
method's first parameter is `self`, and `type: ignore[misc, override]` the same
complaint from mypy.

### `_Piece`

The only data structure up to the renderer:

| Slot | Meaning |
|---|---|
| `type` | The RF token type as a string; `""` while the cell is not classified. |
| `value` | The text of the cell. |
| `offset` | Its position in the whole text. |

There is one per cell, so many of them: `__slots__` saves memory and makes
attribute access faster. The type alias `_Statement` is `list[_Piece]`: the
pieces of a statement, or only its data cells.

### `_split_statements`

The splitter's main loop, mirroring Robot Framework's `Tokenizer.tokenize`. A
BOM at the start is no data, like in Robot Framework: the lines start after
it, and the renderer gives it as whitespace. The loop iterates over
`text.splitlines(True)`; the `True` keeps the line end in `line`,
so `offset += len(line)` stays right. Like in Robot Framework, `\r`, `\f`,
`\x85` and ` ` also end a line. Three variables hold its state:

| Variable | Meaning |
|---|---|
| `statements` | Finished statements. |
| `current` | The statement being built. |
| `pending` | Lines without data (empty or only a comment) after `current`. Whether a following `...` pulls them into `current` is still open. |

For each line:

1. `_split_line` returns the cells of the line as pieces.
2. **Fast path:** a line without `#` and `...` that does not start
   with `|` can have no comment, no continuation and no empty cell but the
   indentation. It has data exactly if it has cells. Other lines go through
   `_handle_comments_and_continuation` and `_remove_trailing_empty`.
3. One of three cases:
   - **Continuation:** `_remove_leading_empty` removes the indentation before
     `...`; without data after it, `_ensure_data_after_continuation` adds an
     empty cell. Then the `pending` lines and this line are appended to
     `current`.
   - **Data:** `current` is finished and goes to `statements`, the `pending`
     lines after it as statements of their own; this line becomes `current`.
   - **No data:** the line goes to `pending`.
4. At the end, `current` and the remaining `pending` lines are added and
   empty statements dropped.

The example gives:

```
[('', 'T', 0)]
[('', '', 2), ('', 'Log', 6), ('', 'a', 13), ('COMMENT', '# c', 18), ('CONTINUATION', '...', 27), ('', 'b', 34)]
[('COMMENT', '# alone', 36)]
[('', 'K', 46), ('', 'x', 50), ('SEPARATOR', '', 55)]
```

- The empty line at offset 22 has no cells. It waits in `pending`, and the
  `...` line pulls it into the `Log` statement, where it adds nothing.
- `# alone` has no data and waits in `pending`. The pipe line after it has
  data, so `# alone` becomes a statement of its own. Robot Framework would add
  it to the statement before; this is the deliberate difference the docstring
  mentions. It changes nothing in the highlighting.
- `('', '', 2)` is the indentation before `Log` as an empty cell. The classifier
  makes it a `SEPARATOR`.

### `_split_line`

The cells of a line:

1. `data = line.rstrip()` removes the line end and trailing whitespace, so no
   cell contains them.
2. A line starting with `|` followed by whitespace or the line end is in the
   pipe separated format: `_split_pipe_line` takes over.
3. Otherwise `_SPACE_SPLITTER.split(data)` splits at two or more whitespace
   characters or a tab. That gives the texts of the cells, not their positions.
4. `data.find(cell, end)` finds each cell's position, starting at the end of the
   previous cell. That is safe: a cell after a separator never starts with
   whitespace, so the first match is the right one.

The first cell of an indented line is `''`, because `split` returns an empty
string before the first separator; its offset is the start of the line.
`    Log    a  ⏎` at offset 100 gives `[('', 100), ('Log', 104), ('a', 111)]`.

**Separators and line ends are not stored.** The text between `Log` (ending at
107) and `a` (starting at 111) is in no piece. The renderer takes it from the
text, as `text[107:111]`. Not creating an object per separator was one of the
larger gains on the way to being twice as fast as Robot Framework's parser.

#### Why `line[:1] == "|"` and not `line[0] == "|"`

A slice never raises: `""[:1]` is `""`, `""[0]` raises `IndexError`. Lines from
`splitlines` are never empty, but `_split_line` does not have to rely on that,
and a lexer must not fail on any input.

The condition is also a copy of Robot Framework's own
(`robot/parsing/lexer/tokenizer.py`):

```python
if line[:1] == "|" and line[:2].strip() == "|":
```

so a change in Robot Framework is easy to find here; `_is_pipe_line` in
`_rf_backend.py` uses the same rule. Each half excludes a different case:

| Line | `line[:1]` | `line[:2].strip()` | Pipe format? |
|---|---|---|---|
| `'\| a'` | `'\|'` | `'\|'` | yes |
| `'\|'` or `'\|\n'` | `'\|'` | `'\|'` | yes |
| `'\|a'` | `'\|'` | `'\|a'` | no: the pipe must be followed by whitespace or the line end |
| `' \| a'` | `' '` | `'\|'` | no: the pipe must be the first character |

The first half is also a cheap shortcut: it is false for almost every line, and
the second half is then not evaluated.

### `_split_pipe_line`

`_PIPE_SPLITTER` has a capturing group, so `split` returns cell, separator,
cell, … starting and ending with a cell. The loop makes pieces of the even
indexes (the cells) and counts `offset` over all parts, separators included.
The cell before the first pipe, always empty, is dropped, and so is the cell
after the last pipe if it is empty. The lookbehind `(?<=\s)` splits
`| a | b |` correctly in one pass, where Robot Framework splits the rest of the
line again after each pipe. `(?<!\s)` lets a whitespace run be tried only from
its start; otherwise a long run inside a cell would take quadratic time.

### `_handle_comments_and_continuation`

Runs only for lines outside the fast path, mirroring the method of the same name
in Robot Framework's tokenizer. From the first cell starting with `#` on,
everything is `COMMENT`, also later cells without `#`. The first data cell `...`
becomes `CONTINUATION`, but only while no data came before it. The first cell is
checked after `lstrip`, because it may start with a space of indentation.
Returns `(has_data, continues)`.

### `_remove_trailing_empty`

From the end backwards, types empty cells as `SEPARATOR` up to the first
non-empty data cell. That is mostly the empty cell between the last two pipes
of `| K | x |  |`. Robot Framework deletes such cells; here they stay pieces, so
that the classifier does not read them as data. They have no text for the
renderer.

### `_remove_leading_empty`

Only for continuation lines: removes the empty cells before `...`, which are the
indentation, from the list, in one pass, as removing them one by one takes
quadratic time on a line with many of them; left in, they would be empty data cells in the
middle of a statement. Their text is not lost: it is now in the gap before
`...`, which the renderer outputs as whitespace.

### `_ensure_data_after_continuation`

For `...` without data after it, inserts an empty cell right after the `...`,
like Robot Framework: `...` alone continues the statement with an empty value,
which gives `[Documentation]` an empty line, for example.

### `_set_types`

Gives a sequence of cells one type. Part of the classifier, which uses it all
the time.

**Result of part 1:** a list of statements, each a list of pieces. Data cells
have the type `""`; comments, continuations and empty cells at the end of pipe
lines are typed already.

## Part 2: classifier

The classifier sets `piece.type` of every data cell, the pieces with
`type == ""`, in place and returns nothing.

### The tables before it

The rules are data; the functions only look them up.

| Table | Content | Used by |
|---|---|---|
| `_FILE_SETTINGS`, `_TEST_SETTINGS`, `_KEYWORD_SETTINGS` | Which settings are allowed where, as RF token types | `_SETTINGS_ALLOWED` |
| `_SETTINGS_ALLOWED` | Context (`"file"`, `"test"`, `"keyword"`) → allowed settings. A snippet is a keyword body. | `_classify_setting` |
| `_MULTI_USE`, `_SINGLE_VALUE`, `_NAME_AND_ARGUMENTS` | May be used more than once / takes one value at most / first value is a name. Like Robot Framework's `Settings`. | `_classify_setting` |
| `_OPENS_BLOCK`, `_IN_KEYWORD`, `_IN_BLOCK` | Building blocks of `_ALLOWED` | |
| `_ALLOWED` | Context or innermost block → allowed control words. `RETURN` not directly in a test, `BREAK` only in blocks, `ELSE` only in `IF` and `TRY`. | `_classify_body_statement` |
| `_MISPLACED` | Control words that are an `ERROR` where they are not allowed, instead of a keyword call | `_classify_body_statement` |
| `_INLINE_IF_LENGTH` | 3: an inline IF has at least `IF  condition  branch` | `_classify_body_statement` |
| `_FOR_OPTIONS` | FOR separators and their options, such as `IN ENUMERATE` → `start` | `_lex_for_header` |
| `_WHITESPACE` | Like in Robot Framework, control words and setting names match with any whitespace character, a non-breaking space for example | everywhere |
| `_Context`, `_SettingContext` | `Literal` types of the contexts | signatures |

#### Why the contexts are strings and not an enum

`_classify_body_statement` looks up the allowed words with

```python
block = self.blocks[-1] if self.blocks else self.context
...
elif word in _ALLOWED[block]:
```

so `block` is either a context (`"test"`, `"keyword"`) or a block
word from `self.blocks` (`"FOR"`, `"IF"`, `"inline IF"`, …), and both are keys of
the same dict. The block words are the RF token types that `_classify_control`
also sets as `cell.type`. An enum would need all of these strings to become enum
members, or one dict with two kinds of keys. String literals are also interned
and cache their hash, while an enum member computes its hash in Python, once
per statement here.

`Literal` types cost nothing at run time (`from __future__ import annotations`
keeps annotations unevaluated) and let mypy catch typos, so `self.context` and
the `context` parameters use them. `_SettingContext` also has `"file"`, the
Settings section, which is never a body's context.

### `_Classifier.__init__`

Sets up the state.

**For the whole file:**

| Attribute | Meaning |
|---|---|
| `snippet` | The text has no section header. |
| `languages` | Additional built-in languages. |
| `permissive` | A language that is not built in was named. |
| `header_types`, `setting_types`, `bdd_prefix` | English only at first, from `_language_names(())`, which is cached. |
| `test_template` | The keyword of `Test Template`. |
| `file_settings` | Settings already used in the Settings section. |

**Per body:** `context`, `blocks` (the stack of open blocks), `body_settings`,
`template` (the values of `[Template]`) and `calls` (deferred keyword calls).

### `classify`

The entry point.

1. **Data cells only:** `data` has per statement only the untyped pieces.
   Comments, `...` and separators from part 1 are gone; no code after this has
   to skip them.
2. **Sections:** `filter(None, data)` drops statements without data,
   such as comment lines. A statement whose first cell starts with `*` opens a
   section; `sections[0]` collects everything before the first header.
3. **Snippet or file:** with `sections[0]` only, the text has no
   header: a snippet, classified as one keyword body with
   `_classify_bodies(…, "keyword")`. Snippets usually show keyword calls and
   control structures; a whole test or keyword has its header and name.
   Otherwise the preamble, then the sections.
4. **Empty cells become `SEPARATOR`**, also where a function typed an
   empty cell as `ARGUMENT`. No function has to care about empty cells.

### `_classify_preamble`

The lines before the first header. A line is read as `"Language: German"`: its
cells are joined with spaces and split at the first `:`.

- If the key is not `language`, the line is a `COMMENT`; Robot Framework ignores
  text before the first header.
- Otherwise it is `CONFIG`, and `_language_code` looks up the language. Unknown
  sets `self.permissive`; built in and not English adds the code to
  `self.languages`.

Then `_language_names(tuple(self.languages))` rebuilds the lookup tables with
the file's languages:

```
[('CONFIG', 'Language: German')]
[('TESTCASE HEADER', '*** Testfälle ***')]
[('TESTCASE NAME', 'T')]
[('KEYWORD', 'Angenommen Log'), ('ARGUMENT', 'x')]
```

That `Angenommen` is a BDD prefix is decided only by the renderer, with
`bdd_prefix`; to the classifier the whole cell is a `KEYWORD`.

### `_classify_sections`

Three passes:

1. Classify all headers with `_classify_header`.
2. **All Settings sections first**, as Robot Framework's `FileLexer.lex` does.
   Only then is `Test Template` known while the tests are classified, also when
   the Settings section is at the end of the file.
3. The rest: test cases and tasks →
   `_classify_bodies(…, "test", "TESTCASE NAME")`, keywords →
   `_classify_bodies(…, "keyword", "KEYWORD NAME")` (both from the table
   `_BODY_SECTIONS`), variables → `_lex_variable` per line, unknown headers
   in permissive mode → `_classify_unknown_section`, comments and invalid
   headers → all `COMMENT`.

### `_classify_header`

Normalizes the header text (whitespace to spaces, `strip("* ")`, `title()`) and
looks it up in `header_types`. Unknown normally means `INVALID HEADER`, with the
other cells `COMMENT`. In permissive mode an unknown header may be a translated
one: it is shown as a header, and `_classify_header` returns `""`, so that
`_classify_sections` guesses its section.

### `_classify_unknown_section`

An unknown section in permissive mode, guessed line by line:

| Line | Becomes |
|---|---|
| unindented, starting with `${`, `@{` or `&{` | a line of a Variables section, via `_lex_variable` |
| unindented, otherwise | `KEYWORD NAME` and `ARGUMENT`s, which also suits a translated setting |
| indented | the body of a keyword, classified like any body |

Control words are English in every language, so control structures are
recognized as usual. What this guesses wrong, on purpose: translated settings
look like names with arguments, a template test shows keyword calls, and a
translated Comments section is highlighted as names and calls.

### `_classify_setting`

For the Settings section (`context="file"`) and for `[Settings]` in bodies.

1. Normalize the name and look it up in `setting_types`: `"Suite Setup"` →
   `"SUITE SETUP"`, unknown → `""`.
2. `used` is `file_settings` or `body_settings`, depending on the context.
3. **Validate,** like Robot Framework's `Settings._validate`. It is an
   error if the setting is not allowed in the context (which also catches
   unknown names), was used before and is not in `_MULTI_USE`, or is in
   `_SINGLE_VALUE` and has more than one value. Then the name becomes `ERROR`
   and the values `COMMENT`; in permissive mode `SETTING` and `ARGUMENT`, because
   it may be a translated setting.
4. **Otherwise** set the type, remember the setting as used and type
   the values with the helpers below. `Test Template` remembers its keyword in
   `self.test_template`.

Returns the type or `""`; `_classify_body_statement` needs it to recognize
`[Template]`.

```
Suite Setup     A          → SUITE SETUP, NAME
Suite Setup     B          → ERROR, COMMENT           (used twice)
Test Timeout    1    2     → ERROR, COMMENT, COMMENT  (one value only)
Library    X    AS    Y    → LIBRARY, NAME, AS, NAME
```

### `_classify_bodies`

Splits the statements of a section into bodies, the single tests or keywords.

- A non-empty first cell (text in column 1) is a name: it gets `name_type` and a
  new body starts. The rest of its line, `cells[1:]`, is the body's first
  statement, as in `T    Log    x`.
- Otherwise the leading empty cells, the indentation, are cut off and the
  statement is added to the current body.

`bodies[0]` collects the indented lines before the first name. In a snippet
`name_type` is empty: there are no names, everything is one body. Each body goes
to `_classify_body`.

### `_classify_body`

1. Reset the per body state.
2. Pass every non-empty statement to `_classify_body_statement`.
3. **Only then the keyword calls**, which `_classify_body_statement` collected in
   `self.calls`. A `[Template]` applies to the whole test, also to lines before
   it and inside blocks, so whether a template applies is known only at the end
   of the body. In a templated test (`_template_set()`) all cells are
   `ARGUMENT`; otherwise `_classify_call(cells, "KEYWORD")` types them.

```
*** Test Cases ***
T
    Log    a              → ARGUMENT, ARGUMENT  (although [Template] comes later)
    [Template]    Check   → TEMPLATE, NAME
    1    2                → ARGUMENT, ARGUMENT
```

### `_template_set`

Mirrors Robot Framework's `TestCaseSettings.template_set`:

| `[Template]` in the test | Result |
|---|---|
| none | `Test Template` decides |
| without a value, or `NONE` | no template, even with `Test Template` |
| an empty value (`\| [Template] \| \|`) | `Test Template` decides |
| a keyword | template |

### `_classify_body_statement`

The core of the classifier. First:

- `first` is the first cell.
- `word` is that cell with normalized whitespace, but only if it is upper case:
  control words always are, so most cells skip the regex.
- `block` is the innermost open block, or the context.

Then the first matching case wins:

1. **`[Name]` with no open block:** a body setting, via
   `_classify_setting`. For `[Template]` in a test its values are remembered.
   Inside a block, `[Tags]` is a keyword call, like in Robot Framework.
2. **Inside an inline IF and starting with `[assign]  IF`:** the header of
   the inline IF being split, typed with `_classify_call(cells, "INLINE IF")`.
   This case must come before case 3: the header `${a} =  IF  $x` has three
   cells itself and would otherwise be split as a new inline IF, endlessly.
3. **At least three cells starting with `[assign]  IF`:** an inline IF,
   handled by `_classify_inline_if`. `IF  condition` alone, two cells, falls
   through and opens an IF block in case 4.
4. **`word` is allowed in the block:** a control word, handled by
   `_classify_control`.
5. **A misplaced control word:** `ERROR`, the rest `ARGUMENT`. This
   checks `first`, not `word`: like in Robot Framework only the exact spelling
   is an error. Never inside an inline IF, where `END` in a branch is a keyword
   name, and never in permissive mode, where it is a keyword call.
6. **Anything else:** a keyword call, deferred to `self.calls`.

```
*** Keywords ***
K
    ${a}    ${b} =    IF    $x    Get    ELSE IF    $y    Other    1    ELSE    Third
    END       → ERROR  (no open block)
    ELSE      → ERROR
```

### `_classify_inline_if`

1. Remember the stack depth and push `"inline IF"`. From now on
   `_ALLOWED["inline IF"]` and case 2 apply.
2. `_split_inline_if` splits the cells into parts; each non-empty part goes
   through `_classify_body_statement` again.
3. `del self.blocks[depth:]` removes everything the inline IF pushed. That can be
   more than `"inline IF"`: a `GROUP` in a branch opens a block that, like in
   Robot Framework, takes the following parts and closes with the inline IF.

For the line above, `_split_inline_if` gives:

```
['${a}', '${b} =', 'IF', '$x']  → case 2: ASSIGN, ASSIGN, INLINE IF, ARGUMENT
['Get']                         → case 6: deferred, later KEYWORD
['ELSE IF', '$y']               → case 4: ELSE IF, ARGUMENT
['Other', '1']                  → case 6: later KEYWORD, ARGUMENT
['ELSE']                        → case 4: ELSE
['Third']                       → case 6: later KEYWORD
```

As the branches go to `self.calls`, a template applies to them too.

### `_classify_control`

1. The first cell's type is `word`. The RF token types are named like the words,
   except `RETURN`, whose type is `RETURN STATEMENT`.
2. All other cells are `ARGUMENT` at first.
3. Four words need more: `FOR` → `_lex_for_header`; `WHILE` → the options
   `limit`, `on_limit` and `on_limit_message`; `EXCEPT` → `_lex_except_header`;
   `VAR` → `_lex_var`.
4. **The stack:** `FOR`, `WHILE`, `GROUP`, `IF` and `TRY` push, `END` pops. `pop`
   never runs on an empty stack: `END` is allowed only in blocks (`_IN_BLOCK`),
   elsewhere case 5 made it an `ERROR`, or in permissive mode case 6 a keyword
   call.

### Helper lexers

Each mirrors a Robot Framework function, named in its docstring.

- **`_unindented`:** the cells after the indentation, the leading empty
  cells; for `_classify_bodies` and `_classify_unknown_section`.
- **`_lex_variable`:** a line of the Variables section. The first cell is
  `VARIABLE`, the others `ARGUMENT`; a scalar (`$`) allows the option
  `separator=` at the end.
- **`_lex_for_header`:** `VARIABLE` up to the separator (`IN`,
  `IN RANGE`, …), which becomes `FOR SEPARATOR`; `ARGUMENT` after it. The
  separator decides which options are allowed.
  ```
  FOR    ${i}    IN ENUMERATE    @{x}    start=1
  → FOR, VARIABLE, FOR SEPARATOR, ARGUMENT, OPTION
  ```
- **`_lex_except_header`:** patterns are `ARGUMENT`, `AS` is `AS`, then
  `VARIABLE`. The option `type=` counts only before `AS`, hence `end_index`.
- **`_lex_var`:** the name is `VARIABLE`; options are `scope` and, for
  scalars, `separator`.
- **`_lex_name_and_arguments`:** `NAME`, then `ARGUMENT`s. For setups,
  teardowns, templates, resources and metadata.
- **`_lex_name_arguments_and_with_name`:** for `Library`. If the second to
  last cell is `AS` or `WITH NAME`, it becomes `AS` and the last cell `NAME`.
- **`_lex_options`:** goes through the cells **from the end**. While a cell
  is `name=value` with an allowed name not seen before, it becomes `OPTION`; the
  loop stops at the first other cell. Options must therefore come last: a
  `start=1` among the values stays an `ARGUMENT`.

### Keyword calls and inline IFs

- **`_is_assign`:** whether a cell assigns, like `${x}`, `${x} =` or
  `@{x}[0] =`. Cells not starting with `${`, `@{` or `&{` return at once, which
  is almost every cell. Otherwise a trailing `=` is cut off, and
  `_find_variable` must find a variable spanning all the rest, items included,
  with a non-empty name. `%{…}`, an environment variable, cannot be assigned.
- **`_starts_inline_if`:** skips leading assignments; the first other cell
  must be exactly `IF`.
- **`_classify_call`:** `ASSIGN` up to the first cell that is no
  assignment, which gets `keyword_type` (`KEYWORD` or `INLINE IF`); after it
  only `ARGUMENT`s. An assignment after the keyword is an ordinary argument.
- **`_split_inline_if`:** a generator splitting the cells into headers and
  branches. The cell after `IF` and `ELSE IF` is always the condition, whatever
  it is, and is yielded with its header. `ELSE` is a part of its own; all other
  cells collect into branches. It may yield empty parts, which
  `_classify_inline_if` skips.

### Languages

- **`_language_key`:** like in Robot Framework, case, whitespace and
  hyphens do not count: `"pt-BR"`, `"PT BR"` and `"ptbr"` are the same.
- **`_LANGUAGE_CODES`:** built once on import; key → code for codes and
  names, so `"de"` and `"german"` both give `"de"`.
- **`_language_code`:** a lookup in that dict.
- **`_language_names`, cached for 32 combinations of languages:** for
  English and the given codes, two dicts (title cased header and setting names
  → RF token types) and the BDD prefix pattern. The English singular headers (`"Setting"`, `"Test Case"`, …)
  come first; Robot Framework has them only in English. Then the languages in
  order, a later one replacing the same name of an earlier one, like in Robot
  Framework.
- **`_bdd_prefix_pattern`:** the prefixes lower cased and sorted longest
  first, so that a longer prefix wins over a shorter one it starts with. A space
  in a prefix matches any whitespace character, and whitespace must follow. For
  German:
  ```
  (?:angenommen|given|aber|dann|then|wenn|when|and|but|und)\s
  ```

**Result of part 2:** every piece with text has an RF token type, and
`classifier.bdd_prefix` is ready. Both go to `_render`.

## Part 3: renderer

The renderer turns the typed statements, and the text between them, into
Pygments tokens. It needs only the RF token types, the text and the BDD prefix
pattern, so it renders the statements of both backends.

### `_render`

A generator: for each statement first the gap before it (`_render_gap`), then
the statement (`_render_statement`); at the end the gap after the last one. A
gap holds separators, line ends and lines without pieces. As each gap reaches
exactly from the end of one piece to the start of the next, every character of
the text is in exactly one token: the tokens joined give the text again.

### `_render_gap`

The separators and line ends in `text[start:end]`, rendered as Robot
Framework's `SEPARATOR` and `EOL` tokens would be: each line end is a
`Whitespace` token of its own, and in the pipe separated format each pipe is
`Punctuation`. A single `\n`, the most common gap, returns at once.

### `_render_statement`

The loop over every cell, the hottest code of the lexer. It is one function
with a branch per RF token type, because a helper function per type would cost
a call per cell (hence the `noqa` for its complexity).

Before each piece, the gap since the previous one is rendered: plain spaces and
tabs as one `Whitespace` token, anything else through `_render_gap`. Empty
pieces render nothing.

The context of a cell is the most recent **head**, the last type that is not
in `_NON_HEADS` (`ARGUMENT`, `NAME`, `OPTION`, …), and the number of arguments
since it. It cannot be the first cell, because Robot Framework's lexer groups
statements differently, for example an inline IF as one statement with several
heads.

| Cell | Condition | Becomes |
|---|---|---|
| `ARGUMENT` | first after `IF`, `ELSE IF`, `INLINE IF`, `WHILE` (`_CONDITIONS`) | a Python expression, `_render_expression` |
| `ARGUMENT` | after `[Arguments]` | `_render_argument_spec` |
| `ARGUMENT` | after `DOCUMENTATION` / `…TAGS` | `String.Doc` / `Name.Tag` |
| `ARGUMENT` | without `{` and `\` | one `String` token at once, the most common cell |
| `KEYWORD` | starts with a BDD prefix followed by a name | `Generic.Emph`, then `Name.Function` |
| `NAME` | after Metadata / a setup, teardown or template / else | `Name.Attribute` / `Name.Function` / `Name.Namespace` |
| `ASSIGN`, `VARIABLE` | maybe with a trailing `=` | the variable with type hints, `=` as `Operator` |
| `OPTION` | `name=value` | `Name.Attribute`, `Operator`, the value with escapes |
| `SEPARATOR` | only from Robot Framework's lexer | `Whitespace` and the pipe as `Punctuation` |
| `TESTCASE NAME`, `KEYWORD NAME` | | `Generic.Subheading`; a keyword name with embedded arguments |
| a setting in brackets | `[Tags]` and the like | brackets `Punctuation`, the name `Keyword.Namespace` |
| anything else | | one token by `_TOKEN_MAP` |

`_TOKEN_MAP` maps every RF token type of Robot Framework's lexer except `EOS`,
which has no text, plus `SETTING`, the native type of a setting that may be a
translated one in permissive mode.

### `_render_argument_spec` and `_tokens`

`_render_argument_spec` renders an `[Arguments]` cell: the variable with its
type hint (`${count: int}`), then `=` as `Operator` and the default value.
`_tokens` turns consecutive `(text, token type)` parts into tokens at the right
offsets and leaves out empty parts; most renderers build their result with it.

### Variables: `_find_variable`, `_find_closing`, `_partition`

`_find_variable(value, start)` finds the first variable in `value[start:]` as
`_Variable(start, end, spans)`; `spans` are the contents of its braces and of
the brackets of its items (`${x}[0][key]`). It mirrors `robot.variables.search`:

- `_VARIABLE_START` finds `${`, `@{`, `&{` and `%{` and skips escapes like
  `\${`.
- The most common variable, `${name}` without nesting, escapes or items, is one
  match of `_SIMPLE_VARIABLE`.
- Otherwise `_find_closing` counts brackets. Only `$`, `@` and `&` variables
  have items, `%` (environment) variables do not.
- If the first candidate is not closed, there is no variable, like in Robot
  Framework. That also keeps the search linear.

`_partition(value, char)` is `str.partition` that skips `char` inside
variables, for `%{NAME=default}` and embedded arguments.

### `_render_value`

Renders a cell value: text outside variables gets the base type, its escapes
(`\n`, `\x41`, …) `String.Escape` if `escapes` is set, and variables their own
tokens.

- A value without `{`, and without escapes to render, is one token at once.
- A value with variables costs the most and repeats often: `_render_at_zero`
  renders it once at offset 0 into an LRU cache, and `_render_value` only moves
  the cached tokens to the offset. Nested values and values over
  `_MAX_CACHED_LENGTH` (500) characters are not cached, which keeps the caches
  small.
- `_render_parts` does the work: the text between variables, then
  `_render_variable` for each variable. Variables nest at most `_MAX_DEPTH`
  (32) levels.

The value renderers call each other for every variable, so their flags are
arguments rather than an options object, whose attribute lookups would cost
time on every call (hence the `noqa` for their argument counts).

### `_render_variable` and `_render_base`

`_render_variable` renders `${`, the base and `}` as `Punctuation`, then the
brackets of the items with their contents. `${{ expression }}` is inline
Python: its content goes to `_render_expression`.

`_render_base` renders the name between the braces:

| Base | Becomes |
|---|---|
| `%{NAME=default}` | the name, `=` as `Operator`, the default as `String` |
| `${name:pattern}` in a keyword name | the name, `:` as `Punctuation`, the pattern as `String.Regex` |
| `${name: int}` where type hints are allowed | the name, the type hint as `Keyword.Type` |
| `${True}`, `${42}`, `${0x1F}`, `${None}`, `${EMPTY}` | `Name.Constant` |
| anything else | the name as `Name.Variable`, with nested variables |

### Expressions: `_render_expression`, `_render_expression_at_zero`, `_lex_python`

Conditions and inline Python are highlighted with Pygments' `PythonLexer`:

1. `_expression_variables` finds the Robot Framework variables in the
   expression: `${name}` and the like, and `$name` outside them (`_DOLLAR_NAME`,
   which follows Python identifiers).
2. They are masked with underscores of the same length, so that the text stays
   valid Python and the offsets stay right.
3. `_lex_python` lexes the masked text, with its own cache.
4. The variables are rendered over the Python tokens. `Error` tokens become
   `String`: Robot Framework evaluates a condition only when it runs it, so
   Python that does not lex is no error in the data. Like in Robot Framework, a
   `$name` inside a Python string or comment stays part of it.

Expressions over `_MAX_EXPRESSION_LENGTH` (500) characters are rendered as
values instead, because `PythonLexer` takes quadratic time on some long inputs;
nesting is limited to `_MAX_EXPRESSION_DEPTH` (8).

**Result of part 3:** the token stream Pygments gets from
`get_tokens_unprocessed`.

## Part 4: the plugin and its RF backend

```
robotframeworklexer.RobotFrameworkLexer._statements     (__init__.py)
├─ _split_statements, _Classifier.classify              ← always: modes, languages, fallback
└─ _rf_backend.rf_statements
   └─ statements_with_errors
      ├─ _robot_lexer → BuiltInLanguages                 ← imports Robot Framework once
      ├─ _snippet_statements (a snippet) → _statements
      └─ _statements → _value_in_text, _without_indent
```

### The plugin's `RobotFrameworkLexer` (`__init__.py`)

A subclass of the standalone lexer that adds the alias `robot`, a slightly
higher `priority` (so that `guess_lexer_for_filename` picks it over Pygments'
built-in lexer when `analyse_text` cannot decide), and the option `backend`:
`auto` (default), `robot` or `native`.

It overrides only `_statements`. With `native` it is the standalone one.
Otherwise the native splitter and classifier still run first: they decide
snippet and permissive mode, give the BDD prefix pattern and are the fallback.
Then `rf_statements` tries Robot Framework's lexer; if it returns statements,
they replace the native ones. The renderer is the same either way.

### `rf_statements` (`_rf_backend.py`)

Returns Robot Framework's statements for the text, or `None` so that the native
ones are used. A lexer must not fail or hang, and highlighting must never run
code from the text, so it returns `None` when:

- the text is in permissive mode: Robot Framework would import the named
  language module;
- the text starts with a BOM, which Robot Framework drops;
- a statement has more than `_MAX_CELLS` (1000) cells: Robot Framework's
  tokenizer takes quadratic time in the empty cells of a line;
- Robot Framework is missing or older than 7.2, raises, or its tokens do not
  cover the text exactly, which is checked once more at the end.

### `_robot_lexer`

Imports Robot Framework when it is first used, never when the plugin is
imported, and caches the result. It returns `None` if Robot Framework is
missing or too old. Two guards:

- `BuiltInLanguages` accepts only languages built into Robot Framework; for any
  other `Language:` value Robot Framework would import a module or file of that
  name.
- The text is passed as `io.StringIO`, never as a `str`: Robot Framework reads a
  one-line `str` as a file path.

### `statements_with_errors` and `_statements`

`statements_with_errors` lexes the text as a suite (or resource or init) file
and returns `(pieces, first error)` per statement; the tests use the errors.

`_statements` cuts Robot Framework's tokens at `EOS` into statements of
`_Piece`s, drops zero-length tokens and counts the offsets from the token
values. `_value_in_text` maps a token back onto the text, also where Robot
Framework turned `\r\n` into `\n`. Unlike the native splitter, these pieces
include `SEPARATOR` and `EOL` tokens; the renderer handles both.

### `_snippet_statements`

Robot Framework needs a header, so a snippet is lexed as the body of a fake
keyword: `*** Keywords ***` and a name come before it, and every non-empty
line is indented (`| ` for a pipe separated line). Afterwards the header and
the name are dropped, the added indentation is removed again
(`_without_indent`) and the offsets are moved back onto the original text. If
anything does not fit, for example a snippet starting with `...`, which would
continue the fake name, it returns `None`.

## Debugging

To step through the lexer with a debugger, run a small test like this one
under the debugger, for example as a launch configuration that runs `pytest`
as a module:

```python
from robotframeworklexer import robotframework as rf


def test_debug():
    for cached in (rf._render_at_zero, rf._render_expression_at_zero, rf._lex_python):
        cached.cache_clear()
    text = '*** Test Cases ***\nT\n    Log    ${x}\n'
    tokens = list(rf.RobotFrameworkLexer().get_tokens_unprocessed(text))
    assert ''.join(value for _, _, value in tokens) == text
```

- **The renderer is a generator.** `_render` runs only while its tokens are
  consumed; without `list(...)` no breakpoint in the renderer is hit.
- **Caches.** `_render_at_zero`, `_render_expression_at_zero` and `_lex_python`
  keep results for the whole process. A value seen before, such as a second
  `${user}`, skips the breakpoints in `_render_parts` unless the caches are
  cleared.
- **Standalone or plugin.** `robotframework.RobotFrameworkLexer` always uses the
  native splitter and classifier. The plugin's
  `robotframeworklexer.RobotFrameworkLexer` uses Robot Framework's lexer if it is
  installed; the native classifier still runs, but its result is replaced. Use
  `backend="native"` to debug the plugin's native path.
- **`get_tokens_unprocessed`, not `get_tokens`**, to get the text unchanged and
  see the offsets the lexer uses.
- `pygmentize -l robot -O backend=native -f raw file.robot` prints the token
  stream without a debugger.
