#!/usr/bin/env python

"""Highlight a Robot Framework file into a standalone HTML page."""

from __future__ import annotations

import argparse
from pathlib import Path

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name


def generate(inpath, outpath='out.html', style='default'):
    text = Path(inpath).read_text(encoding='utf-8')
    # With an encoding, the page declares it and highlight returns bytes.
    formatter = HtmlFormatter(full=True, style=style, encoding='utf-8')
    Path(outpath).write_bytes(highlight(text, get_lexer_by_name('robot'), formatter))
    return outpath


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inpath', help='Robot Framework file to highlight')
    parser.add_argument(
        '--out', default='out.html', help='output file (default: %(default)s)'
    )
    parser.add_argument(
        '--style', default='default', help='Pygments style (default: %(default)s)'
    )
    args = parser.parse_args()
    print(generate(args.inpath, args.out, args.style))
