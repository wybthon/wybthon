---
description: Share a value such as a theme, a session, or a store with a whole subtree of components without passing it through every level.
---

# Context

Context makes a value available to every component below a certain point, without passing it as a prop through each level. Themes, the signed-in user, and shared stores are typical uses.

Create a context, provide a value around some children, and read it anywhere beneath them:

```python live title="theme.py"
from wybthon import Accessor, Context, component, create_context, create_signal, html, render, use_context

Theme: Context[Accessor[str]] = create_context(name="Theme")


@component
def Preview():
    theme = use_context(Theme)
    colors = {
        "light": "background: #fff; color: #222",
        "dark": "background: #222; color: #fff",
    }
    return html(t'<p class="card" style={colors[theme()]}>This card is {theme()}.</p>')


@component
def Page():
    # This component knows nothing about the theme.
    return html(t"<section><h3>Page</h3>{Preview()}</section>")


@component
def App():
    theme, set_theme = create_signal("light")

    def toggle():
        set_theme(lambda t: "dark" if t == "light" else "light")

    return html(t"""
      <button onclick={toggle}>Switch theme</button>
      <{Theme} value={theme}><{Page} /></{Theme}>
    """)


render(App(), "#app")
```

## Providing a value

The object [`create_context`][wybthon.create_context] returns is its own provider. Use it as a tag with a `value`, or call it with the value first and the children after:

```python
html(t"<{Theme} value={theme}><{Header} /><{Main} /></{Theme}>")
html(t"<div>{Theme(theme, Header(), Main())}</div>")
```

The children don't run until the provider mounts them, so they always see the value. When providers for the same context are nested, the nearest one wins:

```python
Theme(
    "light",
    Label(),  # reads "light"
    Theme("dark", Label()),  # reads "dark"
)
```

## Reading a value

[`use_context(Theme)`][wybthon.use_context] returns the nearest provided value. Call it in the component body and keep the result.

It also works inside a memo, an effect, an event handler, or a [`For`][wybthon.For] row, and through [`Show`][wybthon.Show], [`Loading`][wybthon.Loading], and [`Portal`][wybthon.Portal]. The lookup follows the tree of components, not the tree of DOM elements, so a dialog rendered into `<body>` still finds its context.

A background task you start yourself, such as with `asyncio.create_task`, leaves the component tree at its first `await`. Read the context before that.

## Values that change

`use_context` returns exactly what the provider was given. For a value that changes, provide the **accessor**, as the example does with `value={theme}`, and call it where you need the value. Only those places update; the provider and its children stay mounted.

!!! warning "Pass the accessor, not a read"
    `<{Theme} value={theme()}>` looks reactive, but the provider reads its value once, when it mounts. Consumers would get the string `"light"` forever.

If descendants need to write too, provide the setter as well:

```python
Theme = create_context(name="Theme")

html(t"<{Theme} value={(theme, set_theme)}><{Page} /></{Theme}>")

# In a component below:
theme, set_theme = use_context(Theme)
```

For anything larger, provide a [store](stores.md) and the functions that change it. A store's view is reactive already, so it needs no accessor:

```python
from dataclasses import dataclass, field

from wybthon import component, create_context, create_store, html, use_context


@dataclass
class CartState:
    items: list[str] = field(default_factory=list)


class Cart:
    def __init__(self):
        self.state, self._edit = create_store(CartState())

    def add(self, item: str) -> None:
        self._edit(lambda draft: draft.items.append(item))


CartContext = create_context(name="Cart")


@component
def CartBadge():
    cart = use_context(CartContext)
    return html(t"<span>{len(cart.state.items)} items</span>")


@component
def Shop():
    return html(t"<{CartContext} value={Cart()}><{CartBadge} /></{CartContext}>")
```

A plain value is fine when it never changes.

## Defaults

`create_context("light")` declares a default, returned when no provider is above the reader. Without one, the read raises [`ContextNotFoundError`][wybthon.ContextNotFoundError], which usually beats a silent `None` for something every page needs, such as a session. Pass `name=` to identify the context in that error.

```python
from wybthon import create_context

Theme = create_context("light")  # reading without a provider gives "light"
Session = create_context(name="Session")  # reading without a provider raises
```

## Next steps

- Share larger state with [Stores](stores.md).
- Read [Lifecycle and ownership](lifecycle.md) for the tree that context lookups follow.
- Browse the [`wybthon.context`](../api/context.md) API reference.
