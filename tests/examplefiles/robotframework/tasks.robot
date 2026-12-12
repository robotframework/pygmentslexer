*** Settings ***
Documentation     An RPA file: tasks with a template from Task Template.
Task Template     Archive Invoice
Task Tags         rpa    invoices
Task Timeout      5 minutes

*** Tasks ***
Archive January
    2026-01    ${INBOX}

Archive February
    [Tags]    monthly
    2026-02    ${INBOX}/february

Archive Nothing
    [Template]    NONE
    Log    Template disabled: this is a keyword call.

*** Variables ***
${INBOX}          /data/inbox

*** Keywords ***
Archive Invoice
    [Arguments]    ${month}    ${folder}=${INBOX}
    Log    Archiving ${month} from ${folder}
