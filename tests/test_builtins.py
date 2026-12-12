"""The generated language data matches the installed Robot Framework."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from robotframeworklexer import _robotframework_builtins as _builtins

robot_version = pytest.importorskip('robot.version')


def test_generated_data_matches_robot_framework(tmp_path):
    generated = _builtins.ROBOT_FRAMEWORK_VERSION
    installed = robot_version.VERSION
    if installed != generated:
        pytest.skip(
            f'The data was generated from Robot Framework {generated}, but {installed} is installed.'
        )
    module = Path(_builtins.__file__)
    copy = tmp_path / module.name
    shutil.copyfile(module, copy)
    subprocess.run([sys.executable, '-I', str(copy)], check=True, capture_output=True)
    assert copy.read_text(encoding='utf-8') == module.read_text(encoding='utf-8')
