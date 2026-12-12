"""Render the golden files' inputs into one HTML page, both backends side by side.

Used by ``invoke preview`` and the CI, which uploads the page as an artifact
of every run. A drop-down selects the file, a button switches the code between
a dark and a light style. The ``robot`` backend uses Robot Framework if it is
installed and falls back to the native backend otherwise; the page says which.
"""

from __future__ import annotations

import html
from pathlib import Path

from pygments import format as format_tokens
from pygments.formatters import HtmlFormatter

from robotframeworklexer import RobotFrameworkLexer, _rf_backend

ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / 'tests' / 'examplefiles' / 'robotframework'
SNIPPETS = ROOT / 'tests' / 'snippets' / 'robotframework'
BACKENDS = ('native', 'robot')
DARK_STYLE = 'material'
LIGHT_STYLE = 'default'

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:,">
<title>Robot Framework lexer: golden files</title>
<style>
:root {{ --bg: #111; --panel: #1c1c1c; --line: #333; --text: #e6e6e6;
         --muted: #9a9a9a; --accent: #00c0b5; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: var(--bg); color: var(--text);
        font: 15px/1.5 system-ui, sans-serif; }}
header {{ position: sticky; top: 0; z-index: 1; display: flex; gap: 1em;
          align-items: center; flex-wrap: wrap; padding: 0.8em 1.5em;
          background: #000; border-bottom: 2px solid var(--accent); }}
header h1 {{ margin: 0 auto 0 0; font-size: 1.1em; font-weight: 600; }}
header h1 span {{ color: var(--accent); }}
select, button {{ font: inherit; color: var(--text); background: var(--panel);
                  border: 1px solid var(--line); border-radius: 6px;
                  padding: 0.35em 0.7em; cursor: pointer; }}
select:hover, button:hover {{ border-color: var(--accent); }}
main {{ padding: 1.5em; }}
.meta {{ color: var(--muted); margin: 0 0 1em; }}
.same {{ color: var(--accent); }}
.differs {{ color: #ff6b6b; font-weight: 600; }}
.columns {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 1em; }}
@media (max-width: 900px) {{ .columns {{ grid-template-columns: 1fr; }} }}
.column h2 {{ margin: 0 0 0.4em; font-size: 0.85em; font-weight: 600;
              text-transform: uppercase; letter-spacing: 0.05em;
              color: var(--muted); }}
.highlight {{ border: 1px solid var(--line); border-radius: 8px;
              overflow-x: auto; }}
.highlight pre {{ margin: 0; padding: 0.8em 1em; font-size: 13px;
                  line-height: 1.45; }}
.linenos {{ opacity: 0.5; user-select: none; }}
{css}
/* Text the styles leave uncolored, such as punctuation, gets the
   style's own text color, not the page's. */
.code-dark .highlight {{ color: #eeffff; }}
.code-light .highlight {{ color: #1f2328; }}
</style>
</head>
<body class="code-dark">
<header>
  <h1><span>Robot Framework</span> lexer &middot; golden files</h1>
  <select id="file" aria-label="File">{options}</select>
  <button id="theme" type="button">Light code</button>
</header>
<main>
<p class="meta">The native and the robot backend side by side; robot uses
{robot}.</p>
{sections}
</main>
<script>
const select = document.getElementById('file');
const button = document.getElementById('theme');
function show(id) {{
  document.querySelectorAll('main section').forEach(
    section => section.hidden = section.id !== id);
  select.value = id;
}}
select.addEventListener('change', () => {{
  location.hash = select.value; show(select.value);
}});
function theme(name) {{
  document.body.className = 'code-' + name;
  button.textContent = name === 'dark' ? 'Light code' : 'Dark code';
  try {{ localStorage.setItem('code-theme', name); }} catch (e) {{}}
}}
button.addEventListener('click', () => theme(
  document.body.className === 'code-dark' ? 'light' : 'dark'));
let saved = null;
try {{ saved = localStorage.getItem('code-theme'); }} catch (e) {{}}
theme(saved || 'dark');
const wanted = location.hash.slice(1);
show(document.getElementById(wanted) ? wanted : select.options[0].value);
</script>
</body>
</html>
"""


def golden_inputs() -> list[tuple[str, str]]:
    """``(name, text)`` of the example files and the snippets' inputs."""
    inputs = []
    for path in sorted(EXAMPLES.glob('*.robot')):
        inputs.append((f'examplefiles/{path.name}', _read(path)))
    for path in sorted(SNIPPETS.glob('*.txt')):
        text = _read(path).split('---input---\n', 1)[1]
        inputs.append((f'snippets/{path.name}', text.split('---tokens---\n', 1)[0]))
    return inputs


def build(target: Path) -> Path:
    """Write ``index.html`` with all golden inputs to ``target``."""
    target.mkdir(parents=True, exist_ok=True)
    formatter = HtmlFormatter(linenos='inline')
    css = '\n'.join(
        HtmlFormatter(style=style).get_style_defs(f'.code-{theme} .highlight')
        for theme, style in (('dark', DARK_STYLE), ('light', LIGHT_STYLE))
    )
    options = []
    sections = []
    for index, (name, text) in enumerate(golden_inputs()):
        tokens = {
            backend: list(RobotFrameworkLexer(backend=backend).get_tokens(text))
            for backend in BACKENDS
        }
        if tokens['native'] == tokens['robot']:
            verdict = '<span class="same">same tokens</span>'
        else:
            verdict = '<span class="differs">tokens differ</span>'
        columns = ''.join(
            f'<div class="column"><h2>{backend}</h2>'
            f'{format_tokens(tokens[backend], formatter)}</div>'
            for backend in BACKENDS
        )
        file_id = f'file-{index}'
        options.append(f'<option value="{file_id}">{html.escape(name)}</option>')
        sections.append(
            f'<section id="{file_id}" hidden><p class="meta">'
            f'{html.escape(name)}: {verdict}</p>'
            f'<div class="columns">{columns}</div></section>'
        )
    robot = 'Robot Framework' if _rf_backend._robot_lexer() else 'no Robot Framework'
    page = target / 'index.html'
    page.write_text(
        PAGE.format(
            css=css,
            options=''.join(options),
            robot=robot,
            sections='\n'.join(sections),
        ),
        encoding='utf-8',
    )
    return page


def _read(path: Path) -> str:
    with path.open(encoding='utf-8', newline='') as file:
        return file.read()
