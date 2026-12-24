---
description: "Give each page of a Wybthon app a URL: routes, path and search params, nested layouts, links, and preloading."
---

# Router

A router shows a different component for each URL, without reloading the page. You list the routes, and write links as ordinary `<a href>` elements.

```python live address title="surf_guide.py"
from wybthon import Children, component, html
from wybthon.router import Route, create_router

BREAKS = {"1": "Malibu", "2": "Pipeline"}


@component
def Home():
    return html(t"<h1>Surf guide</h1><p>Pick a break.</p>")


@component
def Break(params: dict[str, str]):
    return html(t"""
      <h1>{BREAKS.get(params["id"], "Unknown break")}</h1>
      <p>Break number {params["id"]}.</p>
    """)


@component
def NotFound():
    return html(t"<h1>Not found</h1>")


@component
def Shell(children: Children = None):
    return html(t"""
      <nav>
        <a href="/">Home</a>
        <a href="/breaks/1">Malibu</a>
        <a href="/breaks/2">Pipeline</a>
      </nav>
      <main>{children}</main>
    """)


routes = [
    Route("/", Home),
    Route("/breaks/:id", Break),
    Route("*404", NotFound),
]
router = create_router(routes)


def app():
    return router(root=Shell)
```

- [`create_router(routes)`][wybthon.router.create_router] builds the router. Call it once, at module level.
- [`Route(path, component)`][wybthon.router.Route] connects a URL pattern to a component. `:id` matches one segment of the path and hands it over in `params`.
- `router(root=Shell)` renders the matched page inside `Shell`, which stays on the page while you navigate. `router()` renders the page alone.

Import router names from `wybthon.router`; the top-level `wybthon` package doesn't export them.

## Patterns

| Pattern | Matches | `params` |
| --- | --- | --- |
| `/users` | `/users`, `/users/` | `{}` |
| `/users/:id` | `/users/42` | `{"id": "42"}` |
| `/posts/:page?` | `/posts`, `/posts/2` | `{"page": ""}`, `{"page": "2"}` |
| `/docs/*rest` | `/docs`, `/docs/a/b` | `{"rest": ""}`, `{"rest": "a/b"}` |
| `*404` | Anything | `{"404": "the/path"}` |

- Values are always strings, already URL-decoded.
- A catch-all (`*name`) must be the last segment. A bare `*` captures into `params["wildcard"]`.
- When several routes match, exact text beats a parameter, and a parameter beats a catch-all. The order of the list doesn't matter, so `*404` can go anywhere.

If nothing matches, the router renders nothing. Add a `*404` route for a not-found page.

## Links

Write plain anchors. The router handles a click on a link to your own site and leaves everything else to the browser: clicks with a modifier key, links with a `target` or `download` attribute or `rel="external"`, links to another site, and links to a `#fragment` on the same page. Calling `event.prevent_default()` in a click handler stops the router as well.

To navigate from code, call [`navigate(path)`][wybthon.router.navigate]. `replace=True` replaces the current history entry, and `scroll=False` keeps the scroll position.

To style the link for the current page, use [`use_link_state(href)`][wybthon.router.use_link_state]. It returns two accessors:

- `active()` is true on the link's page and the pages below it. Pass `end=True` for the page itself only. The home page is never "below", so its link is active only on `/`.
- `current()` is true when the path and the query both match, which is what `aria-current="page"` means.

```python
from wybthon import Children, component, html
from wybthon.router import use_link_state


@component
def NavLink(href: str, children: Children = None):
    state = use_link_state(lambda: href)
    return html(t"""
      <a
        href={href}
        class={"active" if state.active() else ""}
        aria-current={"page" if state.current() else None}
      >
        {children}
      </a>
    """)
```

## What a page receives

A route's component declares the props it wants, and the router passes only those:

| Parameter | Value |
| --- | --- |
| `params: dict[str, str]` | The parts of the path that the pattern captured. |
| `search: SearchParams` | The query string. |
| `data: Any` | What the route's [`preload`](#preloading) returned. |
| `children: Children` | The matched child route, in a [layout](#nested-routes-and-layouts). |

A page can have parameters of its own, too, as long as they have defaults.

These are ordinary props, so they stay up to date (except [loaded `data`](#preloading)). Going from `/breaks/1` to `/breaks/2` in the example above doesn't create a new `Break`. The same one gets new `params`, and only the text that reads them changes. Read `params` in the markup, a memo, or an effect, not at the top of the body, which runs once.

## Search params

[`use_search_params()`][wybthon.router.use_search_params] returns the query string's values and a function that changes them. Because the URL holds the state, a reload, a shared link, and the back button all keep it. Watch the address as you click:

```python live address title="sorting.py"
from wybthon import For, component, html
from wybthon.router import Route, create_router, use_search_params

BOARDS = [("Fish", 170), ("Longboard", 275), ("Shortboard", 185)]


@component
def Boards():
    search, set_search = use_search_params()

    def by_name():
        set_search(sort=None)

    def by_length():
        set_search(sort="length")

    def ordered():
        column = 1 if search.get("sort") == "length" else 0
        return sorted(BOARDS, key=lambda board: board[column])

    def row(board, index):
        return html(t"<li>{board[0]}, {board[1]} cm</li>")

    return html(t"""
      <button onclick={by_name}>By name</button>
      <button onclick={by_length}>By length</button>
      <ul>{For(ordered(), row)}</ul>
    """)


router = create_router([Route("/", Boards)])


def app():
    return router()
```

- `search` reads like a dictionary, and each read is tracked. `search["sort"]` is the last value given for `sort`, and `search.get_all("tag")` lists every value of a repeated parameter.
- `set_search(...)` changes only the names you pass. `None` or `""` removes one, and a list gives a name several values. It keeps the scroll position, and takes `replace=True` to avoid a new history entry.

## Reading the URL anywhere

Any component under the router can use these, however deep it is:

| Function | Returns |
| --- | --- |
| [`use_params()`][wybthon.router.use_params] | The path parameters, as a mapping: `use_params()["id"]`. |
| [`use_search_params()`][wybthon.router.use_search_params] | The query's values, and a function that changes them. |
| [`use_location()`][wybthon.router.use_location] | The URL: `.path`, `.search`, `.hash`, `.query`, and `.href`. |
| [`use_route_matches()`][wybthon.router.use_route_matches] | An accessor for the matched routes, outermost first. |

Reads are tracked, so use them where they can update.

## Nested routes and layouts

Give a route `children` to wrap several pages in shared markup. The wrapper is a *layout*: it stays in place while you move between its pages, and shows the current one where it puts `{children}`.

```python live address title="account.py"
from wybthon import Children, component, html
from wybthon.router import Route, create_router


@component
def Home():
    return html(t"<p><a href='/users/ada'>Open Ada's account</a></p>")


@component
def Account(params: dict[str, str], children: Children = None):
    return html(t"""
      <div class="card">
        <h2>{params["name"].title()}</h2>
        <nav>
          <a href="/users/{params["name"]}">Profile</a>
          <a href="/users/{params["name"]}/plan">Plan</a>
        </nav>
        {children}
      </div>
    """)


@component
def Profile():
    return html(t"<p>Joined in 1843.</p>")


@component
def Plan(params: dict[str, str]):
    return html(t"<p>{params['name'].title()} is on the free plan.</p>")


account = Route("/users/:name", Account, children=[Route("/", Profile), Route("/plan", Plan)])
router = create_router([Route("/", Home), account])


def app():
    return router()
```

- A child's path continues its parent's, even though it starts with `/`.
- Children see the parameters their parents captured.
- A layout never matches by itself. `/users/ada` works because of the `Route("/", Profile)` child.
- A route with no component only groups paths: `Route("/admin", children=[...])`.
- [`Outlet()`][wybthon.router.Outlet] renders the same child as `{children}`, for when it's more convenient deeper in the layout.

## Preloading

A route's `preload` function starts loading its data early: when the user points at or focuses a link to the page, or else when the page opens. By the time they click, the data is often there.

```python
from wybthon import component, create_memo, html
from wybthon.router import PreloadArgs, Route, create_router, query


@query
async def get_user(user_id: str) -> dict[str, str]:
    return await fetch_user(user_id)


def preload_user(args: PreloadArgs):
    return get_user(args.params["id"])


@component
def User(params: dict[str, str]):
    user = create_memo(lambda: get_user(params["id"]))
    return html(t"<h1>{user()['name']}</h1>")


router = create_router([Route("/users/:id", User, preload=preload_user)])
```

Return the call, so that the router runs it. [`query`][wybthon.router.query] remembers the request, and the page's own `get_user` call reuses it. See [Queries](full-stack.md#queries).

- [`PreloadArgs`][wybthon.router.PreloadArgs] has the `params`, the `location`, and the `intent`, which is `"preload"` for a link, `"initial"` for the first page, or `"navigate"`.
- When `preload` returns an awaitable, the router waits for it before showing the page. The first wait shows the [`Loading`](#while-a-page-loads) fallback, and later ones keep the current page.
- `preload` runs once for each address, and the router keeps the result.
- The page can take the result as its `data` prop. Use that for a value `preload` returns directly. For data that has to load, read a query in the page, as above: it follows the parameters when they change, and its errors reach a boundary, while `data` is `None` in both cases.
- A [`lazy`][wybthon.lazy] component's code is loaded at the same moments.
- [`preload_route(href)`][wybthon.router.preload_route] preloads a page from your own code.
- Add `preload="false"` to an anchor to leave that link out, or pass `preload_links=False` to `create_router` to leave out all of them.

## While a page loads

If the new page's data or code isn't ready, the nearest [`Loading`][wybthon.Loading] shows its fallback. Put one in the layout, around `{children}`, so the menu stays on screen:

```python
@component
def Shell(children: Children = None):
    return html(t"""
      <nav><a href="/">Home</a> <a href="/users/ada">Ada</a></nav>
      <{Loading} fallback={html(t"<p>Loading...</p>")}>{children}</{Loading}>
    """)
```

Going from `/users/ada` to `/users/grace` is different. Both are the same route, so its component stays, and the old content stays with it until the new data arrives. [Async and loading](async-loading.md) explains how this works.

## Serving from a subpath

If your app lives at `/shop/`, pass `base="/shop"` to `create_router`. Route patterns stay relative to it, so `/cart` matches `/shop/cart`. Links don't: write the full path in `href`, including the base.

## File routes

In a larger app, let the file system define the routes. [`file_routes(package)`][wybthon.router.file_routes] builds the same route list from a package with one module per page. See [File routes](full-stack.md#file-routes).

```python
router = create_router(file_routes("app.routes"))
```

## Outside the browser

- **On the server**, the request's URL picks the page, and a URL that matches nothing gets a 404 status. `navigate` does nothing there. In a `*404` page, call [`http_status(404)`][wybthon.http_status], because the pattern itself did match.
- **In tests**, `navigate` changes the current URL without a browser history. Call [`flush`][wybthon.flush] after it.
- **In tools**, [`match_route`][wybthon.router.match_route] matches a path against a route list, and [`router.match(href)`][wybthon.router.Router.match] returns the routes a URL would show. Neither renders anything.

    ```python
    from wybthon.router import RouteSpec, match_route

    routes = [RouteSpec("/"), RouteSpec("/users", children=[RouteSpec("/:id")])]
    route, found = match_route(routes, "/users/42")
    found["params"]  # {"id": "42"}
    match_route(routes, "/missing")  # None
    ```

## Next steps

- Read [Full-stack apps](full-stack.md) for queries, form actions, and pages rendered on the server.
- Read [Async and loading](async-loading.md) for loading states and transitions.
- Study the [Router example](../examples/router.md), which adds a lazy page and an error boundary.
- Browse the [`wybthon.router`](../api/router.md) API reference.
