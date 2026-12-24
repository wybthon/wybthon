---
description: "Reference for wybthon.server: render components to an HTML string or a stream, with async data and response headers."
---

# `wybthon.server` { #wybthon.server }

`wybthon.server` turns components into HTML in ordinary Python. You need it only when you render from your own server: `wyb build` and [`wybthon.asgi`](asgi.md) call it for you. [Concepts: Server rendering](../concepts/server-rendering.md) explains the whole process.

```python
import asyncio

from wybthon import RequestEvent, component, html, http_header
from wybthon.server import render_to_stream


@component
def App():
    http_header("Cache-Control", "max-age=60")
    return html(t"<p>Hello from the server</p>")


async def main():
    event = RequestEvent(url="/")
    page = await render_to_stream(App(), event=event)
    print(event.response.status, event.response.header_items(), page)


asyncio.run(main())
```

| Name | Description |
| --- | --- |
| [`render_to_string`][wybthon.server.render_to_string] | `render_to_string(view, *, url=None, event=None)`: the HTML, right away. Async data isn't loaded, so `Loading` boundaries show their fallbacks. |
| [`render_to_stream`][wybthon.server.render_to_stream] | `render_to_stream(view, *, url=None, event=None, timeout=30.0)`: a [`RenderStream`][wybthon.server.RenderStream]. Await it for the complete HTML, or iterate it for chunks. |

- `view` is a node such as `App()`, or a function that returns one.
- `url` is the path and query string the router reads. If you pass both `url` and `event`, `url` wins.
- `event` is a [`RequestEvent`][wybthon.RequestEvent]. Read the status and headers from `event.response` after the render, or after a stream's first chunk.
- `timeout` is the longest wait for data, in seconds. Whatever isn't ready loads in the browser.
- A stream can be used once. Using it again raises a `RuntimeError`.

The output goes inside the mount element and ends with a `<script>` that carries the data. The browser's side is [`hydrate`][wybthon.hydrate].

## Reference

::: wybthon.server

## Next steps

- [Request](request.md): the event, status codes, headers, and cookies
- [`wybthon.asgi`](asgi.md): a ready-made server built on these functions
- [Concepts: Server rendering](../concepts/server-rendering.md)
