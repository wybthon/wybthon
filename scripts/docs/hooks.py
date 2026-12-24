"""MkDocs hooks: template highlighting, live examples, and the runner that powers them."""

from __future__ import annotations

import json
import os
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

RUNNER = Path(__file__).resolve().parents[2] / "docs" / "_live"
LIVE = "live"


def on_config(config: Any, **kwargs: Any) -> Any:
    """Teach the Markdown fences about `python live` blocks."""
    fences = config.mdx_configs["pymdownx.superfences"]["custom_fences"]
    fences.append({"name": "python", "class": "wyb-live", "format": live.format_live, "validator": live.validate_live})
    return config


def on_post_build(config: Any, **kwargs: Any) -> None:
    """Write the playground's samples, and build the runner (an ordinary Wybthon app) into the site.

    `WYB_DOCS_PYODIDE_URL` points the runner at a copy of Pyodide other than the
    CDN's, for working offline and for testing.
    """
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
