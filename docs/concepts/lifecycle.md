---
description: When Wybthon components, effects, and cleanups run, from mount to unmount, and the ownership tree that disposes them.
---

# Lifecycle and ownership

A component body runs once, when the component mounts. Everything it creates belongs to it: memos, effects, child components, and cleanups. When the component leaves the page, all of it is disposed. There are no lifecycle methods to override; you register functions while the body runs.

Mount and unmount the panel to see the order. The log lives in the parent, so it survives:

```python live title="lifecycle.py"
from collections.abc import Callable

from wybthon import (
    For,
    Show,
    component,
    create_effect,
    create_signal,
    html,
    on_cleanup,
    on_settled,
    render,
)


@component
def Panel(log: Callable[[str], None]):
    count, set_count = create_signal(0)

    def add():
        set_count(lambda n: n + 1)

    log("body: runs once")
    on_settled(lambda: log("on_settled: the panel is on the page"))
    on_cleanup(lambda: log("on_cleanup: the panel is gone"))
    create_effect(count, lambda n: log(f"effect: count is {n}"))

    return html(t"<p>Count: {count()} <button onclick={add}>Add one</button></p>")


@component
def App():
    shown, set_shown = create_signal(False)
    entries, set_entries = create_signal([])

    def log(message):
        set_entries(lambda e: [*e, message])

    def toggle():
        set_shown(lambda s: not s)

    return html(t"""
      <button onclick={toggle}>{"Unmount" if shown() else "Mount"}</button>
      {Show(shown(), Panel(log=log))}
      <ol>{For(entries(), lambda entry: html(t"<li>{entry}</li>"))}</ol>
    """)


render(App(), "#app")
```

1. **The body runs** and returns the markup. Nothing is on the page yet.
2. **The markup is added to the page.**
3. **Effects run** for the first time.
4. **`on_settled` functions run.**
5. Each later change updates the page, then runs the effects that depend on it. The body doesn't run again.
6. **On unmount**, everything the component owns is disposed, and its cleanups run.

## What to use when

| Function | Runs | Typical use |
| --- | --- | --- |
| The component body | Once, before the elements exist | Create signals, memos, and handlers |
| [`on_settled`][wybthon.on_settled] | Once, after the component's elements are on the page | Focus an input, start a widget |
| [`create_effect`][wybthon.create_effect] | After mount, then after each change to what it tracks | Keep something outside the page in step |
| [`on_cleanup`][wybthon.on_cleanup] | When the current scope is disposed or runs again | Cancel a timer, close a connection |
| [`on_hydration_end`][wybthon.on_hydration_end] | Once, when a [server-rendered](server-rendering.md) page has finished hydrating | Work that must wait for hydration |

During a server render, `on_settled`, effects, and `on_hydration_end` don't run.

## Working with elements after mount

The body runs before the elements exist, so a ref is empty there. Read it in `on_settled`. If the function returns another function, that one runs on unmount, which suits a widget that needs both a start and a stop:

```python
from wybthon import Ref, component, html, on_settled


@component
def Map(lat: float, lng: float):
    container = Ref()

    def start():
        widget = create_map(container.current.element, lat, lng)
        return widget.remove

    on_settled(start)
    return html(t'<div class="map" ref={container}></div>')
```

Reading `lat` in `start` gives its value at that moment. If the map should follow later changes, use an effect on `(lat, lng)` instead.

Inside a [`Loading`][wybthon.Loading] boundary, content mounts and settles while its fallback still shows, so don't take `on_settled` as a sign that async data has arrived.

## Cleaning up after an effect

An effect's apply function may return a cleanup. It runs before the next apply, and when the effect is disposed. In this stopwatch, "Pause" and "Remove" both cancel the timer through the same line, `return task.cancel`:

```python live title="stopwatch.py"
import asyncio

from wybthon import Show, component, create_effect, create_signal, html, render


@component
def Stopwatch():
    running, set_running = create_signal(True)
    tenths, set_tenths = create_signal(0)

    async def tick():
        while True:
            await asyncio.sleep(0.1)
            set_tenths(lambda n: n + 1)

    def start(is_running):
        if is_running:
            task = asyncio.create_task(tick())
            return task.cancel

    create_effect(running, start)

    def toggle():
        set_running(lambda r: not r)

    return html(t"""
      <p>{tenths() / 10:.1f} seconds</p>
      <button onclick={toggle}>{"Pause" if running() else "Resume"}</button>
    """)


@component
def App():
    shown, set_shown = create_signal(True)

    def toggle():
        set_shown(lambda s: not s)

    return html(t"""
      {Show(shown(), Stopwatch(), fallback=html(t"<p>No stopwatch, no timer.</p>"))}
      <button onclick={toggle}>{"Remove" if shown() else "Add a new one"}</button>
    """)


render(App(), "#app")
```

`on_cleanup` does the same job in any scope. What it belongs to depends on where you call it:

| Called in | Runs |
| --- | --- |
| A component body | When the component unmounts |
| A list row | When the row leaves the list |
| A function a template expression calls | Before the expression's next result is shown, and when it's removed |
| Either function of `create_effect` | Before the next apply, and on disposal |
| A memo or [`create_tracked_effect`][wybthon.create_tracked_effect] | Before the next run, and on disposal |

The last two rows differ while [async data is loading](async-loading.md#transitions). An effect's next apply waits until the change appears on the page, and the cleanup of the previous one waits with it. A connection opened in an effect therefore stays open for as long as the page shows the data it belongs to.

## The ownership tree

Each component, effect, memo, template expression, list row, and `Show` branch is an **owner**. Owners form a tree that follows the component tree:

<div class="wyb-tree" markdown>

- `render`
    - `App`
        - `Header`
        - `Main`
            - `Counter`
                - an effect
                - an expression, such as `{count()}`
            - a `For` row
                - a memo

</div>

New nodes attach to the owner that's active when they're created, and disposal follows the tree:

1. Children are disposed before their parent.
2. Within one owner, cleanups run in reverse order: the last one registered runs first.
3. The owner's elements leave the page in the same update.

An owner that runs again disposes its children first. An effect created inside a condition in a memo, for example, doesn't pile up.

A component returned from a template expression survives when the expression runs again and returns the same component in the same place. It's updated with the new props, and it's disposed when the expression stops returning it. To remount it on purpose, see [Starting over when an identity changes](components.md#starting-over-when-an-identity-changes).

[Context](context.md) and [error boundaries](error-boundaries.md) use the same tree to find the nearest provider or boundary above.

## Roots

[`render`][wybthon.render] returns a [`Root`][wybthon.Root]. Calling its `dispose()` unmounts the app and disposes everything under it.

For reactive work that isn't part of a component, [`create_root`][wybthon.create_root] makes an owner you dispose yourself. It passes `dispose` to your function and returns whatever the function returns:

```python
from wybthon import create_effect, create_root


def watch(dispose):
    create_effect(count, lambda n: save(n))
    return dispose


stop = create_root(watch, detached=True)
stop()  # the effect is gone
```

A root created inside a component is disposed with that component. With `detached=True` it stands alone, and lives until you dispose it.

## After an `await`

Async memos, async effects, and async event handlers keep their owner across an `await`, so you can create primitives and read context after one.

In a task you start yourself, the owner is lost at the first `await`. Capture it before, and restore it with [`run_with_owner`][wybthon.run_with_owner]:

```python
import asyncio

from wybthon import component, create_effect, get_owner, html, run_with_owner


@component
def Notifier():
    owner = get_owner()

    async def connect():
        await wait_until_ready()
        run_with_owner(owner, lambda: create_effect(messages, show_notification))

    asyncio.create_task(connect())
    return html(t"<p>Notifications are on.</p>")
```

Disposing a scope cancels the async memos, effects, handlers, and [actions][wybthon.action] that belong to it. Their `finally` blocks still run, and may `await` to clean up.

## Common mistakes

- **Starting something without stopping it.** Return a cleanup from the effect, or register one with `on_cleanup`.
- **Touching an element in the body.** It doesn't exist yet. Use `on_settled` or an effect.
- **Expecting an effect to run at once.** The first run comes after mount. In a test, call [`flush`][wybthon.flush] after `create_effect` if nothing else flushes.
- **Reading a prop at the top level of the body.** The value is frozen at mount, and dev mode warns. Read it in the markup, a memo, or an effect.

## Next steps

- Read [Reactivity](reactivity.md) for flushes and tracking.
- Read [Async and loading](async-loading.md) for data that arrives later.
- Use elements directly with [DOM interop](dom.md).
