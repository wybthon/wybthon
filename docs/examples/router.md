---
description: Client-side routing in Wybthon with a nested layout, a path parameter, a search parameter, and active links.
---

# Router

Several pages in one app. Watch the address as you follow the links.

```python live address title="router.py"
import asyncio

from wybthon import Children, Loading, component, create_memo, html
from wybthon.router import Route, SearchParams, create_router, use_link_state, use_location

SPOTS = {
    "malibu": "A long right-hander.",
    "trestles": "High-performance peaks.",
    "rincon": "The queen of the coast.",
}


@component
def Home():
    return html(t"<h2>Home</h2><p>Pick a spot from the menu.</p>")


@component
def Spots(children: Children = None):
    # A layout: the child route's page appears where `children` stands.
    return html(t"""
      <h2>Spots</h2>
      <nav>
        <a href="/spots/malibu">Malibu</a>
        <a href="/spots/trestles?units=ft">Trestles, in feet</a>
        <a href="/spots/rincon">Rincon</a>
      </nav>
      {children}
    """)


async def load_height(name: str) -> float:
    await asyncio.sleep(0.5)  # stands in for a request
    return len(name) / 5


@component
def Spot(params: dict[str, str], search: SearchParams):
    height = create_memo(lambda: load_height(params["name"]))

    def size():
        if search.get("units") == "ft":
            return f"{height() * 3.28:.0f} ft"
        return f"{height():.1f} m"

    return html(t"""
      <div class="card">
        <p>{SPOTS.get(params["name"], "Unknown spot.")}</p>
        <p>Today: {size()}</p>
      </div>
    """)


@component
def NotFound():
    location = use_location()
    return html(t"<h2>Not found</h2><p>There's no page at {location.path}.</p>")


@component
def NavLink(href: str, end: bool = False, children: Children = None):
    link = use_link_state(lambda: href, end=end)
    return html(t"<a href={href} class={'active' if link.active() else ''}>{children}</a>")


@component
def Shell(children: Children = None):
    return html(t"""
      <nav>
        <{NavLink} href="/" end={True}>Home</{NavLink}>
        <{NavLink} href="/spots">Spots</{NavLink}>
        <{NavLink} href="/lost">Broken link</{NavLink}>
      </nav>
      {Loading(children, fallback=html(t"<p class='muted'>Loading...</p>"))}
    """)


router = create_router(
    [
        Route("/", Home),
        Route("/spots", Spots, children=[Route("/"), Route("/:name", Spot)]),
        Route("*404", NotFound),
    ]
)


def app():
    return router(root=Shell)
```

## How it works

- [`create_router`][wybthon.router.create_router] matches the address to a [`Route`][wybthon.router.Route] and shows its component.
- **Nested routes.** `Spots` is a layout. `/spots` shows it with nothing inside, through the empty `Route("/")`, and `/spots/malibu` puts `Spot` where `{children}` stands.
- **Parameters.** `Spot` declares `params` and `search`, and the router fills them in. Going from one spot to another updates them in place, so the component isn't created again.
- **Search parameters.** `/spots/trestles?units=ft` sets `search.get("units")`.
- **Active links.** [`use_link_state`][wybthon.router.use_link_state] says whether a link points to the current page. `end=True` makes Home match `/` alone, since every address starts with `/`.
- **Anything else** goes to `*404`.
- `router(root=Shell)` keeps the menu on screen. While a page loads its data, the previous one stays until the new one is ready.

The links are plain `<a>` tags. Clicks with a modifier key, and links with a `target`, go to the browser as usual.

## Load a page's code when it's needed

[`lazy`][wybthon.lazy] imports a page on the first visit, or as soon as the pointer rests on a link to it:

```python
from wybthon import lazy
from wybthon.router import Route

Team = lazy(lambda: ("app.pages.team", "Page"))

Route("/team", Team)
```

## Next steps

- Read [Router](../concepts/router.md) for navigation, preloading, and data.
- Let your folders define the routes with [file routes](../concepts/full-stack.md#file-routes).
