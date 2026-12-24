---
description: Build a surf log with Wybthon in seven short steps, from the first component to a tested production build.
---

# Tutorial: build a surf log

You'll build a small app that records surf sessions. It has a form, a list, a search box, a forecast that takes a moment to load, and a page for each surf spot. This is most of the finished app. Press **Run**, add a session, and follow the links:

```python live address collapsed title="surf_log.py"
from dataclasses import dataclass, field

from wybthon import (
    Children,
    For,
    Show,
    component,
    create_memo,
    create_signal,
    create_store,
    html,
)
from wybthon.router import Route, create_router


@dataclass
class Session:
    id: int
    spot: str
    waves: int


@dataclass
class Log:
    sessions: list[Session] = field(default_factory=list)


first = [Session(1, "Malibu", 12), Session(2, "Trestles", 7), Session(3, "Malibu", 19)]
log, set_log = create_store(Log(first))


@component
def Home():
    spot, set_spot = create_signal("")
    waves, set_waves = create_signal("5")

    def edit_spot(event):
        set_spot(event.target.value)

    def edit_waves(event):
        set_waves(event.target.value)

    def add(event):
        event.prevent_default()
        new_id = max((session.id for session in log.sessions), default=0) + 1
        session = Session(new_id, spot(), int(waves()))
        set_log(lambda draft: draft.sessions.append(session))
        set_spot("")

    def row(session, index):
        def remove():
            def edit(draft):
                del draft.sessions[index()]

            set_log(edit)

        return html(t"""
          <li>
            <a href="/spots/{session.spot}">{session.spot}</a>, {session.waves} waves
            <button onclick={remove}>Remove</button>
          </li>
        """)

    return html(t"""
      <h1>Surf log</h1>
      <form onsubmit={add}>
        <label>Spot <input value={spot()} oninput={edit_spot} required></label>
        <label>Waves
          <input type="number" min="0" value={waves()} oninput={edit_waves} required>
        </label>
        <button>Add</button>
      </form>
      <ul>{For(log.sessions, row)}</ul>
    """)


@component
def Spot(params: dict[str, str]):
    counts = create_memo(lambda: [s.waves for s in log.sessions if s.spot == params["name"]])

    def totals():
        return html(t"""
          <p>Sessions: {len(counts())}. Waves: {sum(counts())}. Best: {max(counts())}.</p>
        """)

    return html(t"""
      <h1>{params["name"]}</h1>
      {Show(counts(), totals, fallback=html(t"<p>No sessions yet.</p>"))}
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
        <a href="/spots/Mavericks">Mavericks</a>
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

The tutorial assumes you know Python and have seen a little HTML. You don't need JavaScript or experience with another framework.

## The steps

1. [Components](components.md): describe the page with HTML and functions.
2. [State and events](state.md): make it respond to clicks.
3. [Lists and forms](lists.md): keep a list of sessions and add to it.
4. [Derived values](derived.md): search the list and total the waves.
5. [Async data](async.md): load a forecast, and cope when that fails.
6. [Pages](pages.md): give each spot a URL.
7. [Save, test, and ship](ship.md): keep the data, test the app, and build it.

Every example runs in the page, and **Edit in playground** opens it in an editor. You can follow the whole tutorial that way without installing anything.

## Set up a project

To build the app on your own machine, install [Python 3.14](https://www.python.org/downloads/) or later, then create a project:

```bash
python -m pip install wybthon
wyb init surf-log
cd surf-log
wyb dev --open
```

Your browser opens the starter app, a counter. Leave `wyb dev` running: it updates the page each time you save a file.

These are the files you'll work with:

| File | What it holds |
| --- | --- |
| `app/main.py` | Your app. Its `app()` function returns what the page shows. |
| `index.html` | The page around it. Your app appears inside `<div id="app">`. |
| `wybthon.toml` | Build settings, including the entry point `app.main:app`. |

!!! note "`render` in the examples, `app` in a project"

    The examples here end with `render(App(), "#app")`, which puts a component on the page. In a project, Wybthon does that for you. Leave out the `render` call and return the component from `app()`:

    ```python
    def app():
        return App()
    ```

## Next steps

- Start with [Components](components.md).
- Or read [Getting started](../getting-started.md) for a one-page introduction.
