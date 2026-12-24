---
description: API reference for wybthon.component, covering the @component decorator, how parameters behave as props, and the Component type.
---

# `wybthon.component` { #wybthon.component }

The [`@component`][wybthon.component] decorator makes a function a component: its parameters are its props, and its body runs once per instance. For a guided tour, see [Components](../concepts/components.md).

| Name | Description |
| --- | --- |
| [`component`][wybthon.component] | The decorator. |
| [`Component`][wybthon.Component] | What it returns. Calling one, as in `Counter(label="Clicks")`, returns a [`VNode`][wybthon.vnode.VNode]. |
| [`builtin`][wybthon.component.builtin] | Internal: marks a built-in such as `Show`, so a template passes it live arguments, as it does a component. |

```python
from collections.abc import Callable
from typing import Any

from wybthon import Children, component, create_signal, html, untrack


@component
def Counter(
    label: str = "Count",
    initial: int = 0,
    on_change: Callable[[int], None] | None = None,
):
    count, set_count = create_signal(untrack(lambda: initial))

    def increment():
        value = set_count(lambda n: n + 1)
        if on_change is not None:
            on_change(value)

    return html(t"<button onclick={increment}>{label}: {count()}</button>")


@component
def Card(title: str, children: Children = None, **attrs: Any):
    return html(t'<section class="card" {attrs}><h2>{title}</h2>{children}</section>')


heading, set_heading = create_signal("Hello")

html(t"<div>{Counter(label=heading(), initial=5, on_change=print)}</div>")
html(t"<{Card} title={heading()} id='intro'><p>Body</p></{Card}>")
```

## Parameters

| Parameter | Behavior |
| --- | --- |
| `title: str` | Required. Reading it returns the parent's current value, and tracks it. |
| `step: int = 1` | Optional. |
| `tags: list[str] = prop(default_factory=list)` | Optional, with a default made once per instance. |
| `on_pick: Callable[..., Any]`, `count: Accessor[int]` | Reads as what the parent passed, including an accessor. |
| `children: Children = None` | The content of a tag, the `children` keyword, or the nodes in `Card(...)[...]`. |
| `**attrs: Any` | A live, read-only view of the props the component doesn't declare. |
| `*args`, or anything before `/` | A `SyntaxError`. |

- The parent may pass a value, an accessor, or an expression in a template. A read unwraps an accessor, unless the parameter is annotated as callable, alone or in a union. A read never calls a plain function, whatever the annotation.
- Parameters are read-only. Assigning, deleting, or otherwise rebinding one is a `SyntaxError` when the module is compiled.
- Positional arguments bind in order, as in any call: `Greeting("Ada")` is `Greeting(name="Ada")`. They're never children.
- In dev mode, an unknown prop, a missing one, or a `key` raises `TypeError` at the call. So does calling a component with parameters whose module wasn't [compiled](../concepts/compiler.md#where-it-runs).

## What a component returns

The body may return a node, a string or number, a list of these, `None`, or an accessor or zero-argument function, which becomes a live region.

## When props can change

A component receives new props only when a region that re-renders contains it directly, or when `render` runs again in the same container. In a template, a list row, a `Show` branch, or another component's output, it never does. There, reading a constant prop subscribes to nothing, and a prop passed as an expression is read straight from its source. [`is_static`][wybthon.is_static] reports whether a prop is a plain value.

## Reference

::: wybthon.component

## Next steps

- [Components](../concepts/components.md): the guide, with examples you can run.
- [Reactivity](reactivity.md): `prop`, `merge`, `omit`, `is_static`, `Children`, and `resolve_children`.
- [Typing](../guides/typing.md): how type checkers see components.
