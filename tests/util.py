"""Helpers shared by the tests."""

import os
from pathlib import Path
from types import SimpleNamespace

from robotframeworklexer.robotframework import (
    _TOKEN_MAP,
    _Classifier,
    _split_statements,
)

#: The RF token types by name, such as ``T.FOR_SEPARATOR == 'FOR SEPARATOR'``,
#: also ``EOS``, which Robot Framework's lexer gives without text.
T = SimpleNamespace(
    **{rf_type.replace(' ', '_'): rf_type for rf_type in [*_TOKEN_MAP, 'EOS']}
)
TESTS = Path(__file__).parent
#: Robot Framework's own test data, for the differential tests.
RF_CORPUS = Path(
    os.environ.get(
        'RF_CORPUS', TESTS.parent.parent / 'robotframework' / 'atest' / 'testdata'
    )
)
#: Whether ``RF_CORPUS`` was set explicitly: then it must be complete.
RF_CORPUS_REQUIRED = 'RF_CORPUS' in os.environ
#: Robot Framework 7.5.1 has 742 data files; fewer than this means the
#: corpus is incomplete or not the right directory.
RF_CORPUS_MIN_FILES = 700


def data_tokens(text):
    """``(value, RF token type)`` of the classified, non-empty data tokens.

    Separators and EOLs are left out.
    """
    statements = _split_statements(text)
    _Classifier().classify(statements)
    return [
        (t.value, t.type)
        for s in statements
        for t in s
        if t.value and t.type not in (T.SEPARATOR, T.EOL)
    ]
