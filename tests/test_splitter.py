from robotframeworklexer.robotframework import _split_statements
from util import T


def flat(stmts):
    return [(t.type, t.value) for s in stmts for t in s]


def spans(text, stmts):
    """The text of each statement, from its first piece to its last."""
    return [text[s[0].offset : s[-1].offset + len(s[-1].value)] for s in stmts]


def test_space_and_tab_separators():
    stmts = _split_statements('Log    a b\tc\n')
    assert [(t.offset, t.value) for s in stmts for t in s] == [
        (0, 'Log'),
        (7, 'a b'),
        (11, 'c'),
    ]


def test_indentation_gives_empty_first_cell():
    assert flat(_split_statements('    Log    x\n'))[:2] == [('', ''), ('', 'Log')]


def test_pipe_format():
    stmts = _split_statements('| Log | x |\n')
    assert [(t.offset, t.value) for s in stmts for t in s] == [(2, 'Log'), (8, 'x')]


def test_pipe_format_empty_cells():
    assert flat(_split_statements('| | x\n')) == [('', ''), ('', 'x')]


def test_comment_starts_only_at_cell_start():
    assert flat(_split_statements('Log    a#b    # c    d\n')) == [
        ('', 'Log'),
        ('', 'a#b'),
        (T.COMMENT, '# c'),
        (T.COMMENT, 'd'),
    ]
    assert flat(_split_statements('Log    \\#x\n'))[1] == ('', '\\#x')


def test_continuation_joins_statements_across_comment_lines():
    stmts = _split_statements('Log    a\n# note\n...    b\n\n')
    assert len(stmts) == 1
    assert (T.CONTINUATION, '...') in flat(stmts)


def test_trailing_comment_lines_split_off():
    text = 'Log    a\n# c\n\nLog    b\n'
    assert spans(text, _split_statements(text)) == ['Log    a', '# c', 'Log    b']


def test_offsets_are_absolute():
    stmts = _split_statements('a  b\n  c\n')
    assert [(t.offset, t.value) for s in stmts for t in s] == [
        (0, 'a'),
        (3, 'b'),
        (5, ''),
        (7, 'c'),
    ]


def test_lone_continuation_gets_empty_data_cell():
    flat_tokens = flat(_split_statements('Log\n...\n'))
    assert (T.CONTINUATION, '...') in flat_tokens
    assert flat_tokens.index(('', '')) == flat_tokens.index((T.CONTINUATION, '...')) + 1


def test_text_between_pieces_is_separators_and_line_ends():
    for text in [
        'a\r\nb',
        'a\rb  c',
        'x\x0cy',
        '  ',
        '',
        '|',
        '| |\n',
        '...\n...',
        '| a |  | b |\n',
        'Log    a    # c\n    ...    b\n',
    ]:
        pieces = sorted(
            (t for s in _split_statements(text) for t in s), key=lambda t: t.offset
        )
        rest, end = [], 0
        for piece in pieces:
            assert piece.offset >= end
            rest.append(text[end : piece.offset])
            end = piece.offset + len(piece.value)
        rest.append(text[end:])
        assert not ''.join(rest).replace('|', '').strip()


def test_pipe_edge_cases():
    assert flat(_split_statements('|\t| a\n')) == [('', ''), ('', 'a')]
    # An empty cell at the end of a line is no value.
    assert flat(_split_statements('| a |  |\n')) == [('', 'a'), (T.SEPARATOR, '')]
    # No whitespace after the first pipe: not the pipe format.
    assert flat(_split_statements('|x\n')) == [('', '|x')]
    assert _split_statements('|\n') == []


def test_whitespace_only_lines_have_no_pieces():
    assert _split_statements('   ') == []
    assert _split_statements('\n') == []


def test_single_leading_space_does_not_hide_continuation_or_comment():
    assert flat(_split_statements('Log\n ...    x\n # c\n'))[1:3] == [
        (T.CONTINUATION, ' ...'),
        ('', 'x'),
    ]
    assert flat(_split_statements(' # c\n')) == [(T.COMMENT, ' # c')]


def test_indented_continuation_drops_empty_indentation_cell():
    stmts = _split_statements('Log\n    # c\n    ...    y\n')
    assert len(stmts) == 1
    assert flat(stmts)[-3:] == [(T.COMMENT, '# c'), (T.CONTINUATION, '...'), ('', 'y')]


def test_comment_lines_before_leading_continuation_join_it():
    text = '# c\n...    x\nLog\n'
    assert spans(text, _split_statements(text)) == ['# c\n...    x', 'Log']
