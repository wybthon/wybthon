---
description: API reference for wybthon.portal, whose Portal renders content into another element while keeping its signals and context.
---

# `wybthon.portal` { #wybthon.portal }

[`Portal`][wybthon.Portal] renders its content into another element, by default the page's `<body>`. Use it for dialogs, tooltips, and toasts that have to escape their parent's layout.

| Name | Description |
| --- | --- |
| [`Portal`][wybthon.Portal] | `Portal(children, *, mount="body")` |

- `children` is a node, a list of nodes, or a zero-argument function, which becomes a live region.
- `mount` is a CSS selector, an [`Element`][wybthon.Element], or a kernel node id. It's read once, and the target must already be on the page.

```python
from wybthon import Portal, Show, component, create_signal, html


@component
def App():
    is_open, set_open = create_signal(False)

    def toggle():
        set_open(lambda value: not value)

    dialog = Portal(
        html(t"""
          <div role="dialog" aria-label="Note">
            <p>I'm in #modal-root</p>
            <button onclick={toggle}>Close</button>
          </div>
        """),
        mount="#modal-root",
    )

    return html(t"""
      <div>
        <button onclick={toggle}>Open</button>
        {Show(is_open(), dialog)}
      </div>
    """)
```

- **Ownership.** The content belongs to the component that renders the portal. Context, signals, and error boundaries work as they do for content in place, and the content is removed with its owner.
- **Events.** Handlers inside a portal run wherever its target is, including `<body>`. An event bubbles through the target's ancestors on the page, so it doesn't reach the elements around the `Portal` call.
- **Server rendering.** A portal renders nothing on the server. Its content appears once the page has hydrated.

## Reference

::: wybthon.portal

## Next steps

- [Components](../concepts/components.md#portals): a portal you can run.
- [Flow](flow.md): `Show`, which decides when the portal is there.
- [DOM](dom.md): `Element` for the mount target.
