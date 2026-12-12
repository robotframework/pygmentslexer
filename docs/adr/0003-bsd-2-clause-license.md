# BSD 2-Clause license, with code adapted from Robot Framework

The standalone lexer is copied into Pygments, which is licensed under the BSD
2-Clause License; this repository was licensed under the Apache License 2.0.
The same code would have had two licenses, and every copy into Pygments would
have needed a license change. The lexer also follows Robot Framework's lexer
closely, and some functions are adapted from it, while Robot Framework is
licensed under the Apache License 2.0.

The Robot Framework Foundation holds all rights to Robot Framework and to this
repository; Nokia transferred its rights to the Foundation. It therefore
licenses this repository under the BSD 2-Clause License (`LICENSE.txt`), the
same as Pygments, and contributes the code adapted from Robot Framework under
it as well:

- Functions adapted from Robot Framework carry the comment
  `# Adapted from Robot Framework (Apache License 2.0), see the module docstring.`;
  the module docstring of `robotframework.py` says that Robot Framework is
  licensed under the Apache License 2.0 and that the Foundation contributes
  these functions under the module's license.
- The data in `_robotframework_builtins.py` is names and translations
  extracted from Robot Framework's `robot.conf.languages`; its docstring says
  so in the same way. Its generator is written for this project; it shares
  only the regeneration convention (`if __name__ == '__main__':`) with
  Pygments' other builtins modules.
- Code from the 1.1 lexer, written at Nokia, is not part of 2.0: the lexer is
  a complete rewrite.

`upstream.relicense` now replaces only the copyright line with Pygments'; the
license line of the modules is already BSD. Contributions to this repository
must fit the BSD 2-Clause License (`AI_POLICY.md`, `CONTRIBUTING.md`).

Rejected:

- Keeping Apache 2.0 here and contributing the modules under BSD only to
  Pygments: two licenses for one code base, a license change on every copy,
  and contributors here could not see under which license their code ends up
  in Pygments.
- BSD for this repository, with the adapted functions still under Apache 2.0:
  Pygments would get a file with two licenses, as its old Robot Framework
  lexer has with its Nokia Apache 2.0 notice, which is harder for Pygments and
  for everyone who redistributes it.

Consequences: release 2.0 changes the license from Apache 2.0 to BSD 2-Clause,
which the release notes state. Code adapted from Robot Framework later needs
the same comment.
