"""Live examples: `python` code blocks the reader can run in the page.

A fence marked `live` renders as its code, followed by the HTML the example
renders to and a button that starts it for real:

    ```python live title="counter.py"
    ...
    render(Counter(), "#app")
    ```

The preview comes from running the example through Wybthon's compiler and
server renderer while the docs build, so an example that stops working fails
the build. docs/scripts/live.js swaps the preview for the runner
(docs/_live) when the reader starts it.

Options: `title="..."` names the file, `collapsed` starts with the code folded,
`address` shows the example's URL in a small address bar (for routing), and
`sample="..."` offers the example in the playground's menu under that name.
"""

from __future__ import annotations

import ast
import html
import re
import sys
import types
from typing import Any

from wybthon import reconciler
from wybthon.compiler import compile_source
from wybthon.server import render_to_string

__all__ = ["PAGE", "PREVIEWS", "SAMPLES", "format_live", "prerender", "validate_live"]

_STATE = re.compile(r"<script\b[^>]*data-wyb-state[^>]*>.*?</script>", re.S)
_LONG = 34
_OPTIONS = {"live", "title", "collapsed", "address", "hl_lines", "sample"}

# The examples in the playground's menu, by name.
SAMPLES: dict[str, str] = {}
# Each page's first example, prerendered, for the cards that show it.
PREVIEWS: dict[str, str] = {}
# The page being rendered (its path in docs/), which a fence isn't told.
PAGE = [""]
_ICONS = {
    "run": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.1v13.8a1 1 0 0 0 1.5.86l11-6.9a1 1 0 0 0 0-1.72l-11-6.9A1 1 0 0 0 8 5.1Z"/></svg>',  # noqa: E501
    "edit": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m14.1 5.6 4.3 4.3L8.3 20H4v-4.3L14.1 5.6Zm1.4-1.4 1.8-1.8a1 1 0 0 1 1.4 0l2.9 2.9a1 1 0 0 1 0 1.4l-1.8 1.8-4.3-4.3Z"/></svg>',  # noqa: E501
}


def prerender(source: str, name: str = "example.py") -> str:
    """Run an example in CPython and return the HTML of the view it mounts.

    Raises whatever the example raises, and `ValueError` when it mounts nothing.
    """
    views: list[Any] = []
    module = types.ModuleType("__main__")
    main, render = sys.modules["__main__"], reconciler.render
    import wybthon

    sys.modules["__main__"] = module
    # Python shares one node for every `Load` or `Add`, and mkdocstrings hangs whole
    # modules on them, which the compiler would then copy (100 times slower).
    for node in ast.walk(ast.parse(source)):
        if not node._fields:
            node.__dict__.clear()
    wybthon.render = reconciler.render = lambda view, container: views.append(view)  # type: ignore[assignment]
    try:
        exec(compile_source(source, name), module.__dict__)
        if not views and callable(getattr(module, "app", None)):
            views.append(module.app)
        if not views:
            raise ValueError("a live example must call render(...) or define app()")
        return _STATE.sub("", render_to_string(views[-1], url="/"))
    finally:
        wybthon.render = reconciler.render = render
        sys.modules["__main__"] = main


def validate_live(language: str, inputs: dict[str, Any], options: dict[str, Any], attrs: Any, md: Any) -> bool:
    """Accept only the `python` fences that ask to be live."""
    if "live" not in inputs or not _OPTIONS.issuperset(inputs):
        return False
    options.update(inputs)
    return True


def format_live(source: str, language: str, class_name: str, options: dict[str, Any], md: Any, **kwargs: Any) -> str:
    """Render a live fence: the highlighted code, the prerendered preview, and the controls."""
    page = PAGE[0]
    if "sample" in options:
        SAMPLES[options["sample"]] = source
    highlight = {key: options[key] for key in ("title", "hl_lines") if key in options}
    code = md.preprocessors["fenced_code_block"].highlight(
        src=source, language=language, options=highlight, md=md, classes=[], id_value="", attrs={}
    )
    title = html.escape(str(options.get("title", "Example")), quote=True)
    if options.get("collapsed"):
        code = f'<details class="wyb-live__source"><summary>Show the code</summary>{code}</details>'
    address = '<span class="wyb-live__address" data-live-address>/</span>' if options.get("address") else ""
    preview = prerender(source, str(options.get("title", "example.py")))
    PREVIEWS.setdefault(page, preview)
    stage = (
        f'<div class="wyb-live__stage">'
        f'<div class="wyb-live__bar">'
        f'<button type="button" class="wyb-live__run" data-live-run>{_ICONS["run"]}<span>Run</span></button>'
        f'{address}<span class="wyb-live__status" data-live-status role="status"></span>'
        f'<a class="wyb-live__edit" data-live-edit href="/playground/">{_ICONS["edit"]}'
        f"<span>Edit in playground</span></a>"
        f"</div>"
        f'<div class="wyb-live__view" data-live-view><template data-live-preview>{preview}</template></div>'
        f"</div>"
    )
    # Below a long program, the result would be off the screen: show it first.
    body = stage + code if source.count("\n") > _LONG or options.get("collapsed") else code + stage
    # An <article>, since the search plugin's exclusion ends at the first nested tag of the same name.
    return (
        f'<article class="wyb-live" data-live data-search-exclude aria-label="Live example: {title}">{body}</article>'
    )
