"""Compile and run the example the parent page sends, in place of the last one.

The parent page (docs/scripts/live.js) posts source code; `run` compiles it
the way `wyb build` compiles a module, executes it, and reports what it printed
or raised. An example mounts itself with `render(..., "#app")`, or defines
`app()`, the entry point `wyb init` generates.
"""

import inspect
import sys
import traceback
import types

import wybthon
from wybthon import Root, html, reconciler
from wybthon.compiler import compile_source

FILENAME = "main.py"

_roots: list[Root] = []


class _Stream:
    """A text stream that forwards whole writes to the parent page."""

    encoding = "utf-8"

    def __init__(self, kind: str):
        self.kind = kind

    def write(self, text: str) -> int:
        from js import wybRunner

        wybRunner.print(self.kind, text)
        return len(text)

    def flush(self) -> None: ...

    def isatty(self) -> bool:
        return False


def _tracked_render(view, container):
    root = _render(view, container)
    if root not in _roots:
        _roots.append(root)
    return root


def _describe(error: BaseException) -> str:
    """The traceback from the example's own frames down, as a terminal would show it."""
    frames = traceback.extract_tb(error.__traceback__)
    first = next((i for i, frame in enumerate(frames) if frame.filename == FILENAME), None)
    own = [frame for frame in frames[first:] if frame.filename == FILENAME] if first is not None else []
    lines = ["Traceback (most recent call last):\n", *traceback.format_list(own)] if own else []
    return "".join([*lines, *traceback.format_exception_only(error)]).rstrip()


async def run(source: str) -> str | None:
    """Run an example; returns the traceback when it fails."""
    while _roots:
        _roots.pop().dispose()
    module = types.ModuleType("__main__")
    module.__file__ = FILENAME
    sys.modules["__main__"] = module
    try:
        exec(compile_source(source, FILENAME), module.__dict__)
        entry = getattr(module, "app", None)
        if not _roots and callable(entry):
            view = entry()
            if inspect.isawaitable(view):
                view = await view
            _tracked_render(view, "#app")
        wybthon.flush()
    except BaseException as error:
        return _describe(error)
    return None


def app():
    """Expose `run` to the page; the runner itself renders nothing."""
    from js import wybRunner
    from pyodide.ffi import create_proxy

    global _render
    _render = reconciler.render
    wybthon.render = reconciler.render = _tracked_render
    wybthon.set_dev_mode(True)
    sys.stdout, sys.stderr = _Stream("log"), _Stream("error")
    wybRunner.ready(create_proxy(run))
    return html(t"")
