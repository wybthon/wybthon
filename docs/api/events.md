---
description: API reference for wybthon.events, covering the DomEvent object, the event() listener options, and how handler names map to events.
---

# `wybthon.events` { #wybthon.events }

What an event handler receives, and how to set a listener's options. For how to write handlers, see [Events](../concepts/events.md).

| Name | Description |
| --- | --- |
| [`DomEvent`][wybthon.DomEvent] | The object a handler receives. |
| [`event`][wybthon.event] | `event(handler, *, capture=False, passive=False, once=False)`: attach a handler to the element itself, with the browser's listener options. |
| [`EventHandler`][wybthon.EventHandler] | What `event` returns: the handler and its options. |

```python
from wybthon import DomEvent, component, create_signal, event, html


@component
def TagInput():
    tags, set_tags = create_signal([])
    draft, set_draft = create_signal("")

    def edit(evt: DomEvent) -> None:
        set_draft(evt.target.value)

    def keydown(evt: DomEvent) -> None:
        if evt.key == "Enter" and draft():
            evt.prevent_default()
            set_tags(lambda old: [*old, draft()])
            set_draft("")

    def clear() -> None:  # no event needed
        set_tags([])

    return html(t"""
      <div>
        <input value={draft()} oninput={edit} onkeydown={keydown}>
        <button onclick={event(clear, once=True)}>Clear once</button>
        <ul>{[html(t"<li>{tag}</li>") for tag in tags()]}</ul>
      </div>
    """)
```

## `DomEvent` fields

`DomEvent` is built from a snapshot that arrives with the event, so its fields need no further calls to JavaScript.

| Field | Value |
| --- | --- |
| `type` | The event type, such as `"click"`. |
| `target` | The original target: `value`, `checked`, `selected_values`, `scroll_top`, `files`, and `element` (the browser's node). |
| `current_target` | The [`Element`][wybthon.Element] whose handler is running. |
| `key`, `code` | From a keyboard event, or `None`. |
| `alt_key`, `ctrl_key`, `meta_key`, `shift_key`, `is_composing` | `bool`. |
| `button`, `client_x`, `client_y` | From a mouse or pointer event, or `0`. |
| `detail` | The native event's `detail`, copied through JSON, or `None`. |
| `raw` | The native event, or `None` once dispatch is over. |

`prevent_default()` does nothing in a handler registered with `passive=True`. `target.element`, `target.files`, and `raw` cross into JavaScript when you read them.

## Handler names

| Where | Accepted names |
| --- | --- |
| An element in a template | `on<type>` is delegated, and `on:<type>` is a native listener on the element. Both are lowercase. `onClick` and `on_click` are errors. |
| A spread or [`h()`][wybthon.vnode.h] props | `on_<type>`, and `on_<type>_capture` for the capture phase. |
| A component tag | `onclick`, `onClick`, and `on:click` all become the `on_click` prop. |

- A handler takes the event if it has a positional parameter or `*args`. Otherwise, it's called with no arguments.
- In a template, a handler that's neither callable nor `None` raises `TypeError`.
- `onclick={make_handler(id)}` calls `make_handler` once, when the template is created. The compiler never defers a handler.
- An element has one handler per event type and phase.

## Dispatch

- A delegated type has one native listener on each root: every container passed to [`render`][wybthon.render] and every mounted [`Portal`][wybthon.Portal]'s target. All the handlers on an event's path run in one call into Python, followed by one flush.
- `focus`, `blur`, `mouseenter`, `mouseleave`, `pointerenter`, `pointerleave`, `scroll`, `load`, `error`, `invalid`, and `toggle` don't bubble, so their handlers are attached to the element, whichever form you write.
- `stop_propagation()` ends the walk up the delegated path and stops the native event. `prevent_default()` is applied when the dispatch returns.
- An `async def` handler runs as a task that belongs to the element. Replacing the handler or removing the element cancels it.
- An exception in a handler is logged, and the event continues to the next one.

## Reference

::: wybthon.events

## Next steps

- [Events](../concepts/events.md): the guide, with examples you can run.
- [VNode](vnode.md#prop-names-and-values): how prop names map in spreads and `h()`.
- [Testing](testing.md): fire events in ordinary Python.
- [Kernel](kernel.md): the listener commands and the dispatch payload.
