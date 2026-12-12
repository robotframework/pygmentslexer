"""Native backend vs RF backend over Robot Framework's own test data.

Both backends must give every non-empty cell the same RF token type, and
their statements rendered by the shared ``_render`` must give the same
Pygments token stream. Because the renderer and ``_TOKEN_MAP`` are shared,
every difference points to a bug in the native splitter or classifier.

The cell by cell comparison lexes resource and init files as RF does. The
plugin's lexer has no file name and lexes everything as a suite file; its
``auto`` backend must give the same tokens as the native backend.
"""

from __future__ import annotations

import bisect
import sys
from pathlib import Path

import pytest
from pygments.token import Error

from robotframeworklexer import RobotFrameworkLexer as HybridLexer
from robotframeworklexer import _rf_backend
from robotframeworklexer.robotframework import (
    RobotFrameworkLexer,
    _bdd_prefix_pattern,
    _Classifier,
    _render,
    _split_statements,
)
from util import RF_CORPUS, RF_CORPUS_MIN_FILES, RF_CORPUS_REQUIRED, TESTS, T

EXAMPLES = TESTS / 'examplefiles' / 'robotframework'
SNIPPETS = TESTS / 'snippets' / 'robotframework'

robot_version = pytest.importorskip('robot.version')
if not _rf_backend.is_supported(robot_version.VERSION):
    pytest.skip(
        'Robot Framework is older than the RF backend supports',
        allow_module_level=True,
    )

from robot.api import Token  # noqa: E402
from robot.conf import Languages  # noqa: E402

#: Substrings of RF errors that are deliberate differences (spec non-goal
#: "distinguishing suite / init / resource files": the native backend
#: allows the union of headers and settings of all file types). Statements
#: with such an error are left out of the comparison on both sides.
KNOWN_ERRORS = (
    # Settings that are only valid in suite files, e.g. "Setting 'Test
    # Setup' is not allowed in resource file." / "... in suite
    # initialization file."
    'is not allowed in resource file',
    'is not allowed in suite initialization file',
    # Section headers that are only valid in suite files, e.g. "Resource
    # file with 'Test Cases' section is invalid."
    'section is invalid',
    'section is not allowed in suite initialization file',
)

#: Upper bound for the non-empty native cells left out of the comparison
#: because of ``KNOWN_ERRORS`` over the whole corpus (19 with RF 7.5.1).
MAX_EXCLUDED_CELLS = 30

_NOT_CELLS = (T.SEPARATOR, T.EOL)


def corpus_paths():
    if not RF_CORPUS.is_dir():
        return []
    return [
        path
        for path in sorted(RF_CORPUS.rglob('*'))
        if path.suffix in ('.robot', '.resource')
    ]


def corpus_files():
    params = [
        pytest.param(path, id=path.relative_to(RF_CORPUS).as_posix())
        for path in corpus_paths()
    ]
    params += [
        pytest.param(path, id=f'examples/{path.name}')
        for path in sorted(EXAMPLES.glob('*.robot'))
    ]
    return params


def read(path):
    """The text of a data file as Pygments sees it, or skip the test."""
    try:
        with Path(path).open(encoding='utf-8', newline='') as f:
            text = f.read()
    except UnicodeDecodeError:
        pytest.skip('not valid UTF-8')
    # Pygments strips a leading BOM in get_tokens.
    return text[1:] if text[:1] == '﻿' else text


def kind_for(path: Path) -> str:
    """``resource``, ``init`` or ``suite``, the way RF decides it."""
    if path.suffix == '.resource':
        return 'resource'
    if path.stem == '__init__':
        return 'init'
    return 'suite'


def modes(text):
    classifier = _Classifier()
    classifier.classify(_split_statements(text))
    return classifier


def is_permissive(text):
    """Whether the native backend lexes ``text`` in permissive mode: a
    ``Language:`` line names a language that is not built into RF."""
    return modes(text).permissive


def rf_statements(text, kind='suite'):
    """``(pieces, first error)`` per statement, lexed by RF."""
    statements = _rf_backend.statements_with_errors(text, modes(text).snippet, kind)
    assert statements is not None, 'RF cannot be used or tokens do not match'
    return statements


def rf_bdd_prefix(statements):
    """The BDD prefix pattern of the languages RF configured from the
    ``Language:`` lines (``CONFIG`` statements) among ``statements``."""
    names = []
    for tokens in statements:
        if tokens[0].type == Token.CONFIG:
            line = ' '.join(t.value for t in tokens if t.type == Token.CONFIG)
            names.append(line.split(':', 1)[1].strip())
    return _bdd_prefix_pattern(list(Languages(names).bdd_prefixes))


def native(text):
    """The native backend's statements and BDD prefix pattern."""
    statements = _split_statements(text)
    classifier = _Classifier()
    classifier.classify(statements)
    return statements, classifier.bdd_prefix


def native_statements(text):
    return native(text)[0]


def cells(statements, bdd_prefix=None, text=None):
    """``(offset, type, value)`` of the non-empty data tokens."""
    return [
        (t.offset, t.type, t.value)
        for s in statements
        for t in s
        if t.value and t.type not in _NOT_CELLS
    ]


def rendered(statements, bdd_prefix, text):
    return list(_render(text, statements, bdd_prefix))


def known_differences(rf_stmts):
    """``(start, end)`` spans of the statements with a ``KNOWN_ERRORS``
    error. A rejected section header spans its whole section."""
    spans = []
    section_end = sys.maxsize  # the last section ends with the text
    for tokens, error in reversed(rf_stmts):
        start = tokens[0].offset
        header = any(t.type.endswith('HEADER') for t in tokens)
        if error and any(known in error for known in KNOWN_ERRORS):
            last = tokens[-1]
            end = last.offset + len(last.value)
            spans.append((start, section_end if header else end))
        if header:
            section_end = start
    spans.reverse()
    return spans


def without(items, spans):
    """Leave out the ``(offset, ...)`` items inside any of the spans."""
    if not spans:
        return items
    starts = [start for start, _ in spans]
    result = []
    for item in items:
        index = bisect.bisect_right(starts, item[0]) - 1
        if index < 0 or item[0] >= spans[index][1]:
            result.append(item)
    return result


def compare(text, kind, view):
    """``view`` of both backends, without the known differences."""
    rf_stmts = rf_statements(text, kind)
    spans = known_differences(rf_stmts)
    native_stmts, native_bdd_prefix = native(text)
    rf_tokens = [tokens for tokens, _ in rf_stmts]
    return (
        without(view(native_stmts, native_bdd_prefix, text), spans),
        without(view(rf_tokens, rf_bdd_prefix(rf_tokens), text), spans),
    )


def assert_same(text, native, rf):
    """Like ``native == rf``, but reports the first difference compactly."""
    if native == rf:
        return
    index = next(
        (index for index, (n, r) in enumerate(zip(native, rf)) if n != r),
        min(len(native), len(rf)),
    )
    offset = (native[index:] or rf[index:])[0][0]
    line = text.count('\n', 0, offset) + 1
    pytest.fail(
        f'First difference at line {line} (item {index}):\n'
        f'  native: {native[index : index + 3]}\n'
        f'  rf:     {rf[index : index + 3]}'
    )


def assert_permissive(text):
    """Permissive mode: only round trip and no ``Error`` are checked.

    Files naming only built-in languages are compared like English ones.
    """
    tokens = list(RobotFrameworkLexer().get_tokens_unprocessed(text))
    assert ''.join(value for _, _, value in tokens) == text
    assert not [t for t in tokens if t[1] in Error]


def test_explicit_corpus_is_complete():
    if not RF_CORPUS_REQUIRED:
        pytest.skip('RF_CORPUS not set')
    assert RF_CORPUS.is_dir(), f'RF_CORPUS does not exist: {RF_CORPUS}'
    count = len(corpus_paths())
    assert count >= RF_CORPUS_MIN_FILES, (
        f'RF_CORPUS has only {count} .robot/.resource files: {RF_CORPUS}'
    )


def test_known_differences_stay_few():
    if not RF_CORPUS.is_dir():
        pytest.skip(f'RF corpus not found: {RF_CORPUS}')
    excluded = 0
    for path in corpus_paths():
        try:
            text = read(path)
        except pytest.skip.Exception:
            continue
        if is_permissive(text):
            continue
        spans = known_differences(rf_statements(text, kind_for(path)))
        native = cells(native_statements(text))
        excluded += len(native) - len(without(native, spans))
    assert 0 < excluded <= MAX_EXCLUDED_CELLS


@pytest.mark.parametrize('path', corpus_files())
def test_native_matches_rf_types(path):
    text = read(path)
    if is_permissive(text):
        assert_permissive(text)
        return
    assert_same(text, *compare(text, kind_for(path), cells))


@pytest.mark.parametrize('path', corpus_files())
def test_end_to_end_same_pygments_stream(path):
    text = read(path)
    if is_permissive(text):
        assert_permissive(text)
        return
    assert_same(text, *compare(text, kind_for(path), rendered))


@pytest.mark.parametrize(
    'text',
    [
        'Log    x\n',
        'Log    x',
        '\n  Log    x\n\n# comment\n...    y\n',
        '| Log | x |\n| | Log | y |\n',
        'IF    $x    Log    x\nFOR    ${i}    IN    1    2\n    Log    ${i}\nEND\n',
    ],
)
def test_snippet_adapter(text):
    rf_stmts = rf_statements(text)
    assert ''.join(t.value for s, _ in rf_stmts for t in s) == text
    assert_same(text, cells(native_statements(text)), cells([s for s, _ in rf_stmts]))
    assert_same(text, *compare(text, 'suite', rendered))


def test_adapter_keeps_crlf_newlines():
    text = '*** Test Cases ***\r\nT\r\n    Log    x  \r\n'
    rf_stmts = rf_statements(text)
    assert ''.join(t.value for s, _ in rf_stmts for t in s) == text
    assert_same(text, *compare(text, 'suite', rendered))


def test_known_differences_are_left_out():
    text = '*** Settings ***\nTest Setup    Log    x\nLibrary    Foo\n*** Keywords ***\nK\n    No Operation\n'
    native, rf = compare(text, 'resource', cells)
    assert native == rf
    setup, library = text.index('Test Setup'), text.index('Library')
    assert (setup, T.TEST_SETUP, 'Test Setup') not in native
    assert (library, T.LIBRARY, 'Library') in native


def golden_inputs():
    """The example files and the inputs of the snippets."""
    params = [
        pytest.param(path.read_text(encoding='utf-8'), id=f'examples/{path.name}')
        for path in sorted(EXAMPLES.glob('*.robot'))
    ]
    for path in sorted(SNIPPETS.glob('*.txt')):
        text = path.read_text(encoding='utf-8')
        text = text.split('---input---\n', 1)[1].split('---tokens---\n', 1)[0]
        params.append(pytest.param(text, id=f'snippets/{path.name}'))
    return params


def assert_auto_is_native(text):
    """The ``auto`` backend gives the native backend's tokens, and uses RF
    except where it must fall back (permissive mode)."""
    statements = _split_statements(text)
    classifier = _Classifier()
    classifier.classify(statements)
    used_rf = _rf_backend.rf_statements(text, statements, classifier) is not None
    assert used_rf is not classifier.permissive
    native = RobotFrameworkLexer()
    auto = HybridLexer(backend='auto')
    assert_same(
        text,
        list(auto.get_tokens_unprocessed(text)),
        list(native.get_tokens_unprocessed(text)),
    )
    assert list(auto.get_tokens(text)) == list(native.get_tokens(text))


@pytest.mark.parametrize('path', corpus_files())
def test_auto_backend_matches_native_on_files(path):
    assert_auto_is_native(read(path))


@pytest.mark.parametrize('text', golden_inputs())
def test_auto_backend_matches_native_on_golden_inputs(text):
    assert_auto_is_native(text)
