from robotframeworklexer._robotframework_builtins import HEADERS, SETTINGS
from robotframeworklexer.robotframework import (
    _SETTINGS,
    _Classifier,
    _split_statements,
)
from util import T, data_tokens


def _modes(text):
    classifier = _Classifier()
    classifier.classify(_split_statements(text))
    return classifier


def test_implicit_comment_and_language_config():
    assert data_tokens('Language: German\nfoo\n*** Settings ***\n')[:3] == [
        ('Language: German', T.CONFIG),
        ('foo', T.COMMENT),
        ('*** Settings ***', T.SETTING_HEADER),
    ]


def test_headers_plural_singular_invalid():
    assert data_tokens('*** Test Case ***\n')[0][1] == T.TESTCASE_HEADER
    assert data_tokens('*** Tasks ***\n')[0][1] == T.TASK_HEADER
    assert data_tokens('*** Bogus ***    x\n') == [
        ('*** Bogus ***', T.INVALID_HEADER),
        ('x', T.COMMENT),
    ]


def test_file_settings_and_aliases():
    assert data_tokens('*** Settings ***\nForce Tags    a\nTask Setup    Kw    x\n')[
        1:
    ] == [
        ('Force Tags', T.TEST_TAGS),
        ('a', T.ARGUMENT),
        ('Task Setup', T.TEST_SETUP),
        ('Kw', T.NAME),
        ('x', T.ARGUMENT),
    ]


def test_library_as_and_with_name():
    assert data_tokens('*** Settings ***\nLibrary    L    a    AS    N\n')[1:] == [
        ('Library', T.LIBRARY),
        ('L', T.NAME),
        ('a', T.ARGUMENT),
        ('AS', T.AS),
        ('N', T.NAME),
    ]
    assert ('WITH NAME', T.AS) in data_tokens(
        '*** Settings ***\nLibrary    L    WITH NAME    N\n'
    )


def test_unknown_setting():
    assert data_tokens('*** Settings ***\nSuite Precondition    Kw\n')[1:] == [
        ('Suite Precondition', T.ERROR),
        ('Kw', T.COMMENT),
    ]


def test_variables_section_with_separator_option():
    assert data_tokens('*** Variables ***\n${X}    a    b    separator=,\n')[1:] == [
        ('${X}', T.VARIABLE),
        ('a', T.ARGUMENT),
        ('b', T.ARGUMENT),
        ('separator=,', T.OPTION),
    ]


def test_snippet_mode_every_line_is_body():
    assert data_tokens('Log    x\n    No Operation\n') == [
        ('Log', T.KEYWORD),
        ('x', T.ARGUMENT),
        ('No Operation', T.KEYWORD),
    ]


def test_permissive_mode_unknown_header_is_not_error():
    toks = data_tokens('Language: custom.py\n*** Testfälle ***\nT\n    Log    x\n')
    assert ('*** Testfälle ***', T.TESTCASE_HEADER) in toks
    assert ('T', T.KEYWORD_NAME) in toks


def test_permissive_mode_guesses_unknown_sections_line_by_line():
    # A variable starts a line of the Variables section; another unindented
    # line is a name with arguments, which also suits a translated setting;
    # indented lines are a keyword body, where control words are English.
    toks = data_tokens(
        'Language: Klingon\n*** ghItlh ***\nLibrary    Collections\n${GRUSS}    Hallo\n'
        '*** mIw ***\nMy Keyword\n    [Arguments]    ${x}\n    ${y} =    Log    ${x}\n'
        '    IF    $x    Log    a\n    RETURN    ${x}\n'
    )
    assert toks == [
        ('Language: Klingon', T.CONFIG),
        ('*** ghItlh ***', T.TESTCASE_HEADER),
        ('Library', T.KEYWORD_NAME),
        ('Collections', T.ARGUMENT),
        ('${GRUSS}', T.VARIABLE),
        ('Hallo', T.ARGUMENT),
        ('*** mIw ***', T.TESTCASE_HEADER),
        ('My Keyword', T.KEYWORD_NAME),
        ('[Arguments]', T.ARGUMENTS),
        ('${x}', T.ARGUMENT),
        ('${y} =', T.ASSIGN),
        ('Log', T.KEYWORD),
        ('${x}', T.ARGUMENT),
        ('IF', T.INLINE_IF),
        ('$x', T.ARGUMENT),
        ('Log', T.KEYWORD),
        ('a', T.ARGUMENT),
        ('RETURN', T.RETURN_STATEMENT),
        ('${x}', T.ARGUMENT),
    ]


def test_permissive_mode_has_no_errors():
    # Misplaced control words are keyword calls, unknown settings settings.
    toks = data_tokens(
        'Language: custom.py\n*** mIw ***\nK\n    END\n    ELSE\n    [Qagh]    x\n'
        '*** Test Cases ***\nT\n    RETURN\n    BREAK\n'
    )
    assert T.ERROR not in {rf_type for _, rf_type in toks}
    assert ('END', T.KEYWORD) in toks
    assert ('RETURN', T.KEYWORD) in toks


def test_translated_headers_and_settings():
    toks = data_tokens(
        'Language: de\n*** Einstellungen ***\nBibliothek    Collections\n'
        'Testvorbereitung    Kw    a\nAufgabenmarker    t\nForce Tags    f\n'
        '*** Variablen ***\n${X}    1\n*** Aufgaben ***\nT\n    Log    x\n'
        '*** Testfall ***\n*** Test Cases ***\n'
    )
    assert toks == [
        ('Language: de', T.CONFIG),
        ('*** Einstellungen ***', T.SETTING_HEADER),
        ('Bibliothek', T.LIBRARY),
        ('Collections', T.NAME),
        ('Testvorbereitung', T.TEST_SETUP),
        ('Kw', T.NAME),
        ('a', T.ARGUMENT),
        ('Aufgabenmarker', T.TEST_TAGS),
        ('t', T.ARGUMENT),
        # English names stay valid; Force Tags is Test Tags, set already.
        ('Force Tags', T.ERROR),
        ('f', T.COMMENT),
        ('*** Variablen ***', T.VARIABLE_HEADER),
        ('${X}', T.VARIABLE),
        ('1', T.ARGUMENT),
        ('*** Aufgaben ***', T.TASK_HEADER),
        ('T', T.TESTCASE_NAME),
        ('Log', T.KEYWORD),
        ('x', T.ARGUMENT),
        # Only English headers have a singular form.
        ('*** Testfall ***', T.INVALID_HEADER),
        ('*** Test Cases ***', T.TESTCASE_HEADER),
    ]


def test_translated_names_are_normalized_like_rf():
    toks = data_tokens(
        'Language: fi\n* ASETUKSET\nsetin\xa0alustus    Kw\nTestin Tagit    a\n'
    )
    assert toks[1:] == [
        ('* ASETUKSET', T.SETTING_HEADER),
        ('setin\xa0alustus', T.SUITE_SETUP),
        ('Kw', T.NAME),
        # A deprecated name, still valid.
        ('Testin Tagit', T.TEST_TAGS),
        ('a', T.ARGUMENT),
    ]


def test_shared_translation_resolves_like_rf():
    # Hindi has one name for Suite Teardown, Test Teardown and Task
    # Teardown; RF takes it for Task Teardown, which is Test Teardown.
    toks = data_tokens('Language: hi\n*** Settings ***\nपरीक्षण कार्य अंत    Kw\n')
    assert toks[2] == ('परीक्षण कार्य अंत', T.TEST_TEARDOWN)


def test_language_codes_and_names_like_rf():
    for value in (
        'pt-BR',
        'pt-br',
        'PTBR',
        'p-tbr',
        'Brazilian    Portuguese',
        'brazilianportuguese',
        ' zh-cn',
        'Chinese Simplified',
    ):
        toks = data_tokens(f'Language: {value}\n*** Configurações ***\n*** 设置 ***\n')
        headers = [t for v, t in toks if v[0] == '*']
        chinese = value.lower().strip()[:2] in ('zh', 'ch')
        assert headers == [
            T.INVALID_HEADER if chinese else T.SETTING_HEADER,
            T.SETTING_HEADER if chinese else T.INVALID_HEADER,
        ], value
        assert not _modes(f'Language: {value}\n*** Tasks ***\n').permissive


def test_many_language_lines_combine():
    toks = data_tokens(
        'Language: de\nlanguage: FI\nLanguage: English\nLanguage: de\n'
        '*** Einstellungen ***\n*** Asetukset ***\n*** Settings ***\n'
    )
    assert [t for _, t in toks[4:]] == [T.SETTING_HEADER] * 3
    assert _modes('Language: de\nlanguage: FI\n*** Tasks ***\n').languages == [
        'de',
        'fi',
    ]


def test_unknown_language_is_permissive_mode_and_known_ones_stay_exact():
    classifier = _modes('Language: de\nLanguage: my_language.py\n*** Tasks ***\n')
    assert classifier.permissive
    assert classifier.languages == ['de']
    toks = data_tokens(
        'Language: de\nLanguage: my_language.py\n*** Einstellungen ***\nBibliothek    C\nBiblioteca    D\n'
    )
    assert toks[3:] == [
        ('Bibliothek', T.LIBRARY),
        ('C', T.NAME),
        ('Biblioteca', T.SETTING),
        ('D', T.ARGUMENT),
    ]


def test_unknown_header_without_language_line_is_error():
    assert data_tokens('*** Testfälle ***\n')[0][1] == T.INVALID_HEADER


# Further cases, checked against Robot Framework 7.


def test_language_line_variants():
    assert data_tokens('language:    de    # c\n*** Tasks ***\n')[:3] == [
        ('language:', T.CONFIG),
        ('de', T.CONFIG),
        ('# c', T.COMMENT),
    ]
    # Indented or with a space before the colon: just a comment.
    assert data_tokens('  Language: de\nLanguage : de\n*** Tasks ***\n')[:2] == [
        ('Language: de', T.COMMENT),
        ('Language : de', T.COMMENT),
    ]


def test_english_language_line_is_not_permissive():
    for value in ('en', 'English', ' EN '):
        toks = data_tokens(f'Language:{value}\n*** Testfälle ***\n')
        assert toks[1] == ('*** Testfälle ***', T.INVALID_HEADER)


def test_language_line_after_first_header_is_ignored():
    toks = data_tokens('*** Comments ***\nLanguage: de\n*** Testfälle ***\n')
    assert toks[1:] == [
        ('Language: de', T.COMMENT),
        ('*** Testfälle ***', T.INVALID_HEADER),
    ]


def test_header_normalization():
    for header in (
        '***settings***',
        '*Setting',
        '*** SETTINGS',
        '* * Settings * *',
        '| *** Settings *** |',
    ):
        assert data_tokens(header + '\n')[0] == (header.strip('| '), T.SETTING_HEADER)
    # Like RF, each whitespace character is a space, but runs are not collapsed.
    assert data_tokens('*** Test\xa0Cases ***\n')[0][1] == T.TESTCASE_HEADER
    assert data_tokens('| *** Test   Cases *** |\n')[0][1] == T.INVALID_HEADER
    assert data_tokens('*** Comment ***\n')[0][1] == T.COMMENT_HEADER
    assert data_tokens('*** Keyword ***\n')[0][1] == T.KEYWORD_HEADER
    assert data_tokens('*** Variable ***\n')[0][1] == T.VARIABLE_HEADER


def test_extra_header_cells_get_header_type():
    assert data_tokens('*** Test Cases ***    Value    Other\n') == [
        ('*** Test Cases ***', T.TESTCASE_HEADER),
        ('Value', T.TESTCASE_HEADER),
        ('Other', T.TESTCASE_HEADER),
    ]


def test_invalid_and_comment_section_content_is_comment():
    for header in ('*** Bogus ***', '*** Comments ***'):
        toks = data_tokens(header + '\nfoo    bar\n    baz\n')
        assert [t for _, t in toks[1:]] == [T.COMMENT] * 3


def test_all_file_settings():
    text = (
        '*** Settings ***\n'
        'Documentation    d    e\n'
        'Metadata    k    v\n'
        'Name    n\n'
        'Suite Setup    Kw    a\n'
        'Suite Teardown    Kw\n'
        'Test Teardown    Kw\n'
        'Task Template    Kw\n'
        'Task Timeout    1 min\n'
        'Task Tags    t\n'
        'Default Tags    t\n'
        'Keyword Tags    t\n'
        'Resource    r.resource\n'
        'Variables    v.py    a\n'
    )
    assert data_tokens(text)[1:] == [
        ('Documentation', T.DOCUMENTATION),
        ('d', T.ARGUMENT),
        ('e', T.ARGUMENT),
        ('Metadata', T.METADATA),
        ('k', T.NAME),
        ('v', T.ARGUMENT),
        ('Name', T.SUITE_NAME),
        ('n', T.ARGUMENT),
        ('Suite Setup', T.SUITE_SETUP),
        ('Kw', T.NAME),
        ('a', T.ARGUMENT),
        ('Suite Teardown', T.SUITE_TEARDOWN),
        ('Kw', T.NAME),
        ('Test Teardown', T.TEST_TEARDOWN),
        ('Kw', T.NAME),
        ('Task Template', T.TEST_TEMPLATE),
        ('Kw', T.NAME),
        ('Task Timeout', T.TEST_TIMEOUT),
        ('1 min', T.ARGUMENT),
        ('Task Tags', T.TEST_TAGS),
        ('t', T.ARGUMENT),
        ('Default Tags', T.DEFAULT_TAGS),
        ('t', T.ARGUMENT),
        ('Keyword Tags', T.KEYWORD_TAGS),
        ('t', T.ARGUMENT),
        ('Resource', T.RESOURCE),
        ('r.resource', T.NAME),
        ('Variables', T.VARIABLES),
        ('v.py', T.NAME),
        ('a', T.ARGUMENT),
    ]


def test_setting_names_are_case_insensitive_and_whitespace_normalized():
    assert data_tokens('*** Settings ***\nsuite SETUP    Kw\n')[1] == (
        'suite SETUP',
        T.SUITE_SETUP,
    )
    toks = data_tokens('*** Settings ***\nSuite\xa0Setup    Kw\n')
    assert toks[1] == ('Suite\xa0Setup', T.SUITE_SETUP)
    # Like RF, runs of whitespace are not collapsed.
    assert data_tokens('| *** Settings *** |\n| Suite   Setup | Kw |\n')[1:] == [
        ('Suite   Setup', T.ERROR),
        ('Kw', T.COMMENT),
    ]


def test_library_marker_rules():
    # Marker must be second-to-last, is case-sensitive and whitespace-normalized.
    assert data_tokens('*** Settings ***\nLibrary    L    AS    N    x\n')[3:] == [
        ('AS', T.ARGUMENT),
        ('N', T.ARGUMENT),
        ('x', T.ARGUMENT),
    ]
    assert (
        data_tokens('*** Settings ***\nLibrary    L    as    N\n')[3][1] == T.ARGUMENT
    )
    toks = data_tokens('*** Settings ***\nLibrary    L    WITH\xa0NAME    N\n')
    assert ('WITH\xa0NAME', T.AS) in toks
    assert data_tokens('*** Settings ***\nLibrary\n')[1:] == [('Library', T.LIBRARY)]
    assert data_tokens('*** Settings ***\nLibrary    L    AS\n')[1:] == [
        ('Library', T.LIBRARY),
        ('L', T.NAME),
        ('AS', T.ARGUMENT),
    ]


def test_single_value_and_duplicate_settings_are_errors():
    assert data_tokens('*** Settings ***\nTest Timeout    1    2\n')[1:] == [
        ('Test Timeout', T.ERROR),
        ('1', T.COMMENT),
        ('2', T.COMMENT),
    ]
    assert data_tokens('*** Settings ***\nForce Tags    a\nTest Tags    b\n')[3:] == [
        ('Test Tags', T.ERROR),
        ('b', T.COMMENT),
    ]
    # Settings that may be used many times.
    assert T.ERROR not in [
        t
        for _, t in data_tokens(
            '*** Settings ***\nLibrary    A\nLibrary    B\nMetadata    a    b\nMetadata    c    d\n'
            'Resource    a\nResource    b\nVariables    a\nVariables    b\n'
        )
    ]


def test_indented_line_in_settings_section_is_error():
    assert data_tokens('*** Settings ***\n    Library    X\n')[1:] == [
        ('Library', T.COMMENT),
        ('X', T.COMMENT),
    ]


def test_variables_section_details():
    assert data_tokens(
        '*** Variables ***\n'
        '${X}    a    separator=,    separator=;\n'
        '@{L}    a    separator=,\n'
        '${Y}    a    separator=x    b\n'
        '${Z}=    1\n'
    )[1:] == [
        ('${X}', T.VARIABLE),
        ('a', T.ARGUMENT),
        ('separator=,', T.ARGUMENT),
        ('separator=;', T.OPTION),
        ('@{L}', T.VARIABLE),
        ('a', T.ARGUMENT),
        ('separator=,', T.ARGUMENT),
        ('${Y}', T.VARIABLE),
        ('a', T.ARGUMENT),
        ('separator=x', T.ARGUMENT),
        ('b', T.ARGUMENT),
        ('${Z}=', T.VARIABLE),
        ('1', T.ARGUMENT),
    ]


def test_names_and_bodies():
    text = (
        '*** Test Cases ***\nT    Log    x\n    ...    y\n\n    Kw\nT2\n'
        '*** Tasks ***\nTask\n    Kw\n'
        '*** Keywords ***\nK\n    Log    x\n'
    )
    assert data_tokens(text) == [
        ('*** Test Cases ***', T.TESTCASE_HEADER),
        ('T', T.TESTCASE_NAME),
        ('Log', T.KEYWORD),
        ('x', T.ARGUMENT),
        ('...', T.CONTINUATION),
        ('y', T.ARGUMENT),
        ('Kw', T.KEYWORD),
        ('T2', T.TESTCASE_NAME),
        ('*** Tasks ***', T.TASK_HEADER),
        ('Task', T.TESTCASE_NAME),
        ('Kw', T.KEYWORD),
        ('*** Keywords ***', T.KEYWORD_HEADER),
        ('K', T.KEYWORD_NAME),
        ('Log', T.KEYWORD),
        ('x', T.ARGUMENT),
    ]


def test_snippet_mode_has_no_names_and_ignores_language():
    assert data_tokens('Language: de\nLibrary    Foo\n') == [
        ('Language: de', T.KEYWORD),
        ('Library', T.KEYWORD),
        ('Foo', T.ARGUMENT),
    ]
    # An indented `*` cell is not a header.
    assert data_tokens('    *** x ***\n') == [('*** x ***', T.KEYWORD)]


def test_settings_section_is_classified_first():
    statements = _split_statements(
        '*** Test Cases ***\nT\n    a\n*** Settings ***\nTest Template    Kw\nTest Template    Other\n'
    )
    classifier = _Classifier()
    classifier.classify(statements)
    assert classifier.test_template == 'Kw'
    assert _Classifier().test_template is None


def test_no_data_cell_stays_untyped():
    text = (
        'Language: de\n\n# c\n...\n*** Settings ***\n| Library | | x |\n'
        '*** Test Cases ***\nT\n    ...\n    Log    \n| | Kw | |\n*** Foo ***\n  x\n'
    )
    statements = _split_statements(text)
    _Classifier().classify(statements)
    assert all(t.type is not None for s in statements for t in s)
    assert all(
        t.type == T.SEPARATOR
        for s in statements
        for t in s
        if not t.value and t.type != T.EOL
    )


def test_trailing_empty_pipe_cells_are_not_values():
    assert data_tokens(
        '*** Settings ***\n| Test Timeout | 1 | |\n| Name | n | |\n| Test Template | Kw | |\n| Resource | r | | |\n'
    )[1:] == [
        ('Test Timeout', T.TEST_TIMEOUT),
        ('1', T.ARGUMENT),
        ('Name', T.SUITE_NAME),
        ('n', T.ARGUMENT),
        ('Test Template', T.TEST_TEMPLATE),
        ('Kw', T.NAME),
        ('Resource', T.RESOURCE),
        ('r', T.NAME),
    ]
    assert data_tokens('*** Settings ***\n| Library | L | AS | |\n')[1:] == [
        ('Library', T.LIBRARY),
        ('L', T.NAME),
        ('AS', T.ARGUMENT),
    ]
    assert data_tokens('*** Variables ***\n| ${X} | a | separator=, | |\n')[1:] == [
        ('${X}', T.VARIABLE),
        ('a', T.ARGUMENT),
        ('separator=,', T.OPTION),
    ]


def test_trailing_empty_cells_are_dropped_per_line():
    # Also before a continuation line, like RF.
    assert data_tokens(
        '*** Variables ***\n| ${X} | a | separator=, | |\n| ... | b | |\n'
    )[1:] == [
        ('${X}', T.VARIABLE),
        ('a', T.ARGUMENT),
        ('separator=,', T.ARGUMENT),
        ('...', T.CONTINUATION),
        ('b', T.ARGUMENT),
    ]
    # Empty cells in the middle stay values.
    assert data_tokens('*** Settings ***\n| Test Timeout | | 1 |\n')[1:] == [
        ('Test Timeout', T.ERROR),
        ('1', T.COMMENT),
    ]


def test_continuation_without_data_is_one_empty_value():
    statements = _split_statements(
        '*** Settings ***\nTest Timeout    1\n...\n| Name | n |\n| ... | | |\n'
    )
    classifier = _Classifier()
    classifier.classify(statements)
    assert [t.type for t in statements[1] if t.type not in (T.SEPARATOR, T.EOL)] == [
        T.ERROR,
        T.COMMENT,
        T.CONTINUATION,
    ]
    assert [t.type for t in statements[2] if t.type not in (T.SEPARATOR, T.EOL)] == [
        T.ERROR,
        T.COMMENT,
        T.CONTINUATION,
    ]


def test_trailing_empty_cells_in_body():
    calls = []

    class Recorder(_Classifier):
        def _classify_body_statement(self, cells):
            calls.append([c.value for c in cells])

    Recorder().classify(
        _split_statements('*** Test Cases ***\nT\n| | Log | x | |\n| | ... | |\n')
    )
    assert calls == [['Log', 'x', '']]


def test_empty_cells_before_pipe_continuation_are_not_values():
    text = '*** Settings ***\n| Test Timeout | 1 |\n| | ... | |\n| Name | n |\n| | ... | m |\n'
    assert data_tokens(text)[1:] == [
        ('Test Timeout', T.ERROR),
        ('1', T.COMMENT),
        ('...', T.CONTINUATION),
        ('Name', T.ERROR),
        ('n', T.COMMENT),
        ('...', T.CONTINUATION),
        ('m', T.COMMENT),
    ]
    assert data_tokens(
        '*** Settings ***\n| Name | n |\n| | ... |\n| Test Timeout | 1 |\n'
    )[1:] == [
        ('Name', T.ERROR),
        ('n', T.COMMENT),
        ('...', T.CONTINUATION),
        ('Test Timeout', T.TEST_TIMEOUT),
        ('1', T.ARGUMENT),
    ]


def test_permissive_unknown_and_repeated_settings_in_english_section():
    toks = data_tokens(
        'Language: custom.py\n*** Settings ***\nBibliothek    Collections\n'
        'Library    String    AS    S\nTest Timeout    1\n'
        'Test Timeout    2\nName    a    b\n'
    )
    assert toks[2:] == [
        ('Bibliothek', T.SETTING),
        ('Collections', T.ARGUMENT),
        ('Library', T.LIBRARY),
        ('String', T.NAME),
        ('AS', T.AS),
        ('S', T.NAME),
        ('Test Timeout', T.TEST_TIMEOUT),
        ('1', T.ARGUMENT),
        ('Test Timeout', T.SETTING),
        ('2', T.ARGUMENT),
        ('Name', T.SETTING),
        ('a', T.ARGUMENT),
        ('b', T.ARGUMENT),
    ]


def test_unknown_setting_without_language_line_is_error():
    assert data_tokens('*** Settings ***\nBibliothek    Collections\n')[1:] == [
        ('Bibliothek', T.ERROR),
        ('Collections', T.COMMENT),
    ]


def test_every_generated_name_has_rules():
    assert {t for types in HEADERS.values() for t in types} == {
        T.SETTING_HEADER,
        T.VARIABLE_HEADER,
        T.TESTCASE_HEADER,
        T.TASK_HEADER,
        T.KEYWORD_HEADER,
        T.COMMENT_HEADER,
    }
    assert {t for types in SETTINGS.values() for t in types} == set(_SETTINGS)


def test_generated_setting_types_like_rf():
    english = SETTINGS['en']
    assert english[T.SUITE_NAME] == ('Name',)
    assert english[T.TEST_TIMEOUT] == ('Test Timeout', 'Task Timeout')
    # Names RF accepts in every language without translating them.
    assert english[T.TEST_TAGS] == ('Test Tags', 'Task Tags', 'Force Tags')
    assert english[T.DEFAULT_TAGS] == ('Default Tags',)
    assert english[T.RETURN] == ('Return',)
