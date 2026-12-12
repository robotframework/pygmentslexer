| *** Settings *** |
| Documentation | Pipe separated file |
| Library | Collections |
| Suite Setup | Log | Starting |
| Test Setup | Log | Test start |
| Test Teardown | Log | Test end |
| Test Template | Greet |
| Test Timeout | 1 minute |
| Test Tags | pipes |

| *** Variables *** |
| ${GREETING} | Hello, world |
| @{LIST} | one | two | three |

| *** Test Cases *** |
| Greet Everybody |
| | [Documentation] | Loops over a list. |
| | FOR | ${name} | IN | @{LIST} |
| | | ${name} |
| | END |
| | Alice | |

| *** Keywords *** |
| Greet |
| | [Arguments] | ${name} |
| | IF | $name |
| | | Log | ${GREETING}, ${name}! |
| | | ... | console=yes |
| | END |
| | Log Many | a |  b |	c |

| Tabbed |
|	|	Log	|	x	|
|	|	Log Many	|	y	|	z	|
