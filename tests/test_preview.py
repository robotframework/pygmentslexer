"""The HTML preview of the golden files (``preview.py``)."""

from __future__ import annotations

import html
import importlib.util
from pathlib import Path

ROOT = Path(__file__).parent.parent
_spec = importlib.util.spec_from_file_location('preview', ROOT / 'preview.py')
preview = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(preview)


def test_preview_shows_every_golden_input_with_both_backends(tmp_path):
    content = preview.build(tmp_path).read_text(encoding='utf-8')
    inputs = preview.golden_inputs()
    for name, _ in inputs:
        assert f'>{html.escape(name)}</option>' in content
    blocks = content.count('<div class="highlight">')
    assert blocks == len(inputs) * len(preview.BACKENDS)
