---
description: How signals, memos, and effects update a Wybthon page, when staged writes become visible, and what tracks a read.
---

# Reactivity

A **signal** holds a value and remembers which code read it. When the value changes, only that code runs again. Everything on a Wybthon page updates this way: component bodies run once, and each expression in a template that reads a signal becomes its own small subscriber.

This page explains the ideas and how an update flows through them. For a list of every primitive and when to use it, see [Primitives](primitives.md).

## Signals, memos, and effects

Three kinds of node make up the reactive graph:

| Node | What it does | Create it with |
| --- | --- | --- |
| **Signal** | Holds a value you can write. | [`create_signal`][wybthon.create_signal] |
| **Memo** | Computes a value from other nodes and caches it. | [`create_memo`][wybthon.create_memo] |
| **Effect** | Runs a side effect when what it read changes. | [`create_effect`][wybthon.create_effect] |

```python
from wybthon import create_effect, create_memo, create_signal, flush

count, set_count = create_signal(0)
double = create_memo(lambda: count() * 2)
create_effect(double, lambda value: print("double:", value))

flush()  # prints "double: 0"
set_count(1)
flush()  # prints "double: 2"
```

You read a signal or memo by calling it. `count` is an **accessor**, a function that returns the current value, and `count()` is a read. In the browser, updates flush on their own. A plain Python script or a test calls [`flush`][wybthon.flush].

## What tracks a read

A read subscribes only when it happens inside a **tracking scope**. The same `count()` elsewhere returns the value and subscribes to nothing.

| Where you call `count()` | Tracked? |
| --- | --- |
| In a template expression, such as `{count()}` or `class={style_for(count())}` | Yes |
| In a memo, including after an `await` | Yes |
| In an effect's first function (compute) | Yes |
| In an effect's second function (apply) | No |
| In an event handler or an [`action`][wybthon.action] | No |
| At the top level of a component body | No, and dev mode warns |
| Inside [`untrack`][wybthon.untrack], or as `count.peek()` | No |

Dependencies are collected afresh on every run. In `a() if show() else b()`, the expression depends on `show` and on whichever branch it took last time.

## Memos cache their result

A function that reads signals is already reactive when a template calls it, so `{total()}` works whether `total` is a function or a memo. A function runs once for each place that calls it, and again whenever any of those places updates. A memo runs once per change to its inputs, and every reader shares the result.

Type in the note below. The line that shows both counts updates with every keystroke, and calls both. Only the plain function runs again:

```python live title="memo.py"
from wybthon import component, create_memo, create_signal, html, render


@component
def Cart():
    boards, set_boards = create_signal(1)
    note, set_note = create_signal("")
    runs = {"function": 0, "memo": 0}

    def price():
        runs["function"] += 1
        return boards() * 40

    def compute_price():
        runs["memo"] += 1
        return boards() * 40

    cached_price = create_memo(compute_price)

    def report():
        price(), cached_price()
        counts = f"Function runs: {runs['function']}. Memo runs: {runs['memo']}."
        return f"{len(note())} characters. {counts}"

    def add():
        set_boards(lambda n: n + 1)

    def write(event):
        set_note(event.target.value)

    return html(t"""
      <p>Boards: {boards()}. Price: {cached_price()} dollars.</p>
      <button onclick={add}>Add a board</button>
      <label>Note <input value={note()} oninput={write}></label>
      <p class="muted">{report()}</p>
    """)


render(Cart(), "#app")
```

Memos also give you three guarantees:

- **They're computed on demand.** A memo runs once when you create it (unless you pass `lazy=True`), and afterward only when something reads it and an input has changed. Several writes in a row cost one recompute.
- **They never show a half-updated state.** Reading a memo first brings its inputs up to date. If `total` reads `left` and `right`, and both read `n`, `total` never sees a new `left` with an old `right`.
- **They stop updates that change nothing.** When the recomputed value equals the previous one, nothing that depends on the memo runs again.

## Staged writes and flush timing

Calling a setter doesn't change the value right away. It **stages** the write, and reads keep returning the current value until the graph **flushes**. In the browser, a flush happens as soon as an event handler returns, or on a microtask after a write made anywhere else, such as after an `await`.

```python live title="staged.py"
from wybthon import component, create_effect, create_signal, html, render


@component
def Counter():
    count, set_count = create_signal(0)
    seen, set_seen = create_signal(0)
    updates, set_updates = create_signal(0)

    def add_three():
        set_count(lambda n: n + 1)
        set_count(lambda n: n + 1)
        set_count(lambda n: n + 1)
        set_seen(count())  # still the old value: the writes are staged

    create_effect(count, lambda n: set_updates(lambda u: u + 1), defer=True)

    return html(t"""
      <button onclick={add_three}>Add three</button>
      <ul>
        <li>On the page: {count()}</li>
        <li>What the handler read after writing: {seen()}</li>
        <li>Times the effect ran: {updates()}</li>
      </ul>
    """)


render(Counter(), "#app")
```

- **Every write batches.** However many signals a handler sets, each affected effect runs once and the page updates once. There's no `batch()` to call.
- **Pass a function to build on earlier writes.** An updater such as `lambda n: n + 1` receives the latest staged value, so three of them add three. `set_count(count() + 1)` three times would add one.
- **Equal writes do nothing.** Writing a value equal to the current one notifies nobody. The default test is [`is_equal`][wybthon.is_equal]: the same object, or `==`. Change it with [`create_signal`'s `equals`](primitives.md#create_signal).

!!! tip "Mutating a list or dict isn't a write"
    `todos().append(item)` changes the list without telling anyone. Write a new list, `set_todos(lambda t: [*t, item])`, or keep nested data in a [store](stores.md), which you edit in place through a draft.

### The three phases of a flush

1. **Render.** Staged writes take effect, and the template expressions that depend on them run and record their DOM changes.
2. **Commit.** The recorded changes go to the browser in one batch.
3. **Effects.** Your `create_effect` functions run, and can see the updated page.

If an effect writes a signal, the phases repeat until nothing is left to do. Callbacks from [`on_settled`][wybthon.on_settled] run after that. An effect that keeps changing its own dependency raises `RuntimeError` ("reactive update did not stabilize") after a limited number of rounds.

A new effect waits for the effect phase too, so in a component its first run finds the elements mounted and the refs assigned.

## Reading without tracking

An effect takes two functions: the first is tracked and returns a value, and the second receives that value and does the work, untracked. What you return from the first is what the effect depends on, so most effects need nothing more:

```python
from wybthon import create_effect

create_effect(count, lambda n: print("count is now", n))
create_effect(lambda: (a(), b()), lambda pair: print("a or b changed:", pair))
create_effect(count, lambda n, previous: print(f"{previous} -> {n}"))
```

To read something inside a tracking scope without depending on it, use [`untrack`][wybthon.untrack], or `.peek()` for one accessor:

```python
from wybthon import create_memo, untrack

# Depends on name only.
label = create_memo(lambda: f"{name()} (saved at {untrack(clock)})")
count.peek()  # one untracked read

with untrack():  # several reads in a row
    start, step = a(), b()
```

A component's parameters are tracked reads as well. To copy one into local state on purpose, write `untrack(lambda: initial)`.

## What dev mode checks

Dev mode is on during development and off in builds made with `wyb build`. It catches two mistakes that would otherwise fail quietly:

- **Writing in a tracking scope.** Setting a signal or a store in a template expression, a memo, or an effect's compute function raises [`WriteInScopeError`][wybthon.WriteInScopeError]. Derive the value with a memo instead, or move the write to an event handler, an [`action`][wybthon.action], or the effect's apply function.
- **Reading a signal at the top level of a component body.** The body runs once, so the value would never update. Wybthon warns once per component and value. Move the read into the template, a memo, or an effect, or wrap it in `untrack` if one read is what you want.

```python
from wybthon import create_effect, create_memo, create_signal

count, set_count = create_signal(0)
history, set_history = create_signal([])

# Raises WriteInScopeError: a memo computes, it doesn't write.
bad = create_memo(lambda: set_history(lambda h: [*h, count()]))
bad()

# Fine: the write is in the untracked apply function.
create_effect(count, lambda n: set_history(lambda h: [*h, n]))
```

## Who cleans up

Every memo and effect belongs to the scope that created it: a component, a list row, or a region of a template. When that scope goes away, so do they, with their subscriptions. You don't unsubscribe by hand. See [Lifecycle and ownership](lifecycle.md) for the details and for registering your own cleanups.

## Async values

A memo whose body is `async def` is a node like any other. Its first load shows the nearest [`Loading`][wybthon.Loading] fallback. When an input changes later, the parts of the page that depend on that input keep their old state until the new value arrives, so the page never shows a new heading over old data. See [Async and loading](async-loading.md).

## Next steps

- Look up a specific tool in [Primitives](primitives.md).
- Keep lists and nested data in [Stores](stores.md).
- Read [Lifecycle and ownership](lifecycle.md) for mounting, cleanups, and disposal.
- Browse the [`wybthon.reactivity`](../api/reactivity.md) API reference.
