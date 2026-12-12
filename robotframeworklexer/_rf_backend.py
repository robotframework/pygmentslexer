"""Robot Framework's own lexer as the RF backend of the plugin.

Turns the tokens of ``robot.api.get_tokens`` into the same statements of
pieces the native splitter and classifier produce, so that the standalone
lexer's renderer renders them unchanged. Robot Framework is imported when
the RF backend is used first, never when this module is imported.

A lexer must not fail or hang, and highlighting untrusted text must not
run code from it, so ``rf_statements`` returns None, and the caller uses
the native backend, whenever Robot Framework cannot be used: it is not
installed or older than ``MIN_ROBOT_VERSION``, the text names a language
that is not built into Robot Framework, a statement has more cells than
Robot Framework lexes in reasonable time, Robot Framework raises, or its
tokens do not cover the text exactly.
"""

from __future__ import annotations

import io
import re
from collections.abc import Callable, Iterable
from functools import cache
from typing import Any, Literal, Optional

from robotframeworklexer.robotframework import (
    _Classifier,
    _language_code,
    _Piece,
    _Statement,
)

#: The oldest Robot Framework whose lexer knows every RF token type the
#: renderer handles: ``GROUP`` is new in 7.2.
MIN_ROBOT_VERSION = (7, 2)

#: A statement and the first error Robot Framework reported in it.
_StatementWithError = tuple[_Statement, Optional[str]]
#: ``robot.api.Token``: Robot Framework is optional and has no type hints.
_RobotToken = Any
#: The kind of file Robot Framework lexes.
_Kind = Literal['suite', 'resource', 'init']
#: ``(text, kind)`` -> Robot Framework's tokens of ``text``.
_RobotLexer = Callable[[str, _Kind], Iterable[_RobotToken]]

# Snippet mode: the text becomes the body of a fake keyword, as the native
# backend reads a snippet as a keyword body.
_SNIPPET_PREFIX = '*** Keywords ***\nFake\n'
_SPACE_INDENT = '    '
_PIPE_INDENT = '| '
_BOM = '\ufeff'
# Robot Framework's tokenizer takes quadratic time in the empty cells of a
# line: longer statements are left to the native backend.
_MAX_CELLS = 1000


def rf_statements(
    text: str, statements: list[_Statement], classifier: _Classifier
) -> list[_Statement] | None:
    """Statements of ``text`` typed by Robot Framework, or None.

    ``statements`` and ``classifier`` are the native classification of
    ``text``; they decide the modes. In permissive mode a ``Language:`` line
    names a language that is not built in, which Robot Framework would
    import as a module.

    Pygments keeps the BOM of bytes it decodes by guessing the encoding;
    text that starts with one is left to the native backend, because Robot
    Framework drops it.
    Pygments has no file name, so the text is lexed as a suite file.
    """
    if (
        classifier.permissive
        or text[:1] == _BOM
        or any(len(statement) > _MAX_CELLS for statement in statements)
    ):
        return None
    try:
        typed = statements_with_errors(text, classifier.snippet)
    except Exception:
        return None
    if typed is None:
        return None
    pieces = [statement for statement, _ in typed]
    # Checked once more, so that no bug here can lose or garble text.
    if ''.join(piece.value for statement in pieces for piece in statement) != text:
        return None
    return pieces


def statements_with_errors(
    text: str, snippet: bool = False, kind: _Kind = 'suite'
) -> list[_StatementWithError] | None:
    """Lex ``text`` with Robot Framework; ``(pieces, first error)`` per
    statement, or None if Robot Framework cannot be used.

    Statements are cut at ``EOS``, zero-length tokens are dropped and
    offsets are counted from the token values. The error is the first
    ``token.error`` in the statement, deprecation warnings included.
    ``kind`` is ``suite``, ``resource`` or ``init``. A ``Language:`` line
    naming a language that is not built in gets an error instead of being
    imported. May raise what Robot Framework raises.

    A ``snippet``, text without a section header, is lexed as the body of a
    fake keyword, and the tokens are mapped back onto ``text``.
    """
    lex = _robot_lexer()
    if lex is None:
        return None
    if snippet:
        return _snippet_statements(text, _SNIPPET_PREFIX, lex)
    return _statements(text, lex(text, kind))


@cache
def _robot_lexer() -> _RobotLexer | None:
    """Robot Framework's lexer, or None if Robot Framework is not installed
    or too old."""
    # Robot Framework is optional and imported only when it is used.
    try:
        from robot.api import get_init_tokens, get_resource_tokens, get_tokens  # noqa: PLC0415
        from robot.conf.languages import Language, Languages  # noqa: PLC0415
        from robot.errors import DataError  # noqa: PLC0415
        from robot.version import VERSION  # noqa: PLC0415
    except Exception:
        return None
    if not is_supported(VERSION):
        return None

    class BuiltInLanguages(Languages):
        """Languages that accept only languages built into Robot Framework.

        Robot Framework passes the value of a ``Language:`` line to
        ``add_language``, which would also import a module with that name
        or at that path, running its code.
        """

        def add_language(self, lang: Any) -> None:
            if not isinstance(lang, Language):
                code = _language_code(lang) if isinstance(lang, str) else None
                try:
                    if code is None:
                        raise ValueError
                    lang = Language.from_name(code)
                except ValueError:
                    raise DataError(
                        f"Language '{lang}' is not built into Robot Framework."
                    ) from None
            super().add_language(lang)

    getters = {
        'suite': get_tokens,
        'resource': get_resource_tokens,
        'init': get_init_tokens,
    }

    def lex(text: str, kind: _Kind) -> Iterable[_RobotToken]:
        # Never a str: Robot Framework reads a one-line str as a path.
        tokens: Iterable[_RobotToken] = getters[kind](
            io.StringIO(text), data_only=False, lang=BuiltInLanguages()
        )
        return tokens

    return lex


def is_supported(version: str) -> bool:
    """Whether the RF backend can use Robot Framework ``version``."""
    match = re.match(r'(\d+)\.(\d+)', version)
    if not match:
        return False
    return (int(match.group(1)), int(match.group(2))) >= MIN_ROBOT_VERSION


def _statements(
    text: str, tokens: Iterable[_RobotToken], indents: dict[int, int] | None = None
) -> list[_StatementWithError] | None:
    """Cut Robot Framework's tokens into statements of pieces with offsets
    into ``text``, or None if they do not cover ``text`` exactly.

    ``indents`` maps an offset in ``text`` to the length of indentation that
    was added there (snippet mode); it is removed from the token starting
    at that offset, and offsets are counted without it.
    """
    indents = indents or {}
    statements: list[_StatementWithError] = []
    current: _Statement = []
    error = None
    offset = 0  # in text, as Robot Framework saw it
    original = 0  # with the added indentation removed
    for token in tokens:
        if token.type == 'EOS':
            statements.append((current, error))
            current = []
            error = None
            continue
        if not isinstance(token.type, str):
            return None
        if error is None and token.error:
            error = token.error
        value = _value_in_text(text, token.value, offset)
        if value is None:
            return None
        indent = indents.get(offset, 0)
        offset += len(value)
        value = _without_indent(value, indent)
        if value is None:
            return None
        if value:
            current.append(_Piece(token.type, value, original))
            original += len(value)
    if offset != len(text):
        return None
    statements.append((current, error))
    return [(pieces, error) for pieces, error in statements if pieces]


def _value_in_text(text: str, value: str, offset: int) -> str | None:
    """A token's ``value`` as it is in ``text`` at ``offset``, or None if it
    is not there. Robot Framework turns \r\n into \n."""
    if text.startswith(value, offset):
        return value
    if value.endswith('\n') and text.startswith(value[:-1] + '\r\n', offset):
        return value[:-1] + '\r\n'
    return None


def _without_indent(value: str, indent: int) -> str | None:
    """``value`` without the ``indent`` characters of indentation added
    before it, or None if they are not indentation."""
    if value[:indent].strip() not in ('', '|'):
        return None
    return value[indent:]


def _snippet_statements(
    text: str, prefix: str, lex: _RobotLexer
) -> list[_StatementWithError] | None:
    """Snippet mode: lex ``text`` as the body after ``prefix``, a header
    and the name of a fake keyword.

    Every non-empty line is indented (``| `` for a pipe separated line), so
    that Robot Framework reads it as a body statement. The header and the
    name are dropped afterwards and the added indentation is removed again.
    """
    lines = [prefix]
    indents = {}
    offset = len(prefix)
    for line in text.splitlines(True):
        indent = ''
        if line.strip():
            indent = _PIPE_INDENT if _is_pipe_line(line) else _SPACE_INDENT
            indents[offset] = len(indent)
        lines.append(indent + line)
        offset += len(indent + line)
    wrapped = ''.join(lines)
    statements = _statements(wrapped, lex(wrapped, 'suite'), indents)
    if statements is None:
        return None
    # The header and the name are not indented, so nothing was removed
    # from them. A statement continuing the name would include body text.
    header_and_name = 0
    while statements and header_and_name < len(prefix):
        pieces, _ = statements.pop(0)
        header_and_name += sum(len(piece.value) for piece in pieces)
    if header_and_name != len(prefix):
        return None
    for pieces, _ in statements:
        for piece in pieces:
            piece.offset -= len(prefix)
    return statements


def _is_pipe_line(line: str) -> bool:
    # The same rule as Robot Framework and the native splitter.
    return line[:1] == '|' and line[:2].strip() == '|'
