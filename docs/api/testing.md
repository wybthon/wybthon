---
description: Reference for wybthon.testing, with render, Screen queries, fire, wait_for, connect_server, and the ASGI test client.
---

# `wybthon.testing` { #wybthon.testing }

`wybthon.testing` renders components in CPython, into an in-memory document, through the same renderer, scheduler, and event handling the browser uses. The queries follow Testing Library's conventions. For a walkthrough, read the [testing guide](../guides/testing.md).

```python
from wybthon import component, create_signal, html
from wybthon.testing import fire, render


@component
def Counter():
    count, set_count = create_signal(0)

    def increment():
        set_count(lambda n: n + 1)

    return html(t"<button onclick={increment}>Count: {count()}</button>")


def test_counter():
    screen = render(Counter())
    fire.click(screen.get_by_role("button"))
    assert screen.html() == "<button>Count: 1</button>"
```

| Name | Description |
| --- | --- |
| [`render`][wybthon.testing.render] | `render(view, *, strict=True)`: mount a view and return its `Screen`. With `strict=False`, errors no boundary handled are logged instead of raised. |
| [`Screen`][wybthon.testing.Screen] | Queries, plus `html()`, `text()`, `debug()`, and `unmount()`. As a context manager, it unmounts on exit. |
| [`fire`][wybthon.testing.fire] | Dispatch an event and flush the updates it causes. |
| [`cleanup`][wybthon.testing.cleanup] | Unmount every view that's still mounted. The pytest plugin does it after each test. |
| [`raise_unhandled`][wybthon.testing.raise_unhandled] | Raise the errors that no boundary handled. `render`, `fire`, and the pytest plugin call it for you. |
| [`reactive_scope`][wybthon.testing.reactive_scope] | A context manager that owns signals, memos, and effects created outside a component. |
| [`tick`][wybthon.testing.tick], [`wait_for`][wybthon.testing.wait_for] | Run ready async tasks and flush, once or until a condition holds. |
| [`connect_server`][wybthon.testing.connect_server] | A context manager that sends server function calls through their HTTP encoding and validation. |
| [`Client`][wybthon.testing.Client], [`ClientResponse`][wybthon.testing.ClientResponse] | Send requests to an ASGI app in-process, and read the responses. |
| [`TestNode`][wybthon.testing.TestNode], [`TestDocument`][wybthon.testing.TestDocument] | The in-memory DOM that views render into. |

## Queries

| Query | Finds | Variants |
| --- | --- | --- |
| `get_by_role(role, *, name=None)` | Elements by ARIA role and accessible name | `query_by_role`, `get_all_by_role` |
| `get_by_label_text(text)` | Form controls by their label | `query_by_label_text` |
| `get_by_text(text, *, exact=True)` | The innermost elements with that text | `query_by_text`, `get_all_by_text` |
| `get_by_test_id(test_id)` | Elements by `data-testid` | `query_by_test_id`, `get_all_by_test_id` |

`get_by_*` returns the one match, and raises `LookupError` when there's none or more than one. `query_by_*` returns `None` when there's no match. `get_all_by_*` returns a list, and raises when it would be empty. Text and names can be a string or a compiled regular expression.

## Events

`fire(node, event_type, **fields)` dispatches any event. Keyword fields use Python names (`shift_key=True`). The shortcuts:

| Call | Event |
| --- | --- |
| `fire.click(node, **fields)` | `click` |
| `fire.input(node, value)` | Sets the value, and then `input` |
| `fire.change(node, value=None, *, checked=None)` | Sets the value or the checked state, and then `change` |
| `fire.submit(form)` | `submit` |
| `fire.key_down(node, key, **fields)` | `keydown` |
| `fire.focus(node)`, `fire.blur(node)` | `focus`, `blur` |

## Reference

::: wybthon.testing

## Next steps

- [Testing guide](../guides/testing.md)
- [Events](events.md): what a handler receives
- [Full-stack apps](../concepts/full-stack.md): testing server functions and pages
