"""Property and robustness tests: round trip, garbage input, linear time."""

from __future__ import annotations

import gc
import html
import re
import sys
import time
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pygments import highlight
from pygments.formatters import HtmlFormatter, Terminal256Formatter

from robotframeworklexer import RobotFrameworkLexer as HybridLexer
from robotframeworklexer import robotframework
from robotframeworklexer.robotframework import RobotFrameworkLexer

GOLDEN_DIRS = (
    Path(__file__).parent / 'examplefiles' / 'robotframework',
    Path(__file__).parent / 'snippets' / 'robotframework',
)

#: Fragments that exercise the interesting paths of the lexer far more often
#: than random text does.
FRAGMENTS = [
    '*** Settings ***',
    '*** Test Cases ***',
    '*** Keywords ***',
    '*** Variables ***',
    'Language: German',
    '| ',
    ' |',
    '|',
    '    ',
    '\t',
    '  ',
    '\n',
    '\r\n',
    '\r',
    '...',
    '#',
    '\\',
    '${',
    '@{',
    '&{',
    '%{',
    '$',
    '}',
    '{',
    '[',
    ']',
    '=',
    ':',
    'FOR',
    'IN',
    'IN RANGE',
    'END',
    'IF',
    'ELSE IF',
    'ELSE',
    'TRY',
    'EXCEPT',
    'FINALLY',
    'WHILE',
    'GROUP',
    'VAR',
    'RETURN',
    'BREAK',
    'CONTINUE',
    'AS',
    'WITH NAME',
    'Library',
    'Test Template',
    '[Template]',
    '[Arguments]',
    '[Documentation]',
    'Given ',
    'x',
    'name',
    '${{',
    '}}',
    '﻿',
    'ä',
]


def ensure_nl(text):
    """What ``Lexer.get_tokens`` does to the input with default options."""
    if text.startswith('﻿'):
        text = text[1:]
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    text = text.strip('\n')
    if not text.endswith('\n'):
        text += '\n'
    return text


def lex_all(text):
    return list(RobotFrameworkLexer().get_tokens(text))


def check_round_trip(text):
    tokens = lex_all(text)
    assert ''.join(v for _, v in tokens) == ensure_nl(text)
    assert all(v for _, v in tokens)


@settings(max_examples=300, deadline=None)
@given(st.text())
def test_round_trip_random_text(text):
    check_round_trip(text)


@settings(max_examples=300, deadline=None)
@given(st.lists(st.sampled_from(FRAGMENTS), max_size=40).map(''.join))
def test_round_trip_structured_text(text):
    check_round_trip(text)


@settings(max_examples=200, deadline=None)
@given(st.binary())
def test_binary_garbage(data):
    check_round_trip(data.decode('latin-1'))


@settings(max_examples=100, deadline=None)
@given(st.text(alphabet='$@&%{}[]\\ =|\n', max_size=200))
def test_brackets_and_escapes(text):
    check_round_trip(text)


def check_exact_offsets(lexer, text):
    """``get_tokens_unprocessed`` gives back ``text`` with exact offsets."""
    index = 0
    for start, _, value in lexer.get_tokens_unprocessed(text):
        assert start == index
        assert value
        index += len(value)
    assert index == len(text)


# The hybrid lexer with the RF backend: Robot Framework's lexer is fed any
# text (if it is installed); the result must still be lossless.


@settings(max_examples=200, deadline=None)
@given(st.text())
def test_rf_backend_random_text(text):
    lexer = HybridLexer(backend='robot')
    assert ''.join(v for _, v in lexer.get_tokens(text)) == ensure_nl(text)
    check_exact_offsets(lexer, text)


@settings(max_examples=300, deadline=None)
@given(st.lists(st.sampled_from(FRAGMENTS), max_size=40).map(''.join))
def test_rf_backend_structured_text(text):
    lexer = HybridLexer(backend='robot')
    assert ''.join(v for _, v in lexer.get_tokens(text)) == ensure_nl(text)
    check_exact_offsets(lexer, text)


@settings(max_examples=100, deadline=None)
@given(st.binary())
def test_rf_backend_binary_garbage(data):
    check_exact_offsets(HybridLexer(backend='robot'), data.decode('latin-1'))


def test_unprocessed_round_trip_has_no_newline_changes():
    text = 'Log    a\r\nLog    b\r'
    lexer = RobotFrameworkLexer()
    assert ''.join(v for _, _, v in lexer.get_tokens_unprocessed(text)) == text


def test_deeply_nested_variables_do_not_recurse():
    for text in (
        'Log    ' + '${' * 5000 + 'x' + '}' * 5000,
        'Log    ' + '${a' * 5000,
        'Log    ${{' + '(' * 5000,
        '*** Test Cases ***\nT\n' + '    IF    ${x}\n' * 3000,
    ):
        check_round_trip(text)


def best_times(*texts, runs=5, lex=lex_all):
    """The best CPU time of lexing each text with ``lex``, in seconds.

    CPU time is not affected by other processes, the runs of the texts are
    interleaved so that a slow phase affects all of them, and garbage
    collection is off while timing. The renderer's caches are emptied before
    each run, which would otherwise time cache hits.
    """
    caches = (
        robotframework._render_at_zero,
        robotframework._render_expression_at_zero,
        robotframework._lex_python,
    )
    best = [float('inf')] * len(texts)
    gc_was_enabled = gc.isenabled()
    gc.disable()
    try:
        for _ in range(runs):
            for index, text in enumerate(texts):
                for cache in caches:
                    cache.cache_clear()
                start = time.process_time()
                lex(text)
                best[index] = min(best[index], time.process_time() - start)
    finally:
        if gc_was_enabled:
            gc.enable()
    return best


# Windows' process clock ticks in steps of 15.6 ms: a fast run may take 0.
_CLOCK_STEP = 0.016 if sys.platform == 'win32' else 1e-3


def check_linear(make, lex=lex_all, size=10_000):
    # 10x the input must not cost anywhere near 100x the time.
    small, large = best_times(make(size), make(10 * size), lex=lex)
    assert large < max(small, _CLOCK_STEP) * 50, (small, large)


def test_long_line_is_linear():
    check_linear(lambda n: 'Log    ' + 'a  ' * n)


def test_long_variable_content_is_linear():
    check_linear(lambda n: 'Log    ${' + 'a' * n + '}')


def test_many_escapes_are_linear():
    check_linear(lambda n: 'Log    ' + '\\n' * n)


def test_many_unclosed_variables_are_linear():
    check_linear(lambda n: 'Log    ' + '${a ' * (n // 3))


def test_long_expression_is_linear():
    check_linear(lambda n: 'IF    ' + '${x} + ' * (n // 6) + '1')


def test_long_python_string_is_linear():
    # PythonLexer is quadratic on a % followed by digits in a string.
    check_linear(lambda n: "IF    '%" + '0' * n + "'")
    check_linear(lambda n: "Log    ${{'%" + '0' * n + "'}}")


def test_long_whitespace_in_pipe_cell_is_linear():
    check_linear(lambda n: '| | Log | a' + ' ' * n + 'b |')


def test_many_empty_cells_before_continuation_are_linear():
    # Removing them one by one is quadratic, but fast up to a few 100 KB.
    check_linear(lambda n: '| | Log |\n|' + ' |' * (n // 2) + ' ... | b |', size=40_000)


def test_many_empty_pipe_cells_are_linear_with_robot_framework():
    # Robot Framework's tokenizer is quadratic on them: the RF backend
    # leaves such statements to the native one.
    pytest.importorskip('robot.version')
    lexer = HybridLexer(backend='robot')
    check_linear(
        lambda n: '*** Test Cases ***\nT\n| | Log |' + ' |' * (n // 2) + '\n',
        lambda text: list(lexer.get_tokens(text)),
    )


def test_many_lines_are_linear():
    check_linear(
        lambda n: '*** Test Cases ***\nT\n' + '    Log    ${x}    # c\n' * (n // 10)
    )


def test_golden_inputs_highlight_with_formatters():
    inputs = []
    for directory in GOLDEN_DIRS:
        for path in sorted(directory.iterdir()):
            text = path.read_text(encoding='utf-8')
            if path.suffix == '.txt':
                text = text.split('---input---\n', 1)[1].split('---tokens---\n', 1)[0]
            elif path.suffix != '.robot':
                continue
            inputs.append(text)
    assert len(inputs) >= 5
    for text in inputs:
        lexer = RobotFrameworkLexer(stripnl=False)
        expected = text.replace('\r\n', '\n')
        if not expected.endswith('\n'):
            expected += '\n'
        # HTML: the text, escaped, without the markup.
        output = highlight(text, lexer, HtmlFormatter(nowrap=True))
        assert html.unescape(re.sub(r'<[^>]*>', '', output)) == expected
        if '<' in text:
            assert '&lt;' in output
        if '&' in text:
            assert '&amp;' in output
        # Terminal: the text without the ANSI escape sequences.
        output = highlight(text, lexer, Terminal256Formatter())
        assert re.sub(r'\x1b\[[0-9;]*m', '', output) == expected
