import random

from pygments.token import Keyword, Name, Operator, Punctuation, String

from robotframeworklexer.robotframework import _find_variable, _render_value


def r(v, esc=False, **flags):
    return [(t, s) for _, t, s in _render_value(v, 0, String, escapes=esc, **flags)]


def test_find_simple_and_items():
    m = _find_variable('a ${x}[0][k] b')
    # The base and the items, without the braces and brackets.
    assert (m.start, m.end, m.spans) == (2, 12, [(4, 5), (7, 8), (10, 11)])


def test_find_from_start_offset():
    assert _find_variable('${a} ${b}', 4).start == 5
    assert _find_variable('\\${a}', 0) is None
    assert _find_variable('x${a}', 1) is not None


def test_items_only_after_scalar_list_dict():
    assert _find_variable('%{a}[0]').end == 4
    assert _find_variable('@{a}[0]').end == 7


def test_escaped_and_unclosed_are_not_variables():
    assert _find_variable('\\${x}') is None
    assert _find_variable('${a${b') is None
    assert _find_variable('${a}[0') is None
    assert _find_variable('\\\\${x}').start == 2
    assert _find_variable('${a\\}') is None


def test_render_plain_and_surroundings():
    assert r('a ${x} b') == [
        (String, 'a '),
        (Punctuation, '${'),
        (Name.Variable, 'x'),
        (Punctuation, '}'),
        (String, ' b'),
    ]
    assert r('plain') == [(String, 'plain')]
    assert r('') == []


def test_render_offsets():
    toks = list(_render_value('a${x}', 10, String))
    assert [p for p, _, _ in toks] == [10, 11, 13, 14]


def test_render_items():
    assert r('${a}[0][${i}]') == [
        (Punctuation, '${'),
        (Name.Variable, 'a'),
        (Punctuation, '}'),
        (Punctuation, '['),
        (Name.Variable, '0'),
        (Punctuation, ']'),
        (Punctuation, '['),
        (Punctuation, '${'),
        (Name.Variable, 'i'),
        (Punctuation, '}'),
        (Punctuation, ']'),
    ]


def test_render_nested_and_constant_and_type():
    assert r('${a${b}}') == [
        (Punctuation, '${'),
        (Name.Variable, 'a'),
        (Punctuation, '${'),
        (Name.Variable, 'b'),
        (Punctuation, '}'),
        (Punctuation, '}'),
    ]
    assert r('${EMPTY}')[1] == (Name.Constant, 'EMPTY')
    assert r('${0x1F}')[1] == (Name.Constant, '0x1F')
    assert r('${n: int}', type_hints=True)[1:3] == [
        (Name.Variable, 'n'),
        (Keyword.Type, ': int'),
    ]
    assert r('${x: y}')[1:3] == [(Name.Variable, 'x: y'), (Punctuation, '}')]


def test_constants():
    for name in (
        'EMPTY',
        'empty',
        'SPACE',
        'True',
        'false',
        'None',
        'null',
        '1',
        '-1.5',
        '1e3',
        '0x1F',
        '0o17',
        '0b101',
        '1_000',
    ):
        assert r(f'${{{name}}}')[1][0] == Name.Constant, name
    assert r('@{EMPTY}')[1][0] == Name.Constant
    assert r('&{EMPTY}')[1][0] == Name.Constant
    assert r('%{TRUE}')[1][0] == Name.Variable
    assert r('${EMPTYX}')[1][0] == Name.Variable


def test_render_expression():
    toks = r('${{ 1 + 2 }}')
    assert toks[0] == (Punctuation, '${{')
    assert toks[-1] == (Punctuation, '}}')
    assert (Operator, '+') in toks


def test_render_escapes():
    assert r('a\\nb', esc=True) == [
        (String, 'a'),
        (String.Escape, '\\n'),
        (String, 'b'),
    ]
    assert r('a\\nb') == [(String, 'a\\nb')]
    assert r('\\x41\\u00e4\\U0001F600', esc=True) == [
        (String.Escape, '\\x41'),
        (String.Escape, '\\u00e4'),
        (String.Escape, '\\U0001F600'),
    ]
    assert r('\\${x}', esc=True) == [(String.Escape, '\\$'), (String, '{x}')]
    assert r('a\\', esc=True) == [(String, 'a\\')]
    assert r('${a\\n}', esc=True)[1] == (Name.Variable, 'a\\n')


def test_pathological_nesting_does_not_recurse():
    v = '${' * 5000 + 'x' + '}' * 5000
    assert ''.join(s for s in (x[1] for x in r(v))) == v


def test_pathological_large_inputs_round_trip():
    for v in (
        '${' * 50000,
        '${a' * 34000,
        '${a}[' * 20000,
        '${x' * 34000 + '}' * 34000,
        '@{' * 50000 + '}' * 50000,
        '\\' * 100000 + '${x}',
        '${a}' * 25000,
    ):
        assert len(v) >= 100000
        assert ''.join(s for _, s in r(v, True)) == v


def test_type_hint_only_for_outermost_and_without_braces():
    assert r('${a${b: int}}', type_hints=True)[3] == (Name.Variable, 'b: int')
    assert r('${a: list[int]}', type_hints=True)[2] == (Keyword.Type, ': list[int]')
    assert r('${a: ${b}}', type_hints=True)[1] == (Name.Variable, 'a: ')
    assert r('%{a: int}', type_hints=True)[1] == (Name.Variable, 'a: int')
    assert r('@{a: int}', type_hints=True)[2] == (Keyword.Type, ': int')


def test_empty_expressions():
    assert r('${{}}') == [(Punctuation, '${{'), (Punctuation, '}}')]
    assert r('%{{x}}') == [
        (Punctuation, '%{'),
        (Name.Variable, '{x}'),
        (Punctuation, '}'),
    ]
    assert r('${{x}}[0]')[-3:] == [
        (Punctuation, '['),
        (Name.Variable, '0'),
        (Punctuation, ']'),
    ]


def test_embedded_arguments():
    def e(v):
        return r(v, embedded_arguments=True)

    assert e('${n:\\d+}')[1:4] == [
        (Name.Variable, 'n'),
        (Punctuation, ':'),
        (String.Regex, '\\d+'),
    ]
    assert e('${n: int:\\d+}')[1:5] == [
        (Name.Variable, 'n'),
        (Keyword.Type, ': int'),
        (Punctuation, ':'),
        (String.Regex, '\\d+'),
    ]
    assert e('${n: int}')[1:3] == [(Name.Variable, 'n'), (Keyword.Type, ': int')]
    assert e('${a:b:c}')[1:4] == [
        (Name.Variable, 'a'),
        (Punctuation, ':'),
        (String.Regex, 'b:c'),
    ]
    assert e('${n:}')[1:3] == [(Name.Variable, 'n'), (Punctuation, ':')]
    assert e('${n}')[1] == (Name.Variable, 'n')
    assert e('@{n:x}')[1] == (Name.Variable, 'n:x')
    assert r('${n:x}')[1] == (Name.Variable, 'n:x')
    # Only the outermost variables are embedded arguments.
    assert e('${a${b:x}}')[3] == (Name.Variable, 'b:x')


def test_environment_variable_default():
    assert r('%{HOME=${d}/x}') == [
        (Punctuation, '%{'),
        (Name.Variable, 'HOME'),
        (Operator, '='),
        (Punctuation, '${'),
        (Name.Variable, 'd'),
        (Punctuation, '}'),
        (String, '/x'),
        (Punctuation, '}'),
    ]
    assert r('%{A}') == [(Punctuation, '%{'), (Name.Variable, 'A'), (Punctuation, '}')]
    assert r('%{A=}')[2] == (Operator, '=')
    assert r('%{${a=b}=c}')[1:] == [
        (Punctuation, '${'),
        (Name.Variable, 'a=b'),
        (Punctuation, '}'),
        (Operator, '='),
        (String, 'c'),
        (Punctuation, '}'),
    ]


def test_fuzz_round_trip_and_offsets():
    rng = random.Random(20261207)
    alphabet = [
        '$',
        '@',
        '&',
        '%',
        '{',
        '}',
        '[',
        ']',
        '\\',
        '=',
        ':',
        ' ',
        'x',
        '${',
        '}[',
        ': int',
        '\\x41',
        '${{',
        '}}',
    ]
    for _ in range(2000):
        text = ''.join(rng.choice(alphabet) for _ in range(rng.randint(0, 20)))
        for esc in (False, True):
            for types in (False, True):
                for embedded in (False, True):
                    pos = 0
                    for index, _, token in _render_value(
                        text,
                        0,
                        String,
                        escapes=esc,
                        type_hints=types,
                        embedded_arguments=embedded,
                    ):
                        assert token, (text, esc, types, embedded)
                        assert index == pos, (text, esc, types, embedded)
                        pos += len(token)
                    assert pos == len(text), (text, esc, types, embedded)
