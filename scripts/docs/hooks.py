"""MkDocs hooks: template highlighting, live examples, and the runner that powers them."""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

import highlight
import live
from mkdocs.exceptions import PluginError

from wybthon.build import build_app

highlight.install()

# The playground's menu, in order; each name is a fence's `sample` option.
SAMPLE_ORDER = [
    "Counter",
    "Lists and stores",
    "Async data",
    "Forms",
    "Routing",
]

# On a card: `<span class="wyb-thumb" data-preview-of="examples/counter.md"></span>`.
THUMB = re.compile(r'(<span class="wyb-thumb" data-preview-of="([^"]+)")></span>')
RUNNER = Path(__file__).resolve().parents[2] / "docs" / "_live"
LIVE = "live"


def on_config(config: Any, **kwargs: Any) -> Any:
    """Teach the Markdown fences about `python live` blocks."""
    fence = {"name": "python", "class": "wyb-live", "format": live.format_live, "validator": live.validate_live}
    config.mdx_configs.setdefault("pymdownx.superfences", {})["custom_fences"] = [fence]
    return config


def on_page_markdown(markdown: str, page: Any, **kwargs: Any) -> None:
    """Tell the live fences which page they're on."""
    live.PAGE[0] = page.file.src_uri


def _thumb(match: re.Match[str]) -> str:
    if match[2] not in live.PREVIEWS:
        raise PluginError(f"{match[2]} has no live example to show on a card")
    return f'{match[1]} aria-hidden="true"><template data-live-preview>{live.PREVIEWS[match[2]]}</template></span>'


def on_post_build(config: Any, **kwargs: Any) -> None:
    """Fill the example cards, write the playground's samples, and build the runner app.

    `WYB_DOCS_PYODIDE_URL` points the runner at a copy of Pyodide other than the
    CDN's, for working offline and for testing.
    """
    examples = Path(config.site_dir) / "examples" / "index.html"
    examples.write_text(THUMB.sub(_thumb, examples.read_text(encoding="utf-8")), encoding="utf-8")
    if set(live.SAMPLES) != set(SAMPLE_ORDER):
        raise PluginError(f"SAMPLE_ORDER doesn't match the docs' samples: {sorted(live.SAMPLES)}")
    samples = [{"name": name, "code": live.SAMPLES[name]} for name in SAMPLE_ORDER]
    (Path(config.site_dir) / "scripts" / "samples.json").write_text(json.dumps(samples), encoding="utf-8")
    with tempfile.TemporaryDirectory() as scratch:
        project = Path(scratch) / "runner"
        shutil.copytree(RUNNER, project, ignore=shutil.ignore_patterns("dist", "__pycache__"))
        url = os.environ.get("WYB_DOCS_PYODIDE_URL")
        if url:
            settings = project / "wybthon.toml"
            settings.write_text(f'pyodide-url = "{url}"\n{settings.read_text(encoding="utf-8")}', encoding="utf-8")
        built = Path(scratch) / "built"
        build_app(project, output=built, base=f"/{LIVE}/")
        shutil.copytree(built, Path(config.site_dir) / LIVE, dirs_exist_ok=True)
