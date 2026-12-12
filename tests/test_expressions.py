import random

from pygments.token import (
    Comment,
    Error,
    Keyword,
    Name,
    Number,
    Operator,
    Punctuation,
    String,
    Whitespace,
)

from robotframeworklexer.robotframework import (
    RobotFrameworkLexer,
    _render_expression,
    _render_value,
)


def lex(text):
    return [(t, v) for t, v in RobotFrameworkLexer().get_tokens(text) if v.strip()]


def expr(v):
    return [(t, s) for _, t, s in _render_expression(v, 0)]


def check(value, tokens):
    """Round trip with exact, contiguous offsets."""
    pos = 0
    for index, _, text in tokens:
        assert index == pos
        assert text
        pos += len(text)
    assert pos == len(value)


def test_variable_inside_python_string_keeps_quotes():
    assert expr("'${n}' == 'x'")[:5] == [
        (String.Single, "'"),
        (Punctuation, '${'),
        (Name.Variable, 'n'),
        (Punctuation, '}'),
        (String.Single, "'"),
    ]


def test_dollar_name_and_operators():
    toks = expr('$count > 3')
    assert toks[:2] == [(Punctuation, '$'), (Name.Variable, 'count')]
    assert (Operator, '>') in toks
    assert (Number.Integer, '3') in toks


def test_dollar_name_may_start_with_any_letter():
    # Like Python identifiers, which Robot Framework's $name follows.
    assert expr('$ärger > 3')[:2] == [(Punctuation, '$'), (Name.Variable, 'ärger')]
    assert expr('$1 > 3')[0] != (Punctuation, '$')


def test_invalid_python_never_error():
    assert Error not in {t for t, _ in expr('a ? b ` c')}


def test_inline_python_variable_and_round_trip():
    v = '${{ len($items) + 1 }}'
    toks = [(t, s) for _, t, s in _render_value(v, 0, String)]
    assert ''.join(s for _, s in toks) == v
    assert (Name.Builtin, 'len') in toks


def test_if_condition_uses_python():
    assert (Operator.Word, 'and') in lex(
        '*** Test Cases ***\nT\n    IF    $a and $b\n        Kw\n    END\n'
    )


def test_offsets_with_offset():
    tokens = list(_render_expression('$a == 1', 10))
    assert tokens[0] == (10, Punctuation, '$')
    assert tokens[1] == (11, Name.Variable, 'a')


def test_no_trailing_newline_added():
    assert ''.join(s for _, s in expr('x == 1')) == 'x == 1'


def test_items_and_other_identifiers():
    toks = expr('${d}[k] in @{l} and &{m} and %{E}')
    assert toks[:6] == [
        (Punctuation, '${'),
        (Name.Variable, 'd'),
        (Punctuation, '}'),
        (Punctuation, '['),
        (Name.Variable, 'k'),
        (Punctuation, ']'),
    ]
    assert (Punctuation, '@{') in toks
    assert (Punctuation, '&{') in toks
    assert (Punctuation, '%{') in toks
    assert (Operator.Word, 'in') in toks


def test_escaped_dollar_is_not_a_variable():
    toks = expr(r'\$a')
    assert (Name.Variable, 'a') not in toks
    assert ''.join(s for _, s in toks) == r'\$a'


def test_dollar_name_inside_python_string_is_string():
    # Robot Framework does not replace $name inside Python strings.
    toks = expr("'$a' == x")
    assert (Name.Variable, 'a') not in toks
    assert ''.join(s for t, s in toks if t in String) == "'$a'"


def test_dollar_name_inside_python_comment_is_comment():
    assert expr('$a  # $b')[-2:] == [(Comment.Single, '# '), (Comment.Single, '$b')]


def test_variables_inside_inline_python():
    toks = [(t, s) for _, t, s in _render_value('${{ ${x} + $y }}', 0, String)]
    assert toks[0] == (Punctuation, '${{')
    assert toks[-1] == (Punctuation, '}}')
    assert (Name.Variable, 'x') in toks
    assert (Name.Variable, 'y') in toks
    assert (Operator, '+') in toks


def test_nested_inline_python_in_expression():
    v = '${{ 1 + ${{ len($a) }} }} > 2'
    toks = expr(v)
    assert ''.join(s for _, s in toks) == v
    assert toks.count((Punctuation, '${{')) == 2
    assert (Name.Builtin, 'len') in toks
    assert (Name.Variable, 'a') in toks
    assert (Number.Integer, '2') in toks


def test_deep_nesting_is_safe():
    for v in ('${{' * 500 + '1' + '}}' * 500, '${{ ' * 5000):
        tokens = list(_render_expression(v, 0))
        check(v, tokens)
        assert Error not in {t for _, t, _ in tokens}


def test_while_and_else_if_and_inline_if():
    toks = lex(
        '*** Test Cases ***\nT\n'
        '    WHILE    $i < 3\n        Kw\n    END\n'
        '    IF    False\n        Kw\n'
        '    ELSE IF    not $x\n        Kw\n    END\n'
        '    IF    $x is None    Kw    ELSE    Other\n'
    )
    assert (Operator, '<') in toks
    assert (Keyword.Constant, 'False') in toks
    assert (Operator.Word, 'not') in toks
    assert (Keyword.Constant, 'None') in toks
    assert (Operator.Word, 'is') in toks


def test_inline_python_in_keyword_argument():
    toks = lex('*** Test Cases ***\nT\n    Log    ${{ 1 + 2 }}\n')
    assert (Operator, '+') in toks
    assert (Number.Integer, '1') in toks


def test_fuzz():
    rng = random.Random(20261208)
    alphabet = '${}[]$\'"()\\#: ab_1@&%=\n'
    lexer = RobotFrameworkLexer()
    for _ in range(3000):
        v = ''.join(rng.choice(alphabet) for _ in range(rng.randint(0, 30)))
        tokens = list(_render_expression(v, 0))
        check(v, tokens)
        assert Error not in {t for _, t, _ in tokens}
        tokens = list(_render_value(v, 0, String))
        check(v, tokens)
        text = '*** Test Cases ***\nT\n    IF    ' + v + '\n    END\n'
        rendered = lexer.get_tokens_unprocessed(text)
        assert ''.join(s for _, _, s in rendered) == text


def test_whitespace_only_python_tokens_are_whitespace():
    assert expr("$a + ' ' # c") == [
        (Punctuation, '$'),
        (Name.Variable, 'a'),
        (Whitespace, ' '),
        (Operator, '+'),
        (Whitespace, ' '),
        (String.Single, "'"),
        (String.Single, ' '),
        (String.Single, "'"),
        (Whitespace, ' '),
        (Comment.Single, '# c'),
    ]
    for value in ('1 if x else 2', '[a,  b]', 'f(\t1 )', '${{ 1 + 2 }}'):
        assert all(t in Whitespace for t, s in expr(value) if s.isspace())
