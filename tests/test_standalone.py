"""The standalone lexer can be copied into Pygments unchanged."""

import ast
import sys
from pathlib import Path

import pytest

from robotframeworklexer import robotframework

MODULES = Path(robotframework.__file__).parent
STANDALONE = (MODULES / 'robotframework.py', MODULES / '_robotframework_builtins.py')
#: The only relative import: the generated data, a sibling module in
#: Pygments too.
DATA_MODULE = '_robotframework_builtins'


def imports(path):
    """``(level, module)`` of every import in ``path``, also nested ones."""
    tree = ast.parse(path.read_text(encoding='utf-8'))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield 0, alias.name
        elif isinstance(node, ast.ImportFrom):
            yield node.level, node.module or ''


def test_standalone_lexer_imports_only_stdlib_pygments_and_its_data():
    stdlib = getattr(sys, 'stdlib_module_names', None)
    if stdlib is None:
        pytest.skip('sys.stdlib_module_names needs Python 3.10')
    for level, module in imports(STANDALONE[0]):
        if level:
            assert (level, module) == (1, DATA_MODULE)
        else:
            assert module.split('.')[0] in {*stdlib, 'pygments'}, module


def test_generated_data_imports_robot_only_when_regenerating():
    # The data module imports Robot Framework in its `__main__` block,
    # which Pygments never runs. Everything else is stdlib.
    tree = ast.parse(STANDALONE[1].read_text(encoding='utf-8'))
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            pytest.fail(f'top-level import in {STANDALONE[1].name}')


def test_standalone_lexer_never_imports_robot():
    for level, module in imports(STANDALONE[0]):
        assert not (level == 0 and module.split('.')[0] == 'robot')


def test_statements_hook_is_the_only_input_of_the_renderer():
    class Fixed(robotframework.RobotFrameworkLexer):
        def _statements(self, text):
            piece = robotframework._Piece('KEYWORD', text, 0)
            return [[piece]], robotframework._language_names(())[2]

    tokens = list(Fixed().get_tokens_unprocessed('Given Log'))
    assert [value for _, _, value in tokens] == ['Given ', 'Log']
