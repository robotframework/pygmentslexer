"""The release tasks of ``tasks.py`` against the real package module."""

from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent


@pytest.fixture
def tasks(monkeypatch, tmp_path):
    """``tasks.py`` with ``MODULE`` a copy of the package's ``__init__.py``."""
    pytest.importorskip('invoke')
    monkeypatch.syspath_prepend(str(ROOT))  # tasks.py imports upstream.py
    monkeypatch.chdir(ROOT)  # tasks.py changes to it, this restores the old one
    spec = importlib.util.spec_from_file_location('tasks', ROOT / 'tasks.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.MODULE = tmp_path / '__init__.py'
    shutil.copyfile(ROOT / 'robotframeworklexer' / '__init__.py', module.MODULE)
    return module


def test_version_is_found(tasks):
    assert tasks._version()


def test_set_version(tasks):
    tasks.set_version.body(None, '2.0')  # the function behind the task
    assert tasks._version() == '2.0'
    assert '__version__ = "2.0"\n' in tasks.MODULE.read_text(encoding='utf-8')
