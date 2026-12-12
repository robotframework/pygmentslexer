from util import T, data_tokens


def body(lines):
    return data_tokens(
        '*** Test Cases ***\nT\n' + ''.join('    ' + line + '\n' for line in lines)
    )[2:]


def kw_body(lines):
    return data_tokens(
        '*** Keywords ***\nK\n' + ''.join('    ' + line + '\n' for line in lines)
    )[2:]


def snippet(lines):
    return data_tokens(''.join(line + '\n' for line in lines))


def test_keyword_call_with_assign():
    assert body(['${a}    @{b} =    Kw    x']) == [
        ('${a}', T.ASSIGN),
        ('@{b} =', T.ASSIGN),
        ('Kw', T.KEYWORD),
        ('x', T.ARGUMENT),
    ]


def test_assign_with_items_nesting_and_non_assigns():
    assert body(['${d}[k]=    &{x${i}}    Kw']) == [
        ('${d}[k]=', T.ASSIGN),
        ('&{x${i}}', T.ASSIGN),
        ('Kw', T.KEYWORD),
    ]
    assert body(['${}    Kw'])[0] == ('${}', T.KEYWORD)
    assert body(['%{X}=    Kw'])[0] == ('%{X}=', T.KEYWORD)
    assert body(['${a}==    Kw'])[0] == ('${a}==', T.KEYWORD)
    assert body(['Kw    ${a}'])[1] == ('${a}', T.ARGUMENT)


def test_for_in_enumerate_with_option():
    assert body(['FOR    ${i}    ${x}    IN ENUMERATE    a    start=1', 'END']) == [
        ('FOR', T.FOR),
        ('${i}', T.VARIABLE),
        ('${x}', T.VARIABLE),
        ('IN ENUMERATE', T.FOR_SEPARATOR),
        ('a', T.ARGUMENT),
        ('start=1', T.OPTION),
        ('END', T.END),
    ]


def test_for_zip_options_and_options_only_for_matching_separator():
    toks = body(['FOR    ${x}    IN ZIP    ${a}    mode=STRICT    fill=-', 'END'])
    assert ('mode=STRICT', T.OPTION) in toks
    assert ('fill=-', T.OPTION) in toks
    assert ('start=1', T.ARGUMENT) in body(['FOR    ${x}    IN    start=1', 'END'])
    assert ('IN\xa0RANGE', T.FOR_SEPARATOR) in body(
        ['FOR    ${x}    IN\xa0RANGE    3', 'END']
    )


def test_inline_if_with_else():
    assert body(['${r} =    IF    $x    Kw    ELSE    RETURN']) == [
        ('${r} =', T.ASSIGN),
        ('IF', T.INLINE_IF),
        ('$x', T.ARGUMENT),
        ('Kw', T.KEYWORD),
        ('ELSE', T.ELSE),
        ('RETURN', T.RETURN_STATEMENT),
    ]


def test_inline_if_else_if_and_branch_assign():
    assert body(
        ['IF    $a    ${x}    Kw    ELSE IF    $b    BREAK    ELSE    END']
    ) == [
        ('IF', T.INLINE_IF),
        ('$a', T.ARGUMENT),
        ('${x}', T.ASSIGN),
        ('Kw', T.KEYWORD),
        ('ELSE IF', T.ELSE_IF),
        ('$b', T.ARGUMENT),
        ('BREAK', T.BREAK),
        ('ELSE', T.ELSE),
        ('END', T.KEYWORD),
    ]


def test_if_with_two_cells_is_block():
    assert body(['IF    $x', 'Kw', 'ELSE IF    $y', 'ELSE', 'END']) == [
        ('IF', T.IF),
        ('$x', T.ARGUMENT),
        ('Kw', T.KEYWORD),
        ('ELSE IF', T.ELSE_IF),
        ('$y', T.ARGUMENT),
        ('ELSE', T.ELSE),
        ('END', T.END),
    ]


def test_try_except_as_and_type_option():
    toks = body(
        ['TRY', 'Kw', 'EXCEPT    E*    type=glob    AS    ${e}', 'FINALLY', 'END']
    )
    assert ('type=glob', T.OPTION) in toks
    assert ('AS', T.AS) in toks
    assert ('${e}', T.VARIABLE) in toks
    assert toks[0] == ('TRY', T.TRY)
    assert ('FINALLY', T.FINALLY) in toks


def test_while_group_var_options():
    assert ('limit=5', T.OPTION) in body(['WHILE    True    limit=5', 'BREAK', 'END'])
    assert body(['GROUP    G', 'END'])[0:2] == [('GROUP', T.GROUP), ('G', T.ARGUMENT)]
    assert body(['VAR    ${x}    1    scope=TEST']) == [
        ('VAR', T.VAR),
        ('${x}', T.VARIABLE),
        ('1', T.ARGUMENT),
        ('scope=TEST', T.OPTION),
    ]
    assert body(['VAR    @{x}    1    separator=,'])[-1] == ('separator=,', T.ARGUMENT)


def test_misplaced_control_words_and_test_return():
    assert body(['END'])[0] == ('END', T.ERROR)
    assert body(['BREAK'])[0] == ('BREAK', T.ERROR)
    assert body(['[Return]    x'])[0] == ('[Return]', T.ERROR)
    assert body(['RETURN    x']) == [('RETURN', T.ERROR), ('x', T.ARGUMENT)]
    assert body(['FOR    ${x}    IN    a', 'ELSE', 'EXCEPT', 'END'])[4:7] == [
        ('ELSE', T.ERROR),
        ('EXCEPT', T.ERROR),
        ('END', T.END),
    ]


def test_control_words_allowed_in_any_block_like_rf():
    # RF's lexer accepts BREAK, CONTINUE and RETURN in every block.
    assert body(['IF    $x', 'BREAK', 'RETURN', 'END'])[2:4] == [
        ('BREAK', T.BREAK),
        ('RETURN', T.RETURN_STATEMENT),
    ]


def test_control_words_are_case_sensitive():
    assert body(['for    ${x}    in    a'])[0] == ('for', T.KEYWORD)
    assert body(['end'])[0] == ('end', T.KEYWORD)


def test_keyword_settings_and_return():
    assert kw_body(['[Setup]    Kw', 'RETURN    1'])[:3] == [
        ('[Setup]', T.SETUP),
        ('Kw', T.NAME),
        ('RETURN', T.RETURN_STATEMENT),
    ]


def test_test_and_keyword_settings():
    assert body(
        ['[Documentation]    a    b', '[ Tags ]    t', '[Metadata]    N    v']
    ) == [
        ('[Documentation]', T.DOCUMENTATION),
        ('a', T.ARGUMENT),
        ('b', T.ARGUMENT),
        ('[ Tags ]', T.TAGS),
        ('t', T.ARGUMENT),
        ('[Metadata]', T.METADATA),
        ('N', T.NAME),
        ('v', T.ARGUMENT),
    ]
    assert kw_body(['[Arguments]    ${a}', '[Return]    ${a}']) == [
        ('[Arguments]', T.ARGUMENTS),
        ('${a}', T.ARGUMENT),
        ('[Return]', T.RETURN),
        ('${a}', T.ARGUMENT),
    ]


def test_setting_errors():
    assert body(['[Arguments]    ${a}']) == [
        ('[Arguments]', T.ERROR),
        ('${a}', T.COMMENT),
    ]
    assert kw_body(['[Template]    X'])[0] == ('[Template]', T.ERROR)
    assert body(['[Timeout]    1    2'])[0] == ('[Timeout]', T.ERROR)
    assert body(['[Tags]    a', '[Tags]    b'])[2] == ('[Tags]', T.ERROR)
    assert body(['[Metadata]    a    1', '[Metadata]    b    2'])[3] == (
        '[Metadata]',
        T.METADATA,
    )


def test_settings_only_at_top_level():
    assert body(['FOR    ${x}    IN    a', '[Tags]    t', 'END'])[4] == (
        '[Tags]',
        T.KEYWORD,
    )


def test_settings_reset_per_test():
    toks = data_tokens('*** Test Cases ***\nA\n    [Tags]    a\nB\n    [Tags]    b\n')
    assert toks.count(('[Tags]', T.TAGS)) == 2


def test_old_for_is_keyword_call():
    assert body([':FOR    ${i}    IN    a'])[0] == (':FOR', T.KEYWORD)
    assert body(['\\    Kw'])[0] == ('\\', T.KEYWORD)


def test_template_set_after_tests_applies_inside_for():  # Review Focus 4
    toks = data_tokens(
        '*** Test Cases ***\nT\n    FOR    ${i}    IN    a\n        Kw    ${i}\n'
        '    END\n*** Settings ***\nTest Template    Tmpl\n'
    )
    assert ('Kw', T.ARGUMENT) in toks


def test_template_setting_after_calls_applies_to_whole_test():
    toks = body(['${x}    Kw', '[Template]    Tmpl'])
    assert toks[:2] == [('${x}', T.ARGUMENT), ('Kw', T.ARGUMENT)]
    assert toks[2:] == [('[Template]', T.TEMPLATE), ('Tmpl', T.NAME)]
    toks = data_tokens('*** Test Cases ***\nA\n    [Template]    X\nB\n    Kw\n')
    assert toks[-1] == ('Kw', T.KEYWORD)


def test_template_applies_in_inline_if_but_not_in_keywords():
    toks = data_tokens(
        '*** Settings ***\nTest Template    X\n*** Test Cases ***\nT\n'
        '    IF    $a    Kw\n*** Keywords ***\nK\n    Kw2\n'
    )
    assert ('Kw', T.ARGUMENT) in toks
    assert ('IF', T.INLINE_IF) in toks
    assert ('Kw2', T.KEYWORD) in toks


def test_template_none_disables():
    toks = data_tokens(
        '*** Settings ***\nTest Template    X\n*** Test Cases ***\nT\n    [Template]    NONE\n    Kw\n'
    )
    assert ('Kw', T.KEYWORD) in toks
    toks = data_tokens(
        '*** Settings ***\nTest Template    X\n*** Test Cases ***\nT\n    [Template]\n    Kw\n'
    )
    assert ('Kw', T.KEYWORD) in toks


def test_snippet_is_a_keyword_body():
    assert snippet(['[Arguments]    ${a}', '[Template]    X', 'Kw', 'RETURN    1']) == [
        ('[Arguments]', T.ARGUMENTS),
        ('${a}', T.ARGUMENT),
        ('[Template]', T.ERROR),
        ('X', T.COMMENT),
        ('Kw', T.KEYWORD),
        ('RETURN', T.RETURN_STATEMENT),
        ('1', T.ARGUMENT),
    ]


# A language RF does not know may be a custom language module: permissive mode.


def test_permissive_unknown_bracket_setting():
    toks = data_tokens(
        'Language: custom.py\n*** Testfälle ***\nT\n    [Dokumentation]    x\n'
    )
    assert ('[Dokumentation]', T.SETTING) in toks
    assert ('x', T.ARGUMENT) in toks


def test_permissive_known_settings_stay_normal_and_wrong_context_is_no_error():
    toks = data_tokens(
        'Language: custom.py\n*** Test Cases ***\nT\n    [Tags]    a\n    [Arguments]    ${a}\n'
    )
    assert ('[Tags]', T.TAGS) in toks
    assert ('[Arguments]', T.SETTING) in toks
    assert ('${a}', T.ARGUMENT) in toks


def test_unclosed_blocks_end_with_test():
    toks = data_tokens(
        '*** Test Cases ***\nA\n    FOR    ${x}    IN    a\nB\n    END\n'
    )
    assert toks[-1] == ('END', T.ERROR)


def test_group_in_inline_if_takes_following_branches_like_rf():
    assert body(['IF    $a    GROUP    x    ELSE    Kw    END    ELSE    Y'])[2:] == [
        ('GROUP', T.GROUP),
        ('x', T.ARGUMENT),
        ('ELSE', T.ERROR),
        ('Kw', T.KEYWORD),
        ('END', T.ARGUMENT),
        ('ELSE', T.ERROR),
        ('Y', T.KEYWORD),
    ]


def test_else_if_with_other_whitespace_is_no_syntax_error():
    assert body(['ELSE\xa0IF    x'])[0] == ('ELSE\xa0IF', T.KEYWORD)
    assert body(['IF    $a', 'ELSE\xa0IF    $b', 'END'])[2] == ('ELSE\xa0IF', T.ELSE_IF)


def test_except_with_two_as_markers_like_rf():
    # Options are looked for only before the last AS.
    assert body(['TRY', 'EXCEPT    a    type=glob    AS    ${e}    AS    ${f}', 'END'])[
        1:-1
    ] == [
        ('EXCEPT', T.EXCEPT),
        ('a', T.ARGUMENT),
        ('type=glob', T.ARGUMENT),
        ('AS', T.AS),
        ('${e}', T.VARIABLE),
        ('AS', T.AS),
        ('${f}', T.VARIABLE),
    ]


def test_inline_if_parts_at_the_end_of_the_statement():
    assert body(['${x}    IF']) == [('${x}', T.ASSIGN), ('IF', T.KEYWORD)]
    assert body(['IF    $a    Log    1    ELSE    IF']) == [
        ('IF', T.INLINE_IF),
        ('$a', T.ARGUMENT),
        ('Log', T.KEYWORD),
        ('1', T.ARGUMENT),
        ('ELSE', T.ELSE),
        ('IF', T.INLINE_IF),
    ]
    # The cell after ELSE IF is its condition, whatever it holds.
    assert body(['IF    $a    K    ELSE IF    ELSE    K2']) == [
        ('IF', T.INLINE_IF),
        ('$a', T.ARGUMENT),
        ('K', T.KEYWORD),
        ('ELSE IF', T.ELSE_IF),
        ('ELSE', T.ARGUMENT),
        ('K2', T.KEYWORD),
    ]


def test_var_options_depend_on_variable_type():
    assert body(['VAR    ${x}    a    separator=-    scope=TEST']) == [
        ('VAR', T.VAR),
        ('${x}', T.VARIABLE),
        ('a', T.ARGUMENT),
        ('separator=-', T.OPTION),
        ('scope=TEST', T.OPTION),
    ]
    assert body(['VAR    @{x}    a    separator=-    scope=TEST']) == [
        ('VAR', T.VAR),
        ('@{x}', T.VARIABLE),
        ('a', T.ARGUMENT),
        ('separator=-', T.ARGUMENT),
        ('scope=TEST', T.OPTION),
    ]
    assert body(['VAR']) == [('VAR', T.VAR)]


def test_permissive_repeated_and_overfull_body_settings():
    toks = data_tokens(
        'Language: custom.py\n*** Test Cases ***\nT\n    [Tags]    a\n    [Tags]    b\n    [Timeout]    1    2\n'
    )
    assert toks[3:] == [
        ('[Tags]', T.TAGS),
        ('a', T.ARGUMENT),
        ('[Tags]', T.SETTING),
        ('b', T.ARGUMENT),
        ('[Timeout]', T.SETTING),
        ('1', T.ARGUMENT),
        ('2', T.ARGUMENT),
    ]


def test_unclosed_block_before_keyword_section():
    toks = data_tokens(
        '*** Test Cases ***\nT\n    IF    $x\n        Log    x\n*** Keywords ***\nK\n    END\n    RETURN    1\n'
    )
    assert toks[-5:] == [
        ('*** Keywords ***', T.KEYWORD_HEADER),
        ('K', T.KEYWORD_NAME),
        ('END', T.ERROR),
        ('RETURN', T.RETURN_STATEMENT),
        ('1', T.ARGUMENT),
    ]


def test_translated_body_settings_like_rf():
    toks = data_tokens(
        'Language: de\n*** Testfälle ***\nT\n    [Dokumentation]    x\n'
        '    [Marker]    a\n    [Tags]    b\n    [Argumente]    ${a}\n'
        '*** Schlüsselwörter ***\nK\n    [Argumente]    ${a}\n'
        '    [Return]    x\n'
    )
    assert toks[2:] == [
        ('T', T.TESTCASE_NAME),
        ('[Dokumentation]', T.DOCUMENTATION),
        ('x', T.ARGUMENT),
        ('[Marker]', T.TAGS),
        ('a', T.ARGUMENT),
        # Translated and English names are one setting: allowed only once.
        ('[Tags]', T.ERROR),
        ('b', T.COMMENT),
        ('[Argumente]', T.ERROR),
        ('${a}', T.COMMENT),
        ('*** Schlüsselwörter ***', T.KEYWORD_HEADER),
        ('K', T.KEYWORD_NAME),
        ('[Argumente]', T.ARGUMENTS),
        ('${a}', T.ARGUMENT),
        ('[Return]', T.RETURN),
        ('x', T.ARGUMENT),
    ]


def test_translated_test_template():
    toks = data_tokens(
        'Language: de\n*** Einstellungen ***\nTestvorlage    Kw\n'
        '*** Testfälle ***\nT\n    a    b\nU\n    [Vorlage]    NONE\n'
        '    Log    c\n'
    )
    assert toks[2:] == [
        ('Testvorlage', T.TEST_TEMPLATE),
        ('Kw', T.NAME),
        ('*** Testfälle ***', T.TESTCASE_HEADER),
        ('T', T.TESTCASE_NAME),
        ('a', T.ARGUMENT),
        ('b', T.ARGUMENT),
        ('U', T.TESTCASE_NAME),
        ('[Vorlage]', T.TEMPLATE),
        ('NONE', T.NAME),
        ('Log', T.KEYWORD),
        ('c', T.ARGUMENT),
    ]
