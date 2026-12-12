import subprocess
import sys
import time
import types
from pathlib import Path

import pygments.lexers
import pytest
from pygments.lexers import (
    _mapping,
    get_lexer_by_name,
    get_lexer_for_filename,
    guess_lexer_for_filename,
)
from pygments.token import Generic, Name, Whitespace

from robotframeworklexer import RobotFrameworkLexer
from robotframeworklexer.robotframework import (
    RobotFrameworkLexer as StandaloneLexer,
)

EXAMPLES = Path(__file__).parent / 'examplefiles' / 'robotframework'


def test_alias_robot_resolves_to_plugin():
    assert type(get_lexer_by_name('robot')) is RobotFrameworkLexer


def test_filenames_resolve_to_plugin():
    assert type(get_lexer_for_filename('x.resource')) is RobotFrameworkLexer
    assert type(get_lexer_for_filename('x.robot')) is RobotFrameworkLexer
    assert type(get_lexer_for_filename('dir/__init__.robot')) is RobotFrameworkLexer


def test_guess_lexer_for_filename_returns_plugin():
    text = '*** Test Cases ***\nExample\n    Log    Hello\n'
    for name in ('x.robot', 'x.resource'):
        assert type(guess_lexer_for_filename(name, text)) is RobotFrameworkLexer
    # Pygments' built-in lexer also claims *.robot and *.resource. Without
    # a header both score 0, and the plugin wins by its priority.
    for text in ('Log    x\n', ''):
        assert type(guess_lexer_for_filename('x.robot', text)) is RobotFrameworkLexer


def test_metadata():
    assert RobotFrameworkLexer.aliases == ['robot', 'robotframework']
    assert RobotFrameworkLexer.filenames == ['*.robot', '*.resource']


def test_standalone_lexer_never_claims_robot_alias():
    # Pygments resolves names to built-in lexers before plugins. If the
    # copy in Pygments registered 'robot', the plugin would be unreachable
    # by that name.
    assert StandaloneLexer.aliases == ['robotframework']


def test_plugin_reachable_when_standalone_lexer_is_built_in(monkeypatch):
    # Simulate the upstream state: the standalone lexer registered in
    # Pygments' built-in mapping, replacing today's built-in entry.
    entry = (
        'robotframeworklexer.robotframework',
        StandaloneLexer.name,
        tuple(StandaloneLexer.aliases),
        tuple(StandaloneLexer.filenames),
        tuple(StandaloneLexer.mimetypes),
    )
    monkeypatch.setitem(_mapping.LEXERS, 'RobotFrameworkLexer', entry)
    # Earlier tests may have cached today's built-in class under the name.
    monkeypatch.setitem(
        pygments.lexers._lexer_cache, StandaloneLexer.name, StandaloneLexer
    )
    assert type(get_lexer_by_name('robot')) is RobotFrameworkLexer
    assert type(get_lexer_by_name('robotframework')) is StandaloneLexer


def test_user_options_not_overridden():
    assert RobotFrameworkLexer(tabsize=8).tabsize == 8
    assert RobotFrameworkLexer().tabsize == 0


ROUND_TRIP = [
    '',
    '\n',
    'no header\n  Log    x',
    (
        '*** Settings ***\nLibrary    L    AS    N\n\n*** Test Cases ***\nT\n'
        '    [Tags]    a    # c\n    ${x} =    Given Kw    ${{ 1 }}\n'
        '    ...    more\n'
    ),
    '| *** Keywords *** |\n| Kw | [Arguments] | ${a} |\n|    | Log | ${a} |  \n',
    '*** Variables ***\r\n${X}    1\r\n@{L}    a    b\r\n\x0c\u2028 \t\n',
    '\ufeff*** Test Cases ***\nT\n    IF    $x    Log    y    ELSE    No\n',
]


def test_round_trip_and_exact_indices():
    for text in ROUND_TRIP:
        tokens = RobotFrameworkLexer().get_tokens_unprocessed(text)
        assert isinstance(tokens, types.GeneratorType)
        index = 0
        for start, _, value in tokens:
            assert start == index
            assert value
            assert text[start : start + len(value)] == value
            index += len(value)
        assert index == len(text)


@pytest.mark.parametrize(
    ('text', 'score'),
    [
        ('*** Test Cases ***\n', 0.9),
        ('*** Settings ***\nLibrary    X\n', 0.9),
        ('***Keywords***\n', 0.9),
        ('*** settings\n', 0.9),
        ('*** Tasks ***    # comment\n', 0.9),
        ('*** Variables ***\t\n', 0.9),
        ('| *** Settings *** |\n| Library | X |\n', 0.9),
        ('|  *** Test Cases ***  |  |\n', 0.9),
        ('Intro\n\n*** Comments ***\n', 0.9),
        ('*Setting*\n', 0.3),
        ('* Test Cases *\n', 0.3),
        ('** Keywords **\n', 0.3),
        ('Some text\n', 0.0),
        ('*Settings  Value\n', 0.3),
        ('*Setting\n', 0.0),
        # Markdown and other prose.
        ('# Notes\n\n* Tasks for today\n', 0.0),
        ('* Tasks\n* Keywords\n', 0.0),
        ('*Variables in python*\n', 0.0),
        ('**Settings** are explained below.\n', 0.0),
        ('*** Settings are explained below ***\n', 0.0),
        ('Text *** Settings ***\n', 0.0),
        # Localized files.
        ('Language: German\n\n*** Einstellungen ***\n', 0.9),
        ('language: fi\n***Asetukset***\n', 0.9),
        ('*** Einstellungen ***\n', 0.0),
        ('Language: German\n', 0.0),
        # Windows line ends and a byte order mark.
        ('*** Settings ***\r\nLibrary    X\r\n', 0.9),
        ('*Setting*\r\n', 0.3),
        ('Language: German\r\n\r\n*** Einstellungen ***\r\n', 0.9),
        ('\ufeff*** Keywords ***\nK\n', 0.9),
        ('\ufeffLanguage: German\n*** Einstellungen ***\n', 0.9),
    ],
)
def test_analyse_text(text, score):
    assert RobotFrameworkLexer.analyse_text(text) == score


def test_bom_in_decoded_bytes_is_no_data():
    # Pygments keeps the BOM of bytes it decodes by guessing the encoding.
    text = '*** Settings ***\nLibrary    OperatingSystem\n'.encode('utf-8-sig')
    tokens = list(get_lexer_by_name('robot').get_tokens(text))
    assert tokens[:2] == [(Whitespace, '\ufeff'), (Generic.Heading, '*** Settings ***')]


def test_analyse_text_on_example_files():
    for path in EXAMPLES.glob('*.robot'):
        text = path.read_text(encoding='utf-8')
        assert RobotFrameworkLexer.analyse_text(text) == 0.9, path.name


def test_analyse_text_is_linear():
    text = (
        'Language: x\n*** Settings'
        + ' ' * 100_000
        + 'x\n'
        + '* Tasks ' * 20_000
        + '\n***'
        + 'x' * 100_000
    )
    start = time.process_time()
    RobotFrameworkLexer.analyse_text(text)
    assert time.process_time() - start < 0.5


IMPORT_TIMER = """
import time
import pygments.lexer, pygments.lexers.python, pygments.token
start = time.perf_counter()
import robotframeworklexer
print(time.perf_counter() - start)
"""


def test_module_imports_quickly():
    # Pygments' own modules are imported first: only this module counts.
    root = Path(__file__).parent.parent
    times = [
        float(
            subprocess.run(
                [sys.executable, '-c', IMPORT_TIMER],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
            ).stdout
        )
        for _ in range(3)
    ]
    # Generous for slow machines; importing Robot Framework takes far longer.
    assert min(times) < 0.050, times


def joined(lexer, text):
    return ''.join(value for _, value in lexer.get_tokens(text))


def test_lexer_options_like_pygments():
    # The assertions of Pygments' test_basic_api.test_lexer_options,
    # including the ensurenl=False ones it exempts the old lexer from.
    lexer = RobotFrameworkLexer(stripnl=False)
    assert joined(lexer, 'a\nb') == 'a\nb\n'
    assert joined(lexer, '\n\n\n') == '\n\n\n'
    lexer = RobotFrameworkLexer(stripall=True)
    assert joined(lexer, '   \n  b\n\n\n') == 'b\n'
    lexer = RobotFrameworkLexer(ensurenl=False)
    assert joined(lexer, 'a\nb') == 'a\nb'
    lexer = RobotFrameworkLexer(ensurenl=False, stripall=True)
    assert joined(lexer, 'a\nb\n\n') == 'a\nb'


@pytest.mark.parametrize('text', ROUND_TRIP[1:])
def test_ensurenl_false_keeps_text(text):
    text = text.lstrip('﻿')
    lexer = RobotFrameworkLexer(ensurenl=False, stripnl=False)
    assert joined(lexer, text) == text.replace('\r\n', '\n').replace('\r', '\n')


@pytest.mark.parametrize(
    'char', ['\r', '\v', '\f', '\x1c', '\x1d', '\x1e', '\x85', '\u2028', '\u2029']
)
def test_line_breaks_like_rf(char):
    # RF splits data into lines with str.splitlines, so these characters
    # end a line, as a newline does.
    get_tokens = pytest.importorskip('robot.api').get_tokens
    text = f'*** Test Cases ***\nT\n    Log    a{char}    Log    b\n'
    rf_keywords = [
        token.value
        for token in get_tokens(text, data_only=True)
        if token.type == 'KEYWORD'
    ]
    keywords = [
        value
        for _, token_type, value in RobotFrameworkLexer().get_tokens_unprocessed(text)
        if token_type is Name.Function
    ]
    assert keywords == rf_keywords == ['Log', 'Log']
