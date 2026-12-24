---
description: Test Wybthon components with pytest and no browser. Render, query, fire events, wait for async data, and test routes and server functions.
---

# Testing

Test components with plain `pytest`, with no browser and no Pyodide. [`wybthon.testing`][wybthon.testing] renders a component into an in-memory document through Wybthon's real renderer, and then lets you find elements and use them the way a person would:

```python
from wybthon import component, create_signal, html
from wybthon.testing import fire, render


@component
def Counter(label: str):
    count, set_count = create_signal(0)

    def increment():
        set_count(lambda n: n + 1)

    return html(t"<p>{label}: {count()}</p><button onclick={increment}>Add one</button>")


def test_counter_increments():
    screen = render(Counter(label="Clicks"))
    assert screen.get_by_text("Clicks: 0")

    fire.click(screen.get_by_role("button", name="Add one"))
    assert screen.get_by_text("Clicks: 1")
```

There's nothing to configure. Installing Wybthon registers a pytest plugin that compiles the templates and components in your test files, unmounts whatever a test rendered, and fails a test whose view raised an error.

## Set up the project

Import Wybthon in a `conftest.py` at the root of your tests:

```python title="tests/conftest.py"
import wybthon  # noqa: F401  (compiles the modules imported after it)
```

The plugin compiles test files. Your application's modules are compiled by an import hook, which `import wybthon` installs for the modules imported *after* it. Without the `conftest.py`, a test file whose first import is an application module loads that module uncompiled, and dev mode raises [`TemplateError`][wybthon.TemplateError] with "this template wasn't compiled."

## Render

[`render`][wybthon.testing.render] takes anything you can render, such as a component call or an [`html`][wybthon.html] template, and returns a [`Screen`][wybthon.testing.Screen]:

| On the screen | What it does |
| --- | --- |
| `html()` | Returns the markup, without Wybthon's internal comments |
| `text()` | Returns the text, with whitespace collapsed |
| `debug()` | Prints the markup, to see what a query searched |
| `unmount()` | Unmounts the view, which runs its cleanups |

A test that checks what happens on unmount can use `with render(...) as screen:`, which unmounts when the block ends.

## Find elements

Look for elements by what a person sees or hears: their role, label, or text. Fall back to a test id when there's nothing else to go on.

| Query | Finds |
| --- | --- |
| `get_by_role(role, name=None)` | Elements by ARIA role, such as `button`, `link`, `textbox`, `checkbox`, `heading`, or `listitem`. `name` is the accessible name: an `aria-label`, a form control's label, or the text. |
| `get_by_label_text(text)` | The form control a `<label>` names, or the element with that `aria-label` |
| `get_by_text(text, exact=True)` | The innermost elements with that text. With `exact=False`, it matches part of the text and ignores case. |
| `get_by_test_id(test_id)` | Elements by `data-testid` |

Text and names can be a string or a compiled regular expression. Each query comes in three forms:

| Form | No match | One match | Several matches |
| --- | --- | --- | --- |
| `get_by_*` | Raises `LookupError` | Returns it | Raises `LookupError` |
| `query_by_*` | Returns `None` | Returns it | Raises `LookupError` |
| `get_all_by_*` (except labels) | Raises `LookupError` | Returns a list | Returns a list |

Each match is a [`TestNode`][wybthon.testing.TestNode]. Check its `text_content`, `attributes`, `value`, and `checked`:

```python
import re

from wybthon import html
from wybthon.testing import render


def test_form_markup():
    form = html(t"""
      <form>
        <label for="email">Email</label>
        <input id="email" type="email">
        <button disabled>Save</button>
        <p role="status">Saved 3 items</p>
      </form>
    """)
    screen = render(form)
    assert screen.get_by_label_text("Email").attributes["type"] == "email"
    assert "disabled" in screen.get_by_role("button", name="Save").attributes
    assert screen.get_by_text(re.compile(r"Saved \d+ items"))
    assert screen.query_by_role("alert") is None
```

## Fire events

[`fire`][wybthon.testing.fire] dispatches an event and applies every update it causes, so the next line sees the finished page:

| Call | What it does |
| --- | --- |
| `fire.click(node)` | Clicks |
| `fire.input(node, "Ada")` | Sets a control's value, and then fires `input` |
| `fire.change(node, "b")`, `fire.change(node, checked=True)` | Sets the value or the checked state, and then fires `change` |
| `fire.submit(form)` | Submits a form |
| `fire.key_down(node, "Enter")` | Presses a key |
| `fire.focus(node)`, `fire.blur(node)` | Fires `focus` or `blur` |
| `fire(node, "dblclick", shift_key=True)` | Fires any other event. Keywords become the event's fields. |

To test a callback prop, pass a function that records its calls:

```python
from collections.abc import Callable

from wybthon import component, html
from wybthon.testing import fire, render


@component
def SearchBox(on_search: Callable[[str], None]):
    def typed(event):
        on_search(event.target.value)

    return html(t'<input aria-label="Search" oninput={typed}>')


def test_reports_each_search():
    searches: list[str] = []
    screen = render(SearchBox(on_search=searches.append))
    fire.input(screen.get_by_label_text("Search"), "wasm")
    assert searches == ["wasm"]
```

## Change a prop

Outside an event, writes wait for the next flush, so call [`flush`][wybthon.flush] after changing a signal yourself. To drive a prop, render the component from a template that reads the signal:

```python
from wybthon import component, create_signal, flush, html
from wybthon.testing import render


@component
def Greeting(name: str):
    return html(t"<p>Hello, {name}</p>")


def test_follows_its_prop():
    name, set_name = create_signal("Ada")
    screen = render(html(t"<{Greeting} name={name()} />"))

    set_name("Grace")
    flush()
    assert screen.text() == "Hello, Grace"
```

## Wait for async code

Async memos and actions need an event loop. Run the test's body with `asyncio.run`, or use a plugin such as `pytest-asyncio`. [`wait_for`][wybthon.testing.wait_for] checks a condition until it holds, and raises `TimeoutError` if it doesn't within a second (or the `timeout` you pass):

```python
import asyncio

from wybthon import Loading, component, create_memo, html
from wybthon.testing import render, wait_for


@component
def UserCard():
    async def load():
        await asyncio.sleep(0.01)
        return {"name": "Ada"}

    user = create_memo(load)
    return Loading(html(t"<p>{user()['name']}</p>"), fallback=html(t"<p>Loading...</p>"))


def test_shows_the_user():
    async def main():
        screen = render(UserCard())
        assert screen.text() == "Loading..."
        await wait_for(lambda: screen.query_by_text("Ada") is not None)

    asyncio.run(main())
```

[`tick`][wybthon.testing.tick] moves one step at a time instead: `await tick()` runs the tasks that are ready, and then flushes. To wait for a memo's value with no component involved, `await` [`resolve(user)`][wybthon.resolve].

## Test state without a page

Signals, memos, effects, and stores work with nothing rendered. [`reactive_scope`][wybthon.testing.reactive_scope] owns what you create inside it, and disposes it when the block ends:

```python
from wybthon import create_effect, create_memo, create_signal, flush
from wybthon.testing import reactive_scope


def test_doubled():
    with reactive_scope():
        count, set_count = create_signal(1)
        doubled = create_memo(lambda: count() * 2)
        seen: list[int] = []
        create_effect(doubled, lambda value, previous: seen.append(value))

        flush()  # an effect first runs on the next flush
        set_count(5)
        assert doubled() == 2  # the write is still waiting
        flush()
        assert seen == [2, 10]
```

## Routes

[`navigate`][wybthon.router.navigate] works in a test, and so do links:

```python
from wybthon import component, flush, html
from wybthon.router import Route, create_router, navigate
from wybthon.testing import fire, render


@component
def Home():
    return html(t'<h1>Users</h1><a href="/users/7">Ada</a>')


@component
def User(params: dict[str, str]):
    return html(t"<h1>User {params['id']}</h1>")


router = create_router([Route("/", Home), Route("/users/:id", User)])


def test_link_opens_the_user():
    navigate("/")
    flush()
    screen = render(router())
    fire.click(screen.get_by_role("link", name="Ada"))
    assert screen.get_by_role("heading").text_content == "User 7"
```

The location is shared by the whole process, so start each test by navigating to the page it needs. To check only which route a path matches, use `router.match("/users/7")`, which needs no rendering.

## Server functions

In a test, a component calls a server function directly, as code on the server does. Wrap the test in [`connect_server`][wybthon.testing.connect_server] to send each call through the encoding and validation it gets over HTTP:

```python
import asyncio

from wybthon import Loading, component, create_memo, html, server_function
from wybthon.testing import connect_server, render, wait_for


@server_function
async def add(a: int, b: int) -> int:
    return a + b


@component
def Sum():
    total = create_memo(lambda: add(2, 3))
    return Loading(html(t"<p>Total: {total()}</p>"), fallback=html(t"<p>Adding...</p>"))


def test_sum():
    async def main():
        with connect_server():
            screen = render(Sum())
            await wait_for(lambda: screen.query_by_text("Total: 5") is not None)

    asyncio.run(main())
```

To request whole pages, form posts, and HTTP handlers from a full-stack app, use [`Client`][wybthon.testing.Client] on the app from `create_app`. It asks for HTML, as a browser does; to reach a handler that a page also matches, such as a `[...404].py` page, pass `headers={"accept": "application/json"}`. See [Full-stack apps](../concepts/full-stack.md).

## Errors and warnings

A test fails when a component, a markup expression, an effect, or an event handler raises an error that no [`Errored`][wybthon.Errored] boundary handles, even if the test never looks at that part of the page. To test a failure on purpose, put the component in a boundary and check the fallback:

```python
from wybthon import Errored, component, html
from wybthon.testing import render


@component
def Price(amount: float):
    if amount < 0:
        raise ValueError("A price can't be negative.")
    return html(t"<p>{amount:.2f}</p>")


def test_rejects_a_negative_price():
    def failed(error, retry):
        return html(t'<p role="alert">{error()}</p>')

    screen = render(Errored(Price(amount=-1), fallback=failed))
    assert screen.get_by_role("alert").text_content == "A price can't be negative."
```

When a test is about how the rest of the page behaves after an unhandled error, pass `render(view, strict=False)`, which logs errors instead of raising them.

Dev-mode warnings are Python warnings of the category [`WybthonWarning`][wybthon.WybthonWarning]:

```python
import pytest

from wybthon import WybthonWarning, component, create_signal, html
from wybthon.testing import render


@component
def Frozen(title: str):
    label = title.upper()  # read once, so it never updates
    return html(t"<p>{label}</p>")


def test_warns_about_a_frozen_prop():
    title, set_title = create_signal("hi")
    with pytest.warns(WybthonWarning, match="top level"):
        render(html(t"<{Frozen} title={title()} />"))
```

Each warning is issued once per process. To turn them all into failures, add a filter to your pytest configuration:

```toml title="pyproject.toml"
[tool.pytest.ini_options]
filterwarnings = ["error::wybthon.WybthonWarning"]
```

## Tests that build source code

A test that generates a module's source as a string has to compile it before running it, because neither the plugin nor the import hook sees it. Use [`compile_source`][wybthon.compiler.compile_source]:

```python
from typing import Any

from wybthon.compiler import compile_source
from wybthon.testing import render

SOURCE = """
from wybthon import html

def view(name):
    return html(t"<p>{name.upper()}</p>")
"""


def test_generated_view():
    module: dict[str, Any] = {}
    exec(compile_source(SOURCE, "generated.py"), module)
    assert render(module["view"]("ada")).text() == "ADA"
```

## What still needs a browser

The in-memory document has no layout, no CSS, and no JavaScript APIs, so `from js import window` fails there. A [`Portal`][wybthon.Portal] looks for its target in the page, so it needs a browser too. Import `js` inside the functions that use it, and test that code against `wyb dev` or a build with a browser tool such as [Playwright](https://playwright.dev/python/). Wait for `window.__WYB.status` to be `"ready"` before you interact with the page.

## Next steps

- Look up every query and helper in the [`wybthon.testing` reference](../api/testing.md).
- Check component tags' props before the tests run: [Typing](typing.md).
- Working on Wybthon itself? Its own test suites are described in [Contributing](../meta/contributing.md).
