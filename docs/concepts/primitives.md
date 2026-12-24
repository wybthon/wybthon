---
description: The Wybthon reactive primitives by task, covering signals, memos, effects, async helpers, list mapping, and selection, and when to use each.
---

# Primitives

This page is the practical catalog: what each reactive primitive is for, its options, and what to reach for when. If signals are new to you, read [Reactivity](reactivity.md) first; it explains tracking, staged writes, and flushes.

There are no ordering or naming rules. Primitives are ordinary function calls, so you can create them in a loop, an `if`, or a helper function.

## What to reach for

| You want to | Use |
| --- | --- |
| Hold a value that changes | [`create_signal`](#create_signal) |
| Hold nested data, such as a list of records | [`create_store`][wybthon.create_store]; see [Stores](stores.md) |
| Compute a value from others and cache it | [`create_memo`](#create_memo) |
| Let the user edit a value that comes from somewhere else | [`create_signal(fn)`](#a-signal-that-follows-another-value) |
| Load data | [`create_memo` with `async def`](#async-memos) |
| Do something outside the graph when a value changes | [`create_effect`](#create_effect) |
| Run code once the component is on the page | [`on_settled`](#on_settled-and-on_cleanup) |
| Clean up a timer, listener, or connection | [`on_cleanup`](#on_settled-and-on_cleanup) |
| Read without subscribing | [`untrack`](reactivity.md#reading-without-tracking) or `.peek()` |
| Render a list | [`For`][wybthon.For]; see [Components](components.md#showing-and-repeating) |
| Mark one selected row in a long list | [`create_projection`](#selection-with-create_projection) |
| Save something on a server | [`action`][wybthon.action]; see [Async and loading](async-loading.md#actions-and-optimistic-state) |

Two habits cover most code. If a value can be computed from others, derive it with a function or a memo instead of keeping a second signal in step with an effect. Use effects for what happens outside the graph: the document title, local storage, a chart library, a log.

## Reactive holes

A **reactive hole** is a place in a template where a dynamic expression goes: one that calls something, reads an attribute, indexes, or names a component parameter. The [compiler](compiler.md) turns it into a function, and the renderer runs that function in a scope of its own. The component body runs once, and each hole updates its own spot on the page.

```python
from wybthon import component, create_signal, html


@component
def Demo():
    count, set_count = create_signal(0)

    def status():
        return "danger" if count() > 5 else "ok"

    def increment():
        set_count(lambda n: n + 1)

    return html(t"""
      <p>Doubled: {count() * 2}</p>
      <p class="badge badge-{status()}">{status()}</p>
      <button onclick={increment}>Add one</button>
    """)
```

- **As a child**, a hole may produce text, a number, a template or component call, a list of these, or `None` for nothing. Booleans render nothing too.
- **As an attribute**, the whole value is one unit. `class="badge badge-{status()}"` updates as a single string.
- **Event handlers and refs are never reactive.** `onclick={increment}` passes the function itself.
- **A hole is a scope.** What you create or register with [`on_cleanup`][wybthon.on_cleanup] in a function it calls is cleaned up before the hole's next result is shown.

In an [`h()`][wybthon.vnode.h] tree, which the compiler doesn't rewrite, pass an accessor or a zero-argument function yourself: `h("p", None, count)`.

## `create_signal`

[`create_signal`][wybthon.create_signal] returns a getter and a setter.

```python
from wybthon import create_signal, flush

count, set_count = create_signal(0)
set_count(5)  # stage a value
count()  # 0 until the flush
flush()  # automatic in the browser
count()  # 5

set_count(lambda n: n + 1)  # or compute it from the latest value
count.peek()  # read without subscribing
```

Options:

- **`equals`** decides whether a write counts as a change. The default compares by identity, then `==`. Pass `False` to notify on every write, or a function `(old, new) -> bool` that returns `True` when the two should count as equal.
- **`name`** labels the signal in dev-mode messages.
- **`owned_write=True`** allows writes from inside a memo or a hole, which otherwise raise [`WriteInScopeError`][wybthon.WriteInScopeError]. Reserve it for state private to that scope.

A setter calls any function you give it, so to store a function as the value, return it from an updater: `set_formatter(lambda _: format_price)`.

### A signal that follows another value

Pass a function instead of a value, and the signal follows whatever the function reads. Writing it overrides the value until a source changes. This suits a form field that starts from the selected record and resets when the selection moves:

```python live title="draft.py"
from wybthon import component, create_signal, html, render

SPOTS = {"Malibu": "Long, mellow rights", "Pipeline": "Shallow reef. Respect it."}


@component
def Editor():
    spot, set_spot = create_signal("Malibu")
    draft, set_draft = create_signal(lambda: SPOTS[spot()])

    def choose(event):
        set_spot(event.target.value)

    def edit(event):
        set_draft(event.target.value)

    options = [html(t"<option>{name}</option>") for name in SPOTS]
    return html(t"""
      <p><label>Spot <select onchange={choose}>{options}</select></label></p>
      <p><label>Notes <input value={draft()} oninput={edit}></label></p>
      <p class="muted">{"Unsaved changes" if draft() != SPOTS[spot()] else "No changes"}</p>
    """)


render(Editor(), "#app")
```

Edit the notes, then choose the other spot: the draft starts over from the new record, with no effect to copy it.

## `create_memo`

[`create_memo`][wybthon.create_memo] returns a cached, read-only accessor for a derived value.

```python
from wybthon import create_memo

total = create_memo(lambda: sum(item["price"] for item in cart()))
total()  # tracked
total.peek()  # untracked
```

A plain function is enough when the work is cheap and one place reads it. Use a memo when the computation is expensive, when several places read it, or when readers should ignore recomputations that give the same answer. [Reactivity](reactivity.md#memos-cache-their-result) shows the difference.

Options:

- **`equals`** works as it does for a signal, and decides whether readers hear about a recompute.
- **`lazy=True`** waits for the first read before computing, and drops the subscriptions when the last subscriber leaves.
- **`unobserved`** is called when the last subscriber leaves. Pair it with `lazy=True` to release a resource nobody is using.
- **`loading_value`** and **`ssr_source`** apply to [async memos](#async-memos).

If the function takes a parameter, it receives the previous value, or `None` on the first run.

## Async memos

Give `create_memo` an `async def` function, and the result is an accessor for data that isn't there yet. The nearest [`Loading`][wybthon.Loading] boundary covers the wait.

```python
from wybthon import create_deferred, create_memo


async def load_user():
    # The read is tracked, so the memo reloads when user_id changes.
    return await fetch_json(f"/api/users/{user_id()}")


user = create_memo(load_user)
feed = create_deferred(load_feed)
```

[`create_deferred`][wybthon.create_deferred] differs in what happens on a *reload*. With `create_memo`, the parts of the page that depend on the changed input wait for the new data. With `create_deferred`, they update at once and the old data stays until the new data lands. It takes `equals`, `name`, `loading_value`, and `ssr_source`.

The helpers that go with async values:

| Name | Purpose |
| --- | --- |
| [`is_pending(fn)`][wybthon.is_pending] | Whether a change to what `fn` reads is still in flight; for "refreshing" hints. |
| [`latest(fn)`][wybthon.latest] | Read ahead: the newest value, without waiting for the rest of the page. |
| [`refresh(memo)`][wybthon.refresh] | Load again quietly. |
| [`resolve(fn)`][wybthon.resolve] | Await a settled value in an action, a handler, or a test. |
| [`from_source(source)`][wybthon.from_source] | Turn a subscription, observable, or async iterable into a stream a memo can hold. |

[Async and loading](async-loading.md) covers all of them, along with actions and optimistic state.

## `create_effect`

[`create_effect`][wybthon.create_effect] runs a side effect after the page has updated. It takes two functions:

- **compute** is tracked. It reads signals and returns a value.
- **apply** is untracked. It receives that value, does the work, and may write signals.

```python
from wybthon import create_effect

create_effect(count, lambda value: print("count is", value))
create_effect(count, lambda value, previous: print(previous, "->", value))
create_effect(lambda: (width(), height()), lambda size: resize_canvas(*size))
```

If apply returns a function, that function runs before the next apply and when the effect is disposed. That makes start and stop a pair:

```python
def connect(room):
    socket = open_socket(room)
    return socket.close


create_effect(room_id, connect)
```

Options and behavior:

- **`defer=True`** skips the first apply, so the effect reacts only to later changes.
- **`error`** receives exceptions from either function. Without it, they go to the nearest [`Errored`][wybthon.Errored] boundary.
- **An `async def` compute** may `await`; reads after an `await` are tracked too.
- **The previous value** is passed to compute as well, if it takes a parameter.
- **`.dispose()`** on the returned object stops the effect early.

### Variants you'll rarely need

- [`create_tracked_effect(fn)`][wybthon.create_tracked_effect] uses one function for both jobs. Register cleanup with `on_cleanup`. Writes inside it raise `WriteInScopeError` in dev mode.
- [`create_render_effect(compute, apply)`][wybthon.create_render_effect] runs before the DOM commit, and for the first time as soon as it's created. It's for building rendering primitives.
- [`create_reaction(effect)`][wybthon.reactivity.create_reaction], imported from `wybthon.reactivity`, returns `track(fn)`. The next change to anything `fn` read runs `effect` once; call `track` again to rearm it.

## `on_settled` and `on_cleanup`

[`on_settled`][wybthon.on_settled] runs a function once the component's elements are on the page, so refs are ready. If that function returns another one, it runs on unmount. [`on_cleanup`][wybthon.on_cleanup] registers teardown for the current scope.

```python
from wybthon import Ref, component, html, on_settled


@component
def Chart(data: list[float]):
    canvas = Ref()

    def start():
        chart = draw(canvas.current, data)
        return chart.destroy

    on_settled(start)
    return html(t"<canvas ref={canvas}></canvas>")
```

Both raise `RuntimeError` outside a component or other reactive scope. [Lifecycle and ownership](lifecycle.md) has the timing and the order of cleanups.

From an event handler, [`on_flush`][wybthon.on_flush] runs a function right after the pending update reaches the page, which is the moment to measure or focus something the handler just changed.

## Selection with `create_projection`

Suppose each row of a table asks `selected() == row_id`. Then every row runs again whenever the selection moves. A [`create_projection`][wybthon.create_projection] keyed by the selection notifies only the row that was selected and the row that is now:

```python live title="selection.py"
from wybthon import For, component, create_projection, create_signal, html, render

SPOTS = ["Malibu", "Pipeline", "Mavericks", "Jeffreys Bay"]


@component
def SpotPicker():
    selected, set_selected = create_signal("Malibu")
    is_selected = create_projection(lambda: {selected(): True})

    def row(name):
        checks = []

        def status():
            checks.append(name)
            return f"{'Selected' if is_selected.get(name) else ''} (checks: {len(checks)})"

        def select():
            set_selected(name)

        return html(t"""
          <tr>
            <td><button onclick={select}>{name}</button></td>
            <td>{status()}</td>
          </tr>
        """)

    return html(t"<table><tbody>{For(lambda: SPOTS, row)}</tbody></table>")


render(SpotPicker(), "#app")
```

The count shows how often each row looked at the selection. `is_selected` is a read-only [store](stores.md). Each `is_selected.get(name)` subscribes to that one key, and returns `None` while the key is absent.

## `map_array`

In a template, use [`For`][wybthon.For] and [`Repeat`][wybthon.Repeat]. [`map_array`][wybthon.reactivity.map_array] and [`repeat`][wybthon.reactivity.repeat], from `wybthon.reactivity`, do the same matching for values that aren't markup. Each row's function runs once, its result is reused while the row stays in the list, and its cleanups run when it leaves.

`keyed` selects how rows are matched between updates, and with it what the row function receives. `For` works the same way:

| `keyed` | Rows match by | `fn(item, index)` receives |
| --- | --- | --- |
| `True` (default) | Identity; strings, numbers, and tuples by value | The item, `Accessor[int]` |
| `False` | Position | `Accessor[T]`, `int` |
| A function, `key(item)` | Key | `Accessor[T]`, `Accessor[int]` |

A function with one parameter gets the item alone.

```python
from wybthon import create_signal
from wybthon.reactivity import map_array, repeat

names, set_names = create_signal(["Ana", "Ben"])
numbered = map_array(names, lambda name, index: f"{index() + 1}. {name}")
numbered()  # ["1. Ana", "2. Ben"]

rating, set_rating = create_signal(3)
stars = repeat(rating, lambda i: f"star {i}", start=1)
stars()  # ["star 1", "star 2", "star 3"]
```

Both accept `fallback`, a function whose result is the single row when the list is empty.

## Props helpers

Components declare props as parameters, which covers most needs. These helpers handle the rest; [Components](components.md#forwarding-attributes) shows them in use.

| Name | Purpose |
| --- | --- |
| [`prop(default_factory=...)`][wybthon.prop] | A mutable default, created once per component instance. |
| [`merge(*sources)`][wybthon.merge] | Combine dicts and `**rest` views into one reactive view. Later sources win. |
| [`omit(source, *keys)`][wybthon.omit] | A view without some keys, or without those a function picks. |
| [`is_static(param)`][wybthon.is_static] | Whether the parent passed a plain value instead of an expression. |
| [`resolve_children(fn)`][wybthon.resolve_children] | Flatten and cache a `children` prop so you can inspect it. |
| [`flatten(children)`][wybthon.flatten] | The same, uncached. |

## Small utilities

| Name | Purpose |
| --- | --- |
| [`create_unique_id()`][wybthon.create_unique_id] | An id for `for` and `id` pairs that matches between server and browser. |
| [`flush()`][wybthon.flush] | Apply staged writes now, in a test or a script. |
| [`create_root(fn)`][wybthon.create_root] | A scope you dispose yourself; see [Lifecycle](lifecycle.md#roots). |
| [`get_owner`][wybthon.get_owner] and [`run_with_owner`][wybthon.run_with_owner] | Carry the current scope across an `await`; see [Lifecycle](lifecycle.md#after-an-await). |
| [`is_equal(a, b)`][wybthon.is_equal] | The default comparison: identity, then `==`. |
| [`is_accessor(value)`][wybthon.reactivity.is_accessor] | Whether the renderer would treat a value as reactive. |

For annotations such as [`Accessor[T]`][wybthon.Accessor] and [`Setter[T]`][wybthon.Setter], see the [Typing guide](../guides/typing.md#accessors-setters-and-memos).

## Next steps

- Keep lists and nested data in [Stores](stores.md).
- Load and save data with [Async and loading](async-loading.md).
- Look up signatures in the [`wybthon.reactivity`](../api/reactivity.md) API reference.
