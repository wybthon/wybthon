---
description: "Build an app with a server in one Python codebase: server functions, queries, forms that work without JavaScript, and file routes."
---

# Full-stack apps

A full-stack Wybthon app has one codebase and runs in two places. The server renders each page, so it shows before Python has started in the browser. The browser calls functions on the server as if they were local, and there's no API to design in between.

## Create a project

```bash
wyb init my-app --server
cd my-app
wyb dev --open
```

The starter is a small todo app with these files:

```text
my-app/
    wybthon.toml          settings, including server = true
    index.html            the page around your app
    app/
        main.py           the router and the shared layout
        todos.py          server functions: read the list, add to it
        routes/
            index.py      the page at /
            about.py      the page at /about
            [...404].py   any other URL
        server/
            store.py      code that never reaches the browser
```

`wyb dev` rebuilds when you save a file, reloads the server's code, and updates the open page in place.

## Server functions

Decorate an `async def` with [`server_function`][wybthon.server_function], and it runs on the server wherever you call it from:

```python
from dataclasses import dataclass

from wybthon import server_function


@dataclass
class Todo:
    id: int
    title: str
    done: bool = False


@server_function
async def complete(todo_id: int) -> Todo:
    from app.server.db import todos  # The browser never imports this.

    return await todos.complete(todo_id)
```

Call it like any coroutine: `todo = await complete(3)`. In the browser, that sends a request and gives you back a real `Todo`. On the server, it calls the function directly.

**What the browser gets.** The build replaces the body with `...` and removes imports that only the body used. Everything else in the module does ship to the browser, so keep secrets inside server functions or in modules listed under [`server-only`](#settings).

**Arguments and results.** These types cross in both directions: the JSON types, dataclasses, enums, tuples, sets, dates and times, `Decimal`, `UUID`, and `bytes`. The server checks each argument against the function's annotations and answers a mismatch, such as `complete("3")`, with a 400 error. Annotate every parameter.

**Errors.** An exception reaches the browser as a [`ServerError`][wybthon.ServerError] with the original type's name. During development, you also get the message. In production, the message is replaced with a general one so that details don't leak. Raise a `ServerError` yourself when the user should see the text:

```python
raise ServerError("Only the owner can do that", "PermissionError")
```

**Where you can define one.** At the top level of a module, or in a class at the top level.

!!! warning "Server functions are public"
    Anyone can send a request to a server function, whether or not your page has a button for it. Check who's asking in each function that needs it. Calls from other sites' pages are refused, but that doesn't replace your own check.

### Reads and writes

Calling a server function counts as a change by default. When it finishes, every [query](#queries) on the page loads again, so what's on screen reflects it.

For a server function that only reads, wrap it in `query`, or use `@server_function(method="GET")`.

### Special responses

Return or raise one of these to do more than return a value:

| Helper | What happens |
| --- | --- |
| [`redirect(url)`][wybthon.redirect] | The browser goes to `url`. If a page is being rendered on the server, it becomes an HTTP redirect. |
| [`reload()`][wybthon.reload] | Queries load again, and nothing else happens. |
| [`respond(value, status=..., headers=...)`][wybthon.respond] | Returns `value` with a status and headers. |

All three accept `revalidate=`, which names the queries that changed. Leave it out to refresh all of them, or pass `""` to refresh none:

```python
@server_function
async def log_search(term: str) -> None:
    await analytics.record(term)
    raise respond(revalidate="")
```

### The request

Inside a server function, [`get_request_event()`][wybthon.get_request_event] returns the current request. (It returns `None` in the browser, so a type checker wants `assert event` first.) Read `event.headers` and `event.cookies`, and `event.locals` for values that [middleware](#middleware) stored. [`set_cookie`][wybthon.set_cookie] and [`http_header`][wybthon.http_header] add to the response.

## Queries

[`query`][wybthon.router.query] makes a read shareable. Components that ask for the same data get one request between them, and the data loads again after a change. Read a query in an async memo, inside a [`Loading`][wybthon.Loading] boundary.

This example is the whole loop in one file: a query, a form that changes its data, and a list that keeps up. A list and `asyncio.sleep` stand in for the server:

```python live title="todos.py"
import asyncio

from wybthon import For, Loading, component, create_memo, html, render
from wybthon.router import form_action, query

DATABASE = ["Wax the board"]


@query
async def list_todos():
    await asyncio.sleep(0.5)
    return list(DATABASE)


async def save(form):
    await asyncio.sleep(0.5)
    DATABASE.append(str(form.get("title")))


add_todo = form_action(save, "add-todo")


@component
def Todos():
    todos = create_memo(lambda: list_todos())

    def row(title, index):
        return html(t"<li>{title}</li>")

    items = html(t"<ul>{For(todos(), row)}</ul>")
    return html(t"""
      {Loading(items, fallback=html(t"<p>Loading...</p>"))}
      <form action={add_todo} method="post">
        <label>New todo <input name="title" required></label>
        <button disabled={add_todo.pending()}>Add</button>
      </form>
    """)


render(Todos(), "#app")
```

In a real app, `list_todos` and `save` would also be server functions, and the rest would stay the same:

```python
@query
@server_function
async def list_todos() -> list[Todo]:
    from app.server.db import todos

    return await todos.all()
```

What a query does with repeated calls:

- **While the server renders a page**, calls with the same arguments share one result. The page carries the results to the browser, so nothing is fetched twice.
- **In the browser**, a result is reused for five seconds. That's long enough for a link's [preload](router.md#preloading) and the page it opens to share one request.
- **After a change**, each memo that read the query loads it again, and keeps showing the old data until the new data arrives.

To refresh by hand, call [`revalidate`][wybthon.router.revalidate]: `revalidate(get_user)` refreshes that query for every set of arguments, and `revalidate()` refreshes everything.

A query is identified by a key, which defaults to the function's module and name. Use `@query("todos")` to choose your own.

## Form actions

[`form_action`][wybthon.router.form_action] turns a server function into something a `<form>` can submit to. The function receives the form's fields as [`FormData`][wybthon.FormData]:

```python
from wybthon import FormData, ServerError, component, html, server_function
from wybthon.router import form_action


@form_action
@server_function
async def add_todo(form: FormData) -> None:
    from app.server.db import todos

    title = str(form.get("title", "")).strip()
    if not title:
        raise ServerError("A todo needs a title", "ValueError")
    await todos.add(title)


@component
def NewTodo():
    return html(t"""
      <form action={add_todo} method="post">
        <label>Title <input name="title" required></label>
        <button disabled={add_todo.pending()}>Add</button>
      </form>
    """)
```

The form works whether or not Python has started:

- **Once Python is running**, the page submits it in the background. `add_todo.pending()` is true meanwhile, and the form has `aria-busy="true"`, which you can style. Queries refresh when it's done.
- **Before that, or without JavaScript**, the browser posts it the usual way. The server runs the same function and sends the visitor back to the page, or wherever the function redirected.

Without JavaScript, the submission travels to the next page in a cookie that lasts 30 seconds, so that page can show the result. The cookie holds the text of every field, so [don't use a form action for a password](https://github.com/wybthon/wybthon/issues/97). Post that form to an [HTTP handler](#http-handlers) instead.

More you can do with an action:

| Code | Effect |
| --- | --- |
| `form.get("photo")` | An uploaded file, as an [`UploadedFile`][wybthon.UploadedFile]. Text fields are strings. |
| `<form action={rename.bind(todo.id)} method="post">` | Calls `rename(todo.id, form)`. |
| `await add_todo(form)` | Runs it from code. |
| `add_todo.on_submit(fn)` | Calls `fn` with the same arguments when a submission starts. Make [optimistic](async-loading.md#actions-and-optimistic-state) changes here. |
| `add_todo.on_settled(fn)` | Calls `fn(submission)` when one ends. |

`on_submit` and `on_settled` belong to the component that calls them.

A form action doesn't have to be a server function, as in the live example above. It then runs only in the browser and needs a name of its own: `form_action(save, "add-todo")`.

### Submissions

[`use_submissions(action)`][wybthon.router.use_submissions] returns an accessor for the action's finished submissions, oldest first. Use it to show an error or a result, including after a post without JavaScript:

```python
from wybthon import component, html
from wybthon.router import use_submissions


@component
def AddError():
    submissions = use_submissions(add_todo)

    def message():
        latest = submissions()[-1:]
        return str(latest[0].error) if latest and latest[0].error else ""

    return html(t'<p class="error" role="alert">{message()}</p>')
```

Each [`Submission`][wybthon.router.Submission] has `input` (the arguments, ending with the form data), `result`, `error`, and `url`, plus `clear()` and `retry()` methods. For a submission that's still running, use `action.pending()`.

## File routes

[`file_routes("app.routes")`][wybthon.router.file_routes] builds the [router's](router.md) routes from a package, one module per page:

```text
app/routes/
    _layout.py        wraps every page (optional)
    index.py          /
    about.py          /about
    users/
        _layout.py    wraps everything under /users
        index.py      /users
        [id].py       /users/:id
    posts/
        [[page]].py   /posts/:page?, an optional parameter
    (marketing)/      groups files without changing the URL
        pricing.py    /pricing
    [...404].py       any other URL
```

```python
from wybthon.router import create_router, file_routes

router = create_router(file_routes("app.routes"))
```

- A page module defines a component named `Page`, and optionally a `preload(args)` function.
- A `_layout.py` defines a component named `Layout`, which puts the page where it renders `{children}`.
- Both declare the props they need (`params`, `search`, `data`, `children`), [like any route component](router.md#what-a-page-receives).
- Other files that start with `_` are ignored, so you can keep helpers next to the pages that use them.
- A page's code loads when it's first needed.

### HTTP handlers

For an endpoint that isn't a page, such as a webhook or a JSON API, define functions named after HTTP methods: `GET`, `POST`, `PUT`, `PATCH`, or `DELETE`.

```python
# app/routes/api/todos/[id].py
from wybthon import respond


async def GET(event):
    todo = await db.todos.get(int(event.locals["params"]["id"]))
    return {"id": todo.id, "title": todo.title}


async def DELETE(event):
    await db.todos.delete(int(event.locals["params"]["id"]))
    return respond(status=204)
```

Handlers accept requests from any site, which a webhook needs. If one acts on a visitor's cookies or handles a form, compare the `origin` header with your own address first. Server functions and form actions do that for you.

`event.locals["params"]` holds the values from the path. `event.request` is the [`Request`][wybthon.asgi.Request], with `method`, `path`, `query`, `headers`, `body`, `json()`, and `form()`.

| Return | The response |
| --- | --- |
| A dictionary, a list, or a dataclass | JSON |
| A string | Plain text |
| `bytes` | Binary data |
| `None` | An empty 204 |
| `respond(value, status=..., headers=...)` | The value, with your status and headers |
| `redirect(url)` | A redirect |
| A [`Response`][wybthon.asgi.Response] | Exactly what you built |

A module can define both `Page` and `GET`. Then a request that accepts `text/html`, which is what a browser sends for a page, gets the page, and other requests get the handler. The starter's `[...404].py` matches every URL, so with it, a browser that opens a handler's address sees the 404 page. The build removes handlers from the browser's copy.

## Serving

```bash
wyb build
wyb serve --port 8000
```

`wyb serve` runs the production build on Wybthon's own small HTTP server, which is fine behind a reverse proxy. The app is a standard ASGI application, so you can use any ASGI server for heavier traffic:

```bash
WYBTHON_PROJECT=. uvicorn --factory wybthon.asgi:create_app
```

Files with a hash in their name are cached for a year. Pages and other files are sent with `cache-control: no-cache`; set your own on a page with [`http_header`][wybthon.http_header]. Request bodies over 10 MB are refused. [Deployment](../guides/deployment.md#serving-a-full-stack-app) covers production setup.

### Settings

These `wybthon.toml` settings matter to full-stack apps. Keep every key above the `[chunks]` line that starter projects end with. TOML reads whatever comes after it as a chunk.

| Setting | Meaning |
| --- | --- |
| `server = true` | Render pages on request and serve server functions. A build that finds a server function without this setting fails. |
| `server-only = ["app/server/**"]` | Modules that never ship to the browser, as glob patterns. |
| `middleware = ["app.auth:authenticate"]` | Functions that wrap requests. The first is the outermost. |
| `prerender = ["/about"]` | Pages rendered once, at build time, and served as they are. |
| `routes = "app/pages"` | The file routes directory, when it isn't `app/routes`. |

### Middleware

Middleware sees a request before your app does and the response after it. Each function receives the [`RequestEvent`][wybthon.RequestEvent] and `call_next`:

```python
from wybthon.asgi import Response


async def authenticate(event, call_next):
    session = event.cookies.get("session")
    event.locals["user"] = await sessions.user_for(session) if session else None
    if event.request.path.startswith("/admin") and event.locals["user"] is None:
        return Response(b"", 303, {"location": "/login"})
    response = await call_next()
    response.headers["x-frame-options"] = "DENY"
    return response
```

Components and server functions read `event.locals` through `get_request_event()`. Middleware wraps pages, server functions, and HTTP handlers. Files from the build, such as scripts, styles, and images, are sent without it.

## Testing

[`wybthon.testing`](../api/testing.md) covers both halves without a browser or a network:

```python
import asyncio

from wybthon.asgi import create_app
from wybthon.testing import Client, connect_server, fire, render, wait_for

from app.routes.index import Page


def test_adding_a_todo():
    async def scenario():
        with connect_server(), render(Page()) as screen:
            fire.input(screen.get_by_role("textbox"), "Write tests")
            fire.submit(screen.get_by_role("form"))
            await wait_for(lambda: screen.query_by_text("Write tests") is not None)

    asyncio.run(scenario())


def test_the_form_works_without_javascript():
    client = Client(create_app("."))
    response = client.post_form("/_wyb/fn/app.todos:add_todo", {"title": "Buy milk"})
    assert response.status == 303
    assert "Buy milk" in client.get("/").text
```

- [`connect_server()`][wybthon.testing.connect_server] sends server function calls through the same encoding and checks as a real request. Without it, they're plain function calls.
- [`Client`][wybthon.testing.Client] sends whole requests to the app and keeps cookies between them. It needs a build, so run `wyb build` first.

## Next steps

- Read [Router](router.md) for links, layouts, and preloading.
- Read [Server rendering](server-rendering.md) for streaming, status codes, and hydration.
- Read [Deployment](../guides/deployment.md) to put the app online.
- Browse the [`wybthon.server_functions`](../api/server_functions.md) API reference.
