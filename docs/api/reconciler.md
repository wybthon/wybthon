---
description: "Reference for wybthon.reconciler: render and hydrate a page, dispose it, and the lower-level mount, patch, and unmount."
---

# `wybthon.reconciler` { #wybthon.reconciler }

The reconciler puts markup on the page and keeps it up to date. Apps use three names from it, all exported from `wybthon`:

| Name | Description |
| --- | --- |
| [`render`][wybthon.render] | `render(node, container)`: mount markup, and return a `Root`. |
| [`hydrate`][wybthon.hydrate] | The same, for a container that already holds [server-rendered](../concepts/server-rendering.md#hydration) HTML. |
| [`Root`][wybthon.Root] | The mounted page: `.dispose()`, `.container`, `.vnode`, and `.node_id`. |

```python
from wybthon import component, create_signal, html, render


@component
def App():
    title, set_title = create_signal("Hello")
    return html(t"<h1>{title()}</h1>")


root = render(App(), "#app")

# Later, to take it down:
root.dispose()
```

`container` is a CSS selector or an [`Element`][wybthon.Element]. Rendering into the same container again updates what's there. `dispose()` removes the markup, disposes every effect and memo in it, and stops listening for events.

In an app created with `wyb init`, you don't call `render`. The page's bootstrap script calls it with what your `app()` function returns.

## Lower-level functions

These work on nodes one at a time, and exist for the framework's own control flow and tests:

| Name | Description |
| --- | --- |
| [`mount`][wybthon.reconciler.mount] | Create a node under a parent, optionally before another node. |
| [`patch`][wybthon.reconciler.patch] | Update a mounted node to match a new one, keeping what it can. |
| [`unmount`][wybthon.reconciler.unmount] | Dispose a node's effects, and remove it from the page. |

None of them touches the DOM directly. They queue commands for the [kernel](kernel.md), which applies them in one batch. [Matching old and new](../concepts/vdom.md#matching-old-and-new) describes what `patch` keeps and what it rebuilds.

An error raised while mounting or updating goes to the nearest [`Errored`][wybthon.Errored] boundary.

## Reference

::: wybthon.reconciler

## Next steps

- [Concepts: Virtual DOM](../concepts/vdom.md)
- [Kernel](kernel.md): the commands and the backends that run them
- [VNode](vnode.md): the nodes these functions work on
