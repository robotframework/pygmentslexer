import ast
import re
from pathlib import Path

import pytest
from pygments.token import (
    Comment,
    Error,
    Generic,
    Keyword,
    Name,
    Operator,
    Punctuation,
    String,
    Text,
    Whitespace,
)

from robotframeworklexer import _rf_backend, robotframework
from robotframeworklexer.robotframework import (
    _SETTINGS,
    _TOKEN_MAP,
    RobotFrameworkLexer,
    _language_names,
    _Piece,
    _render_statement,
)
from util import T

ENGLISH_BDD_PREFIX = _language_names(())[2]


def lex(text):
    return [(t, v) for t, v in RobotFrameworkLexer().get_tokens(text) if v.strip()]


def contains_run(items, run):
    """Whether ``run`` occurs in ``items`` as consecutive items."""
    return any(
        items[index : index + len(run)] == run
        for index in range(len(items) - len(run) + 1)
    )


def render(*tokens):
    """Render a statement given as ``(type, value)`` pairs."""
    statement = []
    offset = 0
    for rf_type, value in tokens:
        statement.append(_Piece(rf_type, value, offset))
        offset += len(value)
    text = ''.join(value for _, value in tokens)
    return [
        (t, v) for _, t, v in _render_statement(text, statement, ENGLISH_BDD_PREFIX)
    ]


def test_token_map_covers_every_rf_type():
    # The token types of the oldest Robot Framework the RF backend supports
    # and newer; older ones lack some, such as GROUP.
    version = pytest.importorskip('robot.version').VERSION
    if not _rf_backend.is_supported(version):
        pytest.skip('Robot Framework is older than the RF backend supports')
    token = pytest.importorskip('robot.api').Token
    rf = {v for k, v in vars(token).items() if k.isupper() and isinstance(v, str)}
    assert rf - set(_TOKEN_MAP) == {T.EOS}  # it has no text
    assert set(_TOKEN_MAP) - rf == {T.SETTING}


def test_rf_token_types_in_the_lexer_are_known():
    # The lexer writes RF token types as plain strings: catch typos.
    tree = ast.parse(Path(robotframework.__file__).read_text(encoding='utf-8'))
    words = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and re.fullmatch('[A-Z][A-Z ]*', node.value)
    }
    syntax = {'IN', 'IN RANGE', 'IN ENUMERATE', 'IN ZIP', 'NONE', 'WITH NAME'}
    assert words - set(_TOKEN_MAP) == syntax


def test_token_map_has_setting_and_no_error_for_valid_types():
    assert _TOKEN_MAP['SETTING'] is Keyword.Namespace
    assert _TOKEN_MAP['NAME'] is Name.Namespace
    assert _TOKEN_MAP['ARGUMENT'] is String
    errors = {k for k, v in _TOKEN_MAP.items() if v is Error}
    assert errors == {'ERROR', 'FATAL ERROR', 'INVALID HEADER', 'FATAL INVALID HEADER'}


def test_contexts():
    toks = lex(
        '*** Settings ***\nDocumentation    Hi\nTest Tags    smoke\nSuite Setup    Kw\n'
        'Library    L    AS    N\nMetadata    Ver    1\n'
    )
    assert (String.Doc, 'Hi') in toks
    assert (Name.Tag, 'smoke') in toks
    assert (Name.Function, 'Kw') in toks
    assert (Name.Namespace, 'N') in toks
    assert (Name.Attribute, 'Ver') in toks


def test_brackets_options_gherkin_assign():
    toks = lex(
        '*** Test Cases ***\nT\n    [Tags]    a\n    ${x} =    Given Kw\n    WHILE    True    limit=5\n    END\n'
    )
    assert contains_run(
        toks, [(Punctuation, '['), (Keyword.Namespace, 'Tags'), (Punctuation, ']')]
    )
    assert (Operator, '=') in toks
    assert (Generic.Emph, 'Given ') in toks
    assert (Name.Attribute, 'limit') in toks


MODERN = """*** Settings ***
Test Tags    a
Keyword Tags    k
Library    Foo    AS    Bar

*** Test Cases ***
Modern
    VAR    ${y}    value    scope=TEST
    IF    $x > 1
        Log    big
    ELSE IF    $x == 0
        Log    zero
    ELSE
        Log    small
    END
    TRY
        Fail    x
    EXCEPT    x    type=glob    AS    ${err}
        Log    ${err}
    FINALLY
        No Operation
    END
    WHILE    True    limit=5
        BREAK
    END
    GROUP    Name
        Log    ${{ [1, 2] }}
    END
    ${a}    ${b}=    Kw    arg

*** Keywords ***
Kw
    [Arguments]    ${a}    ${b}=${1}
    [Setup]    Log    x
    RETURN    ${a}
"""


def test_no_error_for_modern_syntax():
    assert Error not in {t for t, _ in lex(MODERN)}


def test_context_from_most_recent_head_not_first_token():
    # RF backend: an ELSE IF branch of an inline IF in its own statement.
    assert render(
        (T.KEYWORD, 'Log'),
        (T.SEPARATOR, '    '),
        (T.ARGUMENT, 'x'),
        (T.SEPARATOR, '    '),
        (T.DOCUMENTATION, '[Documentation]'),
        (T.SEPARATOR, '  '),
        (T.ARGUMENT, 'doc'),
    )[-1] == (String.Doc, 'doc')
    toks = render(
        (T.EOS, ''),
        (T.ELSE_IF, 'ELSE IF'),
        (T.SEPARATOR, '  '),
        (T.ARGUMENT, '$x'),
        (T.SEPARATOR, '  '),
        (T.KEYWORD, 'Kw'),
        (T.SEPARATOR, '  '),
        (T.ARGUMENT, 'a'),
        (T.EOS, ''),
    )
    assert toks[0] == (Keyword, 'ELSE IF')
    assert (Name.Function, 'Kw') in toks
    assert toks[-1] == (String, 'a')


def test_zero_length_tokens_skipped_and_unknown_type_is_text():
    assert render((T.EOS, ''), (T.END, ''), (T.KEYWORD, 'Kw'), (T.EOS, '')) == [
        (Name.Function, 'Kw')
    ]
    assert render(('NO SUCH TYPE', 'x')) == [(Text, 'x')]


def test_setting_names_on_heads():
    toks = render(
        (T.METADATA, 'Metadata'),
        (T.SEPARATOR, '  '),
        (T.NAME, 'Ver'),
        (T.SEPARATOR, '  '),
        (T.ARGUMENT, '1'),
    )
    assert toks == [
        (Keyword.Namespace, 'Metadata'),
        (Whitespace, '  '),
        (Name.Attribute, 'Ver'),
        (Whitespace, '  '),
        (String, '1'),
    ]
    for head in (
        T.SETUP,
        T.TEARDOWN,
        T.TEMPLATE,
        T.TEST_TEMPLATE,
        T.SUITE_SETUP,
        T.SUITE_TEARDOWN,
        T.TEST_SETUP,
        T.TEST_TEARDOWN,
    ):
        assert render((head, 'X'), (T.NAME, 'Kw'))[1] == (Name.Function, 'Kw')
    assert render((T.RESOURCE, 'Resource'), (T.NAME, 'r'))[1] == (Name.Namespace, 'r')
    for head in (T.TAGS, T.DEFAULT_TAGS, T.KEYWORD_TAGS):
        assert render((head, 'X'), (T.ARGUMENT, 't'))[1] == (Name.Tag, 't')
    assert render((T.SUITE_NAME, 'Name'), (T.ARGUMENT, 'n'))[1] == (String, 'n')


def test_brackets_only_split_for_bracketed_settings():
    assert render((T.SETTING, '[Foo]')) == [
        (Punctuation, '['),
        (Keyword.Namespace, 'Foo'),
        (Punctuation, ']'),
    ]
    assert render((T.DOCUMENTATION, 'Documentation')) == [
        (Keyword.Namespace, 'Documentation')
    ]
    assert render((T.ERROR, '[Bad]'), (T.COMMENT, 'x')) == [
        (Error, '[Bad]'),
        (Comment, 'x'),
    ]


def test_pipe_and_space_separators():
    assert render(
        (T.SEPARATOR, '| '),
        (T.KEYWORD, 'Kw'),
        (T.SEPARATOR, ' | '),
        (T.ARGUMENT, 'a'),
        (T.SEPARATOR, ' |'),
        (T.EOL, '\n'),
    ) == [
        (Punctuation, '|'),
        (Whitespace, ' '),
        (Name.Function, 'Kw'),
        (Whitespace, ' '),
        (Punctuation, '|'),
        (Whitespace, ' '),
        (String, 'a'),
        (Whitespace, ' '),
        (Punctuation, '|'),
        (Whitespace, '\n'),
    ]
    assert render((T.SEPARATOR, '\t'), (T.EOL, '  \n')) == [
        (Whitespace, '\t'),
        (Whitespace, '  \n'),
    ]


def test_escapes_only_in_argument_and_option_values():
    toks = render((T.KEYWORD, 'K\\n'), (T.SEPARATOR, '  '), (T.ARGUMENT, 'a\\nb'))
    assert toks[0] == (Name.Function, 'K\\n')
    assert toks[2:] == [(String, 'a'), (String.Escape, '\\n'), (String, 'b')]
    assert render((T.DOCUMENTATION, 'Documentation'), (T.ARGUMENT, '\\t'))[1] == (
        String.Escape,
        '\\t',
    )
    # Robot Framework resolves escapes in option values: separator=\n is a newline.
    assert render((T.OPTION, 'separator=\\n'))[-1] == (String.Escape, '\\n')


def test_options():
    assert render((T.OPTION, 'scope=${s}')) == [
        (Name.Attribute, 'scope'),
        (Operator, '='),
        (Punctuation, '${'),
        (Name.Variable, 's'),
        (Punctuation, '}'),
    ]


def test_gherkin_prefix():
    assert render((T.KEYWORD, 'and then ${x}')) == [
        (Generic.Emph, 'and '),
        (Name.Function, 'then '),
        (Punctuation, '${'),
        (Name.Variable, 'x'),
        (Punctuation, '}'),
    ]
    assert render((T.KEYWORD, 'Given')) == [(Name.Function, 'Given')]
    assert render((T.KEYWORD, 'Butter Kw')) == [(Name.Function, 'Butter Kw')]


def test_assignment_and_variable_cells():
    assert render((T.ASSIGN, '${x: int} =')) == [
        (Punctuation, '${'),
        (Name.Variable, 'x'),
        (Keyword.Type, ': int'),
        (Punctuation, '}'),
        (Whitespace, ' '),
        (Operator, '='),
    ]
    assert render((T.ASSIGN, '@{x}=')) == [
        (Punctuation, '@{'),
        (Name.Variable, 'x'),
        (Punctuation, '}'),
        (Operator, '='),
    ]
    assert render((T.VARIABLE, '${v: str}'))[2] == (Keyword.Type, ': str')
    assert render((T.VARIABLE, '${v}='))[-1] == (Operator, '=')


def test_type_hints_in_arguments_only_after_arguments_head():
    toks = render((T.ARGUMENTS, '[Arguments]'), (T.ARGUMENT, '${a: int}'))
    assert (Keyword.Type, ': int') in toks
    toks = render((T.KEYWORD, 'Kw'), (T.ARGUMENT, '${a: int}'))
    assert (Keyword.Type, ': int') not in toks


def test_embedded_arguments_in_keyword_names():
    assert render((T.KEYWORD_NAME, 'Do ${x:\\d+}')) == [
        (Generic.Subheading, 'Do '),
        (Punctuation, '${'),
        (Name.Variable, 'x'),
        (Punctuation, ':'),
        (String.Regex, '\\d+'),
        (Punctuation, '}'),
    ]
    assert render((T.TESTCASE_NAME, 'T ${x}'))[0] == (Generic.Subheading, 'T ')


def test_first_argument_after_condition_head_is_expression(monkeypatch):
    seen = []

    def expression(value, offset):
        seen.append(value)
        yield offset, String.Other, value

    monkeypatch.setattr(robotframework, '_render_expression', expression)
    for head in (T.IF, T.ELSE_IF, T.INLINE_IF, T.WHILE):
        seen.clear()
        render((head, 'X'), (T.ARGUMENT, 'cond'), (T.ARGUMENT, 'other'))
        assert seen == ['cond']
    seen.clear()
    render(
        (T.FOR, 'FOR'),
        (T.VARIABLE, '${x}'),
        (T.FOR_SEPARATOR, 'IN'),
        (T.ARGUMENT, 'cond'),
    )
    assert seen == []


def test_control_words_and_misc():
    assert render(
        (T.FOR, 'FOR'),
        (T.VARIABLE, '${i}'),
        (T.FOR_SEPARATOR, 'IN RANGE'),
        (T.ARGUMENT, '1'),
        (T.EXCEPT, 'EXCEPT'),
        (T.AS, 'AS'),
        (T.CONTINUATION, '...'),
        (T.COMMENT, '# c'),
        (T.CONFIG, 'Language: de'),
        (T.SETTING_HEADER, '*** Settings ***'),
    ) == [
        (Keyword, 'FOR'),
        (Punctuation, '${'),
        (Name.Variable, 'i'),
        (Punctuation, '}'),
        (Keyword, 'IN RANGE'),
        (String, '1'),
        (Keyword, 'EXCEPT'),
        (Keyword, 'AS'),
        (Punctuation, '...'),
        (Comment, '# c'),
        (Comment.Preproc, 'Language: de'),
        (Generic.Heading, '*** Settings ***'),
    ]


def test_setting_types_are_the_namespace_keywords():
    namespace = {t for t, p in _TOKEN_MAP.items() if p is Keyword.Namespace}
    assert namespace == {*_SETTINGS, T.SETTING}
    for rf_type in namespace:
        assert render((rf_type, '[X]')) == [
            (Punctuation, '['),
            (Keyword.Namespace, 'X'),
            (Punctuation, ']'),
        ]


def test_argument_spec_default_separator_is_operator():
    text = '*** Keywords ***\nK\n    [Arguments]    ${a}    ${b}=${1}    ${c: int}=0    ${d}=x=y    @{e}\n'
    tokens = lex(text)
    start = tokens.index((Punctuation, ']')) + 1
    assert tokens[start:] == [
        (Punctuation, '${'),
        (Name.Variable, 'a'),
        (Punctuation, '}'),
        (Punctuation, '${'),
        (Name.Variable, 'b'),
        (Punctuation, '}'),
        (Operator, '='),
        (Punctuation, '${'),
        (Name.Constant, '1'),
        (Punctuation, '}'),
        (Punctuation, '${'),
        (Name.Variable, 'c'),
        (Keyword.Type, ': int'),
        (Punctuation, '}'),
        (Operator, '='),
        (String, '0'),
        (Punctuation, '${'),
        (Name.Variable, 'd'),
        (Punctuation, '}'),
        (Operator, '='),
        (String, 'x=y'),
        (Punctuation, '@{'),
        (Name.Variable, 'e'),
        (Punctuation, '}'),
    ]


def test_bdd_prefixes_of_the_file_languages():
    toks = lex(
        'Language: fr\n*** Cas de test ***\nT\n    Étant donné que Kw\n    étant\xa0donné Kw\n    Given Kw\n    Soit\n'
    )
    assert (Generic.Emph, 'Étant donné que ') in toks
    assert (Generic.Emph, 'étant\xa0donné ') in toks
    assert (Generic.Emph, 'Given ') in toks
    assert (Name.Function, 'Soit') in toks
    assert (Name.Function, 'Angenommen Kw') in lex(
        '*** Test Cases ***\nT\n    Angenommen Kw\n'
    )
