---
description: "Render pages to HTML so they show before Python starts, then hydrate them: prerendering, streaming, and async data."
---

# Server rendering

A page that runs Python in the browser has nothing to show until Pyodide has downloaded and started. Server rendering fills that gap. Your components run in ordinary Python first and produce HTML, which the browser shows right away. When Python is ready, Wybthon takes over that HTML and makes it interactive, a step called *hydration*.

It helps search engines, too, and links and forms work while Python is still loading.

There are three ways to use it:

| Approach | Pages are rendered | Good for |
| --- | --- | --- |
| [Prerendering](#prerendering) | Once, when you build | Sites that look the same for everyone, on any static host |
| [Full-stack apps](full-stack.md) | On each request, by `wyb serve` or an ASGI server | Signed-in users, fresh data, forms |
| [`wybthon.server`](#rendering-from-another-framework) | On each request, by your own server | Adding Wybthon to an existing Python site |

## Prerendering

List the pages in `wybthon.toml`:

```toml
entry = "app.main:app"
mount = "#app"
prerender = ["/", "/pricing"]
crawl = true
```

`wyb build` renders each one to its own `index.html` file. With `crawl = true`, it also follows the links in those pages and renders what they lead to.

Every other URL is handled in the browser. The build writes an empty page to `200.html` for them, so point your host's fallback at that file. [Deployment](../guides/deployment.md) has the details.

The project's `index.html` marks where the rendered page goes and where the build adds the tags that start Python. Until then, the placeholder between the first two comments is what shows on a page that wasn't prerendered:

```html
<div id="app"><!-- wyb:app --><p id="wyb-loading" role="status">Loading...</p><!-- /wyb:app --></div>
<!-- wyb:bootstrap -->
```

The build imports your app in regular Python, where there's no browser. Import `js` and `pyodide` inside the functions that use them, not at the top of a module.

## Writing components for both sides

Most components need no changes. Keep these differences in mind:

- **Effects don't run on the server.** Neither do [`on_settled`][wybthon.on_settled] and [`on_flush`][wybthon.on_flush] callbacks. Refs and event handlers aren't attached either. All of these start in the browser.
- **A write made while rendering has no effect** on markup that's already written.
- **[`Portal`][wybthon.Portal] renders nothing** until the browser takes over.
- **`navigate` does nothing.** The router uses the request's URL.

The browser's first render has to match the server's. Avoid reading the clock, random numbers, or browser state in the markup, and use one of these instead:

- An effect or `on_settled`, which run only in the browser.
- [`client_only`][wybthon.client_only], which shows a fallback on the server and the real content once the page is live:

    ```python
    client_only(MapWidget(lat=lat, lng=lng), fallback=html(t"<p>Loading the map...</p>"))
    ```

- [`is_server()`][wybthon.is_server], to choose a different path in ordinary code.
- [`create_unique_id()`][wybthon.create_unique_id] for `id` and `for` pairs. It gives the same ID on both sides.

## Async data

An async memo works the same way on the server. The server waits for the data, renders with it, and sends the values along with the page. The browser starts from those values, so it doesn't show a loading state or fetch them again.

```python
from wybthon import component, create_memo, html


@component
def Profile(user_id: int):
    user = create_memo(lambda: fetch_user(user_id))
    return html(t"<h1>{user().name}</h1>")
```

Prefer this form, a plain function that returns a coroutine. While hydrating, Wybthon can call it to see what it reads and then drop the coroutine without fetching. A memo written as an `async def` has to run to reveal its reads, so it fetches again quietly after hydration.

To change where one memo's data loads, pass `ssr_source` to [`create_memo`][wybthon.create_memo]:

| `ssr_source` | On the server | In the browser |
| --- | --- | --- |
| `"server"` (default) | Loads | Uses the server's value |
| `"hybrid"` | Loads | Shows the server's value, then fetches again |
| `"client"` | Doesn't run; its `Loading` boundary shows the fallback | Loads |

Use `"client"` for data that isn't worth making the page wait for, or that needs a browser API.

Values keep their types on the way: dataclasses, enums, dates and times, `Decimal`, `UUID`, `bytes`, tuples, and sets all arrive as themselves. A value that can't be sent, such as an open file, is skipped with a dev-mode warning, and the browser loads it.

If loading fails on the server, the browser gets a [`ServerError`][wybthon.ServerError] with the original exception's type name and message, so an [`Errored`][wybthon.Errored] boundary shows the same thing on both sides. Resetting the boundary tries again in the browser.

## Rendering from another framework

[`wybthon.server`](../api/server.md) has two functions, and three ways to call them:

| Call | Async data | Use it when |
| --- | --- | --- |
| `render_to_string(view, url=...)` | Isn't loaded. Fallbacks are rendered. | The page has none, or the browser should load it. |
| `await render_to_stream(view, url=...)` | Is loaded before you get the HTML. | You want one complete response. |
| `async for chunk in render_to_stream(view, url=...)` | Arrives in pieces. | The page should appear before slow data does. |

`view` is a component call such as `App()`, or a function that returns one. `url` is the path and query string, which the router reads.

This is a page handler for Starlette or FastAPI:

```python
from starlette.requests import Request
from starlette.responses import HTMLResponse

from wybthon import RequestEvent
from wybthon.server import render_to_stream

from app.main import app  # After wybthon, which compiles modules imported after it.


async def page(request: Request):
    path = request.url.path + (f"?{request.url.query}" if request.url.query else "")
    event = RequestEvent(url=path, request=request, locals={"user": request.user})
    body = await render_to_stream(app(), event=event)
    page = TEMPLATE.replace("<!-- app -->", body)
    response = HTMLResponse(page, status_code=event.response.status)
    for name, value in event.response.header_items():
        response.headers.append(name, value)
    return response
```

The result is what goes *inside* the mount element. It ends with a small `<script>` that carries the data to the browser, so insert it as it is.

- Several renders can run at once on one event loop. Don't render from several threads.
- `timeout` (30 seconds by default) limits how long `render_to_stream` waits. Whatever isn't ready shows its fallback and loads in the browser.
- Your server stays in dev mode until you call [`set_dev_mode(False)`][wybthon.set_dev_mode] at startup.

### Streaming

When you iterate the stream, the first chunk is the whole page, with a fallback in each [`Loading`][wybthon.Loading] boundary that's still waiting. Each later chunk holds one boundary's content and a tiny script that puts it in place, and the last one carries the data. Write them all inside the mount element, in order:

```python
async def body():
    yield HEAD + '<div id="app">'
    async for chunk in render_to_stream(app(), url=path):
        yield chunk
    yield "</div>" + TAIL
```

[`Reveal`][wybthon.Reveal] ordering is respected. A stream can be used once: either iterate it or await it.

## Status codes and headers

A component can shape the HTTP response while it renders:

```python
from wybthon import component, get_request_event, html, http_header, http_status


@component
def NotFound():
    http_status(404)
    return html(t"<h1>Not found</h1>")


@component
def Account():
    event = get_request_event()
    user = event.locals.get("user") if event else None
    http_header("cache-control", "private, no-store")
    return html(t"<h1>Welcome back, {user}</h1>")
```

| Function | What it does |
| --- | --- |
| [`http_status(code)`][wybthon.http_status] | Sets the status. |
| [`http_header(name, value)`][wybthon.http_header] | Sets a header. `append=True` adds a value instead of replacing it. |
| [`set_cookie(name, value)`][wybthon.set_cookie] | Sets a cookie. |
| [`get_request_event()`][wybthon.get_request_event] | The current request, or `None` in the browser. Its `locals` holds what your server or [middleware](full-stack.md#middleware) stored. |

In the browser, the first three do nothing, so the component works on both sides.

A status or header belongs to the part of the page that set it. If a component sets one and then fails, its `Errored` boundary shows the fallback and the setting is withdrawn. The fallback can set its own, such as `http_status(500)`.

When you stream, headers go out before the first chunk. Set them in the page's shell, not inside a `Loading` boundary that may still be waiting. The shell itself waits for async data that's read outside any boundary.

A [query](full-stack.md#queries) in the shell can also raise [`redirect(...)`][wybthon.redirect], for example to send signed-out visitors to a login page. That becomes a real HTTP redirect. If it happens inside a boundary, after the headers are gone, the page is redirected by a script instead.

## Hydration

The page that `wyb build` or `wyb serve` produces hydrates by itself. If you render into your own page and start the app yourself, call [`hydrate`][wybthon.hydrate] where you'd otherwise call `render`:

```python
from wybthon import hydrate

hydrate(App(), "#app")
```

It runs your components once, as `render` does, but attaches to the elements that are already there.

**Early input isn't lost.** In a built page, clicks, typing, and form submissions that happen before hydration are recorded, and then replayed once handlers are attached.

**A mismatch isn't fatal.** Where the server's HTML differs from what the browser expects, Wybthon fixes that spot, removes leftovers, and logs a console warning for the first few. Mismatches make hydration slower, so it's worth fixing the cause. A `Loading` fallback that's still showing when hydration starts, as with `ssr_source="client"`, also logs these warnings, and is safe to ignore.

To act at the right moment:

- [`is_hydrating()`][wybthon.is_hydrating] is true while the page is being taken over. Use it to render exactly what the server did, then switch:

    ```python
    from wybthon import component, create_signal, html, is_hydrating, is_server, on_settled


    @component
    def LocalTime():
        time, set_time = create_signal("" if is_server() or is_hydrating() else local_time())

        def show_time():
            set_time(local_time())

        on_settled(show_time)
        return html(t"<span>{time()}</span>")
    ```

- [`on_hydration_end(callback)`][wybthon.on_hydration_end] runs a function once the page is interactive, such as one that starts analytics. If there's nothing to hydrate, it runs right away, on the next tick. Guard it with `is_server()`, because the component runs on the server, too.

### Leaving parts static

An article body or a footer never changes, so there's no reason to spend time hydrating it. Wrap it in [`NoHydration`][wybthon.NoHydration]:

```python
from wybthon import NoHydration, component, html


@component
def Post():
    article = html(t"<article><h1>Title</h1><p>A long, static article...</p></article>")
    return html(t"<div>{LikeButton()}{NoHydration(article)}</div>")
```

The browser keeps that HTML as it is and runs none of its components. Nothing inside can react or handle events, so put interactive parts next to it rather than in it. On a page that wasn't server-rendered, the content renders as usual.

## Limitations

- A derived store or projection with an async body loads in the browser after hydration. Its data isn't sent with the page.
- A `lazy` component in a [separate chunk](../guides/deployment.md#explicit-lazy-chunks) shows its `Loading` fallback while hydrating, unless the chunk was preloaded.

## Next steps

- Read [Full-stack apps](full-stack.md) to render on each request and call the server from your components.
- Read [Async and loading](async-loading.md) for the boundaries that streaming builds on.
- Read [Deployment](../guides/deployment.md) to publish a prerendered site.
- Browse the [`wybthon.server`](../api/server.md) API reference.
