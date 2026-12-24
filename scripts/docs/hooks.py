"""MkDocs hooks: template highlighting, live examples, and the runner that powers them."""

from __future__ import annotations

import datetime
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
from mkdocs.plugins import event_priority

from wybthon.build import build_app

highlight.install()

# The playground's menu, in order; each name is a fence's `sample` option.
SAMPLE_ORDER = [
    "Counter",
    "Lists and stores",
    "Async data",
    "Forms",
    "Routing",
    "To-do list",
    "Bill splitter",
    "Stopwatch",
    "Sortable table",
    "Chart",
    "Snake",
]

# On a card: `<span class="wyb-thumb" data-preview-of="examples/counter.md"></span>`.
THUMB = re.compile(r'(<span class="wyb-thumb" data-preview-of="([^"]+)")></span>')
ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "docs" / "_live"
# The changelog sections shown on the site, and what introduces their entries.
USER_SECTIONS = {"Features": "", "Bug Fixes": "Fix: ", "Performance Improvements": "Performance: "}
LIVE = "live"


def on_config(config: Any, **kwargs: Any) -> Any:
    """Teach the Markdown fences about `python live` blocks."""
    fence = {"name": "python", "class": "wyb-live", "format": live.format_live, "validator": live.validate_live}
    config.mdx_configs.setdefault("pymdownx.superfences", {})["custom_fences"] = [fence]
    return config


@event_priority(100)  # before the social plugin starts drawing the page's card
def on_page_markdown(markdown: str, page: Any, **kwargs: Any) -> str:
    """Tell the live fences which page they're on, describe it, rank it, and list the releases on the changelog."""
    live.PAGE[0] = page.file.src_uri
    heading = re.search(r"^# (.+?)(?: \{.*\})?$", markdown, re.MULTILINE)
    title = heading[1].replace("`", "") if heading else page.title
    if re.match(r"rfcs/\d", live.PAGE[0]):
        page.meta.setdefault("description", f"A Wybthon design document. {title.split(': ', 1)[-1]}.")
        page.meta.setdefault("search", {})["exclude"] = True  # they describe old APIs
        title = f"RFC {page.title}"
    page.meta["heading"] = title
    boost = next((boost for prefix, boost in SEARCH_BOOST.items() if live.PAGE[0].startswith(prefix)), None)
    if boost is not None:
        page.meta.setdefault("search", {})["boost"] = boost
    if "<!-- releases -->" in markdown:
        markdown = markdown.replace("<!-- releases -->", releases((ROOT / "CHANGELOG.md").read_text(encoding="utf-8")))
    return markdown


def releases(changelog: str) -> str:
    """Pick the entries that concern Wybthon's users out of CHANGELOG.md, as Markdown."""
    out: list[str] = []
    for release in re.split(r"^## v", changelog, flags=re.MULTILINE)[1:]:
        heading, _, body = release.partition("\n")
        version, date = re.fullmatch(r"(\S+) \((\S+)\)", heading.strip()).groups()  # type: ignore[union-attr]
        entries: list[str] = []
        for section in re.split(r"^### ", body, flags=re.MULTILINE)[1:]:
            title, _, items = section.partition("\n")
            if title not in USER_SECTIONS:
                continue
            # An entry ends at its commit link; the paragraphs under it are the commit's message.
            for text in re.findall(r"^- (?:\*\*.+?\*\*: )?((?:(?!\n\n).)+?)\s\(?\[`\w{7}`\]", items, re.M | re.S):
                text = re.sub(r"\s+", " ", text).rstrip(" (,")
                text = re.sub(r"\(\[#(\d+)\]\((\S+?)\)$", r"([#\1](\2))", text)
                text = re.sub(r"@\w+", r"`\g<0>`", text)
                entries.append(f"- {USER_SECTIONS[title]}{text}")
        date = f"{datetime.date.fromisoformat(date):%B %-d, %Y}"
        heading = f'### {version} <small>{date}</small> {{ #v{version} data-toc-label="{version}" }}'
        out += [heading, "", *(entries or ["No changes to the package."]), ""]
    return "\n".join(out)


def _thumb(match: re.Match[str]) -> str:
    if match[2] not in live.PREVIEWS:
        raise PluginError(f"{match[2]} has no live example to show on a card")
    return f'{match[1]} aria-hidden="true"><template data-live-preview>{live.PREVIEWS[match[2]]}</template></span>'


# Search ranks what a reader needs first above design history and the page that repeats every module's names.
SEARCH_BOOST = {
    "api/wybthon.md": 0.4,
    "meta/changelog.md": 0.4,
    "getting-started.md": 10,
    "concepts/": 2,
    "api/": 1.8,
    "guides/": 1.5,
}
# Names and roles that the theme's own markup leaves out for screen readers.
ARIA = {
    'data-md-component="progress" role="progressbar"': 'data-md-component="progress" aria-hidden="true"',
    'data-md-component="search" role="dialog"': 'data-md-component="search" role="dialog" aria-label="Search"',
    'class="md-search__options" aria-label="Search"': 'class="md-search__options" aria-label="Search options"',
    '<nav class="md-path" aria-label="Navigation"': '<nav class="md-path" aria-label="Breadcrumbs"',
}


def on_post_page(output: str, **kwargs: Any) -> str:
    """Fill the gaps in the theme's ARIA attributes."""
    for before, after in ARIA.items():
        output = output.replace(before, after)
    return output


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
