---
description: "Reference for wybthon.request: read the current request, and set the response's status, headers, and cookies."
---

# `wybthon.request` { #wybthon.request }

These functions connect a component or a server function to the HTTP request it's answering. They're all exported from `wybthon`. In the browser, `get_request_event` returns `None` and the others do nothing, so a component that calls them works on both sides.

```python
from wybthon import RequestEvent, component, get_request_event, html, http_header, http_status
from wybthon.server import render_to_string


@component
def Report():
    event = get_request_event()
    user = event.locals.get("user") if event else None
    if user is None:
        http_status(403)
        return html(t"<h1>Sign in to see this report</h1>")
    http_header("vary", "cookie")
    return html(t"<h1>Report for {user}</h1>")


event = RequestEvent(url="/report", locals={"user": "Ada"})
body = render_to_string(Report(), event=event)
event.response.status  # 200
event.response.header_items()  # [("vary", "cookie")]
```

| Function | Description |
| --- | --- |
| [`get_request_event`][wybthon.request.get_request_event] | The current [`RequestEvent`][wybthon.request.RequestEvent], or `None` in the browser. |
| [`http_status`][wybthon.request.http_status] | `http_status(code, text=None)`: set the status. |
| [`http_header`][wybthon.request.http_header] | `http_header(name, value, *, append=False)`: set a header, or add another value for it with `append=True`. |
| [`set_cookie`][wybthon.request.set_cookie] | `set_cookie(name, value, *, max_age=None, path="/", domain=None, secure=True, http_only=True, same_site="lax")`: set a cookie. `max_age=0` deletes it. |

| Class | Attributes |
| --- | --- |
| [`RequestEvent`][wybthon.request.RequestEvent] | `url`, `method`, `headers`, `cookies`, `request` (your framework's own request object), `locals` (a dictionary for your data), and `response`. |
| [`ResponseHead`][wybthon.request.ResponseHead] | `status`, `status_text`, `headers` (each name's list of values), `committed`, and `header_items()`, which gives one pair per value. |

What a component sets lasts as long as the part of the page that set it. If that part is replaced before the response goes out, for example by an error boundary's fallback, its status and headers are withdrawn. Once the response's head is sent, `committed` is true and later calls are ignored. See [Status codes and headers](../concepts/server-rendering.md#status-codes-and-headers).

In an [HTTP handler](../concepts/full-stack.md#http-handlers), set the status with [`respond(status=...)`][wybthon.respond] rather than `http_status`.

## Reference

::: wybthon.request

## Next steps

- [Server](server.md): the render functions that take an event
- [`wybthon.asgi`](asgi.md): the server that creates one for each request
- [Concepts: Server rendering](../concepts/server-rendering.md)
