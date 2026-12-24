---
description: "Tutorial step 6: map URLs to components with the router, read a path parameter, and share a layout."
---

# Pages

Each surf spot gets a page of its own. Follow the links and watch the address change above the result.

```python live address title="main.py"
from wybthon import Children, For, component, create_memo, create_store, html
from wybthon.router import Route, create_router

SESSIONS = [
    {"spot": "Malibu", "waves": 12},
    {"spot": "Trestles", "waves": 7},
    {"spot": "Malibu", "waves": 19},
]

log, set_log = create_store({"sessions": SESSIONS})


@component
def Home():
    def row(session, index):
        return html(t"""
          <li>
            <a href="/spots/{session["spot"]}">{session["spot"]}</a>,
            {session["waves"]} waves
          </li>
        """)

    return html(t"<h1>Surf log</h1><ul>{For(log['sessions'], row)}</ul>")


@component
def Spot(params: dict[str, str]):
    def waves_here():
        return [s["waves"] for s in log["sessions"] if s["spot"] == params["name"]]

    counts = create_memo(waves_here)
    return html(t"""
      <h1>{params["name"]}</h1>
      <p>Sessions: {len(counts())}. Waves: {sum(counts())}.</p>
    """)


@component
def NotFound():
    return html(t"<h1>Nothing breaks here</h1><p><a href='/'>Back to the log</a></p>")


@component
def Layout(children: Children = None):
    return html(t"""
      <nav>
        <a href="/">Log</a>
        <a href="/spots/Malibu">Malibu</a>
        <a href="/spots/Trestles">Trestles</a>
        <a href="/shark">Broken link</a>
      </nav>
      {children}
    """)


routes = [
    Route("/", Home),
    Route("/spots/:name", Spot),
    Route("*404", NotFound),
]
router = create_router(routes)


def app():
    return router(root=Layout)
```

## Routes map addresses to components

[`create_router`][wybthon.router.create_router] takes a list of routes. Each [`Route`][wybthon.router.Route] pairs a path with a component:

| Path | Matches |
| --- | --- |
| `/` | The front page |
| `/spots/:name` | `/spots/Malibu`, `/spots/Trestles`, and any other name |
| `*404` | Everything that no other route matches |

A part that starts with a colon is a **parameter**. `Spot` declares `params`, so the router passes it a dictionary, and `params["name"]` is the name from the address. Going from one spot to another updates `params` in the same component, and the memo works out the new numbers.

## Links are plain links

`<a href="/spots/Malibu">` is all you write. The router handles the click without loading a new page, so your data stays put. The Back button works, and so does opening a link in a new tab.

## A layout surrounds every page

`router(root=Layout)` places the current page inside `Layout`, where `{children}` stands in its template. The navigation stays on screen while the page beneath it changes.

This example has no `render` call. The router is the app's root, so `app()` returns it, as in a project's `app/main.py`.

## Put it together

`log` is created outside any component, so every page shares it. The code at the [top of the tutorial](index.md) combines this step with the form from step 3.

In a project you'd split it into files. A module for the data, one for the pages, and `main.py` for the routes works well:

```text
app/
├── log.py       Session, Log, and the store
├── forecast.py  The Forecast component
├── pages.py     Home, Spot, and NotFound
└── main.py      The layout, the routes, and app()
```

## Try it

- Add an `/about` page and a link to it.
- Put the `Forecast` from the [last step](async.md) on each spot's page: `{Forecast(spot=params["name"])}`.

## Next steps

- Finish with [Save, test, and ship](ship.md).
- [Router](../concepts/router.md) covers nested layouts, search parameters, and loading data before a page opens.
