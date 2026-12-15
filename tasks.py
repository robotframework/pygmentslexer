"""Developer tasks. Run `invoke --list` for an overview."""

import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

from invoke import task

from upstream import copy_to_pygments, drift

ROOT = Path(__file__).parent
MODULE = ROOT / 'robotframeworklexer' / '__init__.py'
BUILTINS = ROOT / 'robotframeworklexer' / '_robotframework_builtins.py'
DEFAULT_CORPUS = ROOT.parent / 'robotframework' / 'atest' / 'testdata'

# The tasks work on the repository, wherever invoke is run.
os.chdir(ROOT)


def _command(*args):
    """A command line of ``args``, quoted for the shell invoke uses."""
    return subprocess.list2cmdline(args) if os.name == 'nt' else shlex.join(args)


@task
def test(c, corpus=None, k=None):
    """Run the test suite, optionally against an RF test data corpus."""
    env = {'RF_CORPUS': str(corpus)} if corpus else {}
    cmd = 'pytest'
    if k:
        cmd += f' -k {_command(k)}'
    c.run(cmd, env=env, pty=False)


@task
def lint(c):
    """Check the code and its formatting with ruff."""
    c.run('ruff check .')
    c.run('ruff format --check .')


@task
def goldens(c):
    """Regenerate golden files for example files and snippets."""
    c.run('pytest tests/examplefiles tests/snippets --update-goldens')


@task
def builtins(c):
    """Regenerate the language data from the installed Robot Framework.

    Use the Robot Framework version CI installs, so that the test comparing
    the data with Robot Framework runs there.
    """
    c.run(_command(sys.executable, '-I', str(BUILTINS)))


@task
def preview(c, target='build/preview'):
    """Render the golden files with both backends into an HTML page."""
    # Needs Pygments, which the other tasks must load without.
    from preview import build as build_preview  # noqa: PLC0415

    page = build_preview(ROOT / target)
    print(f'Wrote {page}')


@task
def bench(c):
    """Run the benchmark comparing the new and the v1.1 lexer."""
    script = ROOT / 'benchmarks' / 'bench.py'
    if not script.exists():
        sys.exit(f'Benchmark script {script} does not exist yet.')
    c.run(_command(sys.executable, str(script)))


@task
def upstream(c, pygments):
    """Copy the lexer, its data and the golden files into Pygments.

    `--pygments` is the root of a Pygments checkout. The files are copied
    byte for byte, except that the license lines of the modules become
    Pygments' (see `upstream.relicense`).
    """
    root = Path(pygments).resolve()
    try:
        written = copy_to_pygments(root)
    except ValueError as error:
        sys.exit(str(error))
    for path in written:
        print(f'Wrote {path.relative_to(root)}')
    print(f"""
Next, in {root}:
  tox -e mapfiles      # or: python scripts/gen_mapfiles.py
  pytest tests/examplefiles/robotframework tests/snippets/robotframework \\
      --update-goldens # only for the old goldens, then review the diff
  pytest
See docs/upstream-port.md for the rest.""")


@task
def upstream_drift(c):
    """Compare the lexer and its data with Pygments' master branch.

    Fetches them from GitHub. Fails only if Pygments has the new lexer
    and it differs from this repository's.
    """
    differ, report = drift()
    print(report)
    if differ:
        sys.exit(1)


@task
def clean(c):
    """Remove build and cache artifacts."""
    for name in ('dist', 'build', '.pytest_cache', '.hypothesis'):
        shutil.rmtree(ROOT / name, ignore_errors=True)
    for dirpath, dirnames, _ in os.walk(ROOT):
        for d in list(dirnames):
            if d in ('.venv', '.git'):
                dirnames.remove(d)
            elif d == '__pycache__' or d.endswith('.egg-info'):
                dirnames.remove(d)
                shutil.rmtree(Path(dirpath) / d, ignore_errors=True)


@task
def build(c):
    """Build sdist and wheel with flit."""
    c.run('flit build')


@task
def publish(c, corpus=None):
    """Run all tests, including the RF corpus comparison, and publish to PyPI.

    The corpus is ``--corpus``, ``RF_CORPUS`` or
    ``../robotframework/atest/testdata``; publishing aborts without it.
    """
    corpus = Path(corpus or os.environ.get('RF_CORPUS') or DEFAULT_CORPUS)
    if not corpus.is_dir():
        sys.exit(
            f'RF test data not found at {corpus}. Clone Robot Framework next to this repository or give --corpus.'
        )
    version = _version()
    tag = c.run(
        'git describe --tags --exact-match', hide=True, warn=True
    ).stdout.strip()
    if tag != f'v{version}':
        sys.exit(
            f'Version {version} is not tagged v{version} at HEAD; see Releasing in CONTRIBUTING.md.'
        )
    clean(c)
    test(c, corpus=corpus)
    c.run('flit publish')


VERSION = re.compile(r"^__version__ = ([\"'])(.*)\1$", re.MULTILINE)


def _version():
    match = VERSION.search(MODULE.read_text(encoding='utf-8'))
    if not match:
        sys.exit('Could not find __version__.')
    return match.group(2)


@task
def set_version(c, version):
    """Set `__version__` in robotframeworklexer/__init__.py."""
    src = MODULE.read_text(encoding='utf-8')
    new, n = VERSION.subn(f'__version__ = "{version}"', src)
    if n != 1:
        sys.exit('Could not find __version__.')
    MODULE.write_text(new, encoding='utf-8')
    print(f'Version set to {version}')
