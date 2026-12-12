from pathlib import Path

pytest_plugins = ['pytester']

CONFTEST = Path(__file__).with_name('conftest.py')
SNIPPET = "---input---\nabc\n\n---tokens---\n'abc'         Name.Function\n'\\n'          Text.Whitespace\n"


def _setup(pytester, snippet):
    tests = pytester.mkdir('tests')
    (tests / 'conftest.py').write_text(
        CONFTEST.read_text(encoding='utf-8'), encoding='utf-8'
    )
    d = tests / 'snippets' / 'robotframework'
    d.mkdir(parents=True)
    f = d / 'x.txt'
    # Bytes, so that Windows writes no CRLF: golden files have LF line ends.
    f.write_bytes(snippet.encode('utf-8'))
    return f


def _run(pytester, *args):
    return pytester.runpytest_subprocess('-p', 'no:cacheprovider', *args)


def test_matching_snippet_passes(pytester):
    _setup(pytester, SNIPPET)
    _run(pytester).assert_outcomes(passed=1)


def test_mismatch_fails(pytester):
    _setup(pytester, SNIPPET.replace('Name.Function', 'Text'))
    _run(pytester).assert_outcomes(failed=1)


def test_update_goldens_writes_output(pytester):
    f = _setup(pytester, '---input---\nabc\n\n---tokens---\n')
    _run(pytester, '--update-goldens').assert_outcomes(passed=1)
    assert f.read_text(encoding='utf-8') == SNIPPET
