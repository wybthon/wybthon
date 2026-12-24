---
description: API reference for wybthon.dom, covering Ref, which receives a mounted element, and Element, a wrapper around a DOM node.
---

# `wybthon.dom` { #wybthon.dom }

Access to real DOM nodes, for the things templates don't express. For when and how to use it, see [DOM interop](../concepts/dom.md).

| Name | Description |
| --- | --- |
| [`Ref`][wybthon.Ref] | Holds `.current`: an [`Element`][wybthon.Element] while the element is mounted, and `None` before and after. |
| [`Element`][wybthon.Element] | A wrapper around a DOM node. `.element` is the browser's own node. |

```python
from wybthon import Ref, component, html, on_settled


@component
def FancyInput(ref: Ref | None = None):
    local = Ref()

    def focus():
        local.current.element.focus()

    on_settled(focus)
    return html(t'<input type="text" ref={[local, ref]}>')
```

An element's `ref` accepts a `Ref`, a function that receives the `Element`, or a list of either. If the function returns a function, that one is called when the element is removed or gets a different ref.

There are four ways to make an `Element`:

| Call | Wraps |
| --- | --- |
| `Element("div")` | A new node |
| `Element("#app", existing=True)` | The first node that matches a selector |
| `Element(node=raw)` | A node from another API |
| `Element(node_id=42)` | A node Wybthon created, by its number; refs and events use this one |

Reading `.element`, `find`, `find_all`, `Element.query`, and `Element.query_all` send pending changes to the page first, so they see everything you've written so far in the current update.

## Reference

::: wybthon.dom

## Next steps

- [DOM interop](../concepts/dom.md): the guide, with examples you can run.
- [Events](events.md): `current_target` is an `Element`.
- [VNode](vnode.md#prop-names-and-values): how the `ref` prop and DOM properties behave.
