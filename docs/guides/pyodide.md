---
description: Work with Pyodide from Wybthon, including browser APIs, JavaScript interop, async code, PyPI packages, and lazy loading.
---

# Pyodide

Wybthon runs in the browser on [Pyodide](https://pyodide.org/), which is CPython compiled to WebAssembly. A project created by `wyb init` loads it for you, at a pinned version, so most components never mention it. This page covers the places where it shows: browser APIs, async code, packages, and running Wybthon without the `wyb` tools.

## Use browser APIs

Pyodide's `js` module holds the page's global scope, such as `window`, `document`, `fetch`, and `localStorage`. Import it inside the function that uses it:

```python
from wybthon import component, create_signal, html


@component
def CopyLink():
    copied, set_copied = create_signal(False)

    async def copy():
        from js import navigator, window

        await navigator.clipboard.writeText(window.location.href)
        set_copied(True)

    return html(t"<button onclick={copy}>{'Copied' if copied() else 'Copy link'}</button>")
```

A module that imports `js` at the top can't be imported in ordinary Python, which is where your tests run and where pages are prerendered. An import inside a function runs only when the function does.

You can `await` a JavaScript promise directly. Values that aren't strings, numbers, or booleans arrive as proxies, so convert them:

| To convert | Use |
| --- | --- |
| A JavaScript object or array to Python | `value.to_py()` |
| A Python dict or list to JavaScript | `pyodide.ffi.to_js(value, dict_converter=Object.fromEntries)`, with `Object` from `js` |
| JSON text | `json.dumps` and `json.loads` in Python, with no conversion |

## Fetch data

Put the request in an async [`create_memo`][wybthon.create_memo]. [`Loading`][wybthon.Loading] shows a fallback until the data arrives, and [`Errored`][wybthon.Errored] catches a failure. When `user_id` changes, the request runs again:

```python
from wybthon import Loading, component, create_memo, html


@component
def User(user_id: str):
    async def load():
        from js import fetch

        response = await fetch(f"/api/users/{user_id}")
        if not response.ok:
            raise RuntimeError(f"The server answered {response.status}.")
        return (await response.json()).to_py()

    user = create_memo(load)
    return Loading(html(t"<h2>{user()['name']}</h2>"), fallback=html(t"<p>Loading...</p>"))
```

See [Async and Loading](../concepts/async-loading.md) for refreshing, transitions, and errors.

## Listen from JavaScript

Handlers in templates need no conversion. When you pass a Python function to a JavaScript API that keeps it, such as `addEventListener` or `setInterval`, wrap it in `create_proxy`, and destroy the proxy when the component goes away:

```python
from wybthon import component, create_signal, html, on_settled


@component
def ConnectionStatus():
    online, set_online = create_signal(True)

    def listen():
        from js import navigator, window
        from pyodide.ffi import create_proxy

        def update(event=None):
            set_online(navigator.onLine)

        update()
        proxy = create_proxy(update)
        window.addEventListener("online", proxy)
        window.addEventListener("offline", proxy)

        def stop():
            window.removeEventListener("online", proxy)
            window.removeEventListener("offline", proxy)
            proxy.destroy()

        return stop

    on_settled(listen)
    return html(t"<p>{'Online' if online() else 'Offline'}</p>")
```

[`on_settled`][wybthon.on_settled] runs `listen` once the component is on the page, and runs the function it returns when the component is removed. For repeated work, an `asyncio` task is often easier than `setInterval`; the [stopwatch example](authoring-patterns.md) shows one.

To call a method on an element, use a [`Ref`][wybthon.Ref]. Its `current` is an [`Element`][wybthon.Element], whose `.element` is the DOM node itself.

## Know the event loop

Your code runs on the page's main thread, in one event loop shared with the browser:

- **There are no threads.** While Python computes, the page can't scroll or respond. Split long work into slices with [`map_cooperative`][wybthon.scheduling.map_cooperative], or call `await asyncio.sleep(0)` now and then.
- **`asyncio` works.** `sleep`, `gather`, and `create_task` behave as usual. `asyncio.run` doesn't, because the loop is already running.
- **Updates are batched.** Signal writes apply when the event handler finishes or, in other code, in the next microtask. You rarely need [`flush`][wybthon.flush].

## Add packages

Names listed under `packages` or `wheels` in `wybthon.toml` are installed before the app starts. See [Packages](deployment.md#packages).

To keep the start fast, install a large package when it's first needed. The loader you give to [`lazy`][wybthon.lazy] can be async:

```python
from wybthon import Loading, component, html, lazy


async def load_plot():
    import micropip

    await micropip.install("matplotlib")
    from app.plot import Plot  # imports matplotlib

    return Plot


Plot = lazy(load_plot)


@component
def Report():
    return Loading(html(t"<{Plot} />"), fallback=html(t"<p>Loading the chart...</p>"))
```

Pure Python packages and [the ones Pyodide builds](https://pyodide.org/en/stable/usage/packages-in-pyodide.html) work. A package with compiled code that hasn't been built for WebAssembly doesn't.

## Load your own code later

[`lazy`][wybthon.lazy] also delays importing one of your modules. Give it the module's path and, optionally, the component's name:

```python
from wybthon import lazy
from wybthon.router import Route, create_router

About = lazy(lambda: ("app.about.page", "Page"))

router = create_router([Route("/about", About)])
```

The router starts loading `About` when the pointer rests on a link to its route, or the link gets focus. Without a name, `lazy` uses the module's `Page` or `default`. To delay the download as well as the import, put the module in [a chunk](deployment.md#explicit-lazy-chunks).

## Without a project

`wyb dev` and `wyb build` compile your templates and start the app. In a page that you set up yourself, or a Pyodide notebook, install Wybthon and render from Python:

```python
import micropip

await micropip.install("wybthon")

from wybthon import render

from my_app import App  # imported after wybthon, so its templates are compiled

render(App(), "#app")
```

Keep components in a module, as here. Importing Wybthon installs a hook that compiles the modules imported after it, but code passed straight to `runPython` or typed into a console isn't compiled. In dev mode, such a template raises [`TemplateError`][wybthon.TemplateError] when it can't stay up to date.

Wybthon needs Python 3.14, so it needs Pyodide 314 or later. Dev mode starts on. For a public page, turn it off with [`set_dev_mode(False)`][wybthon.set_dev_mode] before importing your app; `wyb build` does that for you.

## Next steps

- Learn how async values work: [Async and Loading](../concepts/async-loading.md).
- See why the first visit is slower than the next: [Deployment](deployment.md#boot-snapshots).
- Run the same components in Python: [Server rendering](../concepts/server-rendering.md) and [Testing](testing.md).
