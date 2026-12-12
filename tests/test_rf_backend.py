"""The plugin's hybrid lexer and its RF backend."""

from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import pytest
from pygments.lexers import get_lexer_by_name
from pygments.token import Error
from pygments.util import OptionError

from robotframeworklexer import RobotFrameworkLexer, _rf_backend
from robotframeworklexer.robotframework import (
    RobotFrameworkLexer as StandaloneLexer,
)
from robotframeworklexer.robotframework import _Classifier, _split_statements
from util import T

robot_api = pytest.importorskip('robot.api')
robot_version = pytest.importorskip('robot.version')

#: For tests that lex with Robot Framework: the installed one may be older
#: than the RF backend supports, and then the native backend is used.
needs_rf_backend = pytest.mark.skipif(
    not _rf_backend.is_supported(robot_version.VERSION),
    reason='Robot Framework is older than the RF backend supports',
)

BACKENDS = ('auto', 'robot')
MARKER_MODULE = '''\
from pathlib import Path
Path({marker!r}).write_text('imported')
from robot.conf.languages import Language
class Custom(Language):
    """Custom"""
    settings_header = 'Asetukset'
'''


def tokens(text, backend):
    return list(RobotFrameworkLexer(backend=backend).get_tokens_unprocessed(text))


def native_tokens(text):
    return list(StandaloneLexer().get_tokens_unprocessed(text))


def rf_statements(text):
    statements = _split_statements(text)
    classifier = _Classifier()
    classifier.classify(statements)
    return _rf_backend.rf_statements(text, statements, classifier)


@pytest.fixture
def no_robot(monkeypatch):
    """The RF backend as if Robot Framework were not installed."""
    monkeypatch.setattr(_rf_backend, '_robot_lexer', lambda: None)


@pytest.fixture
def robot_lexer(monkeypatch):
    """Replace Robot Framework's lexer with the function given."""

    def replace(lex):
        monkeypatch.setattr(_rf_backend, '_robot_lexer', lambda: lex)

    return replace


# Options


def test_backend_option():
    assert RobotFrameworkLexer().backend == 'auto'
    for backend in ('auto', 'native', 'robot'):
        assert RobotFrameworkLexer(backend=backend).backend == backend
        lexer = get_lexer_by_name('robot', backend=backend)
        assert type(lexer) is RobotFrameworkLexer
        assert lexer.backend == backend
    with pytest.raises(OptionError):
        RobotFrameworkLexer(backend='rf')


def test_metadata_is_the_standalone_lexers():
    # Only the aliases differ: the plugin adds 'robot'.
    for name in ('name', 'url', 'filenames', 'mimetypes', 'version_added'):
        assert getattr(RobotFrameworkLexer, name) == getattr(StandaloneLexer, name)
    text = '*** Test Cases ***\n'
    assert (
        RobotFrameworkLexer.analyse_text(text)
        == StandaloneLexer.analyse_text(text)
        == 0.9
    )


def test_native_backend_does_not_use_robot(robot_lexer):
    def fail(text, kind):
        raise AssertionError('RF lexer used')

    robot_lexer(fail)
    text = '*** Test Cases ***\nT\n    Log    x\n'
    assert tokens(text, 'native') == native_tokens(text)


@needs_rf_backend
def test_rf_backend_is_used():
    text = '*** Test Cases ***\nT\n    Log    x\n'
    statements = rf_statements(text)
    assert statements is not None
    assert [(p.type, p.value) for p in statements[-1] if p.value.strip()] == [
        (T.KEYWORD, 'Log'),
        (T.ARGUMENT, 'x'),
    ]


# Fallback


@pytest.mark.skipif(
    _rf_backend.is_supported(robot_version.VERSION),
    reason='Robot Framework is new enough for the RF backend',
)
def test_falls_back_with_too_old_robot_framework():
    text = '*** Test Cases ***\nT\n    Log    x\n'
    assert rf_statements(text) is None
    for backend in BACKENDS:
        assert tokens(text, backend) == native_tokens(text)


@pytest.mark.parametrize('backend', BACKENDS)
def test_falls_back_without_robot(no_robot, backend):
    text = '*** Test Cases ***\nT\n    Log    x\n'
    assert tokens(text, backend) == native_tokens(text)


@pytest.mark.parametrize(
    ('version', 'supported'),
    [
        ('7.2', True),
        ('7.2.1', True),
        ('7.5.2.dev1', True),
        ('8.0b1', True),
        ('7.1.1', False),
        ('7.0', False),
        ('6.1.1', False),
        ('', False),
        ('x', False),
    ],
)
def test_supported_versions(version, supported):
    assert _rf_backend.is_supported(version) is supported


def test_too_old_robot_is_not_used(monkeypatch):
    monkeypatch.setattr(robot_version, 'VERSION', '7.1.1')
    _rf_backend._robot_lexer.cache_clear()
    try:
        assert _rf_backend._robot_lexer() is None
        assert rf_statements('*** Test Cases ***\nT\n') is None
    finally:
        _rf_backend._robot_lexer.cache_clear()


@pytest.mark.parametrize('backend', BACKENDS)
def test_falls_back_when_robot_raises(robot_lexer, backend):
    def fail(text, kind):
        raise RecursionError

    robot_lexer(fail)
    text = '*** Test Cases ***\nT\n    Log    x\n'
    assert tokens(text, backend) == native_tokens(text)


@pytest.mark.parametrize(
    'values',
    [
        ['*** Test Cases ***\n'],  # too short
        ['*** Test Cases ***\n', 'T\n', 'extra'],  # too long
        ['*** Test Cases ***\n', 'X\n'],  # different text
    ],
)
def test_falls_back_when_tokens_do_not_cover_the_text(robot_lexer, values):
    robot_lexer(
        lambda text, kind: [robot_api.Token(T.COMMENT, value) for value in values]
    )
    text = '*** Test Cases ***\nT\n'
    assert rf_statements(text) is None
    assert tokens(text, 'robot') == native_tokens(text)


def test_unknown_rf_token_types_are_rendered_as_text(robot_lexer):
    robot_lexer(lambda text, kind: [robot_api.Token('NEW TYPE', text)])
    text = '*** Test Cases ***\n'
    assert [value for _, _, value in tokens(text, 'robot')] == [text]


def test_tokens_without_type_fall_back(robot_lexer):
    robot_lexer(lambda text, kind: [robot_api.Token(None, text)])
    text = '*** Test Cases ***\n'
    assert rf_statements(text) is None


def test_bom_falls_back():
    # Pygments' get_tokens removes it; get_tokens_unprocessed does not.
    text = '\ufeff*** Test Cases ***\nT\n    Log    x\n'
    assert rf_statements(text) is None
    assert tokens(text, 'robot') == native_tokens(text)


@needs_rf_backend
def test_crlf_is_kept():
    text = '*** Test Cases ***\r\nT\r\n    Log    x  \r\n\r\n'
    assert rf_statements(text) is not None
    result = tokens(text, 'robot')
    assert ''.join(value for _, _, value in result) == text
    assert result == native_tokens(text)


# Snippet mode


@needs_rf_backend
@pytest.mark.parametrize(
    'text',
    [
        'Log    x\n',
        'Log    x',
        '\n  Log    x\n\n# comment\n...    y\n',
        '| Log | x |\n| | Log | y |\n',
        'IF    $x    Log    x\nFOR    ${i}    IN    1    2\n    Log    ${i}\nEND\n',
        '[Arguments]    ${a}\n[Setup]    Log    x\nRETURN    ${a}\n',
        'Log    a\r\nLog    b\r\n',
        # Test-only settings are errors in both backends: a snippet is a keyword body.
        '[Template]    Log\n    a\n',
        '[Metadata]    Owner    QA\nLog    x\n',
    ],
)
def test_snippets(text):
    assert rf_statements(text) is not None
    assert tokens(text, 'robot') == native_tokens(text)


def test_snippet_continuing_before_any_statement_falls_back():
    # RF would continue the fake keyword's name with it.
    text = '...    x\n'
    assert rf_statements(text) is None
    assert tokens(text, 'robot') == native_tokens(text)


# Security: text never makes Robot Framework touch files or import code.


@pytest.fixture
def marker_module(tmp_path):
    """A language module that creates ``marker`` when it is imported."""
    marker = tmp_path / 'marker'
    module = tmp_path / 'custom_lang.py'
    module.write_text(MARKER_MODULE.format(marker=str(marker)), encoding='utf-8')
    return module, marker


def language_files(module):
    """Texts naming ``module`` as their language in every way RF accepts."""
    data = '\n*** Asetukset ***\nDocumentation    x\n'
    yield f'Language: {module}{data}'  # path
    yield f'language:    {module}{data}'
    yield f'Language: {module.name}{data}'  # relative path
    yield f'Language: {module.stem}{data}'  # module name
    yield f'Language: {module.stem}\n...    \n{data}'  # continued value
    # Behind a built-in language and on a continuation line.
    yield f'Language: Finnish\nLanguage: {module.stem}{data}'
    yield f'Language:\n...    {module.stem}{data}'


def test_robot_would_import_the_marker_module(marker_module, tmp_path, monkeypatch):
    # Without the guards RF imports the module: the test below is real.
    module, marker = marker_module
    monkeypatch.syspath_prepend(str(tmp_path))
    text = next(language_files(module))
    list(robot_api.get_tokens(io.StringIO(text)))
    assert marker.exists()
    sys.modules.pop(module.stem, None)


@pytest.mark.parametrize('backend', BACKENDS)
def test_language_modules_are_never_imported(
    marker_module, tmp_path, monkeypatch, backend
):
    module, marker = marker_module
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.chdir(tmp_path)
    for text in language_files(module):
        result = tokens(text, backend)
        assert ''.join(value for _, _, value in result) == text
        assert not marker.exists(), text
    assert module.stem not in sys.modules


@needs_rf_backend
def test_rf_backend_itself_refuses_language_modules(
    marker_module, tmp_path, monkeypatch
):
    # Even if the native classifier missed a Language: line, the languages
    # given to RF accept built-in languages only.
    module, marker = marker_module
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.chdir(tmp_path)
    for text in language_files(module):
        statements = _rf_backend.statements_with_errors(text)
        assert statements is not None
        errors = [error for _, error in statements if error]
        assert any('Invalid language configuration' in error for error in errors), text
        assert not marker.exists(), text


@needs_rf_backend
def test_built_in_language_names_never_import_files(tmp_path, monkeypatch):
    # RF imports a file or directory named like the language if one exists
    # in the working directory, before looking at its own languages.
    marker = tmp_path / 'marker'
    package = tmp_path / 'fi'
    package.mkdir()
    (package / '__init__.py').write_text(
        MARKER_MODULE.format(marker=str(marker)), encoding='utf-8'
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.chdir(tmp_path)
    text = 'Language: fi\n\n*** Asetukset ***\nDokumentaatio    x\n'
    for backend in BACKENDS:
        result = tokens(text, backend)
        assert not [token for _, token, _ in result if token in Error]
    statements = _rf_backend.statements_with_errors(text)
    assert statements is not None
    assert not any(e for _, e in statements)
    assert not marker.exists()


@pytest.mark.parametrize('backend', BACKENDS)
def test_one_line_text_naming_a_file_is_not_read(tmp_path, backend):
    path = tmp_path / 'secret.robot'
    path.write_text('*** Test Cases ***\nSecret\n', encoding='utf-8')
    for text in (str(path), path.as_uri()):
        result = tokens(text, backend)
        assert ''.join(value for _, _, value in result) == text


@needs_rf_backend
@pytest.mark.skipif(
    sys.platform == 'win32', reason='Windows file names cannot contain "*"'
)
def test_one_line_text_is_lexed_not_read_as_a_path(tmp_path, monkeypatch):
    # Robot Framework reads a one-line str as a path: the text must reach
    # it as a StringIO, also when a file of that name exists.
    monkeypatch.chdir(tmp_path)
    text = '*** Keywords ***'
    (tmp_path / text).write_text(
        '*** Keywords ***\nSecret\n    Log    x\n', encoding='utf-8'
    )
    statements = _rf_backend.statements_with_errors(text)
    assert statements is not None
    assert ''.join(piece.value for pieces, _ in statements for piece in pieces) == text


IMPORT_CHECK = """
import sys
import robotframeworklexer
from robotframeworklexer import RobotFrameworkLexer
RobotFrameworkLexer(backend='native').get_tokens('Log    x')
list(RobotFrameworkLexer(backend='native').get_tokens('Log    x'))
print(sorted(name for name in sys.modules if name.split('.')[0] == 'robot'))
"""


def test_importing_the_plugin_does_not_import_robot():
    root = Path(__file__).parent.parent
    result = subprocess.run(
        [sys.executable, '-c', IMPORT_CHECK],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    assert result.stdout.strip() == '[]'
