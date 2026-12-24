---
description: Set up the Wybthon repository, run its tests, preview the docs site, and open a pull request.
---

# Contributing

Bug reports, fixes, documentation, and ideas are all welcome. This page gets you from a clone to a pull request. The complete rules, including commit messages and releases, are in [`CONTRIBUTING.md`](https://github.com/wybthon/wybthon/blob/main/CONTRIBUTING.md).

## Set up

Install [uv](https://docs.astral.sh/uv/), and then:

```bash
git clone https://github.com/wybthon/wybthon.git
cd wybthon
uv sync --group dev --group docs
```

This creates `.venv` with Python 3.14, Wybthon in editable form, and everything the tests and the docs need. Prefix commands with `uv run` to use it.

## Work on the code

| Path | What's there |
| --- | --- |
| `src/wybthon/` | The framework, the `wyb` command, and the server |
| `tests/` | Unit tests, which run without a browser |
| `tests/e2e/` | Browser tests, with Playwright and Pyodide |
| `docs/` | This site |
| `scripts/docs/` | The site's build hooks and the playground's editor |
| `benchmarks/` | Benchmarks and work-count checks |

Run the checks that apply to your change:

```bash
uv run pytest -q                     # unit tests
uv run ruff format .                 # format
uv run ruff check .                  # lint
uv run mypy                          # types
./scripts/check.sh                   # all of the above, as CI runs them
```

The browser tests need Chromium, which you install once:

```bash
uv run playwright install chromium
uv run pytest -q -m e2e tests/e2e
```

To try your change in an app, create one and serve it from the repository:

```bash
uv run wyb init /tmp/scratch
uv run wyb dev --dir /tmp/scratch --open
```

## Work on the docs

```bash
uv run mkdocs serve
```

Pages are Markdown files in `docs/`, and the API reference comes from docstrings. The [style guide](style-guide.md) covers how to write them, how live examples work, and which checks to run.

The playground's code editor is a JavaScript bundle that's committed to the repository. Rebuild it only if you change `scripts/docs/editor/`:

```bash
cd scripts/docs/editor
npm ci
npm run build    # writes docs/scripts/vendor/editor.js
```

## Open a pull request

1. **Check that nobody else is on it.** Comment on the issue, and wait to be assigned. If there's no issue and the change isn't small, open one first.
2. **Keep it to one change.** Include tests for new behavior, and update the pages that describe it.
3. **Give it a title in [Conventional Commits](https://www.conventionalcommits.org/) form,** such as `fix(router): keep the query string on redirect`. The title becomes the commit, and decides the next version number.

A change to the public API's design, to a runtime contract, or to the build's output starts with an [RFC](../rfcs/index.md).

## Report a bug

[Open an issue](https://github.com/wybthon/wybthon/issues/new/choose) with the smallest component that shows the problem, what you expected, and what happened. A [playground](../playground.md) link is ideal, since it carries the code.

## Next steps

- Read how the docs are written: [Documentation style guide](style-guide.md).
- See how the pieces of the framework fit together: [Mental model](../concepts/mental-model.md) and the [RFCs](../rfcs/index.md).
- Find something to work on: [open issues](https://github.com/wybthon/wybthon/issues).
