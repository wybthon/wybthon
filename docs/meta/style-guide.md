---
description: Write Wybthon documentation and docstrings, from voice and page structure to code samples, live examples, and previewing the site.
---

# Documentation style guide

This page covers how Wybthon's docs and docstrings are written, and how to check them. In short:

- Lead with what something is and the smallest useful example.
- Run every example you write. The test suite compiles all of them.
- Link API names, and say each thing on one page.

## Preview the site

```bash
uv sync --group dev --group docs
uv run mkdocs serve
```

Open <http://127.0.0.1:8000/>. The site rebuilds when a page changes, and also when the theme, the scripts in `scripts/docs/`, or a docstring in `src/wybthon/` does.

| Variable | Effect |
| --- | --- |
| `SOCIAL_CARDS=false` | Skips the preview images for links. They need fonts from Google Fonts, so set this when you work offline. |
| `WYB_DOCS_PYODIDE_URL=<url>` | Loads Pyodide for the live examples from another copy than the public one |

Before you open a pull request, run the docs' tests and the strict build, as CI does:

```bash
uv run pytest -q tests/test_docs_examples.py tests/test_docs_references.py
uv run ruff format --check docs
uv run mkdocs build --strict
```

The tests compile every `python` block, render every live example, and check that every import and API link names something real. The strict build fails on a broken link. Ruff formats the Python inside Markdown, too.

## Voice

Write for someone who's trying to get something done. Use plain words, address the reader as "you," and prefer a table or a list to a long paragraph. Leave out praise ("powerful," "blazing fast") and words that judge the reader ("simply," "just," "of course").

Grammar and punctuation follow *The Chicago Manual of Style*, with a few house rules:

- **No em dashes** (U+2014), and no hyphens or en dashes standing in for them. Use a comma, a colon, parentheses, or two sentences.
- **Straight quotes and apostrophes** (`"` and `'`), so that text can be pasted into code.
- **Contractions** where they're natural, such as *it's* and *don't*.
- **The serial comma:** signals, memos, and effects.
- **"For example" and "that is"** in place of *e.g.* and *i.e.*, which take a comma where you do use them.
- **Sentence case** for titles and headings.
- **Hyphens** in a compound before a noun (*fine-grained updates*), but not after it (*updates are fine grained*).

## Page structure

Every page starts with front matter and one H1:

```markdown
---
description: Test Wybthon components with pytest, without a browser.
---

# Testing

Test components with plain `pytest`. ...
```

- **The description** appears in search results and link previews. Write one specific sentence of fewer than 160 characters, without a colon, or in quotation marks if it has one.
- **The opening** says what the thing is or does, and shows it.
- **Sections** go from common to rare. Put implementation details last, under "Under the hood," or leave them out.
- **The end** is a `## Next steps` section with two to four links, each with a few words about why to follow it.

API pages open with prose and tables, and then have a `## Reference` section, where `#!text ::: wybthon.module` renders the docstrings. Add a new page to `nav` in `mkdocs.yml`.

## Links

Link an API name the first time a page mentions it:

```markdown
Pass the function to [`create_memo`][wybthon.create_memo].
```

The brackets hold the name's full path. Link to other pages with relative paths to the `.md` file, and to a heading with its anchor: `[Fire events](../guides/testing.md#fire-events)`. If you rename a heading that other pages link to, keep its anchor: `## New name { #old-anchor }`.

## Components of a page

**Admonitions** are for something the reader could miss at a cost. Use one or two on a page at most, and never a `>` blockquote:

```markdown
!!! warning
    Server functions are public. Check who's calling.
```

**Tabs** show alternatives, such as two hosts or two frameworks:

```markdown
=== "nginx"

    First alternative.

=== "Netlify"

    Second alternative.
```

**Card grids** are for pages that send readers elsewhere:

```markdown
<div class="grid cards" markdown>

-   **[Counter](examples/counter.md)**

    Signals, memos, and events.

-   **[Forms](examples/forms.md)**

    Validation and accessible errors.

</div>
```

For cards that show an example's result, as on the [Examples](../examples.md) page, add the class `wyb-gallery` to the grid and start each card with `<span class="wyb-thumb" data-preview-of="examples/counter.md"></span>`.

Two more wrappers, `wyb-flow` and `wyb-tree`, draw a list as steps or as a tree. [Mental model](../concepts/mental-model.md) and [Lifecycle and ownership](../concepts/lifecycle.md) have one each.

## Code samples

- **Make them complete.** Include the imports, so that a reader can copy the block and run it.
- **Show one idea.** Cut everything that isn't about it.
- **Name the language** of every block: `python`, `bash`, `toml`, `html`, `text`.
- **Name the file** when it matters: `title="app/main.py"`.
- **Write expressions directly:** `{count()}`, `{count() * 2}`, `{title}`. The compiler keeps them live.
- **Name event handlers.** Use an inline lambda, in parentheses, only when the page is about it.
- **Declare props as parameters,** with annotations. Annotate callbacks as `Callable[...]` and content as `Children`.
- **Use [`html`][wybthon.html] for markup.** [`h`][wybthon.vnode.h] is for pages about building markup in code.
- **Label every form control,** with a `<label>` or `aria-label`.

To try a sample, save it to a file and run it with `uv run wyb run example.py`, rendering through [`wybthon.testing`][wybthon.testing].

## Live examples

Add `live` to a Python block, and readers can run it on the page and edit it in the playground:

````markdown
```python live title="counter.py"
from wybthon import component, create_signal, html, render


@component
def Counter():
    count, set_count = create_signal(0)

    def increment():
        set_count(lambda n: n + 1)

    return html(t"<button onclick={increment}>Clicked {count()} times</button>")


render(Counter(), "#app")
```
````

Here's the result:

```python live title="counter.py"
from wybthon import component, create_signal, html, render


@component
def Counter():
    count, set_count = create_signal(0)

    def increment():
        set_count(lambda n: n + 1)

    return html(t"<button onclick={increment}>Clicked {count()} times</button>")


render(Counter(), "#app")
```

The build renders each one to HTML with Wybthon's own server renderer, so readers see the result before Python starts, and an example that raises an error fails the build.

| Option | Effect |
| --- | --- |
| `title="counter.py"` | Names the file. Give every example one. |
| `collapsed` | Folds the code, for a long program whose result matters more |
| `address` | Shows an address bar, for examples with routes |
| `hl_lines="4 5"` | Highlights lines |
| `sample="Counter"` | Adds the example to the playground's menu. The name must also be in `SAMPLE_ORDER` in `scripts/docs/hooks.py`. |

A live example is a complete program that ends by calling `render(..., "#app")`, or that defines `app()`, the entry function of a project. A few things to know:

- **Keep it under 35 lines.** The result of a longer one goes above the code.
- **Don't use the network.** Simulate slow work with `asyncio.sleep`.
- **Import `js` and `pyodide` inside functions,** since the build runs the example without a browser.
- **`print()` shows up only in the playground.**
- **Use the runner's styles.** Plain elements look right as they are, and the classes `card`, `muted`, `error`, `success`, and `done` are available.

Use them where running the code teaches something. One to four on a concept page is plenty.

## Docstrings

Docstrings follow [Google's Python style](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings), and appear in the API reference:

```python
def repeat(count, fn, *, start=0, fallback=None):
    """Map an integer range to rows, each with its own owner scope.

    `fn(i)` runs once per slot for `i` in `range(start, start + count)`.
    Growing the count maps only the new slots, and shrinking it disposes
    the removed ones.

    Args:
        count: The number of slots, or an accessor for it.
        fn: Maps one slot number to a row.
        start: The first slot number, or an accessor for it.
        fallback: Called for a single row when the count is zero.

    Returns:
        A memo yielding the list of mapped rows.

    Example:
        ```python
        count, set_count = create_signal(3)
        rows = repeat(count, lambda i: html(t"<li>Row {i}</li>"))
        ```
    """
```

- Start with one sentence in the imperative that ends in a period.
- Then use only the sections that apply, in this order: `Args`, `Returns`, `Yields`, `Raises`, `Note`, `Warning`, `Example`.
- Leave types to the annotations.
- Describe a class's constructor in the class's docstring, and its fields under `Attributes`.
- Open each module with a sentence about what it's for. The API pages don't show module docstrings, so put anything a reader needs on the page too.
- Give private helpers a one-line docstring. They're left out of the site.

`uv run ruff check src/wybthon` checks the format.

## Comments in code

Explain why, not what. A good comment gives a constraint, a trade-off, or a link to the bug it works around. Delete a comment that repeats the code, and turn a `TODO` into an issue.

## Next steps

- Set up the project and open a pull request: [Contributing](contributing.md).
- See the style in practice: [Testing](../guides/testing.md), or [`wybthon.testing`](../api/testing.md) for an API page.
