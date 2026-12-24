---
description: Install Wybthon, create a project, and write your first reactive component in Python.
---

# Getting started

This page takes you from nothing to a tested, built app in about ten minutes. To try Wybthon without installing it, open the [playground](playground.md).

## Install Wybthon and create an app

You need [Python 3.14](https://www.python.org/downloads/) or later. Node.js isn't involved.

=== "pip"

    ```bash
    python -m pip install wybthon
    wyb init my-app
    cd my-app
    wyb dev --open
    ```

=== "uv"

    ```bash
    uvx --python 3.14 --from wybthon wyb init my-app
    cd my-app
    uv run wyb dev --open
    ```

`wyb dev` serves the app and opens it in your browser. Save a Python file and the page updates in place, without a reload. The first load downloads Python for the browser ([Pyodide](https://pyodide.org/)), so it needs a network connection.

If you use uv, put `uv run` before the commands on the rest of this page.

The project is small:

| File | What it holds |
| --- | --- |
| `app/main.py` | Your app. Its `app()` function returns the root of the page. |
| `index.html` | The HTML page around the app. |
| `wybthon.toml` | Build settings, such as the entry point and Python packages. |
| `pyproject.toml` | The project's Python metadata. |

## Read a component

This is the component `wyb init` writes for you, in short form. Run it:

```python live title="app/main.py"
from wybthon import component, create_signal, html, render


@component
def App():
    count, set_count = create_signal(0)

    def increment():
        set_count(lambda n: n + 1)

    return html(t"""
      <h1>My Wybthon app</h1>
      <button onclick={increment}>Count: {count()}</button>
      <p>Doubled: {count() * 2}</p>
    """)


render(App(), "#app")
```

- [`create_signal`][wybthon.create_signal] makes a value the page can follow. `count()` reads it, and `set_count(...)` changes it.
- [`html`][wybthon.html] takes a *t-string*, new in Python 3.14. The markup is ordinary HTML with Python expressions in braces.
- `onclick={increment}` calls `increment` on each click. Pass the function itself, without parentheses.
- `App` runs **once**. When `count` changes, Wybthon runs `{count()}` and `{count() * 2}` again and updates those two pieces of text. The heading, the button, and the function itself are left alone.

In a project, return the component from `app()` in place of the `render` call at the end:

```python
def app():
    return App()
```

## Add props

A component's parameters are its props. Give them annotations and defaults, as in any function:

```python live title="app/main.py"
from wybthon import component, create_signal, html, render


@component
def Counter(label: str, step: int = 1):
    count, set_count = create_signal(0)

    def increment():
        set_count(lambda n: n + step)

    return html(t"""
      <p><button onclick={increment}>+{step}</button> {label}: {count()}</p>
    """)


@component
def App():
    return html(t"""
      <h1>Beach day</h1>
      {Counter(label="Waves")}
      {Counter(label="Seconds in the tube", step=5)}
    """)


render(App(), "#app")
```

Each counter keeps its own state. Your editor and type checker see an ordinary call, so they catch a missing `label` or a misspelled `stpe`.

Templates also accept a tag form, `<{Counter} label="Waves" />`, which reads well around other markup. [Components](concepts/components.md) covers both.

## Test it

[`wybthon.testing`](guides/testing.md) runs components in ordinary Python, with no browser. Install pytest with `python -m pip install pytest` or `uv add --dev pytest`, then add a test:

```python title="tests/test_counter.py"
from wybthon.testing import fire, render

from app.main import Counter


def test_counter_adds_its_step():
    with render(Counter(label="Waves", step=5)) as screen:
        fire.click(screen.get_by_role("button"))
        assert screen.get_by_text("Waves: 5", exact=False)
```

```bash
python -m pytest
```

## Build it

```bash
wyb build
wyb preview
```

`wyb build` writes a static site to `dist/`, and `wyb preview` serves it on your machine. The front page is already rendered as HTML, so it shows before Python has loaded. Upload `dist/` to any static host. See [Deployment](guides/deployment.md).

## Start with a server

Wybthon can also render pages on a server and let the browser call your Python functions there. Create that kind of project with `--server`, outside the folder of your first one:

```bash
wyb init my-server-app --server
cd my-server-app
wyb dev --open
```

The starter is a to-do list whose form works even before Python has loaded in the browser. See [Full-stack apps](concepts/full-stack.md).

## Next steps

- Build a complete app in the [tutorial](tutorial/index.md).
- Read [Mental model](concepts/mental-model.md) for how updates work.
- Coming from another framework? Read [Migrating from React](guides/migrating-from-react.md) or [Migrating from Solid](guides/migrating-from-solid.md).
