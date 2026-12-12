"""Pygments lexer for Robot Framework data.

The plugin's lexer is the standalone lexer of ``robotframework`` (written
to be copied unchanged into Pygments as ``pygments.lexers.robotframework``,
with its generated data in ``_robotframework_builtins``) with one
addition: if Robot Framework is installed, its own lexer types the pieces
of the text (the RF backend, see ``_rf_backend``) instead of the native
splitter and classifier. Both produce RF token types, which the standalone
lexer's renderer turns into Pygments tokens.
"""

from __future__ import annotations

import re
from typing import Any, ClassVar

from pygments.util import get_choice_opt

from robotframeworklexer import _rf_backend
from robotframeworklexer.robotframework import (
    RobotFrameworkLexer as StandaloneLexer,
)
from robotframeworklexer.robotframework import (
    _Classifier,
    _split_statements,
    _Statement,
)

__version__ = '2.0.0.dev1'
__all__ = ['RobotFrameworkLexer']

#: Values of the ``backend`` option.
BACKENDS = ['auto', 'native', 'robot']


class RobotFrameworkLexer(StandaloneLexer):
    """For `Robot Framework <https://robotframework.org>`_ data.

    Additional options accepted:

    `backend`
        ``'auto'`` (default) uses Robot Framework's own lexer if Robot
        Framework 7.2 or newer is installed, and the lexer's native
        classification otherwise. ``'robot'`` asks for Robot Framework's
        lexer, but falls back the same way: a lexer never fails. Text
        whose ``Language:`` line names a language that is not built into
        Robot Framework always uses the native classification, so that no
        language module is imported. ``'native'`` never uses Robot
        Framework.
    """

    # Only the plugin registers 'robot'. Pygments prefers its built-in
    # lexers when looking up a name, so the standalone lexer must never
    # claim 'robot' upstream, or this plugin could no longer be selected.
    aliases: ClassVar[list[str]] = ['robot', 'robotframework']
    # Both lexers claim *.robot and *.resource. When analyse_text cannot
    # decide, as for a text without headers, the higher priority makes
    # guess_lexer_for_filename choose the plugin, not a random one.
    priority = 0.1

    def __init__(self, **options: Any) -> None:
        super().__init__(**options)
        self.backend = get_choice_opt(options, 'backend', BACKENDS, 'auto')

    def _statements(self, text: str) -> tuple[list[_Statement], re.Pattern[str]]:
        if self.backend == 'native':
            return super()._statements(text)
        # The native classifier decides the modes and the languages also
        # for the RF backend, and is the fallback.
        statements = _split_statements(text)
        classifier = _Classifier()
        classifier.classify(statements)
        rf_statements = _rf_backend.rf_statements(text, statements, classifier)
        if rf_statements is not None:
            statements = rf_statements
        return statements, classifier.bdd_prefix
