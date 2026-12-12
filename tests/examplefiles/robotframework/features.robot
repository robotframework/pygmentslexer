This free text before the first header is an implicit comment section.

*** Settings ***
Documentation     Shopping cart tests.
...               Second documentation line with ${VARIABLE} and \n escape.
Metadata          Version    2.4.1
Metadata          Owner      QA team
Name              Shopping Cart
Library           Collections
Library           OperatingSystem
Library           String    AS    Str
Library           DateTime    WITH NAME    DT
Library           ShopLibrary    ${BASE_URL}    timeout=10s    AS    Shop
Resource          common.resource
Variables         variables.py    ${ENV}
Suite Setup       Open Shop    ${BASE_URL}
Suite Teardown    Close Shop
Task Setup        Reset Cart
Task Teardown     Log    Task finished
Task Timeout      2 minutes
Force Tags        regression
Default Tags      nightly
Keyword Tags      cart

*** Variables ***
${BASE_URL}       https://shop.example.com
${COUNT: int}     42
${RATIO: float}   0.75
${NAMES: list[str]}    alice    bob
${EMPTY_VALUE}    ${EMPTY}
${HEX}            ${0x1F}
${PATH}           %{HOME=/tmp}/shop
${JOINED}         one    two    three    separator=-
@{USERS}          alice    bob    carol
@{MIXED}          ${1}    ${TRUE}    ${NONE}
&{CREDENTIALS}    user=alice    password=secret
&{OPTIONS}        retries=${3}    verbose=${FALSE}
${CALCULATED}     ${{ $COUNT * 2 }}
${NESTED}         ${CREDENTIALS}[user]
${LONG_LIST}      first
...               second
...               third

*** Test Cases ***
Add Single Item
    [Documentation]    Adds one item and checks the total.
    [Tags]    cart    quick
    [Setup]    Reset Cart
    [Timeout]    30 seconds
    [Template]    NONE
    Add Item    apple    1
    ${total} =    Get Total
    Should Be Equal As Numbers    ${total}    1.5
    # A full line comment
    Log    Done    # a trailing comment
    [Teardown]    Log    Teardown of the test

Login With Gherkin Style
    Given the shop is open
    When the user logs in as "alice" with password "secret"
    And the user opens the cart
    Then the cart should be empty
    But no error should be shown

Templated Test
    [Template]    Add Items Should Give Total
    apple     1.5
    banana    ${2.0}
    FOR    ${fruit}    IN    cherry    plum
        ${fruit}    1
    END

Loops
    FOR    ${item}    IN    apple    banana    cherry
        Log    ${item}
    END
    FOR    ${index}    IN RANGE    10
        Log    ${index}
        IF    ${index} > 5    BREAK
        IF    ${index} % 2    CONTINUE
    END
    FOR    ${index}    ${item}    IN ENUMERATE    @{USERS}    start=1
        Log    ${index}: ${item}
    END
    FOR    ${name}    ${price}    IN ZIP    ${NAMES}    ${PRICES}    mode=SHORTEST    fill=0
        Log Many    ${name}    ${price}
    END

Conditionals
    IF    $COUNT > 10
        Log    Many
    ELSE IF    $COUNT > 5
        Log    Some
    ELSE
        Log    Few
    END
    IF    '${BASE_URL}'.startswith('https')    Log    Secure
    ${status} =    IF    $COUNT    Set Variable    yes    ELSE    Set Variable    no
    IF    $COUNT == 1    Log    one    ELSE IF    $COUNT == 2    Log    two    ELSE    Log    other
    ${x}    ${y} =    IF    ${TRUE}    Create List    1    2    ELSE    Create List    3    4

Error Handling
    TRY
        Fail    Something went wrong
    EXCEPT    Something *    type=GLOB
        Log    glob matched
    EXCEPT    ValueError: .*    type=REGEXP    AS    ${error}
        Log    ${error}
    EXCEPT    AS    ${error}
        Log    ${error}
    ELSE
        Log    No error
    FINALLY
        Log    Always
    END

While And Groups
    ${n} =    Set Variable    ${0}
    WHILE    $n < 5    limit=10    on_limit=pass    on_limit_message=Too many
        ${n} =    Evaluate    $n + 1
    END
    WHILE    True    limit=3x
        BREAK
    END
    GROUP    Prepare data
        Create File    ${TEMPDIR}/data.txt
        Log    ${TEMPDIR}
    END

Variables And Values
    VAR    ${name}    value
    VAR    ${local}    value    scope=TEST
    VAR    @{items}    a    b    c    scope=SUITE
    VAR    &{pairs}    a=1    b=2    scope=GLOBAL
    VAR    ${text}    first    second    separator=\n
    Log    ${EMPTY} ${SPACE} ${TRUE} ${FALSE} ${NONE} ${null}
    Log    ${1} ${-1.5} ${1e3} ${0x1F} ${0o17} ${0b101}
    Log    ${CREDENTIALS}[user] ${USERS}[0] ${MATRIX}[1][2]
    Log    ${prefix_${kind}_suffix}
    Log    ${a${b}} %{HOME=/tmp} %{PATH}
    Log    ${{ $COUNT + len($USERS) }}
    Log    ${{ [x for x in range(3)] }}
    Log    Escapes: \n \t \\ \${not a variable} \x41 \u00e4 \U0001F600
    Log    @{USERS}    &{CREDENTIALS}
    Log    ${unclosed
    Log    $not_a_variable

Continuation Lines
    Log Many    first    second
    ...    third    fourth
    ...    fifth
    Create Dictionary
    ...    key=value
    ...    other=${1}

*** Tasks ***
Process Orders
    [Documentation]    Tasks use the same syntax as tests.
    [Tags]    rpa
    FOR    ${order}    IN    @{ORDERS}
        Process Order    ${order}
    END

*** Keywords ***
Add Items Should Give Total
    [Documentation]    Templated test body: arguments are the keyword's input.
    [Arguments]    ${item}    ${expected: float}=0
    ${total} =    Get Total For    ${item}
    Should Be Equal As Numbers    ${total}    ${expected}

Add Item
    [Arguments]    ${name}    ${quantity: int}=1    @{extra}    &{options}
    [Tags]    cart
    [Timeout]    10 seconds
    [Setup]    Log    Adding ${name}
    Log    ${name} x ${quantity}
    [Teardown]    Log    Added ${name}

Get Total
    [Return]    ${total}

Get Total For
    [Arguments]    ${item}
    ${price} =    Evaluate    len($item) * 0.5
    RETURN    ${price}

Find First Even
    [Arguments]    @{numbers}
    FOR    ${number}    IN    @{numbers}
        IF    $number % 2 == 0
            RETURN    ${number}
        END
    END
    RETURN    ${NONE}

The user logs in as "${user}" with password "${password}"
    Log    Logging in ${user}

The user ${action:opens|closes} the cart
    Log    ${action}

The cart should be ${state:\w+}
    Log    ${state}

The shop is open
    No Operation

The user opens the cart
    No Operation

The cart should be empty
    No Operation

No error should be shown
    No Operation

*** Comments ***
Anything in this section is a comment.
Even ${variables} and FOR loops.
