"""Copying the standalone lexer into Pygments and comparing it with Pygments.

The standalone lexer ``robotframeworklexer/robotframework.py`` and its data
``robotframeworklexer/_robotframework_builtins.py`` become
``pygments/lexers/robotframework.py`` and
``pygments/lexers/_robotframework_builtins.py``; the golden files have the
same paths in both repositories. Everything is copied byte for byte except
for one transformation, ``relicense``: it replaces the ``:copyright:`` and
``:license:`` lines that end the module docstrings with the other
repository's lines. Should both repositories use the same lines, it changes
nothing.

Used by ``invoke upstream`` and ``invoke upstream-drift``; standard library
only.
"""

from __future__ import annotations

import difflib
import shutil
import urllib.error
import urllib.request
from collections.abc import Callable
from http import HTTPStatus
from pathlib import Path

ROOT = Path(__file__).resolve().parent
#: Module in this repository -> its path in a Pygments checkout.
MODULES = {
    'robotframeworklexer/robotframework.py': 'pygments/lexers/robotframework.py',
    'robotframeworklexer/_robotframework_builtins.py': 'pygments/lexers/_robotframework_builtins.py',
}
#: Directories of golden files, the same in both repositories.
GOLDEN_DIRS = ('tests/examplefiles/robotframework', 'tests/snippets/robotframework')
#: The license lines that end the module docstrings, by repository.
LICENSE_LINES = {
    'plugin': (
        '    :copyright: Copyright 2012-2015 Nokia Networks and 2016- '
        'Robot\n'
        '        Framework Foundation, see LICENSE.txt.\n'
        '    :license: BSD, see LICENSE.txt for details.\n'
    ),
    'pygments': (
        '    :copyright: Copyright 2006-present by the Pygments '
        'team, see AUTHORS.\n'
        '    :license: BSD, see LICENSE for details.\n'
    ),
}
PYGMENTS_RAW_URL = 'https://raw.githubusercontent.com/pygments/pygments/master/'
#: Only the new lexer imports the generated data; the old one has none.
NEW_LEXER_MARKER = '_robotframework_builtins'


def relicense(source: str, target: str) -> str:
    """``source`` with the license lines of ``target`` (``'plugin'`` or
    ``'pygments'``).

    The license lines are everything from the first line starting with
    ``    :copyright:`` to the end of the module docstring, which must open
    the module. Raises ``ValueError`` if there are none.
    """
    if not source.startswith('"""\n'):
        raise ValueError('The module does not start with a docstring.')
    end = source.find('"""', 4)
    start = source.find('\n    :copyright:', 0, end) + 1
    if end < 0 or start == 0:
        raise ValueError('The module docstring has no license lines.')
    return source[:start] + LICENSE_LINES[target] + source[end:]


def copy_to_pygments(pygments: Path) -> list[Path]:
    """Copy the modules and the golden files into the Pygments checkout
    ``pygments``; return the files written."""
    if not (pygments / 'pygments' / 'lexers').is_dir():
        raise ValueError(f'{pygments} is not a Pygments checkout.')
    written = []
    for ours, theirs in MODULES.items():
        target = pygments / theirs
        _write(target, relicense(_read(ROOT / ours), 'pygments'))
        written.append(target)
    for directory in GOLDEN_DIRS:
        (pygments / directory).mkdir(parents=True, exist_ok=True)
        for path in sorted((ROOT / directory).iterdir()):
            if path.is_file() and not path.name.startswith('.'):  # no .DS_Store
                target = pygments / directory / path.name
                shutil.copyfile(path, target)
                written.append(target)
    return written


def fetch_from_pygments(path: str) -> str | None:
    """The file ``path`` on Pygments' master branch, or None if it does
    not exist."""
    try:
        with urllib.request.urlopen(PYGMENTS_RAW_URL + path, timeout=30) as response:
            content: bytes = response.read()
            return content.decode('utf-8')
    except urllib.error.HTTPError as error:
        if error.code == HTTPStatus.NOT_FOUND:
            return None
        raise


def drift(fetch: Callable[[str], str | None] = fetch_from_pygments) -> tuple[bool, str]:
    """Compare the modules with Pygments' master; ``(differ, report)``.

    The new lexer is not in Pygments yet as long as Pygments has no
    ``robotframework.py`` that uses ``_robotframework_builtins``; that is
    reported but is no difference.
    """
    sources = {ours: fetch(theirs) for ours, theirs in MODULES.items()}
    lexer = sources['robotframeworklexer/robotframework.py']
    if lexer is None or NEW_LEXER_MARKER not in lexer:
        return False, (
            'Not upstream yet: Pygments master still has the old Robot Framework lexer.'
        )
    reports = []
    for ours, theirs in sources.items():
        if theirs is None:
            reports.append(f'{MODULES[ours]}: missing in Pygments.')
            continue
        diff = ''.join(
            difflib.unified_diff(
                _read(ROOT / ours).splitlines(True),
                relicense(theirs, 'plugin').splitlines(True),
                ours,
                f'pygments/master/{MODULES[ours]}',
            )
        )
        if diff:
            reports.append(diff)
    if not reports:
        return False, 'No drift: Pygments master has the same modules.'
    return True, '\n'.join(reports)


def _read(path: Path) -> str:
    with path.open(encoding='utf-8', newline='') as file:
        return file.read()


def _write(path: Path, text: str) -> None:
    with path.open('w', encoding='utf-8', newline='') as file:
        file.write(text)
