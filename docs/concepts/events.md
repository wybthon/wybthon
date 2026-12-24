---
description: Handle clicks, input, and keys in Wybthon, including the event object, async handlers, native listeners, and bubbling.
---

# Events

To handle an event, pass a function to an `on*` attribute: `onclick`, `oninput`, `onkeydown`, and so on. The names are the ones HTML uses.

```python live title="keys.py"
from wybthon import DomEvent, component, create_signal, html, render


@component
def Keys():
    last, set_last = create_signal("nothing yet")

    def pressed(event: DomEvent):
        set_last(event.key)

    def clear():
        set_last("nothing yet")

    return html(t"""
      <label>Type here <input onkeydown={pressed}></label>
      <p>Last key: <strong>{last()}</strong></p>
      <button onclick={clear}>Clear</button>
    """)


render(Keys(), "#app")
```

A handler can take the event, as `pressed` does, or no arguments, as `clear` does.

## Writing handlers

- **Pass the function; don't call it.** `onclick={clear}` is right, and `onclick={clear()}` runs `clear` while the template is being created. If the call returns something that isn't callable, Wybthon raises `TypeError`.
- **Give it a name.** An inline lambda needs parentheses, `onclick={(lambda: set_last(""))}`, because Python reads the `:` as a format spec.
- **Pass `None` for no handler.** `onclick={save if can_save else None}` is evaluated once, when the template is created. To turn a control off later, bind `disabled` instead.
- **Watch for optional parameters.** A handler with any positional parameter gets the event, even if the parameter has a default. For `def reload(force=False)`, `onclick={reload}` passes the event as `force`. Wrap a function like that in one that takes no arguments.

Handlers run untracked, so reading a signal in one doesn't subscribe to anything. When a handler returns, Wybthon applies everything it wrote in one update, before the browser paints. See [Staged writes and flush timing](reactivity.md#staged-writes-and-flush-timing).

If a handler raises, the error is logged to the console and the page keeps working. It doesn't go to an [`Errored`][wybthon.Errored] boundary; see [Error boundaries](error-boundaries.md#event-handlers-are-not-routed).

## The event object

A handler receives a [`DomEvent`][wybthon.DomEvent]:

| Attribute or method | What it is |
| --- | --- |
| `type` | The event's name, such as `"click"`. |
| `target` | The element the event happened on, with `value`, `checked`, `selected_values`, `scroll_top`, and `files`. The browser's own node is `target.element`. |
| `current_target` | The [`Element`][wybthon.Element] whose handler is running. |
| `key`, `code` | The key pressed, for keyboard events; otherwise `None`. |
| `alt_key`, `ctrl_key`, `meta_key`, `shift_key` | Which modifier keys were held. |
| `button`, `client_x`, `client_y` | The mouse button and the pointer's position. |
| `is_composing` | Whether an input method is still composing text. |
| `detail` | The event's `detail`, such as a custom event's data, copied through JSON. |
| `prevent_default()` | Stops the browser's own reaction. |
| `stop_propagation()` | Stops the event from reaching handlers on elements above. |
| `raw` | The browser's event object, for anything else. Read it before the handler returns or awaits. |

The fields come from a snapshot sent along with the event, so reading `event.target.value` costs no extra trip between Python and JavaScript. `target.files`, `target.element`, and `raw` reach into the browser.

Call `prevent_default()` when you take over something the browser would do, such as submitting a form:

```python
def submit(event: DomEvent):
    event.prevent_default()
    search(query())


html(t"<form onsubmit={submit}>...</form>")
```

## Bubbling

An event on an element also reaches the handlers on the elements around it, innermost first. `stop_propagation()` ends the trip:

```python live title="bubbling.py"
from wybthon import DomEvent, component, create_signal, html, render


@component
def Bubbling():
    stop, set_stop = create_signal(False)
    route, set_route = create_signal([])

    def toggle(event: DomEvent):
        set_stop(event.target.checked)

    def clicked_button(event: DomEvent):
        set_route(["button"])
        if stop():
            event.stop_propagation()

    def clicked_card():
        set_route(lambda names: [*names, "card"])

    return html(t"""
      <label><input type="checkbox" onchange={toggle}> Stop at the button</label>
      <div class="card" onclick={clicked_card}>
        <button onclick={clicked_button}>Click me</button>
      </div>
      <p>Handled by: {" then ".join(route())}</p>
    """)


render(Bubbling(), "#app")
```

Some events don't bubble, such as `focus`, `blur`, `mouseenter`, `mouseleave`, and `scroll`. Their handlers run only on the element itself. To hear about focus moving anywhere inside an element, use `onfocusin` and `onfocusout`, which do bubble.

Inside a [`Portal`][wybthon.Portal], events bubble through the elements around the portal's content on the page. They don't reach the component that rendered the portal.

## Async handlers

A handler can be an `async def` function. Wybthon runs it as a task, so there's nothing to schedule yourself:

```python live title="save.py"
import asyncio

from wybthon import component, create_signal, html, render


@component
def Save():
    status, set_status = create_signal("Not saved")

    async def save():
        set_status("Saving...")
        await asyncio.sleep(1)  # a slow server
        set_status("Saved")

    return html(t"""
      <button onclick={save} disabled={status() == "Saving..."}>Save</button>
      <span class="muted">{status()}</span>
    """)


render(Save(), "#app")
```

- The part before the first `await` runs right away, so call `prevent_default()` and `stop_propagation()` there. After an `await`, it's too late.
- The event's fields and `current_target` still work after an `await`. `raw` doesn't.
- Each event starts its own task. A second click doesn't cancel the first, which is why the example disables the button.
- Removing the element cancels its running handlers.

For a write that shows its result before the server confirms it, or that refreshes data on the page afterward, use an [`action`][wybthon.action].

## Listener options and native listeners

Wybthon doesn't attach `onclick` to the element. It attaches one listener to the container you rendered into and finds the right handlers when an event arrives there. This is **delegation**, and it keeps a table with thousands of handlers cheap. Two other forms attach a listener to the element itself:

- **`event(handler, ...)`** sets the browser's listener options:

    ```python
    from wybthon import event, html

    html(t"<button onclick={event(accept, once=True)}>Accept</button>")
    ```

    `once=True` removes the listener after one event. `capture=True` runs the handler on the way down, before the handlers inside the element. `passive=True` promises never to call `prevent_default()`, which can make scrolling smoother.

- **`on:name`** takes any event name, including a custom element's:

    ```python
    html(t"<date-picker on:date-change={pick}></date-picker>")
    ```

    Use it for events that don't bubble, such as a dialog's `on:close` or a video's `on:ended`.

A listener on the element runs as soon as the event gets there, before any delegated handler. If it calls `stop_propagation()`, the event never reaches the container, so no delegated handler runs.

An element takes one handler per event name. To run two functions, call both from one handler.

!!! note "Touch and wheel events"
    Browsers ignore `prevent_default()` in `touchstart`, `touchmove`, and `wheel` listeners attached to the page's body or document. If your app renders into the body, or the element is in a [`Portal`][wybthon.Portal] there, wrap the handler in [`event`][wybthon.event]. That attaches it to the element, where `prevent_default()` works.

## How handlers are spelled

| Where | Spelling |
| --- | --- |
| An element in a template | `onclick`, or `on:click` for a listener on the element. `onClick` and `on_click` are errors that name the right spelling. |
| A spread, or [`h()`][wybthon.vnode.h] props | `on_click`, or `on_click_capture` for the capture phase. |
| A component's callback parameter | `on_click`. On a component tag, `onclick`, `onClick`, and `on:click` all mean `on_click`. |

## Events on the window or document

Attributes only reach elements. To listen on `window` or `document`, or to use another browser API that takes a callback, add the listener in [`on_settled`][wybthon.on_settled] and return a function that removes it:

```python
from wybthon import component, create_signal, html, on_settled


@component
def WindowWidth():
    width, set_width = create_signal(0)

    def listen():
        from js import window
        from pyodide.ffi import create_proxy

        def measure(event=None):
            set_width(window.innerWidth)

        proxy = create_proxy(measure)
        window.addEventListener("resize", proxy)
        measure()

        def stop():
            window.removeEventListener("resize", proxy)
            proxy.destroy()

        return stop

    on_settled(listen)
    return html(t"<p>The window is {width()} pixels wide.</p>")
```

[`create_proxy`](https://pyodide.org/en/stable/usage/api/python-api/ffi.html#pyodide.ffi.create_proxy) keeps the function alive for as long as JavaScript holds it. A listener added this way receives the browser's event, not a `DomEvent`.

## Testing handlers

[`wybthon.testing`](../guides/testing.md#fire-events) renders into an in-memory DOM in ordinary Python. Its [`fire`][wybthon.testing.fire] helpers run your handlers and apply their updates before returning:

```python
from wybthon.testing import fire, render


def test_clear():
    with render(Keys()) as screen:
        fire.key_down(screen.get_by_label_text("Type here"), "a")
        assert screen.get_by_text("a")
        fire.click(screen.get_by_text("Clear"))
        assert screen.get_by_text("nothing yet")
```

## Under the hood

- Each render root and each mounted portal's target gets one native listener per event type in use. The last handler for a type to go away takes its listeners with it.
- When an event arrives, the JavaScript kernel collects the handlers on the event's path and calls into Python once, with the route and the event's fields as one JSON string.
- A compiled template declares its event types when it's registered, so cloning a row costs nothing extra for its handlers.

See [Virtual DOM](vdom.md) for the rest of the renderer.

## Next steps

- [Forms](forms.md): bind controls to state, validate, and submit.
- [DOM interop](dom.md): refs and the `Element` wrapper.
- [`events` API reference](../api/events.md): every field and option.
