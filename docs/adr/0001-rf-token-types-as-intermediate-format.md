# RF token types as intermediate format

The native backend classifies cells into RF token types (named exactly like
Robot Framework's `Token` types) before mapping them to Pygments token types,
instead of producing Pygments token types directly. This lets the RF backend
(`robot.api.get_tokens`) replace the native splitter and classifier later
without touching the renderer (refinement and mapping table), and lets tests compare both
backends cell by cell. Extending the old row-based lexer and a `RegexLexer`
were rejected because neither can model statements spanning lines, nested
blocks and templates cleanly.
