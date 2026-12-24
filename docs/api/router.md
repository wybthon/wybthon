---
description: "Reference for wybthon.router: routes, links, navigation, search params, queries, form actions, and file routes."
---

# `wybthon.router` { #wybthon.router }

`wybthon.router` maps URLs to components, and holds the data layer that full-stack apps use: queries and form actions. Import from it by name; `wybthon` doesn't re-export it. [Concepts: Router](../concepts/router.md) and [Concepts: Full-stack apps](../concepts/full-stack.md) teach it with running examples.

```python
from wybthon import Children, component, html
from wybthon.router import Route, SearchParams, create_router, use_link_state


@component
def Home():
    return html(t"<h1>Home</h1>")


@component
def User(params: dict[str, str], search: SearchParams):
    return html(t"<h1>User {params['id']} ({search.get('tab', 'info')})</h1>")


@component
def NotFound():
    return html(t"<h1>Not found</h1>")


@component
def Shell(children: Children = None):
    users = use_link_state("/users")
    return html(t"""
      <nav>
        <a href="/">Home</a>
        <a href="/users/1?tab=posts" class={"active" if users.active() else ""}>Ada</a>
      </nav>
      {children}
    """)


routes = [
    Route("/", Home),
    Route("/users/:id", User),
    Route("*404", NotFound),
]
router = create_router(routes)


def app():
    return router(root=Shell)
```

## Routing

| Name | Description |
| --- | --- |
| [`create_router`][wybthon.router.create_router] | `create_router(routes, *, base="", preload_links=True)`: the app's [`Router`][wybthon.router.Router]. Call it to render: `router()`, or `router(root=Shell)` with a root layout. |
| [`Route`][wybthon.router.Route] | `Route(path, component=None, children=[], preload=None)`. Patterns: `:id`, `:id?`, and a final `*name` catch-all. |
| [`PreloadArgs`][wybthon.router.PreloadArgs] | What a route's `preload` receives: `params`, `location`, and `intent`. |
| [`Outlet`][wybthon.router.Outlet] | The matched child route, inside a layout. |
| [`file_routes`][wybthon.router.file_routes], [`api_routes`][wybthon.router.api_routes] | The routes, and the HTTP handlers, that a package of route modules defines. |
| [`match_route`][wybthon.router.match_route], [`RouteSpec`][wybthon.router.RouteSpec] | Match a path against a route list without rendering anything. |

A route's component declares the props it wants from `params`, `search`, `data`, and `children`, and the router passes only those. Moving between two URLs of the same route updates its props; only a different route mounts a new component.

## The URL and navigation

| Name | Description |
| --- | --- |
| [`navigate`][wybthon.router.navigate] | `navigate(path, *, replace=False, scroll=True)`: go to another page from code. |
| [`use_params`][wybthon.router.use_params] | The path parameters, as a mapping whose reads are tracked: `use_params()["id"]`. |
| [`use_search_params`][wybthon.router.use_search_params] | `(search, set_search)`: the query's values, read the same way, and a function that merges changes into them. |
| [`use_location`][wybthon.router.use_location] | The URL: `.path`, `.search`, `.hash`, `.query`, and `.href`, each a tracked read. [`url`][wybthon.router.url] is the accessor behind it. |
| [`use_route_matches`][wybthon.router.use_route_matches] | An accessor for the matched routes, outermost first. |
| [`use_link_state`][wybthon.router.use_link_state] | `use_link_state(href, *, end=False)`: `.active()` and `.current()` accessors for styling a link. |
| [`preload_route`][wybthon.router.preload_route] | Start loading a page's code and data from your own code. |

Links are plain `<a href>` elements. The router handles same-origin clicks under its base path. It leaves clicks with a modifier key, and links with `target`, `download`, or `rel="external"`, to the browser.

## Data

| Name | Description |
| --- | --- |
| [`query`][wybthon.router.query], [`Query`][wybthon.router.Query] | Decorate a read so that repeated calls share one request and refresh together. |
| [`revalidate`][wybthon.router.revalidate] | Fetch queries again. |
| [`form_action`][wybthon.router.form_action], [`FormAction`][wybthon.router.FormAction] | Decorate a function so a form can post to it. |
| [`use_submissions`][wybthon.router.use_submissions], [`Submission`][wybthon.router.Submission] | An action's finished submissions, with their results and errors. |

## Reference

::: wybthon.router

## Next steps

- [Concepts: Router](../concepts/router.md)
- [Concepts: Full-stack apps](../concepts/full-stack.md): queries, form actions, and file routes
- [Examples: Router](../examples/router.md)
