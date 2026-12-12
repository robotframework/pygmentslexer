# AI policy

AI tools and coding agents are welcome here. What matters is that a person
understands what they submit and stays responsible for it. This applies to
pull requests, issues, comments, review replies and documentation. It adds to
[`CONTRIBUTING.md`](CONTRIBUTING.md) and exists to protect the maintainers'
time.

*Adapted from the [AI policy of RobotCode](https://github.com/robotcodedev/robotcode/blob/main/AI_POLICY.md).*

## You are responsible

Whatever tools you used, you submit the work and you answer for it. Before you
submit:

- Understand every change and be able to explain it in the review.
- Review all generated code, tests and text yourself.
- Run the checks described in `CONTRIBUTING.md`: the tests with Robot
  Framework's test data, `invoke lint` and the golden files.
- Keep the change focused: no unrelated refactoring, reformatting or generated
  noise.
- Never edit generated files by hand. Regenerate them and say how:
  `_robotframework_builtins.py` with `invoke builtins`, the golden files with
  `invoke goldens`.
- Answer the review yourself.

## Say when AI did substantial work

If an AI tool wrote a substantial part of a pull request, issue or comment,
say so in its description, in one sentence; for example: "Parts of this change
were drafted with an AI assistant and reviewed and tested by me." Spelling
fixes, formatting, AI-reviews and ordinary editor completion need no note.
A note or AI-review does not replace your own review.

## License and origin

Everything you submit must fit the project's license (BSD 2-Clause), and you
must have the right to submit it. Treat generated output as untrusted: do not
submit code whose origin you cannot judge or that looks copied from another
project. Code adapted from Robot Framework is fine, as the Robot Framework
Foundation owns both projects; name the Robot Framework function it follows,
as the rest of the code does, and mark code adapted from it as described in
`docs/adr/0003-bsd-2-clause-license.md`. **You**, not the tool, are the author!

## Issues and comments

AI may help you write, but post only text you have read and edited. Keep it
short: what is wrong, the Robot Framework data that shows it, what you
expected. A bug report needs data that reproduces it.

## Pull requests

AI-assisted pull requests meet the same standards as any other. In particular
for this project:

- Tests cover the behavior, not only the lines changed.
- The standalone lexer still imports nothing but Pygments and the standard
  library, and still handles any input in linear time.
- Both backends still agree over Robot Framework's test data.
- The pull request does not leave investigation, cleanup or design work to the
  maintainers.

## Low-effort submissions

Maintainers may close without detailed review what looks generated without
understanding: changes from a superficial scan, broad mechanical edits,
needless abstractions, comments or tests, changes that misread how the lexer
or Robot Framework works, or anything not verified. Resubmitting the same is
not acceptable.

## Enforcement

The maintainers decide. They may ask for changes with a pointer to this
policy, or close the submission. You are welcome to explain the context in the
same pull request or issue.
