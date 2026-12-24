<p align="center">
  <a href="https://wybthon.com/"><img src="https://raw.githubusercontent.com/wybthon/wybthon/main/docs/assets/banner.jpg" alt="Wybthon" width="800" /></a>
</p>

<p align="center">
  <em>SolidJS for Python. Build reactive web apps in pure Python, with no JavaScript to write.</em>
</p>

<p align="center">
  <a href="https://github.com/wybthon/wybthon/actions/workflows/ci.yml"><img src="https://github.com/wybthon/wybthon/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://github.com/wybthon/wybthon/actions/workflows/release.yml"><img src="https://github.com/wybthon/wybthon/actions/workflows/release.yml/badge.svg" alt="Release" /></a>
  <a href="https://pypi.org/project/wybthon/"><img src="https://img.shields.io/pypi/v/wybthon" alt="PyPI version" /></a>
  <a href="https://pypi.org/project/wybthon/"><img src="https://img.shields.io/pypi/pyversions/wybthon" alt="Python versions" /></a>
  <a href="https://github.com/wybthon/wybthon/blob/main/LICENSE"><img src="https://img.shields.io/pypi/l/wybthon" alt="License: MIT" /></a>
  <a href="https://wybthon.com/"><img src="https://img.shields.io/website?url=https%3A%2F%2Fwybthon.com&label=docs" alt="Docs" /></a>
</p>

<p align="center">
  <a href="https://wybthon.com/getting-started/">Get started</a> ·
  <a href="https://wybthon.com/tutorial/">Tutorial</a> ·
  <a href="https://wybthon.com/playground/">Playground</a> ·
  <a href="https://wybthon.com/examples/">Examples</a> ·
  <a href="https://wybthon.com/api/">API reference</a>
</p>

---

Wybthon brings SolidJS 2.0's reactive model to Python and runs in the browser on [Pyodide](https://pyodide.org/). A component is a function that runs once and returns HTML in a Python 3.14 template string:

```python
from wybthon import component, create_signal, html, render


@component
def Counter(step: int = 1):
    count, set_count = create_signal(0)

    def increment():
        set_count(lambda n: n + step)

    return html(t"""
      <button onclick={increment}>Count: {count()}</button>
      <p>Doubled, that's {count() * 2}.</p>
    """)


render(Counter(step=2), "#app")
```

A click changes the signal, and Wybthon updates the two pieces of text that read it. Nothing else runs again. [Run this example](https://wybthon.com/playground/) in your browser.

## Install

You need Python 3.14 or later.

```bash
pip install wybthon
wyb init my-app
cd my-app
wyb dev --open
```

`wyb dev` updates the open page as you save. `wyb build` writes a static site you can host anywhere. [Getting started](https://wybthon.com/getting-started/) goes through both.

## What's included

- **[Reactivity](https://wybthon.com/concepts/reactivity/):** signals, memos, and effects, with updates batched for you.
- **[Templates](https://wybthon.com/concepts/templates/):** real HTML, checked when the module compiles. Mistakes come with a file and a line.
- **[Components](https://wybthon.com/concepts/components/):** props are ordinary parameters, so mypy and Pyright check every call without a plugin.
- **[Stores](https://wybthon.com/concepts/stores/):** nested state in your own dataclasses, dicts, and lists, tracked field by field.
- **[Async data](https://wybthon.com/concepts/async-loading/):** an `async def` in a memo loads data. Boundaries show loading and error states, and transitions keep the old page up until the new data is ready.
- **[Router](https://wybthon.com/concepts/router/) and [forms](https://wybthon.com/concepts/forms/):** nested routes, preloading, validation, and accessible error messages.
- **[Server rendering](https://wybthon.com/concepts/server-rendering/):** at build time or on each request, with streaming and hydration.
- **[Full-stack apps](https://wybthon.com/concepts/full-stack/):** functions that run on the server and are called like any other, and form actions that work before Python has loaded.
- **[Testing](https://wybthon.com/guides/testing/):** render components in plain CPython and query them by role, label, or text.

## Full stack

`wyb init my-app --server` creates an app with a server side. Call a server function from a component, and the browser sends a request; the function's body and its imports never leave the server:

```python
from wybthon import For, FormData, Loading, component, create_memo, html, server_function
from wybthon.router import form_action, query


@query
@server_function
async def list_todos() -> list[str]:
    from app.server.db import todos  # stays on the server

    return await todos.all()


@form_action
@server_function
async def add_todo(form: FormData) -> None:
    from app.server.db import todos

    await todos.add(str(form["title"]))


@component
def Page():
    todos = create_memo(lambda: list_todos())

    def row(title, index):
        return html(t"<li>{title}</li>")

    return html(t"""
      <{Loading} fallback="Loading...">
        <ul>{For(todos(), row)}</ul>
      </{Loading}>
      <form action={add_todo} method="post">
        <label>New to-do <input name="title"></label>
        <button disabled={add_todo.pending()}>Add</button>
      </form>
    """)
```

The page arrives with its data already in the HTML. Submitting the form updates the list, and it works even before Python has loaded in the browser.

## Test without a browser

```python
from wybthon.testing import fire, render


def test_counter():
    screen = render(Counter(step=2))
    fire.click(screen.get_by_role("button"))
    assert screen.get_by_text("Doubled, that's 4.")
```

## Status

Wybthon is at version 0.x, and a minor release can change or remove an API. Pin the exact version, and read the [changelog](https://wybthon.com/meta/changelog/) before you upgrade. Large changes are designed in [RFCs](https://wybthon.com/rfcs/).

## Contributing

Contributions are welcome. [CONTRIBUTING.md](https://github.com/wybthon/wybthon/blob/main/CONTRIBUTING.md) covers the setup, the checks, and how to propose a change.

## License

[MIT](https://github.com/wybthon/wybthon/blob/main/LICENSE)
