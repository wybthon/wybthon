---
description: "API reference for wybthon.flow: Show, For, Repeat, Switch, Match, dynamic, client_only, and NoHydration."
---

# `wybthon.flow` { #wybthon.flow }

These components decide what's on the page: `Show` and `Switch` pick a branch, and `For` and `Repeat` make rows. When a condition or list changes, only the affected branch or rows are added, moved, or removed. Import them from `wybthon`.

| Name | Description |
| --- | --- |
| [`Show`][wybthon.Show] | `Show(when, children, fallback=None, *, keyed=False)`: one branch or the other, by truthiness. |
| [`Switch`][wybthon.Switch] and [`Match`][wybthon.Match] | `Switch(Match(when, children, *, keyed=False), ..., fallback=None)`: the first branch whose condition is truthy. |
| [`For`][wybthon.For] | `For(each, children, fallback=None, *, keyed=True)`: one row per item. |
| [`Repeat`][wybthon.Repeat] | `Repeat(count, children, fallback=None, *, start=0)`: one row per number, from `start`. |
| [`dynamic`][wybthon.dynamic] | `dynamic(source)`: a component whose implementation, another component or a tag name, comes from an accessor. |
| [`client_only`][wybthon.client_only] | `client_only(children, *, fallback=None)`: content that renders only in the browser. |
| [`NoHydration`][wybthon.NoHydration] | `NoHydration(*children)`: server-rendered HTML that the browser leaves as it is. |
| [`Hydration`][wybthon.Hydration] | `Hydration(*children, id=None)`: renders its children. It exists for parity with Solid 2.0. |
| [`is_hydrating`][wybthon.is_hydrating] | Whether the browser is adopting server-rendered HTML right now. |
| [`on_hydration_end`][wybthon.on_hydration_end] | `on_hydration_end(callback)`: run `callback` once hydration is over. |

The four main ones together:

```python live title="flow.py"
from wybthon import For, Match, Repeat, Show, Switch, component, create_signal, html, render


@component
def Lineup():
    surfers, set_surfers = create_signal(["Ana", "Ben"])

    def join():
        set_surfers(lambda s: [*s, f"Surfer {len(s) + 1}"])

    def leave():
        set_surfers(lambda s: s[1:])

    def row(name, index):
        return html(t"<li>{index() + 1}. {name}</li>")

    def count():
        return len(surfers())

    crowded = html(t"<p>Try another beach.</p>")
    busy = html(t"<p>Getting busy.</p>")
    return html(t"""
      <button onclick={join}>Paddle out</button>
      <button onclick={leave} disabled={not surfers()}>First one goes in</button>
      <ul>{For(surfers(), row, fallback=html(t"<li>Nobody's out.</li>"))}</ul>
      {Switch(Match(count() > 5, crowded), Match(count() > 3, busy), fallback="Plenty of room.")}
      <p>Crowd: {Repeat(count(), lambda i: html(t"<span>*</span>"))}</p>
      {Show(count() == 1, html(t"<p>Only {surfers()[0]} is left.</p>"))}
    """)


render(Lineup(), "#app")
```

## What you can pass

**Conditions and sources** are expressions, accessors, or plain values. In a template, write the expression directly, `{Show(count() > 5, ...)}`; the compiler keeps it reactive. Outside a template, pass an accessor or a function: `Show(lambda: count() > 5, ...)`.

**Branches** are nodes, strings, or functions. Markup and component calls written in place are built only when the branch shows; see [Lazy branches](../concepts/compiler.md#lazy-branches). Each time a branch is selected again, it mounts afresh.

**A branch function with a parameter** receives the condition's value. In `Show(user, greeting)`, `greeting` gets an accessor for the user. The branch mounts again only when the condition turns falsy and back, and the accessor follows any change in between. With `keyed=True`, the function gets the value itself, and the branch mounts again whenever the value changes.

## How `For` matches rows { #for-keying-shapes }

`keyed` selects how rows are matched between updates, and with it what the row function receives:

| `keyed` | Rows match by | `children(item, index)` receives |
| --- | --- | --- |
| `True` (default) | Identity; strings, numbers, and tuples by value | The item, `Accessor[int]` |
| `False` | Position | `Accessor[T]`, `int` |
| A function, `key(item)` | Key; a new object with the same key updates its row | `Accessor[T]`, `Accessor[int]` |

- The row function runs once per row. Anything that should update belongs in the row's template, a memo, or an effect.
- A function with one parameter gets the item alone.
- Use a key function when the list is rebuilt from fresh objects, such as decoded JSON: `For(todos(), row, keyed=lambda todo: todo["id"])`. A [store](../concepts/stores.md) list needs none.
- A plain list held in a variable renders once, and dev mode warns. Pass the accessor or a call to it.

`Repeat` never compares anything. A larger count adds rows at the end, and a smaller one removes them.

## Typed callbacks

Type checkers infer the callback's parameters from the source:

| Call | Inferred parameters |
| --- | --- |
| `For(todos(), lambda todo, i: ...)` | `todo: Todo`, `i: Accessor[int]` |
| `For(todos(), lambda todo, i: ..., keyed=False)` | `todo: Accessor[Todo]`, `i: int` |
| `For(todos(), lambda todo, i: ..., keyed=lambda t: t.id)` | `todo: Accessor[Todo]`, `i: Accessor[int]` |
| `Show(user, lambda u: ...)` | `u: Accessor[User]` |
| `Show(user, lambda u: ..., keyed=True)` | `u: User` |

`For` infers the same types from the list and from its accessor. Give `Show` the accessor, `Show(user, ...)`, when its callback takes the value.

## Choosing a component at run time

`dynamic` takes an accessor for a component or a tag name, and returns a component you call as usual. It mounts afresh when the choice changes, and renders nothing for `None`:

```python
from wybthon import component, create_signal, dynamic, html

compact, set_compact = create_signal(False)
View = dynamic(lambda: Table if not compact() else Cards)


@component
def Page():
    return html(t"<main>{View(rows=rows())}</main>")
```

## Server rendering

`client_only` shows its fallback during a server render and until hydration ends, and then its children. `NoHydration` costs no Python work in the browser and never updates, which suits an article body or a footer. In a page that wasn't server-rendered, both render their children normally. See [Server rendering](../concepts/server-rendering.md#hydration).

## Reference

::: wybthon.flow

## Next steps

- [Concepts: Components](../concepts/components.md#showing-and-repeating)
- [`map_array`][wybthon.reactivity.map_array] and [`repeat`][wybthon.reactivity.repeat]: the same matching for values that aren't markup
- [Selection with `create_projection`](../concepts/primitives.md#selection-with-create_projection)
- [Guides: Performance](../guides/performance.md)
