---
description: Load data with async memos, show fallbacks with Loading and Reveal, and save it with actions and optimistic updates.
---

# Async and loading

Loading data takes two pieces: an `async def` function wrapped in [`create_memo`][wybthon.create_memo], and a [`Loading`][wybthon.Loading] boundary around the markup that shows the result.

```python live title="report.py"
import asyncio

from wybthon import (
    Loading,
    component,
    create_memo,
    create_signal,
    html,
    is_pending,
    latest,
    render,
)

WAVES = {"Malibu": "1.2 m", "Pipeline": "3.5 m", "Mavericks": "9 m"}


@component
def Report():
    spot, set_spot = create_signal("Malibu")

    async def load():
        name = spot()  # tracked: choosing another spot loads again
        await asyncio.sleep(1.2)  # a slow server
        return WAVES[name]

    waves = create_memo(load)

    def choose(event):
        set_spot(event.target.value)

    options = [html(t"<option>{name}</option>") for name in WAVES]
    return html(t"""
      <label>Spot <select onchange={choose}>{options}</select></label>
      <h3>{spot()}</h3>
      <{Loading} fallback={html(t"<p>Loading the first report...</p>")}>
        <p>Waves: {waves()}</p>
      </{Loading}>
      <p class="muted">
        {f"Loading {latest(spot)}..." if is_pending(waves) else "Up to date"}
      </p>
    """)


render(Report(), "#app")
```

Choose another spot and watch the heading. The fallback shows only for the first load. After that, the heading and the waves keep their old values until the new report arrives, and then change together. The page never says "Pipeline" above Malibu's waves.

## What to use when

| Situation | Use |
| --- | --- |
| Load data and show a fallback | `create_memo` with `async def`, inside `Loading` |
| Show a "refreshing" hint | [`is_pending`][wybthon.is_pending] |
| Let one part of the page run ahead of the data | [`latest`][wybthon.latest] |
| Let a widget lag without holding the rest | [`create_deferred`][wybthon.create_deferred] |
| Load something the page can do without | `create_memo(fn, loading_value=...)` |
| Show a fallback again for a new record | `Loading(..., on=...)` |
| Coordinate several fallbacks | [`Reveal`][wybthon.Reveal] |
| Save data | [`action`][wybthon.action] |
| Show a change before the server confirms it | [`create_optimistic`][wybthon.create_optimistic] or [`create_optimistic_store`][wybthon.create_optimistic_store] |
| Load the data again | [`refresh`][wybthon.refresh] |
| Wait for a value in an action or a test | [`resolve`][wybthon.resolve] |
| Load a component's code on demand | [`lazy`][wybthon.lazy] |

## Async memos

An async memo is read like any other accessor, `waves()`. What a read does depends on where the load stands:

- **Before the first value**, the read raises [`NotReadyError`][wybthon.NotReadyError]. You don't catch it. The nearest `Loading` shows its fallback, and a memo built on this one waits too.
- **While loading again**, the read returns the previous value.
- **After a failure**, the read raises the error, which reaches the nearest [`Errored`][wybthon.Errored] boundary.

Every signal the function reads is a dependency, including reads after an `await`. When one changes, a run that's still in flight is canceled and a new one starts.

In the browser, fetch with Pyodide's `fetch` or any async client. Import browser modules inside the function so the component can also run in tests and on a server:

```python
from wybthon import component, create_memo, html


@component
def Profile(user_id: int):
    async def load_user():
        from js import fetch

        response = await fetch(f"/api/users/{user_id}")
        return (await response.json()).to_py()

    user = create_memo(load_user)
    return html(t"<p>{user()['name']}</p>")
```

`user_id` is a prop, so a new value from the parent loads the new user without remounting `Profile`.

### Data the page can do without

With `loading_value`, a memo never makes anything wait for its first load. It returns that value until the data arrives, and doesn't involve `Loading`:

```python
suggestions = create_memo(load_suggestions, loading_value=[])
```

### Streams

An `async def` function that yields updates the memo with each value. The generator is closed when the memo runs again or is disposed.

```python
import asyncio

from wybthon import create_memo


async def countdown():
    for n in range(10, -1, -1):
        yield n
        await asyncio.sleep(1)


seconds = create_memo(countdown)
```

For a source that calls you back, such as a socket or an observable, [`from_source`][wybthon.from_source] does the adapting. Give it a function that takes `next`, `error`, and `complete` callbacks and returns an unsubscribe function: `position = create_memo(lambda: from_source(watch_position))`.

## Loading

[`Loading`][wybthon.Loading] shows `fallback` until everything read inside it has a first value.

- **The content mounts right away**, out of sight. Async memos created in it start at once, so sibling components load in parallel.
- **Reloads keep the content.** Once a memo has a value, loading again doesn't bring the fallback back.
- **New content can.** If something new mounts inside the boundary and starts its own first load, the fallback covers everything in the boundary until it's done. Give a panel that loads separately a boundary of its own.
- **The nearest boundary handles each read.** Nest boundaries to let parts of a page appear on their own.
- **`fallback` can be markup, a string, or a function.** To share one fallback among several boundaries, pass a function that returns it, since a node belongs in one place on the page.

### A fallback for a new record

Moving from one user's page to another's isn't a refresh, and leaving the old user on screen could mislead. Name the input that identifies the record with `on`, and a change to it brings the fallback back instead of holding the old content:

```python
html(t"""
  <{Loading} on={user_id} fallback={html(t"<p>Loading...</p>")}>
    <{Profile} user_id={user_id()} />
  </{Loading}>
""")
```

Create the async memo inside the boundary, as `Profile` does. `on` takes one accessor or a list of them.

### Reveal several boundaries in order

Boundaries that load in parallel appear in whatever order their data arrives, and the page jumps around. [`Reveal`][wybthon.Reveal] coordinates the boundaries inside it. Here the middle panel is the slowest:

```python live title="reveal.py"
import asyncio

from wybthon import Loading, Reveal, Show, component, create_memo, create_signal, html, render


@component
def Panel(name: str, seconds: float):
    async def load():
        await asyncio.sleep(seconds)
        return f"{name} arrived after {seconds} seconds"

    text = create_memo(load)
    return html(t'<p class="card">{text()}</p>')


def panels(choice):
    order, _ = choice
    plan = [("Swell", 0.8), ("Wind", 2.4), ("Tide", 1.6)]
    return Reveal(
        [
            Loading(
                Panel(name=name, seconds=seconds),
                fallback=html(t'<p class="card muted">Loading {name}...</p>'),
            )
            for name, seconds in plan
        ],
        order=order,
    )


@component
def App():
    order, set_order = create_signal("sequential")
    run, set_run = create_signal(0)

    def choose(event):
        set_order(event.target.value)

    def again():
        set_run(lambda n: n + 1)

    orders = ("sequential", "together", "natural")
    options = [html(t"<option>{name}</option>") for name in orders]
    return html(t"""
      <label>Order <select onchange={choose}>{options}</select></label>
      <button onclick={again}>Load again</button>
      {Show((order(), run()), panels, keyed=True)}
    """)


render(App(), "#app")
```

| `order` | Each boundary appears |
| --- | --- |
| `"sequential"` (default) | Once it and every boundary before it are ready |
| `"together"` | Once all of them are ready |
| `"natural"` | As soon as its own data is ready |

With `collapsed=True`, a sequential group shows one fallback at a time instead of all of them. A `Reveal` inside another counts as one boundary in the outer order.

## Transitions

When an input changes and an async memo has to load again, Wybthon **holds** that change: the parts of the page that depend on the input or on the data keep showing the old state, and update together when the data arrives. This is a **transition**. It's automatic, and it's what kept the heading and the waves in step in the first example.

- **Only what's connected waits.** Typing in an unrelated search box shows up at once, even if both writes came from the same handler.
- **Effects wait too.** An effect that depends on a held value runs when the page changes.
- **Each request has its own transition.** Two panels that load separately finish in either order. They wait for each other only when something on the page reads both, such as an expression that adds their results.
- **A newer change replaces an older one.** Choosing a third spot while the second loads cancels the second, and the page goes from the first to the third.
- **A memo nobody shows holds nothing.**

### Show progress during a hold

- **[`is_pending(fn)`][wybthon.is_pending]** is `True` while a change to what `fn` reads is in flight. Pass the accessor, `is_pending(user)`, or a function for a store field. It stays `False` during the first load, which belongs to `Loading`, and during a quiet [`refresh`][wybthon.refresh]. In an action, it turns `True` once refreshed data has arrived and is waiting for the action to end.
- **[`latest(fn)`][wybthon.latest]** reads the newest state, ahead of the hold. It returns `None` for data that has never loaded, and never raises `NotReadyError`.

```python
html(t"""
  <nav>{latest(tab)}</nav>
  <section class={"muted" if is_pending(content) else ""}>{content()}</section>
""")
```

### Let a widget lag

Not every widget is worth waiting for. [`create_deferred`][wybthon.create_deferred] makes an async memo that doesn't hold the page when it loads again: its input updates at once, and the old data stays until the new data lands. Compare the two:

```python live title="deferred.py"
import asyncio
from collections.abc import Callable

from wybthon import (
    Loading,
    component,
    create_deferred,
    create_memo,
    create_signal,
    html,
    is_pending,
    render,
)

RIDES = {"week": 14, "month": 52, "year": 610}


@component
def Rides(title: str, make: Callable):
    period, set_period = create_signal("week")

    async def load():
        chosen = period()
        await asyncio.sleep(1.2)
        return RIDES[chosen]

    rides = make(load)

    def choose(event):
        set_period(event.target.value)

    options = [html(t"<option>{name}</option>") for name in RIDES]
    return html(t"""
      <div class="card">
        <label>{title} <select onchange={choose}>{options}</select></label>
        <{Loading} fallback={html(t"<p>Loading...</p>")}>
          <p class={"muted" if is_pending(rides) else ""}>
            This {period()}: {rides()} waves
          </p>
        </{Loading}>
      </div>
    """)


@component
def App():
    return html(t"""
      <{Rides} title="create_memo" make={create_memo} />
      <{Rides} title="create_deferred" make={create_deferred} />
    """)


render(App(), "#app")
```

The second card says "This month" over last week's number for a moment, dimmed. That's the trade: it responds at once, and it can disagree with itself while it loads. It suits feeds, dashboards, and search results.

## Actions and optimistic state

An [`action`][wybthon.action] wraps a function that saves something. What it writes appears on the page together, when it finishes. State made with [`create_optimistic`][wybthon.create_optimistic] is the exception: it shows at once, and gives way to the real value when the action ends.

Like the wave, then go offline and try again. The count goes up either way, but offline it falls back when the save fails:

```python live title="likes.py"
import asyncio

from wybthon import action, component, create_optimistic, create_signal, html, render


@component
def Wave():
    likes, set_likes = create_signal(41)
    shown, set_shown = create_optimistic(likes)
    offline, set_offline = create_signal(False)
    message, set_message = create_signal("")

    @action
    async def like():
        set_shown(lambda n: n + 1)  # shows now
        await asyncio.sleep(1)  # the server takes a second
        if offline():
            set_message("Couldn't save your like.")
        else:
            set_likes(lambda n: n + 1)  # the real value, shown when the action ends
            set_message("Saved.")

    def on_like():
        like()

    def toggle():
        set_offline(lambda o: not o)

    return html(t"""
      <p><button onclick={on_like}>Like</button> {shown()} likes</p>
      <label><input type="checkbox" checked={offline()} onchange={toggle}> Offline</label>
      <p class="muted">{"Saving..." if like.pending() else message()}</p>
    """)


render(Wave(), "#app")
```

Inside an action:

- **Plain writes wait.** Signals and stores it writes, before or after an `await`, change on the page when the action ends. The action itself reads its own writes.
- **Optimistic writes show now**, and are removed when the action ends, whether it succeeded or failed.
- **`like.pending()`** is `True` from the call until the end. Bind a spinner or a `disabled` attribute to it.
- **An error** goes to the nearest [`Errored`][wybthon.Errored] boundary and to whoever awaits the call. The optimistic writes are removed, but plain writes made before the error stay.
- **Leaving the page cancels it.** An action called from a component's handler is canceled if that component unmounts, so call one that must finish from a component that stays.

A function without `async` can be an action too. Its writes appear together as soon as it returns, and an error it raises goes to the caller only.

Actions that run at the same time finish separately. They wait for each other when they write the same state while both are running, or when one calls the other.

### Optimistic lists

[`create_optimistic_store`][wybthon.create_optimistic_store] does the same for nested data. Its first argument is a function that returns the real data, and its setter takes a [draft](stores.md#drafts):

```python
from wybthon import action, create_optimistic_store, create_store, deep

state, set_state = create_store({"todos": []})
shown, set_shown = create_optimistic_store(lambda: deep(state["todos"]), [])


@action
async def add(title):
    set_shown(lambda todos: todos.append({"title": title, "saving": True}))
    saved = await api_create(title)
    set_state(lambda s: s["todos"].append(saved))
```

Render `shown`. The new row appears with `saving` set, and the saved record replaces it.

If the real data changes while an action runs, its optimistic edits are applied again on top of the new data. Keep their callbacks free of side effects, since they can run more than once.

### Load again after saving

[`refresh(memo)`][wybthon.refresh] runs an async memo again, quietly: `is_pending` stays `False`, and the old value stays on screen. Inside an action, the new value appears with the action's other changes.

```python
from wybthon import action, refresh


@action
async def rename(title):
    await api_rename(title)
    await refresh(todos)
```

### Mark data as changing, and wait for it

- **[`affects(*targets)`][wybthon.affects]**, called in an action, makes `is_pending` report `True` for the signals, memos, or store parts you name until the action ends. Use it to dim the record being saved.
- **[`await until(fn)`][wybthon.until]** waits until `fn()` returns something truthy, looking only at real data and ignoring optimistic edits. Pass `timeout=` in seconds to raise `TimeoutError` instead of waiting forever.
- **[`await resolve(fn)`][wybthon.resolve]** waits for the settled value of `fn()`, or raises its error.

```python
from wybthon import action, affects, refresh, until
from wybthon.router import navigate


@action
async def checkout(cart_id):
    affects(orders)
    order_id = await api_checkout(cart_id)
    refresh(orders)
    await until(lambda: any(order["id"] == order_id for order in orders()))
    navigate(f"/orders/{order_id}")
```

## When loading fails

`Loading` covers waiting, and [`Errored`][wybthon.Errored] covers failure. Put `Errored` on the outside so its fallback can replace the loading content:

```python
html(t"""
  <{Errored} fallback={load_failed}>
    <{Loading} fallback={html(t"<p>Loading...</p>")}>
      <{Profile} user_id={user_id()} />
    </{Loading}>
  </{Errored}>
""")
```

[Error boundaries](error-boundaries.md#failed-loads) shows a complete example with a retry button.

## Load code on demand

[`lazy(loader)`][wybthon.lazy] returns a component whose code is imported the first time it mounts. The nearest `Loading` shows its fallback meanwhile, and the component stays loaded from then on.

```python
from wybthon import Loading, component, html, lazy

Chart = lazy(lambda: ("app.chart", "Chart"))


@component
def Dashboard():
    return html(t"""
      <{Loading} fallback={html(t"<p>Loading the chart...</p>")}>
        <{Chart} data={points()} />
      </{Loading}>
    """)
```

Pass a lazy component to a [`Route`][wybthon.router.Route] to split an app by page. The [router](router.md) starts the import when the pointer rests on a link to the page.

[`lazy_module(loader)`][wybthon.lazy_module] does the same for a module that isn't a component: `parser = lazy_module(lambda: "app.parser")`, and then `module = await parser()`. The [`wybthon.lazy`](../api/lazy.md) reference lists what a loader may return, and covers preloading and build chunks.

## Tips

- **Read async memos, don't await them, in markup.** Fetching by hand and writing the result to a signal gives up `Loading`, transitions, and cancellation.
- **Create a memo where its data is used.** `Loading` mounts its content at once, so moving loads to the top of the page doesn't make them start sooner.
- **Return a coroutine from a plain function for server-rendered pages.** `create_memo(lambda: fetch_user(user_id()))` lets the browser reuse the server's result without fetching again. See [Server rendering](server-rendering.md#async-data).
- **In tests**, use `tick` and `wait_for` from [`wybthon.testing`][wybthon.testing]. See the [Testing guide](../guides/testing.md#wait-for-async-code).

## Next steps

- Handle failures with [Error boundaries](error-boundaries.md).
- Load data per page with the [Router](router.md).
- Read [Runtime contracts](runtime-contracts.md) for the precise rules on transitions and optimistic edits.
- Browse the [`wybthon.loading`](../api/loading.md) API reference.
