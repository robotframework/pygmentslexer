#!/usr/bin/env python
"""Compare lexing speed of the current lexer with the v1.1 lexer.

Usage: python benchmarks/bench.py [--corpus DIR]

The corpus is a directory with ``.robot`` and ``.resource`` files. It defaults
to the ``RF_CORPUS`` environment variable or ``../robotframework/atest/testdata``.
The v1.1 lexer is read from git (``git show v1.1:robotframeworklexer.py``) and
loaded into a temporary module. The new lexer is timed with the native
backend and, if Robot Framework is installed, with the ``auto`` backend,
which uses Robot Framework's lexer. Exits with 1 if the new lexer with the
native backend is slower than the v1.1 lexer.
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import subprocess
import sys
import tempfile
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from robotframeworklexer import RobotFrameworkLexer, _rf_backend  # noqa: E402

REPEATS = 5


def git(*args):
    return subprocess.run(
        ['git', *args], cwd=ROOT, check=True, capture_output=True
    ).stdout


def load_old_lexer():
    try:
        git('rev-parse', '--git-dir')
    except FileNotFoundError:
        sys.exit('Cannot read the v1.1 lexer: git is not installed.')
    except subprocess.CalledProcessError:
        sys.exit(f'Cannot read the v1.1 lexer: {ROOT} is not a git checkout.')
    try:
        source = git('show', 'v1.1:robotframeworklexer.py')
    except subprocess.CalledProcessError:
        sys.exit(
            'Cannot read the v1.1 lexer: git tag v1.1 not found - run `git fetch --tags`.'
        )
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'robotframeworklexer_v11.py'
        path.write_bytes(source)
        spec = importlib.util.spec_from_file_location('robotframeworklexer_v11', path)
        module = importlib.util.module_from_spec(spec)
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', SyntaxWarning)
            spec.loader.exec_module(module)
    return module.RobotFrameworkLexer


def read_corpus(corpus):
    texts = []
    for path in sorted(Path(corpus).rglob('*')):
        if path.suffix not in ('.robot', '.resource') or not path.is_file():
            continue
        try:
            texts.append(path.read_text(encoding='utf-8'))
        except UnicodeDecodeError:
            continue
    return texts


def timeit(lexer, texts):
    start = time.perf_counter()
    for _ in range(REPEATS):
        for text in texts:
            list(lexer.get_tokens(text))
    return time.perf_counter() - start


def main():
    default = (
        os.environ.get('RF_CORPUS')
        or ROOT.parent / 'robotframework' / 'atest' / 'testdata'
    )
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--corpus', default=default, help='directory with test data')
    args = parser.parse_args()
    if not Path(args.corpus).is_dir():
        sys.exit(f'Corpus directory {args.corpus} does not exist.')
    texts = read_corpus(args.corpus)
    if not texts:
        sys.exit(f'No .robot or .resource files found in {args.corpus}.')
    old_time = timeit(load_old_lexer()(), texts)
    new_time = timeit(RobotFrameworkLexer(backend='native'), texts)
    ratio = new_time / old_time
    size = sum(len(t.encode('utf-8')) for t in texts)
    print(f'Corpus: {args.corpus} ({len(texts)} files, {size} bytes, {REPEATS} rounds)')
    print(f'v1.1 lexer:          {old_time:.2f} s')
    print(f'New lexer, native:   {new_time:.2f} s')
    print(f'Ratio new/old:       {ratio:.2f}')
    if _rf_backend._robot_lexer() is None:
        print('New lexer, auto:     Robot Framework 7.2 or newer is not installed')
    else:
        auto_time = timeit(RobotFrameworkLexer(backend='auto'), texts)
        print(f'New lexer, auto:     {auto_time:.2f} s')
        print(f'Ratio auto/native:   {auto_time / new_time:.2f}')
    return 1 if ratio > 1.0 else 0


if __name__ == '__main__':
    sys.exit(main())
