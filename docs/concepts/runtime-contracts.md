---
description: "The guarantees Wybthon makes about reads, transitions, effects, async work, optimistic edits, props, and disposal."
---

# Runtime contracts

This page lists what the runtime guarantees, precisely and by area. Use it to settle a question such as "which value does this read return?" or "when does this cleanup run?" To learn a feature, start with its own page: [Reactivity](reactivity.md), [Async and loading](async-loading.md), [Stores](stores.md), or [Components](components.md).

These terms recur:

- **Published.** The version of a value that the page shows.
- **Flush.** The pass that turns staged writes into a new version of the page.
- **Hold.** A value whose new version waits for async work keeps its published version until that work is done.
- **Transition.** A group of changes that publish together.

## What a read returns

| Read | Returns |
| --- | --- |
| `count()` in an event handler or plain code | The published value. A write you just made isn't visible yet. |
| `count()` in the markup, a memo, or an effect | The value being prepared. If it depends on async work, the result waits for that work. |
| `count()` inside an action | Includes the action's own staged writes. |
| [`latest(count)`][wybthon.latest] | The newest flushed value, even during a hold. `None` before the first async result. |
| [`is_pending(count)`][wybthon.is_pending] | Whether newer data is on its way. It's `False` during a first load, which [`Loading`][wybthon.Loading] shows. |
| `await` [`resolve(expression)`][wybthon.resolve] | The value once everything it reads is fresh. |
| `await` [`until(predicate)`][wybthon.until] | The first truthy result, ignoring optimistic edits. |

In this example, the area takes a second to compute. Click the button and compare the reads while it does:

```python live title="reads.py"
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


@component
def Square():
    side, set_side = create_signal(2)

    async def compute():
        n = side()
        await asyncio.sleep(1)
        return n * n

    area = create_memo(compute)

    def grow():
        set_side(lambda n: n + 1)

    content = html(t"<p>side() is {side()}, and area() is {area()}.</p>")
    return html(t"""
      <button onclick={grow}>Grow</button>
      <p>latest(side) is {latest(side)}. Pending: {"yes" if is_pending(area) else "no"}.</p>
      {Loading(content, fallback=html(t"<p>Computing...</p>"))}
    """)


render(Square(), "#app")
```

More on mixed reads:

- A plain read wins. An expression that reads `count()` and also calls `latest` or `is_pending` still waits for `count()`.
- Outside an action, `latest` doesn't show a write until it's flushed.
- A store follows the same rules for every kind of read: fields, length, membership, iteration, and [`snapshot`][wybthon.snapshot].
- Something that mounts during a hold first shows the published version, and then updates with everything else.

## Writes and flushes

- Signal writes and store updates are staged. A store update that raises stages nothing.
- A setter called with a function gets the newest staged value, so several updates in one handler build on each other.
- A flush runs after an event's handlers finish, and otherwise on the next microtask. [`flush()`][wybthon.flush] runs one now.
- Each flush runs in this order: memos and markup, then the DOM commit, then effects. Reading the DOM directly can force an earlier commit.
- A flush with no async work or actions creates no transition.

## Transitions

- **What starts a hold.** An async memo recomputes, and something on the page reads it. A memo that nothing shows, or that's read only through `is_pending` or `latest`, holds nothing.
- **First loads don't hold.** They show the nearest `Loading` fallback. A later reload keeps the old value on the page.
- **Independent work stays independent.** Each request starts its own transition. Two panels can finish in either order, and unrelated writes publish right away, even from the same handler.
- **Shared work joins.** Two transitions merge when they write the same signal or store entity, when an action in one reads the other's state, or when one expression reads both. An effect that computes `(left(), right())` always sees the two change together.
- **Joined groups stay joined** until they publish. A nested action belongs to its enclosing action's group.
- **Newer requests replace older ones.** If an input changes again, the older task is canceled and its result is never shown.
- **Removing the last reader ends the hold.**
- **`Loading(on=...)` opts out of holding.** When the `on` value changes, the boundary shows its fallback instead of the old content.

A transition is about what's published, not a database transaction. It doesn't isolate reads or roll writes back.

## Ownership and cleanup

- A component owns the memos, effects, list rows, child components, and event tasks created in it. When it's removed, they're all disposed.
- A memo or an effect owns what it creates during one run, and disposes it before the next.
- [`create_root`][wybthon.create_root] belongs to the current owner. Pass `detached=True` only if you'll dispose it yourself.
- [`For`][wybthon.For] keeps each row's state, refs, and DOM when it moves, and disposes a row when its removal is published.
- A keyed [`Show`][wybthon.Show] builds fresh content whenever its value changes.
- Disposal frees memory by reference counting, without waiting for Python's garbage collector. Reference cycles in your own code, such as a nested function that calls itself, still need the collector, which runs when the page is idle.

## Effects

For an effect in two parts, `create_effect(compute, apply)`:

- `compute` is tracked and runs with the markup. `apply` isn't tracked, and runs after the DOM commit.
- During a hold, `apply` waits. The previous run's resources stay alive until the new version is published.
- If a newer change replaces a held run, its `apply` never happens and anything its `compute` created is disposed. The same goes for nested effects and [`on_settled`][wybthon.on_settled] callbacks.
- A cleanup that `apply` returns or registers runs before the next `apply`, or on disposal.

[`create_tracked_effect(fn)`][wybthon.create_tracked_effect] does both jobs in one function. Its cleanup runs before each run, and it can run while async work is pending. Use the two-part form for a resource that has to match what's on the page.

An error raised while preparing markup is held as well, so an attempt that's replaced never shows its error boundary.

## Async work

- Async memos, effects, actions, and event handlers run as `asyncio` tasks. `asyncio.timeout` and `asyncio.TaskGroup` work as usual.
- In an async memo or effect, reads after an `await` are tracked.
- Tasks you create yourself aren't tracked. Use a `TaskGroup` if the parent should cancel them.
- A task is canceled when newer work replaces it or its owner is disposed, and an action's task is canceled when you cancel its future. Its `finally` blocks can still `await`.
- A task that ignores cancellation can't publish an outdated result.
- A quiet refresh doesn't set `is_pending`, but `resolve` and `until` still wait for it.
- An async generator is ready at its first `yield`, so awaiting its value doesn't wait for the stream to end.
- Canceling an awaiter removes its subscriptions and its timeout.
- A derived store that loads data should be an `async def` from the start. If a plain function returns an awaitable only on a later run, readers from before that run don't see it as pending.

## Optimistic edits

- An optimistic edit belongs to the action that made it, and is removed when that action finishes, fails, or is canceled. Edits from other actions stay.
- When actions have joined, their edits are removed together as the group publishes.
- Edits replay in the order they were made over the newest real value. An updater function runs again; a plain value replaces what came before it.
- Because they can run again, updater functions and store edits must be free of side effects and give the same result each time.
- Write the real value before the action ends, or the old one shows briefly when the edit is removed.
- When an action fails, its optimistic edits disappear, but ordinary writes it already made stay.
- An edit made outside an action lasts until the next transition adopts it, so prefer an action.

[`affects(target)`][wybthon.affects], called in an action, makes `is_pending` report `True` for a signal, a memo, or part of a store until the action settles. It doesn't fetch anything. `affects(state.user)` leaves the rest of `state` alone, and `affects(state)` covers all of it.

## Components and props

- A component's body runs once per mount. New props never run it again.
- Reading a parameter returns the parent's current value, and tracks it.
- If the parent passes a signal or a memo, reading the parameter reads through to its value. Any other value, including an ordinary function, is returned as it was passed.
- A parameter annotated as callable (`Callable[...]` or [`Accessor`][wybthon.Accessor], alone or in a union with `None`) always returns exactly what the parent passed.
- Parameters are read-only. Rebinding one is a `SyntaxError`.
- Defaults work as in any function. Use [`prop(default_factory=...)`][wybthon.prop] for a mutable one.
- `**rest` collects undeclared props in a reactive view. `*args` and positional-only parameters aren't allowed.
- In dev mode, an unknown prop or a missing required one raises a `TypeError` at the call or the tag.
- `**rest`, [`merge`][wybthon.merge], and [`omit`][wybthon.omit] return views. `view.label` reads the value, `view["label"]` is an accessor for it, and a missing key reads as `None`. Spreading a view onto an element binds each key.

## Markup

These rules hold in templates and in [`h()`][wybthon.vnode.h] trees:

- In content and attributes, an accessor or any function that can be called without arguments is a reactive expression. Anything else is applied once.
- This includes a function a component received as a prop: `{label}` calls it, although reading `label` doesn't.
- Each expression updates by itself. An attribute with several parts (`class="btn btn-{kind()}"`) updates as one.
- An expression that reads nothing reactive on its first run is dropped, and its output stays.
- Event handlers and refs aren't reactive. A handler can take the event or no arguments.

[The compiler](compiler.md) covers which template expressions become reactive, and which branches are built lazily.

## Inspecting it

The `wybthon.diagnostics` module reports on the running graph without evaluating or changing it:

| Function | Reports |
| --- | --- |
| `inspect_transitions()` | Each open transition: its ID, running actions, pending memos, held values, waiting effects and updates, and `affects` targets. |
| `inspect_graph(owner)` | The tree under an owner, with the same IDs and what blocks each node. |
| `runtime_stats()` | Counts of tasks, transitions, held nodes, and DOM nodes. |

## Relationship to Solid

The async rules follow [Solid 2.0's async data design](https://github.com/solidjs/solid/blob/solid-js%402.0.0-rc.21/documentation/solid-2.0/05-async-data.md), as of release candidate 21. Wybthon doesn't claim complete conformance. It keeps Python's equality, `async def` actions, and real `asyncio` tasks.

## Next steps

- Read [Async and loading](async-loading.md) for transitions in practice.
- Read [Lifecycle and ownership](lifecycle.md) for effects and cleanup.
- Read [Virtual DOM](vdom.md) for how an update reaches the page.
