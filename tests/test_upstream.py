"""Copying the standalone lexer into Pygments (``upstream.py``), offline."""

import importlib.util

import pytest

from util import TESTS

ROOT = TESTS.parent
_spec = importlib.util.spec_from_file_location('upstream', ROOT / 'upstream.py')
upstream = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(upstream)

OLD_PYGMENTS_LEXER = '''"""
    pygments.lexers.robotframework
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

    Lexer for Robot Framework.

    :copyright: Copyright 2006-present by the Pygments team, see AUTHORS.
    :license: BSD, see LICENSE for details.
"""

#  Copyright 2012 Nokia Siemens Networks Oyj
import re
'''


def module_sources():
    return {ours: upstream._read(ROOT / ours) for ours in upstream.MODULES}


def changed_lines(a, b):
    return [line for line in a.splitlines() if line not in b.splitlines()]


@pytest.mark.parametrize('ours', list(upstream.MODULES))
def test_relicense_changes_only_the_license_lines(ours):
    source = module_sources()[ours]
    pygments = upstream.relicense(source, 'pygments')
    assert upstream.relicense(pygments, 'plugin') == source
    assert upstream.relicense(source, 'plugin') == source
    assert (
        changed_lines(source, pygments) == upstream.LICENSE_LINES['plugin'].splitlines()
    )
    assert (
        changed_lines(pygments, source)
        == upstream.LICENSE_LINES['pygments'].splitlines()
    )
    docstring_end = pygments.index('"""', 4)
    assert pygments[:docstring_end].endswith(upstream.LICENSE_LINES['pygments'])


def test_relicense_reads_pygments_headers():
    plugin = upstream.relicense(OLD_PYGMENTS_LEXER, 'plugin')
    assert 'see LICENSE.txt' in plugin
    assert 'Pygments team' not in plugin
    assert upstream.relicense(plugin, 'pygments') == OLD_PYGMENTS_LEXER


def test_relicense_with_the_same_license_changes_nothing(monkeypatch):
    lines = upstream.LICENSE_LINES['pygments']
    monkeypatch.setitem(upstream.LICENSE_LINES, 'plugin', lines)
    for source in module_sources().values():
        pygments = upstream.relicense(source, 'pygments')
        assert upstream.relicense(pygments, 'plugin') == pygments


@pytest.mark.parametrize(
    'source', ['import re\n', '"""Docstring."""\n', '"""\n    No license.\n"""\n']
)
def test_relicense_needs_license_lines(source):
    with pytest.raises(ValueError, match='The module'):
        upstream.relicense(source, 'pygments')


def test_copy_to_pygments(tmp_path):
    (tmp_path / 'pygments' / 'lexers').mkdir(parents=True)
    old_golden = tmp_path / 'tests' / 'snippets' / 'robotframework' / 'old.txt'
    old_golden.parent.mkdir(parents=True)
    old_golden.write_text('kept', encoding='utf-8')
    written = upstream.copy_to_pygments(tmp_path)
    for ours, theirs in upstream.MODULES.items():
        assert (tmp_path / theirs).read_bytes() == upstream.relicense(
            upstream._read(ROOT / ours), 'pygments'
        ).encode('utf-8')
    goldens = [
        path
        for directory in upstream.GOLDEN_DIRS
        for path in sorted((ROOT / directory).iterdir())
    ]
    assert len(written) == len(upstream.MODULES) + len(goldens)
    for path in goldens:
        copy = tmp_path / path.relative_to(ROOT)
        assert copy.read_bytes() == path.read_bytes()
    assert old_golden.read_text(encoding='utf-8') == 'kept'


def test_copy_to_pygments_needs_a_checkout(tmp_path):
    with pytest.raises(ValueError, match='is not a Pygments checkout'):
        upstream.copy_to_pygments(tmp_path)


def fetcher(files):
    return files.get


def pygments_files():
    return {
        theirs: upstream.relicense(upstream._read(ROOT / ours), 'pygments')
        for ours, theirs in upstream.MODULES.items()
    }


def test_drift_old_lexer_is_not_upstream_yet():
    differ, report = upstream.drift(
        fetcher({'pygments/lexers/robotframework.py': OLD_PYGMENTS_LEXER})
    )
    assert not differ
    assert report.startswith('Not upstream yet')


def test_drift_missing_lexer_is_not_upstream_yet():
    differ, report = upstream.drift(fetcher({}))
    assert not differ
    assert report.startswith('Not upstream yet')


def test_drift_same_modules():
    differ, report = upstream.drift(fetcher(pygments_files()))
    assert not differ
    assert report.startswith('No drift')


def test_drift_reports_differences():
    files = pygments_files()
    files['pygments/lexers/robotframework.py'] += '# changed in Pygments\n'
    del files['pygments/lexers/_robotframework_builtins.py']
    differ, report = upstream.drift(fetcher(files))
    assert differ
    assert '+# changed in Pygments' in report
    assert '_robotframework_builtins.py: missing in Pygments.' in report
