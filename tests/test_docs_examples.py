"""The documentation's code compiles, and its live examples run."""

import re
import sys
import textwrap
from pathlib import Path

import pytest

from wybthon.compiler import compile_source
from wybthon.reactivity import _core

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "docs"))

from live import prerender  # noqa: E402

PAGES = sorted([ROOT / "README.md", *(ROOT / "docs").rglob("*.md")])
FENCE = re.compile(r"^(?P<indent> *)```python(?P<options> [^\n]*)?\n(?P<code>.*?)^(?P=indent)```", re.S | re.M)


def _blocks():
    for page in PAGES:
        if "rfcs" in page.parts:  # RFCs record designs as they were proposed
            continue
        text = page.read_text(encoding="utf-8")
        for match in FENCE.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            name = f"{page.relative_to(ROOT).as_posix()}:{line}"
            yield name, (match["options"] or "").split(), textwrap.dedent(match["code"])


BLOCKS = list(_blocks())


@pytest.mark.parametrize("code", [pytest.param(code, id=name) for name, _, code in BLOCKS])
def test_documented_code_compiles(code):
    # Pages show `await` and `return` outside a function to keep snippets short.
    if re.search(r"^(await|return|async with|async for)\b", code, re.M):
        code = "async def snippet():\n" + textwrap.indent(code, "    ")
    compile_source(code, "snippet.py")


@pytest.mark.parametrize("code", [pytest.param(code, id=name) for name, options, code in BLOCKS if "live" in options])
def test_live_examples_render(code):
    try:
        assert prerender(code)
    finally:
        _core.flush()
