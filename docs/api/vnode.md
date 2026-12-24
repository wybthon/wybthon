---
description: "Reference for wybthon.vnode: build markup from code with h(), and how it names and applies attributes and properties."
---

# `wybthon.vnode` { #wybthon.vnode }

`wybthon.vnode` builds markup with function calls instead of a template. Most markup is better as an [`html`][wybthon.html] template. Use [`h`][wybthon.vnode.h] when code decides the structure: a tree of unknown depth, a form generated from data, or a tag chosen at run time.

```python
from wybthon import create_signal, html
from wybthon.vnode import Fragment, h, hole

name, set_name = create_signal("Ada")


def field(label, kind):
    return h("label", {}, label, h("input", {"type": kind}))


view = h(
    "section",
    {"class": "card", "data_testid": "profile"},
    h("h1", {}, "Hello, ", name),  # A signal stays live.
    hole(lambda: f"{len(name())} letters"),  # So does a function.
    [field(label, kind) for label, kind in [("Email", "email"), ("Age", "number")]],
    html(t"<p>Templates mix in: {name()}</p>"),
)
```

| Name | Description |
| --- | --- |
| [`h`][wybthon.vnode.h] | `h(tag, props, *children)`: an element, or a component if `tag` is one. |
| [`Fragment`][wybthon.vnode.Fragment] | `Fragment(*children)`: several nodes with no element around them. |
| [`hole`][wybthon.vnode.hole] | `hole(fn, *, key=None)`: a reactive expression, spelled out. A plain function in a child position means the same. |
| [`VNode`][wybthon.vnode.VNode] | What all of these return, `html` included: `tag`, `props`, `children`, and `key`. |

## Staying reactive

The compiler rewrites templates, not `h()` calls, so Python evaluates every argument on the spot. Pass the signal (`name`) or a function (`lambda: name().upper()`), not `name()`.

Children can be strings, numbers, nodes, lists, or reactive expressions. `None`, `True`, and `False` render nothing. A bare t-string raises a `TypeError`; pass it to `html` first.

A `key` prop identifies a node among its siblings. When it changes, the node or component is built again from scratch.

`h("ul", {})[h("li", {}, "One"), h("li", {}, "Two")]` is another way to write the children.

## Prop names and values

`h()` accepts HTML names and Python-friendly ones. So does a spread in a template (`<input {attrs}>`).

| You write | It becomes |
| --- | --- |
| `class_` | `class` |
| `html_for` or `for_` | `for` |
| `aria_label`, `data_testid` | `aria-label`, `data-testid` |
| `on_click`, `on_input` | A [delegated event handler](events.md). The `on_` prefix is required: `onclick` and `onClick` aren't handlers here. |

How values are applied:

| Prop | Value | Effect |
| --- | --- | --- |
| Any attribute | `None` or `False` | The attribute is removed. |
| Any attribute | `True` | Boolean attributes such as `disabled` are added, and others get `"true"`. |
| Any attribute | Anything else | It's converted to a string. |
| `class` | A list or a dictionary | Joins the true entries, or the keys with true values. |
| `style` | A dictionary | Keys can be `background_color`, `backgroundColor`, or `background-color`. `None` or `False` removes one. |
| `dataset` | A dictionary | Each entry becomes a `data-*` attribute. |
| `value`, `checked`, `selected_values`, `inner_html` | | Set as DOM properties. `value` and `checked` are set again whenever the element is updated, so they win over what the user typed. |
| `ref` | A [`Ref`][wybthon.Ref], a function, or a list of them | Receives the [`Element`][wybthon.Element] when it mounts. |
| `key`, `children` | | Never written to the page. |

A signal, or a function that takes no arguments, makes that one prop reactive. That includes values inside a `class` or `style` dictionary.

Elements inside an `<svg>` are created as SVG automatically.

## Reference

::: wybthon.vnode

## Next steps

- [Concepts: Virtual DOM](../concepts/vdom.md): what happens to a node after you return it
- [Concepts: Templates](../concepts/templates.md): the main way to write markup
- [Events](events.md) and [DOM](dom.md): handlers, `Element`, and `Ref`
