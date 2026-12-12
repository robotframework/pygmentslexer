"""Golden-file collection and shared fixtures."""

from __future__ import annotations

import difflib
from pathlib import Path

import pytest
from pygments.token import Error

from robotframeworklexer.robotframework import RobotFrameworkLexer

TESTS = Path(__file__).parent
EXAMPLES = TESTS / 'examplefiles' / 'robotframework'
SNIPPETS = TESTS / 'snippets' / 'robotframework'
INPUT_MARK = '---input---\n'
TOKENS_MARK = '---tokens---\n'


def pytest_addoption(parser):
    parser.addoption(
        '--update-goldens',
        action='store_true',
        default=False,
        help='rewrite golden files from current lexer output',
    )


def render_tokens(text):
    """Format tokens one per line, as Pygments' golden files do."""
    lines = []
    tokens = list(RobotFrameworkLexer().get_tokens(text))
    for tok, val in tokens:
        lines.append(f'{val!r:<13} {str(tok)[6:]}')
        if val.endswith('\n'):
            lines.append('')
    return '\n'.join(lines).rstrip('\n') + '\n', tokens


def pytest_collect_file(parent, file_path):
    if file_path.suffix == '.robot' and file_path.parent == EXAMPLES:
        return GoldenFile.from_parent(parent, path=file_path, kind='example')
    if file_path.suffix == '.txt' and file_path.parent == SNIPPETS:
        return GoldenFile.from_parent(parent, path=file_path, kind='snippet')
    return None


class GoldenFile(pytest.File):
    def __init__(self, *args, kind, **kwargs):
        super().__init__(*args, **kwargs)
        self.kind = kind

    def collect(self):
        yield GoldenItem.from_parent(self, name=self.path.name, kind=self.kind)


class GoldenItem(pytest.Item):
    def __init__(self, *args, kind, **kwargs):
        super().__init__(*args, **kwargs)
        self.kind = kind

    def runtest(self):
        update = self.config.getoption('--update-goldens')
        path = self.path
        raw = _read(path)
        if self.kind == 'example':
            text = raw
            golden = path.with_name(path.name + '.output')
            actual, tokens = render_tokens(text)
            if any(tok is Error or tok in Error for tok, _ in tokens):
                raise GoldenError('Error tokens are not allowed in example files.')
            self._compare(golden, actual, update)
        else:
            if not raw.startswith(INPUT_MARK) or TOKENS_MARK not in raw:
                raise GoldenError(
                    'Snippet needs ---input--- and ---tokens--- sections.'
                )
            body = raw[len(INPUT_MARK) :]
            text, expected = body.split(TOKENS_MARK, 1)
            actual, _ = render_tokens(text)
            if update:
                _write(path, INPUT_MARK + text + TOKENS_MARK + actual)
            elif actual != expected:
                raise GoldenError(_diff(expected, actual))

    def _compare(self, golden, actual, update):
        if update:
            _write(golden, actual)
            return
        if not golden.exists():
            raise GoldenError(f'Missing {golden.name}; run with --update-goldens.')
        expected = _read(golden)
        if expected != actual:
            raise GoldenError(_diff(expected, actual))

    def repr_failure(self, excinfo, style=None):
        if isinstance(excinfo.value, GoldenError):
            return str(excinfo.value)
        return super().repr_failure(excinfo, style)

    def reportinfo(self):
        return self.path, None, self.name


class GoldenError(Exception):
    pass


def _read(path):
    with Path(path).open(encoding='utf-8', newline='') as f:
        return f.read()


def _write(path, text):
    with Path(path).open('w', encoding='utf-8', newline='') as f:
        f.write(text)


def _diff(expected, actual):
    return ''.join(
        difflib.unified_diff(
            expected.splitlines(True), actual.splitlines(True), 'expected', 'actual'
        )
    )
