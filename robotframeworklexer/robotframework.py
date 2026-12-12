"""
    pygments.lexers.robotframework
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

    Lexer for Robot Framework.

    The splitter cuts the text into statements of pieces: the cells,
    comments and ``...``; the separators and line ends between them stay in
    the text. The classifier gives each data cell its RF token type by Robot
    Framework's rules; the types are the strings of Robot Framework's
    ``Token`` types, such as ``'KEYWORD'``. The renderer turns the pieces,
    and the text between them, into Pygments tokens. It needs only the RF
    token types and the BDD prefixes, so it also renders the tokens of Robot
    Framework's own lexer. The names of headers, settings and BDD prefixes
    in Robot Framework's languages are generated into
    ``_robotframework_builtins``.

    Functions marked as adapted from Robot Framework follow its lexer
    (``robot.parsing``) closely. Robot Framework is copyright the Robot
    Framework Foundation and licensed under the Apache License, Version
    2.0; the Foundation, which holds all its rights, contributes them under
    this module's license.

    :copyright: Copyright 2012-2015 Nokia Networks and 2016- Robot
        Framework Foundation, see LICENSE.txt.
    :license: BSD, see LICENSE.txt for details.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from functools import cache, lru_cache
from itertools import chain, cycle
from typing import ClassVar, Literal, NamedTuple

from pygments.lexer import Lexer
from pygments.lexers.python import PythonLexer
from pygments.token import (
    Comment,
    Error,
    Generic,
    Keyword,
    Name,
    Operator,
    Punctuation,
    String,
    Text,
    Whitespace,
    _TokenType,
)

from ._robotframework_builtins import (
    BDD_PREFIXES,
    HEADERS,
    LANGUAGES,
    SETTINGS,
)

__all__ = ['RobotFrameworkLexer']

_Token = tuple[int, _TokenType, str]
_Tokens = Iterator[_Token]

# A section header line, optionally in the pipe format: the header cell
# alone or followed by a separator and other cells. ``analyse_text`` gets
# the text as it is, so a line may start with a BOM and end with ``\r``.
_SECTION_HEADER_LINE = re.compile(
    r'^\ufeff?(?:\|[ \t]+)?(?P<lead>\*{1,3}) ?'
    r'(?:settings?|variables?|test ?cases?|tasks?|keywords?|comments?)'
    r' ?(?P<trail>\*{0,3})(?:(?P<alone>[ \t]*\r?$)|[ \t]*\|| {2}|\t)',
    re.IGNORECASE | re.MULTILINE,
)
# Localized files: a ``Language:`` line and a ``*** Name ***`` line.
_LANGUAGE_LINE = re.compile(r'^\ufeff?language:', re.IGNORECASE | re.MULTILINE)
_ANY_HEADER_LINE = re.compile(r'^\ufeff?\*{3}[^*\n]+\*{3}[ \t]*\r?$', re.MULTILINE)


class RobotFrameworkLexer(Lexer):
    """For `Robot Framework <https://robotframework.org>`_ data."""

    name = 'RobotFramework'
    url = 'https://robotframework.org'
    aliases: ClassVar[list[str]] = ['robotframework']
    filenames: ClassVar[list[str]] = ['*.robot', '*.resource']
    mimetypes: ClassVar[list[str]] = ['text/x-robotframework']
    version_added = '1.6'

    # Pygments turns analyse_text into a static method: it takes no self.
    def analyse_text(text: str) -> float:  # type: ignore[misc, override]  # noqa: N805
        """By the section headers: ``*** Name ***`` (also without the
        closing stars) gives 0.9. Old style ``*Name*`` gives 0.3, as does
        ``*Name`` followed by other cells; a lone ``* Name`` line is more
        likely a Markdown bullet."""
        score = 0.0
        for match in _SECTION_HEADER_LINE.finditer(text):
            if match.group('lead') == '***':
                return 0.9
            if match.group('trail') or match.group('alone') is None:
                score = 0.3
        if _LANGUAGE_LINE.search(text) and _ANY_HEADER_LINE.search(text):
            return 0.9
        return score

    def get_tokens_unprocessed(self, text: str) -> _Tokens:
        statements, bdd_prefix = self._statements(text)
        return _render(text, statements, bdd_prefix)

    def _statements(self, text: str) -> tuple[list[_Statement], re.Pattern[str]]:
        """Statements of pieces with RF token types and the BDD prefix
        pattern: all the renderer needs. It is a method of its own so that
        a subclass can type the pieces another way and keep the renderer;
        the ``robotframeworklexer`` plugin uses Robot Framework's own lexer.
        """
        statements = _split_statements(text)
        classifier = _Classifier()
        classifier.classify(statements)
        return statements, classifier.bdd_prefix


class _Piece:
    """A cell, comment or ``...`` at ``offset`` with its RF token type, which
    is ``''`` for data cells until they are classified. Robot Framework's
    lexer also gives separators and line ends as pieces.
    """

    __slots__ = ('offset', 'type', 'value')
    type: str
    value: str
    offset: int

    def __init__(self, type_: str, value: str, offset: int) -> None:
        self.type = type_
        self.value = value
        self.offset = offset


# The pieces of a statement, or only its data cells.
_Statement = list[_Piece]


# ---------------------------------------------------------------------------
# Splitter: text -> statements of pieces


def _split_statements(text: str) -> list[_Statement]:
    """Mirrors ``robot.parsing.lexer.tokenizer.Tokenizer.tokenize`` and
    ``_cleanup_tokens``, but keeps comments and the offsets of the cells.
    Unlike in RF, lines without data belong to a statement only if a
    ``...`` line follows them; otherwise each is a statement of its own."""
    statements = []
    current: _Statement = []
    pending: list[_Statement] = []  # lines without data after current
    # Like RF, a BOM is no data. Pygments keeps it in bytes it decodes by
    # guessing the encoding; the renderer gives it as whitespace.
    offset = 1 if text[:1] == '\ufeff' else 0
    # Like RF, also \r, \f, \x85,   and other characters end a line.
    for line in text[offset:].splitlines(True):
        pieces = _split_line(line, offset)
        offset += len(line)
        if '#' in line or '...' in line or line[:1] == '|':
            has_data, continues = _handle_comments_and_continuation(pieces)
            _remove_trailing_empty(pieces)
        else:
            # The common case: no comments, no continuation and, in the
            # space separated format, no empty cell but the indentation.
            has_data, continues = bool(pieces), False
        if continues:
            _remove_leading_empty(pieces)
            if not has_data:
                _ensure_data_after_continuation(pieces)
            for pending_pieces in [*pending, pieces]:
                current += pending_pieces
            pending = []
        elif has_data:
            statements.append(current)
            statements += pending
            current, pending = pieces, []
        else:
            pending.append(pieces)
    return [statement for statement in [*statements, current, *pending] if statement]


# Separators: in the space separated format two or more whitespace
# characters or a tab (written so that the pattern starts with a whitespace
# character, which ``re`` finds fast); in the pipe separated format a pipe
# with whitespace (or the line start or end) on both sides. RF splits the
# rest of the line after each pipe separator, where ``\A`` matches after the
# separator; the lookbehind does the same in one pass. A whitespace run is
# tried only from its start, which keeps long runs linear.
_SPACE_SPLITTER = re.compile(r'\s(?:\s+|(?<=\t))')
_PIPE_SPLITTER = re.compile(r'((?:\A|(?<=\s)|(?<!\s)\s+)\|(?:\s+|\Z))')


def _split_line(line: str, offset: int) -> list[_Piece]:
    """The cells of a line, like ``Tokenizer._tokenize_line``, but with no
    empty cell at the end. Separators and the line end get no pieces: the
    renderer takes them from the text between the pieces."""
    data = line.rstrip()
    if line[:1] == '|' and line[:2].strip() == '|':
        return _split_pipe_line(data, offset)
    pieces = []
    end = 0
    for cell in _SPACE_SPLITTER.split(data) if data else ():
        # A cell after a separator starts with a non-whitespace character,
        # so it is found right after the previous cell.
        start = data.find(cell, end)
        pieces.append(_Piece('', cell, offset + start))
        end = start + len(cell)
    return pieces


def _split_pipe_line(data: str, offset: int) -> list[_Piece]:
    """The cells of a line in the pipe separated format."""
    pieces = []
    # Cells and separators alternate, starting and ending with a cell.
    for index, part in enumerate(_PIPE_SPLITTER.split(data)):
        if not index % 2:
            pieces.append(_Piece('', part, offset))
        offset += len(part)
    # No cells before the pipe that starts and after the pipe that ends a
    # pipe line.
    del pieces[0]
    if pieces and not pieces[-1].value:
        pieces.pop()
    return pieces


# Adapted from Robot Framework (Apache License 2.0), see the module docstring.
def _handle_comments_and_continuation(pieces: list[_Piece]) -> tuple[bool, bool]:
    """Mirrors ``Tokenizer._handle_comments_and_continuation``: cells from
    one starting with ``#`` on are comments, a first data cell ``...`` is a
    continuation. Returns whether the line has data and continues."""
    first = True
    has_data = False
    comments = False
    continues = False
    for piece in pieces:
        if not piece.type:
            # The first cell may start with a space of indentation.
            value = piece.value.lstrip() if first else piece.value
            if comments:
                piece.type = 'COMMENT'
            elif value:
                if value[0] == '#':
                    piece.type = 'COMMENT'
                    comments = True
                elif not has_data:
                    if value == '...' and not continues:
                        piece.type = 'CONTINUATION'
                        continues = True
                    else:
                        has_data = True
        first = False
    return has_data, continues


# Adapted from Robot Framework (Apache License 2.0), see the module docstring.
def _remove_trailing_empty(pieces: list[_Piece]) -> None:
    """Like ``Tokenizer._remove_trailing_empty``, but types as separators."""
    for piece in reversed(pieces):
        if not piece.value:
            piece.type = 'SEPARATOR'
        elif not piece.type:
            break


def _remove_leading_empty(pieces: list[_Piece]) -> None:
    """Mirrors ``Tokenizer._remove_leading_empty``, in one pass."""
    end = next(
        (
            i
            for i, piece in enumerate(pieces)
            if piece.value and piece.type in ('', 'CONTINUATION')
        ),
        len(pieces),
    )
    pieces[:end] = [piece for piece in pieces[:end] if piece.value]


# Adapted from Robot Framework (Apache License 2.0), see the module docstring.
def _ensure_data_after_continuation(pieces: list[_Piece]) -> None:
    """Mirrors ``Tokenizer._ensure_data_after_continuation``: ``...``
    without data continues the statement with an empty value."""
    cont = next(piece for piece in pieces if piece.type == 'CONTINUATION')
    end = cont.offset + len(cont.value)
    pieces.insert(pieces.index(cont) + 1, _Piece('', '', end))


# ---------------------------------------------------------------------------
# Classifier: the RF token types of the data cells, by Robot Framework's rules


def _set_types(cells: Iterable[_Piece], type_: str) -> None:
    for cell in cells:
        cell.type = type_


# Settings by RF token type, by where Robot Framework allows them: in the
# Settings section, in tests and tasks, and in keywords, also in a snippet.
_FILE_SETTINGS = {
    'DOCUMENTATION',
    'METADATA',
    'SUITE NAME',
    'SUITE SETUP',
    'SUITE TEARDOWN',
    'TEST SETUP',
    'TEST TEARDOWN',
    'TEST TEMPLATE',
    'TEST TIMEOUT',
    'TEST TAGS',
    'DEFAULT TAGS',
    'KEYWORD TAGS',
    'LIBRARY',
    'RESOURCE',
    'VARIABLES',
}
_TEST_SETTINGS = {
    'DOCUMENTATION',
    'METADATA',
    'TAGS',
    'SETUP',
    'TEARDOWN',
    'TEMPLATE',
    'TIMEOUT',
}
_KEYWORD_SETTINGS = {
    'DOCUMENTATION',
    'TAGS',
    'SETUP',
    'TEARDOWN',
    'TIMEOUT',
    'ARGUMENTS',
    'RETURN',
}
_SETTINGS_ALLOWED = {
    'file': _FILE_SETTINGS,
    'test': _TEST_SETTINGS,
    'keyword': _KEYWORD_SETTINGS,
}
_SETTINGS = _FILE_SETTINGS | _TEST_SETTINGS | _KEYWORD_SETTINGS
# Like ``robot.parsing.lexer.settings.Settings``: settings allowed more
# than once, settings that take one value at most and settings whose first
# value is a name (of a keyword, resource, variable file or metadata item).
_MULTI_USE = {'METADATA', 'LIBRARY', 'RESOURCE', 'VARIABLES'}
_SINGLE_VALUE = {
    'SUITE NAME',
    'TEST TEMPLATE',
    'TEST TIMEOUT',
    'RESOURCE',
    'TEMPLATE',
    'TIMEOUT',
}
_NAME_AND_ARGUMENTS = {
    'METADATA',
    'SUITE SETUP',
    'SUITE TEARDOWN',
    'TEST SETUP',
    'TEST TEARDOWN',
    'TEST TEMPLATE',
    'SETUP',
    'TEARDOWN',
    'TEMPLATE',
    'RESOURCE',
    'VARIABLES',
}

# Control words allowed directly in a body or in a block, by the kind of the
# body or the word that opened the block. Keyword calls and inline IFs are
# allowed everywhere, ``[Settings]`` directly in a body only.
_OPENS_BLOCK = {'FOR', 'WHILE', 'GROUP', 'IF', 'TRY'}
_IN_KEYWORD = _OPENS_BLOCK | {'VAR', 'RETURN'}
_IN_BLOCK = _IN_KEYWORD | {'CONTINUE', 'BREAK', 'END'}
_ALLOWED = {
    'test': _OPENS_BLOCK | {'VAR'},
    'keyword': _IN_KEYWORD,
    'FOR': _IN_BLOCK,
    'WHILE': _IN_BLOCK,
    'GROUP': _IN_BLOCK,
    'IF': _IN_BLOCK | {'ELSE IF', 'ELSE'},
    'TRY': _IN_BLOCK | {'EXCEPT', 'ELSE', 'FINALLY'},
    'inline IF': {'ELSE IF', 'ELSE', 'VAR', 'GROUP', 'RETURN', 'CONTINUE', 'BREAK'},
}
# Control words that are an error where they are not allowed, instead of a
# keyword call.
_MISPLACED = {
    'ELSE',
    'ELSE IF',
    'EXCEPT',
    'FINALLY',
    'BREAK',
    'CONTINUE',
    'RETURN',
    'END',
}
# Like ``InlineIfLexer.handles``: an inline IF has at least ``IF  condition
# branch``.
_INLINE_IF_LENGTH = 3
# FOR loop separators and the options they allow.
_FOR_OPTIONS = {
    'IN': (),
    'IN RANGE': (),
    'IN ENUMERATE': ('start',),
    'IN ZIP': ('mode', 'fill'),
}
# Like RF, control words and setting names match with any whitespace.
_WHITESPACE = re.compile(r'\s')

# Sections of tests, tasks and keywords: the kind of their bodies and the
# RF token type of their names.
_BODY_SECTIONS: dict[str, tuple[_Context, str]] = {
    'TESTCASE HEADER': ('test', 'TESTCASE NAME'),
    'TASK HEADER': ('test', 'TESTCASE NAME'),
    'KEYWORD HEADER': ('keyword', 'KEYWORD NAME'),
}
# The header cells and the statements of a section.
_Section = tuple[list[_Piece], list[_Statement]]
# The kind of a body; settings also have the Settings section, 'file'.
# Plain strings, because they are keys of ``_ALLOWED`` next to block words.
_Context = Literal['test', 'keyword']
_SettingContext = Literal['file', 'test', 'keyword']


class _Classifier:
    """Gives every data cell of split statements an RF token type.

    Settings sections come first, like in ``blocklexers.FileLexer.lex``, so
    that the test template is known in the whole file. Tests, tasks and
    keywords are classified body by body. A snippet, a text without
    headers, is one keyword body without a name: snippets usually show
    keyword calls and control structures, and a whole test or keyword with
    settings has its header and name.
    """

    def __init__(self) -> None:
        self.snippet = False  # True if the text has no section headers
        self.languages: list[str] = []  # built-in, other than English
        # Permissive mode: a ``Language:`` line names a language that is not
        # built in, such as a custom language module.
        self.permissive = False
        # Title cased names -> RF token types, and the BDD prefix pattern.
        self.header_types, self.setting_types, self.bdd_prefix = _language_names(())
        self.test_template: str | None = None  # Test Template's keyword
        self.file_settings: set[str] = set()  # used in Settings sections
        # The current body: its kind, its open blocks (innermost last), the
        # settings it used, the values of its ``[Template]`` if it has one
        # and its keyword calls, which are classified last.
        self.context: _Context = 'keyword'
        self.blocks: list[str] = []
        self.body_settings: set[str] = set()
        self.template: list[_Piece] | None = None
        self.calls: list[_Statement] = []

    def classify(self, statements: list[_Statement]) -> None:
        data = [
            [piece for piece in statement if not piece.type] for statement in statements
        ]
        # The statements before the first header, then each header with its
        # statements.
        sections: list[_Section] = [([], [])]
        for cells in filter(None, data):
            if cells[0].value.startswith('*'):
                sections.append((cells, []))
            else:
                sections[-1][1].append(cells)
        if len(sections) == 1:
            self.snippet = True
            self._classify_bodies(sections[0][1], 'keyword')
        else:
            self._classify_preamble(sections[0][1])
            self._classify_sections(sections[1:])
        # Empty cells are no values, even where a statement typed them so.
        for cell in chain(*data):
            if not cell.value:
                cell.type = 'SEPARATOR'

    def _classify_preamble(self, statements: list[_Statement]) -> None:
        """Before the first header, ``Language: name`` lines configure the
        languages of the file; other lines are comments."""
        for cells in statements:
            # 'language' has no space: a matching key is in the first cell.
            key, colon, name = ' '.join(c.value for c in cells).partition(':')
            if not colon or key.lower() != 'language':
                _set_types(cells, 'COMMENT')
                continue
            _set_types(cells, 'CONFIG')
            code = _language_code(name)
            if code is None:
                self.permissive = True
            elif code != 'en' and code not in self.languages:
                self.languages.append(code)
        self.header_types, self.setting_types, self.bdd_prefix = _language_names(
            tuple(self.languages)
        )

    def _classify_sections(self, sections: list[_Section]) -> None:
        kinds = [self._classify_header(header) for header, _ in sections]
        for kind, (_, statements) in zip(kinds, sections):
            if kind == 'SETTING HEADER':
                for cells in statements:
                    self._classify_setting(cells, cells[0].value, 'file')
        for kind, (_, statements) in zip(kinds, sections):
            if kind in _BODY_SECTIONS:
                self._classify_bodies(statements, *_BODY_SECTIONS[kind])
            elif kind == 'VARIABLE HEADER':
                for cells in statements:
                    _lex_variable(cells)
            elif not kind:
                self._classify_unknown_section(statements)
            elif (
                kind != 'SETTING HEADER'
            ):  # comments, and invalid sections, which RF ignores
                _set_types(chain(*statements), 'COMMENT')

    def _classify_header(self, header: list[_Piece]) -> str:
        """Classify a section header; return its RF token type, or ``''``
        for an unknown one in permissive mode, which may be a translated one
        and is shown as a header."""
        name = _WHITESPACE.sub(' ', header[0].value).strip('* ').title()
        kind = self.header_types.get(name, '' if self.permissive else 'INVALID HEADER')
        _set_types(header, kind or 'TESTCASE HEADER')
        if kind == 'INVALID HEADER':
            _set_types(header[1:], 'COMMENT')
        return kind

    def _classify_setting(
        self, cells: list[_Piece], name: str, context: _SettingContext
    ) -> str:
        """Classify a setting in ``context``, ``'file'`` for the Settings
        section; return its RF token type if it is valid.

        Mirrors ``robot.parsing.lexer.settings.Settings.lex``, except that
        in permissive mode an invalid setting is no error: it may be a
        translated one.
        """
        setting = self.setting_types.get(_WHITESPACE.sub(' ', name).title(), '')
        used = self.file_settings if context == 'file' else self.body_settings
        values = cells[1:]
        # Like ``Settings._validate`` and ``Settings._lex_error``.
        if (
            setting not in _SETTINGS_ALLOWED[context]
            or (setting in used and setting not in _MULTI_USE)
            or (setting in _SINGLE_VALUE and len(values) > 1)
        ):
            cells[0].type = 'SETTING' if self.permissive else 'ERROR'
            _set_types(cells[1:], 'ARGUMENT' if self.permissive else 'COMMENT')
            return ''
        # Like ``Settings._lex_setting``.
        cells[0].type = setting
        used.add(setting)
        if setting in _NAME_AND_ARGUMENTS:
            _lex_name_and_arguments(values)
        elif setting == 'LIBRARY':
            _lex_name_arguments_and_with_name(values)
        else:
            _set_types(values, 'ARGUMENT')
        if setting == 'TEST TEMPLATE':
            self.test_template = values[0].value if values else ''
        return setting

    def _classify_bodies(
        self, statements: list[_Statement], context: _Context, name_type: str = ''
    ) -> None:
        """A non-empty first cell in a test case, task or keyword section is
        a name; the rest of its statement is already part of the body. Like
        ``blocklexers.TestOrKeywordLexer._handle_name_or_indentation``."""
        self.context = context
        bodies: list[list[_Statement]] = [[]]
        for cells in statements:
            if name_type and cells[0].value:
                cells[0].type = name_type
                bodies.append([cells[1:]])
            else:
                bodies[-1].append(_unindented(cells))
        for body in bodies:
            self._classify_body(body)

    def _classify_unknown_section(self, statements: list[_Statement]) -> None:
        """An unknown section in permissive mode, guessed line by line: an
        unindented line starting with a variable is one of a Variables
        section, another one a name with arguments, which also suits a
        translated setting, and indented lines are the body of a keyword."""
        self.context = 'keyword'
        bodies: list[list[_Statement]] = [[]]
        for cells in statements:
            if not cells[0].value:
                bodies[-1].append(_unindented(cells))
                continue
            if cells[0].value[:2] in ('${', '@{', '&{'):
                _lex_variable(cells)
            else:
                cells[0].type = 'KEYWORD NAME'
                _set_types(cells[1:], 'ARGUMENT')
            bodies.append([])
        for body in bodies:
            self._classify_body(body)

    def _classify_body(self, statements: list[_Statement]) -> None:
        """A test, task or keyword body; a snippet is a keyword body.

        Keyword calls come last: like in RF, a template applies to the whole
        test, also before ``[Template]`` and inside blocks.
        """
        self.blocks = []
        self.body_settings = set()
        self.template = None
        self.calls = []
        for cells in statements:
            if cells:
                self._classify_body_statement(cells)
        templated = self.context == 'test' and self._template_set()
        for cells in self.calls:
            if templated:
                _set_types(cells, 'ARGUMENT')
            else:
                _classify_call(cells, 'KEYWORD')

    # Adapted from Robot Framework (Apache License 2.0), see the module docstring.
    def _template_set(self) -> bool:
        """Mirrors ``settings.TestCaseSettings.template_set``: by the test's
        ``[Template]``, else by Test Template. ``[Template]`` without a value
        or with NONE turns Test Template off, an empty value keeps it."""
        template = self.template
        if template is not None and (
            not template or template[0].value.upper() == 'NONE'
        ):
            return False
        return bool((template and template[0].value) or self.test_template)

    def _classify_body_statement(self, cells: list[_Piece]) -> None:
        """A body statement, by the rules of the innermost open block.

        ``cells`` starts with a non-empty cell, except after a name followed
        by an empty cell (``| T | | Log |``), where RF also keeps it.
        """
        first = cells[0].value
        # Control words are upper case: others need no normalizing.
        word = _WHITESPACE.sub(' ', first) if first.isupper() else first
        block = self.blocks[-1] if self.blocks else self.context
        if not self.blocks and first.startswith('[') and first.endswith(']'):
            setting = self._classify_setting(cells, first[1:-1].strip(), self.context)
            if setting == 'TEMPLATE' and self.context == 'test':
                self.template = cells[1:]
        elif block == 'inline IF' and _starts_inline_if(cells):
            # A header of the inline IF being split: ``[assign]  IF  cond``.
            _classify_call(cells, 'INLINE IF')
        elif len(cells) >= _INLINE_IF_LENGTH and _starts_inline_if(cells):
            # Like ``InlineIfLexer.handles``: ``IF  cond`` alone opens an IF
            # block; a branch after the condition makes it an inline IF.
            self._classify_inline_if(cells)
        elif word in _ALLOWED[block]:
            self._classify_control(word, cells)
        elif first in _MISPLACED and block != 'inline IF' and not self.permissive:
            # Like in RF, only the exact word is an error (``ELSE IF`` with
            # one space); in an inline IF branch it is a keyword name, and
            # permissive mode shows no errors.
            cells[0].type = 'ERROR'
            _set_types(cells[1:], 'ARGUMENT')
        else:
            self.calls.append(cells)

    def _classify_inline_if(self, cells: list[_Piece]) -> None:
        """Each part of an inline IF, by the rules of an inline IF block."""
        # A GROUP in a branch opens a block that, as in RF, takes the
        # following parts; all blocks close with the inline IF.
        depth = len(self.blocks)
        self.blocks.append('inline IF')
        for part in _split_inline_if(cells):
            if part:
                self._classify_body_statement(part)
        del self.blocks[depth:]

    def _classify_control(self, word: str, cells: list[_Piece]) -> None:
        """A control statement, such as ``FOR`` or ``VAR``; ``word`` is its
        first cell with normalized whitespace. Like the header lexers in
        ``robot.parsing.lexer.statementlexers``, such as ``TypeAndArguments``
        for the plain ones."""
        cells[0].type = 'RETURN STATEMENT' if word == 'RETURN' else word
        _set_types(cells[1:], 'ARGUMENT')
        if word == 'FOR':
            _lex_for_header(cells)
        elif word == 'WHILE':
            _lex_options(cells, 'limit', 'on_limit', 'on_limit_message')
        elif word == 'EXCEPT':
            _lex_except_header(cells)
        elif word == 'VAR' and len(cells) > 1:
            _lex_var(cells)
        if word in _OPENS_BLOCK:
            self.blocks.append(word)
        elif word == 'END':
            self.blocks.pop()


def _unindented(cells: list[_Piece]) -> list[_Piece]:
    """``cells`` without the indentation, its leading empty cells."""
    start = 0
    while start < len(cells) and not cells[start].value:
        start += 1
    return cells[start:]


def _lex_variable(cells: list[_Piece]) -> None:
    """Like ``statementlexers.VariableLexer.lex``: a variable and its values;
    a scalar joins its values with ``separator=``."""
    cells[0].type = 'VARIABLE'
    _set_types(cells[1:], 'ARGUMENT')
    if cells[0].value[:1] == '$':
        _lex_options(cells, 'separator')


# Adapted from Robot Framework (Apache License 2.0), see the module docstring.
def _lex_for_header(cells: list[_Piece]) -> None:
    """Mirrors ``statementlexers.ForHeaderLexer.lex``: ``FOR  ${a}  ${b}  IN
    ZIP  ${x}  ${y}  mode=strict``."""
    separator = ''
    for cell in cells[1:]:
        if separator:
            cell.type = 'ARGUMENT'
        elif _WHITESPACE.sub(' ', cell.value) in _FOR_OPTIONS:
            cell.type = 'FOR SEPARATOR'
            separator = _WHITESPACE.sub(' ', cell.value)
        else:
            cell.type = 'VARIABLE'
    _lex_options(cells, *_FOR_OPTIONS.get(separator, ()))


# Adapted from Robot Framework (Apache License 2.0), see the module docstring.
def _lex_except_header(cells: list[_Piece]) -> None:
    """Mirrors ``statementlexers.ExceptHeaderLexer.lex``: ``EXCEPT  pattern
    type=glob  AS  ${error}``."""
    as_index = None
    for index, cell in enumerate(cells[1:], start=1):
        if cell.value == 'AS':
            cell.type = 'AS'
            as_index = index
        elif as_index:
            cell.type = 'VARIABLE'
        else:
            cell.type = 'ARGUMENT'
    _lex_options(cells, 'type', end_index=as_index)


# Adapted from Robot Framework (Apache License 2.0), see the module docstring.
def _lex_var(cells: list[_Piece]) -> None:
    """Mirrors ``statementlexers.VarLexer.lex``: ``VAR  ${name}  values
    scope=...  separator=...``; ``separator=`` only for a scalar."""
    name = cells[1]
    name.type = 'VARIABLE'
    options = ['scope', 'separator'] if name.value[:1] == '$' else ['scope']
    _lex_options(cells, *options)


# Adapted from Robot Framework (Apache License 2.0), see the module docstring.
def _lex_name_and_arguments(cells: list[_Piece]) -> None:
    """Mirrors ``settings.Settings._lex_name_and_arguments``."""
    if cells:
        cells[0].type = 'NAME'
        _set_types(cells[1:], 'ARGUMENT')


# Adapted from Robot Framework (Apache License 2.0), see the module docstring.
def _lex_name_arguments_and_with_name(cells: list[_Piece]) -> None:
    """Mirrors ``Settings._lex_name_arguments_and_with_name``:
    ``Library  name  arguments  AS  alias``."""
    _lex_name_and_arguments(cells)
    marker = cells[-2].value if len(cells) > 1 else None
    if marker and _WHITESPACE.sub(' ', marker) in ('WITH NAME', 'AS'):
        cells[-2].type = 'AS'
        cells[-1].type = 'NAME'


# Adapted from Robot Framework (Apache License 2.0), see the module docstring.
def _lex_options(
    cells: list[_Piece], *names: str, end_index: int | None = None
) -> None:
    """Mirrors ``statementlexers.StatementLexer._lex_options``: trailing
    ``name=value`` cells are options, each name once."""
    seen = set()
    for cell in reversed(cells[:end_index]):
        if '=' in cell.value:
            name = cell.value.split('=')[0]
            if name in names and name not in seen:
                cell.type = 'OPTION'
                seen.add(name)
                continue
        break


def _is_assign(value: str) -> bool:
    """Mirrors ``robot.variables.search.is_assign`` with all of
    ``allow_assign_mark``, ``allow_nested`` and ``allow_items``: whether a
    cell like ``${x}`` or ``@{x}[0] =`` assigns."""
    if not value.startswith(('${', '@{', '&{')):
        return False  # the common case, checked cheaply
    if value.endswith('='):
        value = value[:-1].rstrip()
    match = _find_variable(value)
    # Like ``VariableMatch.is_variable``, and ``%{NAME}`` cannot be assigned.
    if not match or match.start != 0 or match.end != len(value):
        return False
    base_start, base_end = match.spans[0]
    return value[0] in '$@&' and base_start < base_end


# Adapted from Robot Framework (Apache License 2.0), see the module docstring.
def _starts_inline_if(cells: list[_Piece]) -> bool:
    """Mirrors ``statementlexers.InlineIfHeaderLexer.handles``."""
    for cell in cells:
        if cell.value == 'IF':
            return True
        if not _is_assign(cell.value):
            return False
    return False


# Adapted from Robot Framework (Apache License 2.0), see the module docstring.
def _classify_call(
    cells: list[_Piece], keyword_type: Literal['KEYWORD', 'INLINE IF']
) -> None:
    """Mirrors ``statementlexers.KeywordCallLexer._lex_as_keyword_call``;
    with ``'INLINE IF'`` like ``InlineIfHeaderLexer.lex``."""
    keyword_seen = False
    for cell in cells:
        if keyword_seen:
            cell.type = 'ARGUMENT'
        elif _is_assign(cell.value):
            cell.type = 'ASSIGN'
        else:
            cell.type = keyword_type
            keyword_seen = True


# Adapted from Robot Framework (Apache License 2.0), see the module docstring.
def _split_inline_if(cells: list[_Piece]) -> Iterator[list[_Piece]]:
    """Split ``[assign]  IF  cond  branch  ELSE IF  cond  branch  ELSE
    branch`` into headers and branches; may yield empty parts.

    Mirrors ``robot.parsing.lexer.blocklexers.InlineIfLexer._split``: the
    cell after ``IF`` or ``ELSE IF`` is the condition, whatever its value."""
    current: list[_Piece] = []
    expect_condition = False
    for cell in cells:
        if expect_condition:
            current.append(cell)
            yield current
            current = []
            expect_condition = False
        elif cell.value == 'IF':
            current.append(cell)
            expect_condition = True
        elif _WHITESPACE.sub(' ', cell.value) == 'ELSE IF':
            yield current
            current = [cell]
            expect_condition = True
        elif cell.value == 'ELSE':
            yield current
            current = []
            yield [cell]
        else:
            current.append(cell)
    yield current


# ---------------------------------------------------------------------------
# Variables


class _Variable(NamedTuple):
    """``value[start:end]`` is a variable; ``spans`` are the contents of its
    braces and of the brackets of its items."""

    start: int
    end: int
    spans: list[tuple[int, int]]


# Where a variable starts and the brackets counted to find its end; like
# in RF, backslashes escape the next character.
_VARIABLE_START = re.compile(r'\\.|[$@&%]\{', re.DOTALL)
_BRACES = re.compile(r'\\.|[{}]', re.DOTALL)
_SQUARE_BRACKETS = re.compile(r'\\.|[][]', re.DOTALL)
# The most common variable: no nested braces, escapes or items.
_SIMPLE_VARIABLE = re.compile(r'[$@&%]\{[^{}\\]*\}(?!\[)')
_BRACKET_LEVEL = {'{': 1, '[': 1, '}': -1, ']': -1}


def _find_variable(value: str, start: int = 0) -> _Variable | None:
    """The first variable in ``value[start:]``, with items after ``$@&``.

    Like in RF, there is none if the first candidate is not closed. That
    also keeps the search linear.
    """
    match = _VARIABLE_START.search(value, start)
    while match and match.group()[0] == '\\':  # an escape, skipped
        match = _VARIABLE_START.search(value, match.end())
    if not match:
        return None
    simple = _SIMPLE_VARIABLE.match(value, match.start())
    if simple:
        end = simple.end()
        return _Variable(match.start(), end, [(match.end(), end - 1)])
    close = _find_closing(value, match.end(), _BRACES)
    spans = [(match.end(), close)]
    while close >= 0 and match.group() != '%{' and value.startswith('[', close + 1):
        item_start = close + 2
        close = _find_closing(value, item_start, _SQUARE_BRACKETS)
        spans.append((item_start, close))
    return _Variable(match.start(), close + 1, spans) if close >= 0 else None


def _find_closing(value: str, pos: int, brackets: re.Pattern[str]) -> int:
    """The index of the bracket closing the one before ``pos``, or -1."""
    level = 1
    for match in brackets.finditer(value, pos):
        level += _BRACKET_LEVEL.get(match.group(), 0)
        if not level:
            return match.start()
    return -1


def _partition(value: str, char: str) -> tuple[str, str, str]:
    """``value.partition(char)``, skipping ``char`` inside variables."""
    pos = 0
    while True:
        match = _find_variable(value, pos)
        index = value.find(char, pos, match.start if match else len(value))
        if index >= 0:
            return value[:index], char, value[index + 1 :]
        if not match:
            return value, '', ''
        pos = match.end


# ---------------------------------------------------------------------------
# Renderer: statements -> Pygments tokens

# RF token types -> Pygments token types, for the cells the renderer does
# not split further. It has all types of Robot Framework's own lexer but
# ``EOS``, which has no text, because the hybrid lexer renders its tokens
# too (only it gives the ``FATAL`` errors), and ``SETTING``, the native type
# of a setting that may be a translated one.
_SETTING_TYPES = {*_SETTINGS, 'SETTING'}
_TOKEN_MAP: dict[str, _TokenType] = {
    **dict.fromkeys(
        [
            'SETTING HEADER',
            'VARIABLE HEADER',
            'TESTCASE HEADER',
            'TASK HEADER',
            'KEYWORD HEADER',
            'COMMENT HEADER',
        ],
        Generic.Heading,
    ),
    **dict.fromkeys(
        ['INVALID HEADER', 'FATAL INVALID HEADER', 'ERROR', 'FATAL ERROR'], Error
    ),
    **dict.fromkeys(['TESTCASE NAME', 'KEYWORD NAME'], Generic.Subheading),
    **dict.fromkeys(_SETTING_TYPES, Keyword.Namespace),
    'NAME': Name.Namespace,
    'KEYWORD': Name.Function,
    **dict.fromkeys(
        [
            'FOR',
            'FOR SEPARATOR',
            'IF',
            'INLINE IF',
            'ELSE IF',
            'ELSE',
            'TRY',
            'EXCEPT',
            'FINALLY',
            'WHILE',
            'GROUP',
            'END',
            'VAR',
            'RETURN STATEMENT',
            'BREAK',
            'CONTINUE',
            'AS',
        ],
        Keyword,
    ),
    'OPTION': Name.Attribute,
    'ARGUMENT': String,
    **dict.fromkeys(['VARIABLE', 'ASSIGN'], Name.Variable),
    'COMMENT': Comment,
    'CONFIG': Comment.Preproc,
    **dict.fromkeys(['SEPARATOR', 'EOL'], Whitespace),
    'CONTINUATION': Punctuation,
}
# Cells that do not change the context of the following ones: no heads.
_NON_HEADS = {
    'ARGUMENT',
    'NAME',
    'OPTION',
    'AS',
    'SEPARATOR',
    'EOL',
    'COMMENT',
    'CONTINUATION',
}
# Heads whose first argument is a Python expression.
_CONDITIONS = {'IF', 'ELSE IF', 'INLINE IF', 'WHILE'}


def _render(
    text: str, statements: list[_Statement], bdd_prefix: re.Pattern[str]
) -> _Tokens:
    """The tokens of ``text``: of its statements, and of the separators and
    line ends before, between and after them."""
    end = 0  # of the text rendered so far
    for statement in statements:
        yield from _render_gap(text, end, statement[0].offset)
        yield from _render_statement(text, statement, bdd_prefix)
        end = statement[-1].offset + len(statement[-1].value)
    yield from _render_gap(text, end, len(text))


# One branch per RF token type in the loop over every cell: helper functions
# per type would cost a call per cell, a few percent of the lexer's time.
def _render_statement(  # noqa: C901, PLR0912, PLR0915
    text: str, statement: _Statement, bdd_prefix: re.Pattern[str]
) -> list[_Token]:
    """The context of a cell is the most recent head, not the first cell,
    because RF's lexer groups statements differently. Separators and line
    ends between the pieces are taken from ``text``."""
    tokens: list[_Token] = []
    head = ''
    arguments = 0  # since the head
    gap_start = statement[0].offset if statement else 0
    for piece in statement:
        rf_type, value, offset = piece.type, piece.value, piece.offset
        if offset > gap_start:
            gap = text[gap_start:offset]
            if gap.strip(' \t'):  # pipes, line ends or other whitespace
                tokens += _render_gap(text, gap_start, offset)
            else:
                tokens.append((gap_start, Whitespace, gap))
        gap_start = offset + len(value)
        if not value:
            continue
        if rf_type not in _NON_HEADS:
            head = rf_type
            arguments = 0
        if rf_type == 'ARGUMENT':
            arguments += 1
            if arguments == 1 and head in _CONDITIONS:
                tokens += _render_expression(value, offset)
            elif head == 'ARGUMENTS':
                tokens += _render_argument_spec(value, offset)
            else:
                value_type = String
                if head == 'DOCUMENTATION':
                    value_type = String.Doc
                elif head.endswith('TAGS'):
                    value_type = Name.Tag
                if '{' in value or '\\' in value:
                    tokens += _render_value(value, offset, value_type, escapes=True)
                else:  # the most common cell, rendered at once
                    tokens.append((offset, value_type, value))
        elif rf_type == 'KEYWORD':
            # A BDD prefix only if a keyword name follows it.
            prefix = bdd_prefix.match(value)
            end = prefix.end() if prefix and prefix.end() < len(value) else 0
            if end:
                tokens.append((offset, Generic.Emph, value[:end]))
            if '{' in value:
                tokens += _render_value(value[end:], offset + end, Name.Function)
            else:
                tokens.append((offset + end, Name.Function, value[end:]))
        elif rf_type == 'NAME':
            if head == 'METADATA':
                name_type = Name.Attribute
            elif head.endswith(('SETUP', 'TEARDOWN', 'TEMPLATE')):
                name_type = Name.Function  # a keyword
            else:
                name_type = Name.Namespace  # a library, resource or alias
            tokens += _render_value(value, offset, name_type)
        elif rf_type in ('ASSIGN', 'VARIABLE'):
            name = value[:-1].rstrip() if value.endswith('=') else value
            tokens += _render_value(name, offset, Name.Variable, type_hints=True)
            rest = value[len(name) :]  # maybe whitespace and ``=``
            tokens += _tokens(
                offset + len(name), [(rest[:-1], Whitespace), (rest[-1:], Operator)]
            )
        elif rf_type == 'OPTION':
            name, equals, rest = value.partition('=')
            tokens += _tokens(offset, [(name, Name.Attribute), (equals, Operator)])
            tokens += _render_value(
                rest, offset + len(name + equals), String, escapes=True
            )
        elif rf_type == 'SEPARATOR':  # only from Robot Framework's lexer
            tokens += _tokens(
                offset, zip(value.partition('|'), (Whitespace, Punctuation, Whitespace))
            )
        elif rf_type in ('TESTCASE NAME', 'KEYWORD NAME'):
            tokens += _render_value(
                value,
                offset,
                Generic.Subheading,
                embedded_arguments=rf_type == 'KEYWORD NAME',
            )
        elif (
            rf_type in _SETTING_TYPES
            and len(value) > 1
            and value.startswith('[')
            and value.endswith(']')
        ):
            tokens += _tokens(
                offset,
                [
                    ('[', Punctuation),
                    (value[1:-1], Keyword.Namespace),
                    (']', Punctuation),
                ],
            )
        else:
            tokens.append((offset, _TOKEN_MAP.get(rf_type, Text), value))
    return tokens


# A pipe of a separator in the pipe separated format.
_PIPE = re.compile(r'(\|)')


def _render_gap(text: str, start: int, end: int) -> list[_Token]:
    """The separators and line ends in ``text[start:end]``, as Robot
    Framework's ``SEPARATOR`` and ``EOL`` tokens would be rendered: each line
    end and each pipe is a token of its own."""
    gap = text[start:end]
    if gap == '\n':
        return [(start, Whitespace, gap)]  # the most common case
    tokens = []
    for line in gap.splitlines(True):
        if '|' in line:
            tokens += _tokens(
                start, zip(_PIPE.split(line), cycle((Whitespace, Punctuation)))
            )
        else:
            tokens.append((start, Whitespace, line))
        start += len(line)
    return tokens


def _render_argument_spec(value: str, offset: int) -> list[_Token]:
    """An ``[Arguments]`` cell: ``${name: type}``, maybe with ``=default``."""
    match = _find_variable(value)
    end = len(value)
    if match and match.start == 0 and value.startswith('=', match.end):
        end = match.end
    return [
        *_render_value(value[:end], offset, String, escapes=True, type_hints=True),
        *_tokens(offset + end, [(value[end : end + 1], Operator)]),
        *_render_value(value[end + 1 :], offset + end + 1, String, escapes=True),
    ]


def _tokens(offset: int, parts: Iterable[tuple[str, _TokenType]]) -> list[_Token]:
    """Consecutive ``(text, token type)`` parts as tokens, without empty
    ones."""
    tokens = []
    for text, token_type in parts:
        if text:
            tokens.append((offset, token_type, text))
            offset += len(text)
    return tokens


# Variables nest at most this deep; inline Python, which another lexer
# renders, less deep.
_MAX_DEPTH = 32
# Longer names are never constants; that keeps the check cheap.
_MAX_CONSTANT_LENGTH = 64
_MAX_EXPRESSION_DEPTH = 8
# Longer expressions are rendered as values: PythonLexer is quadratic on
# some of them. Longer values are not cached, which bounds the caches.
_MAX_EXPRESSION_LENGTH = 500
_MAX_CACHED_LENGTH = 500
_ESCAPE = re.compile(
    r'(\\(?:x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|.))', re.DOTALL
)
_CONSTANT = re.compile(
    r'(?:(?P<empty>empty)|space|true|false|none|null'
    r'|[-+]?(?:\d[\d_]*(?:\.[\d_]*)?|\.\d[\d_]*)(?:e[-+]?\d[\d_]*)?'
    r'|0x[0-9a-f_]+|0o[0-7_]+|0b[01_]+)',
    re.IGNORECASE,
)


# The value renderers call each other for every variable: their flags are
# arguments, not an object whose attributes each call would look up.
def _render_value(  # noqa: PLR0913
    value: str,
    offset: int,
    base: _TokenType,
    *,
    escapes: bool = False,
    type_hints: bool = False,
    embedded_arguments: bool = False,
    depth: int = 0,
) -> list[_Token]:
    """Text outside variables gets ``base``, its backslash escapes
    ``String.Escape`` if ``escapes`` is set. ``depth`` is the nesting level
    of ``value``. The outermost variables can have ``type_hints``
    (``${name: int}``) or be ``embedded_arguments`` (``${name:pattern}``).
    """
    if '{' not in value and not (escapes and '\\' in value):
        return [(offset, base, value)] if value else []  # plain text
    if depth or '{' not in value or len(value) > _MAX_CACHED_LENGTH:
        return _render_parts(
            value, offset, base, escapes, type_hints, embedded_arguments, depth
        )
    # Values with variables cost the most and repeat often: each is
    # rendered once, at offset 0, and its tokens are moved.
    return [
        (offset + start, token_type, text)
        for start, token_type, text in _render_at_zero(
            value, base, escapes, type_hints, embedded_arguments
        )
    ]


@lru_cache(maxsize=1024)
def _render_at_zero(
    value: str,
    base: _TokenType,
    escapes: bool,
    type_hints: bool,
    embedded_arguments: bool,
) -> tuple[_Token, ...]:
    return tuple(
        _render_parts(value, 0, base, escapes, type_hints, embedded_arguments, 0)
    )


def _render_parts(  # noqa: PLR0913, PLR0917
    value: str,
    offset: int,
    base: _TokenType,
    escapes: bool,
    type_hints: bool,
    embedded_arguments: bool,
    depth: int,
) -> list[_Token]:
    """The text and the variables of a value, as ``_render_value``."""
    tokens: list[_Token] = []
    pos = 0
    while True:
        match = (
            _find_variable(value, pos)
            if depth < _MAX_DEPTH and value.find('{', pos) >= 0
            else None
        )
        text = value[pos : match.start if match else len(value)]
        if escapes and '\\' in text:
            tokens += _tokens(
                offset + pos,
                [
                    (part, String.Escape if index % 2 else base)
                    for index, part in enumerate(_ESCAPE.split(text))
                ],
            )
        elif text:
            tokens.append((offset + pos, base, text))
        if match is None:
            return tokens
        tokens += _render_variable(
            value, offset, match, depth + 1, type_hints, embedded_arguments
        )
        pos = match.end


def _render_variable(  # noqa: PLR0913, PLR0917
    value: str,
    offset: int,
    variable: _Variable,
    depth: int,
    type_hints: bool,
    embedded_arguments: bool,
) -> list[_Token]:
    """A variable in ``value``: its braces with its base, which may be
    inline Python, and the brackets of its items."""
    identifier = value[variable.start]
    (start, end), *items = variable.spans
    base = value[start:end]
    if (
        identifier != '%'
        and len(base) > 1
        and base.startswith('{')
        and base.endswith('}')
    ):
        # Inline Python: ${{ expression }}
        tokens = [
            (offset + variable.start, Punctuation, identifier + '{{'),
            *_render_expression(base[1:-1], offset + start + 1, depth),
            (offset + end - 1, Punctuation, '}}'),
        ]
    else:
        tokens = [
            (offset + variable.start, Punctuation, identifier + '{'),
            *_render_base(
                base, offset + start, identifier, depth, type_hints, embedded_arguments
            ),
            (offset + end, Punctuation, '}'),
        ]
    for start, end in items:
        tokens += [
            (offset + start - 1, Punctuation, '['),
            *_render_value(
                value[start:end], offset + start, Name.Variable, depth=depth
            ),
            (offset + end, Punctuation, ']'),
        ]
    return tokens


def _render_base(  # noqa: PLR0913, PLR0917
    base: str,
    offset: int,
    identifier: str,
    depth: int,
    type_hints: bool,
    embedded_arguments: bool,
) -> list[_Token]:
    """The name of a variable, maybe with a type hint, an embedded argument
    pattern or (``%{NAME=default}``) a default value."""
    if identifier == '%':
        name, equals, default = _partition(base, '=')
        return [
            *_render_value(name, offset, Name.Variable, depth=depth),
            *_tokens(offset + len(name), [(equals, Operator)]),
            *_render_value(default, offset + len(name) + 1, String, depth=depth),
        ]
    if embedded_arguments and identifier == '$':
        name, colon, pattern = _partition(base, ':')
        if colon:
            hint, colon, rest = pattern.partition(':')
            # ``${name: type:pattern}``: a type after ': ', if there is one.
            if name and hint.startswith(' ') and len(hint) > 1:
                parts = [
                    (':' + hint, Keyword.Type),
                    (colon, Punctuation),
                    (rest, String.Regex),
                ]
            else:
                parts = [(':', Punctuation), (pattern, String.Regex)]
            return [
                *_render_value(name, offset, Name.Variable, depth=depth),
                *_tokens(offset + len(name), parts),
            ]
    # The type hint is the part after the last ': ', if it has no braces.
    index = base.rfind(': ') if type_hints else -1
    if index < 0 or '{' in base[index:] or '}' in base[index:]:
        index = len(base)
    name = base[:index]
    match = _CONSTANT.fullmatch(name) if len(name) <= _MAX_CONSTANT_LENGTH else None
    if match and (identifier == '$' or match.group('empty')):
        tokens = [(offset, Name.Constant, name)]
    else:
        tokens = _render_value(name, offset, Name.Variable, depth=depth)
    if index < len(base):
        tokens.append((offset + index, Keyword.Type, base[index:]))
    return tokens


# A ``$name`` variable in a Python expression.
_DOLLAR_NAME = re.compile(r'(?<!\\)\$[^\W\d]\w*')


def _render_expression(value: str, offset: int, depth: int = 0) -> list[_Token]:
    """A condition or the content of ``${{ ... }}``. Like values with
    variables, each is rendered once, at offset 0, and its tokens moved."""
    if len(value) > _MAX_EXPRESSION_LENGTH:
        return _render_value(value, offset, String, depth=depth)
    return [
        (offset + start, token_type, text)
        for start, token_type, text in _render_expression_at_zero(value, depth)
    ]


@lru_cache(maxsize=1024)
def _render_expression_at_zero(value: str, depth: int) -> tuple[_Token, ...]:
    """RF variables are masked with Python identifiers of the same length,
    the result is lexed with ``PythonLexer`` and the variables are rendered
    over its tokens."""
    if depth >= _MAX_EXPRESSION_DEPTH:
        return ((0, String, value),) if value else ()
    variables = _expression_variables(value)
    python = list(value)
    for start, end, _ in variables:
        python[start:end] = '_' * (end - start)
    variables.append((len(value), len(value), False))  # a sentinel
    tokens: list[_Token] = []
    pos = 0
    index = 0  # of the next variable
    for start, python_type, text in _lex_python(''.join(python)):
        token_type = python_type
        if python_type in Error:
            # RF evaluates conditions only when it runs them: Python that
            # does not lex is no error in the data.
            token_type = String
        elif (
            text.isspace() and python_type not in String and python_type not in Comment
        ):
            token_type = Whitespace
        while pos < start + len(text):
            variable_start, end, is_dollar_name = variables[index]
            if variable_start > pos:
                stop = min(start + len(text), variable_start)
                tokens.append((pos, token_type, value[pos:stop]))
                pos = stop
                continue
            if not is_dollar_name:
                tokens += _render_value(value[pos:end], pos, String, depth=depth)
            elif token_type in String or token_type in Comment:
                # RF does not replace ``$name`` in a string or comment.
                tokens.append((pos, token_type, value[pos:end]))
            else:
                tokens += [
                    (pos, Punctuation, '$'),
                    (pos + 1, Name.Variable, value[pos + 1 : end]),
                ]
            index += 1
            pos = end
    return tuple(tokens)


def _expression_variables(value: str) -> list[tuple[int, int, bool]]:
    """The ``(start, end, is $name)`` of the RF variables in an expression:
    ``${name}`` and the like, and ``$name`` outside them."""
    variables = []
    pos = 0
    while True:
        match = _find_variable(value, pos)
        end = match.start if match else len(value)
        variables += [
            (name.start(), name.end(), True)
            for name in _DOLLAR_NAME.finditer(value, pos, end)
        ]
        if not match:
            return variables
        variables.append((match.start, match.end, False))
        pos = match.end


@lru_cache(maxsize=1024)
def _lex_python(source: str) -> tuple[_Token, ...]:
    """``PythonLexer``'s tokens; conditions repeat often."""
    return tuple(_python_lexer().get_tokens_unprocessed(source))


@cache
def _python_lexer() -> PythonLexer:
    return PythonLexer()


# ---------------------------------------------------------------------------
# The names of the built-in languages


def _language_key(name: str) -> str:
    """Like in RF, case, whitespace and hyphens in language names and codes
    are ignored."""
    return ''.join(name.split()).casefold().replace('-', '')


_LANGUAGE_CODES = {
    _language_key(key): code for code, name in LANGUAGES.items() for key in (code, name)
}


def _language_code(name: str) -> str | None:
    """The built-in language a ``Language:`` line names, by code or name."""
    return _LANGUAGE_CODES.get(_language_key(name))


@lru_cache(maxsize=32)
def _language_names(
    codes: tuple[str, ...],
) -> tuple[dict[str, str], dict[str, str], re.Pattern[str]]:
    """Title cased header and setting names of English and the languages
    ``codes`` -> RF token types, and the pattern of their BDD prefixes.

    Like in RF, a name of a later language replaces the same name of an
    earlier one, and only English has singular headers (``Setting``).
    """
    headers = {
        names[0][:-1].title(): header_type
        for header_type, names in HEADERS['en'].items()
    }
    settings: dict[str, str] = {}
    prefixes: list[str] = []
    for code in ('en', *codes):
        for header_type, names in HEADERS[code].items():
            headers.update(dict.fromkeys([name.title() for name in names], header_type))
        for setting_type, names in SETTINGS[code].items():
            settings.update(
                dict.fromkeys([name.title() for name in names], setting_type)
            )
        prefixes += BDD_PREFIXES[code]
    return headers, settings, _bdd_prefix_pattern(prefixes)


def _bdd_prefix_pattern(prefixes: list[str]) -> re.Pattern[str]:
    """Like in RF, case is ignored, any whitespace character matches a space
    in a prefix and a longer prefix wins over a shorter one."""
    words = sorted(
        {prefix.lower() for prefix in prefixes},
        key=lambda prefix: (-len(prefix), prefix),
    )
    alternatives = '|'.join(
        r'\s'.join(map(re.escape, prefix.split(' '))) for prefix in words
    )
    return re.compile(rf'(?:{alternatives})\s', re.IGNORECASE)
