---
description: "API reference for wybthon.context: create_context, use_context, the Context provider, and ContextNotFoundError."
---

# `wybthon.context` { #wybthon.context }

Context passes a value to every component below a provider without threading props. The [Context guide](../concepts/context.md) has a running example. Import everything from `wybthon`.

| Name | Description |
| --- | --- |
| [`create_context`][wybthon.create_context] | `create_context(default, *, name=None)`: a new context. Without a default, reading it outside a provider raises. |
| [`Context`][wybthon.Context] | The context, which is also its provider: `<{Theme} value={theme}>...</{Theme}>` in a template, or `Theme(theme, *children)`. Has `.default`, `.has_default`, and `.name`. |
| [`use_context`][wybthon.use_context] | The nearest provided value, exactly as the provider received it. |
| [`ContextNotFoundError`][wybthon.ContextNotFoundError] | Raised when there's no provider above the reader and no default. A `LookupError`. |

```python
from wybthon import (
    Accessor,
    Context,
    component,
    create_context,
    create_signal,
    html,
    use_context,
)

Theme: Context[Accessor[str]] = create_context(name="Theme")


@component
def ThemedButton():
    theme = use_context(Theme)  # the accessor the provider passed
    return html(t'<button class="btn-{theme()}">Hi</button>')


@component
def App():
    theme, set_theme = create_signal("light")

    def toggle():
        set_theme(lambda t: "dark" if t == "light" else "light")

    return html(t"""
      <button onclick={toggle}>Toggle</button>
      <{Theme} value={theme}><{ThemedButton} /></{Theme}>
    """)
```

- Provide an accessor when the value changes, and call it where you need the value. The provider reads `value={theme()}` only once.
- Nested providers for the same context shadow outer ones.
- `use_context` works in component bodies, memos, effects, event handlers, and list rows, and inside a [`create_root`][wybthon.create_root].

## Reference

::: wybthon.context

## Next steps

- [Concepts: Context](../concepts/context.md)
- [Concepts: Lifecycle and ownership](../concepts/lifecycle.md): the tree that lookups follow
- [Router](router.md): `use_params`, `use_search_params`, and `use_route_matches` read context
