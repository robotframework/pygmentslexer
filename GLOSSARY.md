# Robot Framework Pygments lexer

A Pygments plugin that highlights Robot Framework data, meant to replace the
Robot Framework lexer built into Pygments.

The terms follow Robot Framework's parser (`robot.parsing`) where they can.
Where this project needs its own name, mostly because "token" and "lexer"
already mean something in Pygments, the entry says what Robot Framework
calls it (_RF_), so that the counterpart is easy to find in its code.

## Language

### Token vocabulary

**RF token type**:
The classification of a cell by Robot Framework's rules: the same strings as
Robot Framework's own token types (e.g. `'KEYWORD'`, `'ASSIGN'`,
`'FOR SEPARATOR'`).
_RF_: `Token.type`, the constants of `robot.parsing.lexer.tokens.Token`
_Avoid_: token (alone), RF token, classification

**Pygments token type**:
The highlighting category Pygments styles understand (e.g. `Name.Function`,
`String`).
_RF_: none
_Avoid_: token (alone), style

**Token**:
A pair of a text value and its type; always say which kind of type is meant.
_RF_: `Token`, which also has a line number and column

**Piece**:
A part of a line as the splitter cuts it: a cell, a comment or `...`, with its
RF token type and its offset in the text. The splitter keeps no pieces for
separators and line ends; the renderer takes them from the text between the
pieces. The RF backend's pieces include them.
_RF_: `Token`, any token of the tokenizer
_Avoid_: token (alone), chunk

**Gap**:
The text between two pieces: separators, line ends and lines without data.
The renderer renders it as Robot Framework's separator and line end tokens
would be.
_RF_: the `SEPARATOR` and `EOL` tokens
_Avoid_: whitespace (alone)

### Backends

**RF backend**:
Producing RF token types with Robot Framework's own lexer, in `_rf_backend`.
Used by the hybrid lexer when Robot Framework 7.2 or newer is installed and
the text names no language that is not built in.
_RF_: `robot.api.get_tokens`
_Avoid_: parser, RF parser, RF path

**Native backend**:
Producing RF token types with this project's own splitter and classifier,
without Robot Framework. The only backend of the standalone lexer.
_RF_: none; it mirrors the tokenizer and the lexers
_Avoid_: fallback, internal lexer, own path

### Lexers

**Standalone lexer**:
The `RobotFrameworkLexer` in `robotframeworklexer/robotframework.py`, with the
native backend only. It imports only the standard library, Pygments and its
generated data, and is copied unchanged into Pygments as
`pygments.lexers.robotframework`.
_Avoid_: core lexer, upstream lexer, Pygments lexer

**Hybrid lexer**:
The plugin's `robotframeworklexer.RobotFrameworkLexer`: the standalone lexer
with a `backend` option, using the RF backend where it can and the native
backend otherwise.
_Avoid_: plugin lexer, RF lexer

### Layers

**Splitter**:
Cuts text into statements of pieces: cells, comments and `...`, with their
offsets. It types comments, `...` and the empty cells at the end of a pipe
separated line, but gives the data cells no RF token type yet.
_RF_: the tokenizer, `robot.parsing.lexer.tokenizer.Tokenizer`, which it
mirrors
_Avoid_: parser

**Classifier**:
Gives every cell of the splitter's statements its RF token type. Splitter and
classifier together are the native backend.
_RF_: the lexers in `robot.parsing.lexer`: `FileLexer`, the section, block and
statement lexers, and `Settings`
_Avoid_: lexer (alone), parser

**Renderer**:
Turns statements with RF token types, and the gaps between them, into Pygments
token types: splits cells into variables, brackets, options and Python
expressions (refinement), then maps the rest. Shared by both backends.
_RF_: none
_Avoid_: formatter, mapper, refinement (alone)

### Modes

**Snippet mode**:
How a text without any section header is read: every line as a body statement
of a keyword without a name. Snippets usually show keyword calls and control
structures; a whole test or keyword has its header and name.
_RF_: none; Robot Framework needs a section header
_Avoid_: fallback, fragment mode

**Built-in language**:
A language Robot Framework ships translations for. A `Language:` line naming
one makes its section headers, settings and BDD prefixes valid in addition to
English; the names are generated into `_robotframework_builtins`, keyed by RF
token type.
_RF_: the `Language` subclasses in `robot.conf.languages`
_Avoid_: translation (alone), locale

**Permissive mode**:
How a file whose `Language:` line names a language that is not built in
(e.g. a custom language module) is read: unknown headers and settings may be
translated ones, so they are shown neutrally instead of as errors, and the
sections of unknown headers are guessed line by line. A file with a built-in
language is not in permissive mode; it is read exactly.
_RF_: none; Robot Framework imports the custom language
_Avoid_: localized mode (that is any file with a `Language:` line), fallback,
degraded mode, compatibility mode

### Robot Framework data

**Cell**:
One data value between separators on a line; an empty cell is indentation or
an empty value.
_RF_: a data token; Robot Framework's user guide also says cell
_Avoid_: column, field, token

**Statement**:
One or more cells forming a single logical line, including `...` continuation
lines.
_RF_: `Statement`; in the lexer, a list of tokens ending with an `EOS` token
_Avoid_: row, line

**Section**:
The part of a file that starts with a section header such as
`*** Test Cases ***`; the header decides how its statements are read.
_RF_: `Section`, the section lexers
_Avoid_: table

**Header**:
The first statement of a section, `*** Name ***`, in English or a built-in
language.
_RF_: the `… HEADER` token types, `SectionHeader`
_Avoid_: title

**Body**:
The statements of one test, task or keyword after its name, or of a snippet.
_RF_: `body` of `TestCase` and `Keyword`
_Avoid_: steps

**Body statement**:
A statement inside a body: a keyword call, a control structure or a
`[setting]`.
_RF_: the statements in a `body`
_Avoid_: step

**Block**:
A control structure opened by `FOR`, `WHILE`, `GROUP`, `IF` or `TRY` and
closed by `END`, or an inline `IF`. The classifier keeps the open blocks on a
stack.
_RF_: the nested blocks (`For`, `While`, `Group`, `If`, `Try`); Robot
Framework's `Block` also includes tests, keywords and sections
_Avoid_: scope

**Context**:
The kind of body a statement is in: `'test'` or `'keyword'`, or `'file'` for
the Settings section. It decides which settings and control words are
allowed.
_RF_: `TestCaseContext`, `KeywordContext`, `FileContext` in
`robot.parsing.lexer.context`
_Avoid_: mode
