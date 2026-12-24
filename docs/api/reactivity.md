---
description: "API reference for wybthon.reactivity: signals, memos, effects, async helpers, actions, ownership, list mapping, and props helpers."
---

# `wybthon.reactivity` { #wybthon.reactivity }

Signals, memos, effects, and everything built from them. Nothing here touches the DOM, so it runs the same in CPython and in the browser. To learn the ideas, start with [Reactivity](../concepts/reactivity.md); to choose a tool, see [Primitives](../concepts/primitives.md).

Import these names from `wybthon`, except the ones marked †, which you import from `wybthon.reactivity`.

```python
from wybthon import create_effect, create_memo, create_signal, flush

count, set_count = create_signal(0)
doubled = create_memo(lambda: count() * 2)
create_effect(doubled, lambda value, previous: print(previous, "->", value))

set_count(lambda n: n + 1)
count()  # 0: the write is staged
flush()  # prints "None -> 2"
count()  # 1
```

## State and effects

| Name | Description |
| --- | --- |
| [`create_signal`][wybthon.create_signal] | A `(getter, setter)` pair. Pass a function for a writable value that follows others. |
| [`create_memo`][wybthon.create_memo] | A cached derived value. With an `async def` function, a value that loads. |
| [`create_deferred`][wybthon.create_deferred] | An async memo that doesn't hold the rest of the page when it loads again. |
| [`create_effect`][wybthon.create_effect] | `create_effect(compute, apply)`: a side effect that runs after the page updates. |
| [`create_tracked_effect`][wybthon.create_tracked_effect] | An effect with a single function that both tracks and acts. |
| [`create_render_effect`][wybthon.create_render_effect] | An effect that runs before the DOM commit; for rendering primitives. |
| [`create_reaction`][wybthon.reactivity.create_reaction] † | `create_reaction(effect)` returns `track(fn)`: the next change to what `fn` read runs `effect` once. |
| [`untrack`][wybthon.untrack] | Read without subscribing: `untrack(fn)`, or `with untrack():`. |
| [`flush`][wybthon.flush] | Apply staged writes, update the page, and run effects now. |

## Lifecycle and ownership

| Name | Description |
| --- | --- |
| [`on_settled`][wybthon.on_settled] | Run once after the component mounts. May return a cleanup. |
| [`on_cleanup`][wybthon.on_cleanup] | Run when the current scope is disposed or runs again. |
| [`on_flush`][wybthon.on_flush] | From an event handler, run once right after the pending update reaches the page. |
| [`create_root`][wybthon.create_root] | A scope you dispose yourself; `detached=True` makes it independent of the current one. |
| [`get_owner`][wybthon.get_owner], [`run_with_owner`][wybthon.run_with_owner] | Capture the current scope, and run a function in it later. |
| [`is_disposed`][wybthon.is_disposed] | Whether a scope has been disposed. |
| [`get_observer`][wybthon.reactivity.get_observer] † | The computation that's tracking reads now, or `None`. |
| [`is_server`][wybthon.is_server] | Whether a server render is in progress. |

## Async data

| Name | Description |
| --- | --- |
| [`is_pending`][wybthon.is_pending] | Whether a change to what `fn` reads is in flight. `False` during a first load and a quiet refresh. |
| [`latest`][wybthon.latest] | Read the newest state, ahead of a transition. `None` for data that has never loaded. |
| [`resolve`][wybthon.resolve] | Await the settled value of an expression. |
| [`refresh`][wybthon.refresh] | Run a memo or a derived store again, quietly. Returns an awaitable. |
| [`from_source`][wybthon.from_source] | Turn a subscribe function, an observable, or an async iterable into a stream for a memo. |

## Actions

| Name | Description |
| --- | --- |
| [`action`][wybthon.action] | Wrap a function that saves something. Its writes appear together when it ends. |
| [`create_optimistic`][wybthon.create_optimistic] | A value whose writes show at once and are removed when the action ends. |
| [`affects`][wybthon.affects] | In an action, mark values as pending before they're written. |
| [`until`][wybthon.until] | Await a condition on real data, ignoring optimistic edits. `timeout=` raises `TimeoutError`. |

For optimistic lists and nested data, see [`create_optimistic_store`][wybthon.create_optimistic_store] in [`wybthon.store`](store.md).

## Lists

| Name | Description |
| --- | --- |
| [`map_array`][wybthon.reactivity.map_array] † | Map a reactive list to values, with one scope per row. In markup, use [`For`][wybthon.For]. |
| [`repeat`][wybthon.reactivity.repeat] † | The same for a range of numbers. In markup, use [`Repeat`][wybthon.Repeat]. |

## Props and children

| Name | Description |
| --- | --- |
| [`prop`][wybthon.prop] | `prop(default_factory=list)`: a mutable default, created once per component instance. |
| [`merge`][wybthon.merge] | Combine dicts and views into one reactive view. Later sources win. |
| [`omit`][wybthon.omit] | A view without some keys, or without those a function picks. |
| [`is_static`][wybthon.is_static] | Whether the parent passed a plain value instead of an expression. |
| [`resolve_children`][wybthon.resolve_children] | Resolve, flatten, and cache a `children` prop. |
| [`flatten`][wybthon.flatten] | The same, uncached. |

## Utilities

| Name | Description |
| --- | --- |
| [`create_unique_id`][wybthon.create_unique_id] | An id for `id` and `for` pairs, the same on the server and in the browser. |
| [`is_accessor`][wybthon.reactivity.is_accessor] † | `True` for an accessor or a function without parameters. |
| [`is_equal`][wybthon.is_equal] | The default comparison: identity, then `==`. |

## Types

| Name | Description |
| --- | --- |
| [`Accessor[T]`][wybthon.Accessor] | A callable that returns a reactive value. Has `.peek()`. Signals and memos are accessors. |
| [`Setter[T]`][wybthon.Setter] | The write half of a signal: takes a value or an updater function. |
| [`Signal[T]`][wybthon.Signal] | The accessor `create_signal` returns. |
| [`Memo[T]`][wybthon.Memo] | The accessor `create_memo` returns. |
| [`Action`][wybthon.Action] | What `action` returns. `.pending` is an accessor. |
| [`Children`][wybthon.Children] | The annotation for a `children` parameter. |
| [`ChildrenAccessor`][wybthon.ChildrenAccessor] | What `resolve_children` returns. `.to_array()` always gives a list. |
| [`Owner`][wybthon.reactivity.Owner] † | A scope in the ownership tree. `.dispose()` tears it down. |
| [`Computation`][wybthon.reactivity.Computation] † | The node behind memos and effects, returned by `create_effect`. |
| [`Transition`][wybthon.reactivity.Transition] † | A group of changes held until their data arrives. For tooling. |

## Exceptions

| Name | Raised when |
| --- | --- |
| [`NotReadyError`][wybthon.NotReadyError] | An async value is read before its first value. [`Loading`][wybthon.Loading] handles it. |
| [`WriteInScopeError`][wybthon.WriteInScopeError] | In dev mode, a signal or store is written in a memo, a template expression, or an effect's compute function. |
| [`ServerError`][wybthon.ServerError] | An async memo failed on the server, and the browser is adopting that page. |

## Reference

::: wybthon.reactivity

## Next steps

- [Concepts: Reactivity](../concepts/reactivity.md)
- [Concepts: Async and loading](../concepts/async-loading.md)
- [`wybthon.store`](store.md): nested state
- [Guides: Testing](../guides/testing.md#test-state-without-a-page)
