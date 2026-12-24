---
description: "Reference for wybthon.server_functions: async functions that run on the server, and the responses they can return."
---

# `wybthon.server_functions` { #wybthon.server_functions }

A server function is an `async def` that runs on the server wherever you call it from. Everything here can be imported from `wybthon`. [Concepts: Full-stack apps](../concepts/full-stack.md#server-functions) shows how the pieces fit together.

```python
from wybthon import redirect, server_function


@server_function
async def publish(post_id: int) -> None:
    from app.server.db import posts

    await posts.publish(post_id)
    raise redirect(f"/posts/{post_id}")
```

| Name | Description |
| --- | --- |
| [`server_function`][wybthon.server_function] | The decorator. `@server_function(method="GET")` declares a read, which doesn't refresh queries. |
| [`ServerFunction`][wybthon.ServerFunction] | What it returns. `id` is `module:qualname`, and `url` is the address the browser calls. |
| [`redirect`][wybthon.redirect] | `redirect(url, status=302, *, revalidate=None, headers=None)`: go to another page. |
| [`reload`][wybthon.reload] | `reload(*, revalidate=None, headers=None)`: refresh queries, and nothing else. |
| [`respond`][wybthon.respond] | `respond(value=None, *, status=200, headers=None, revalidate=None)`: return a value with a status and headers. |
| [`FormData`][wybthon.FormData], [`UploadedFile`][wybthon.UploadedFile] | What a [form action](../concepts/full-stack.md#form-actions) receives. |

You can return or raise `redirect`, `reload`, and `respond`. `revalidate` takes the query keys a call changed: `None` refreshes every query, and `""` refreshes none.

## Over HTTP

You rarely see the requests, but they help when you're reading a network log. A call posts `{"args": [...], "kwargs": {...}}` as JSON to `/_wyb/fn/<id>`, under the app's base path. A GET function sends its arguments in the query string. Every call has the header `x-wyb-fn: 1`, which other sites can't send. Only a form post works without it.

| Status | When | Body |
| --- | --- | --- |
| 200 | It returned a value. `respond` can change the status. | `{"ok": value}` |
| 200 | It redirected. | `{"redirect": url}` |
| 400 | An argument is missing, extra, or of the wrong type. | `{"error": {"type": ..., "message": ...}}` |
| 403 | The `x-wyb-fn` header is missing, or a form was posted from another site. | The same shape |
| 404 | There's no such function. | The same shape |
| 405 | The request used GET for a function called with POST, or the reverse. | The same shape |
| 500 | It raised an exception. | The same shape. In production, `message` is generic unless you raised a [`ServerError`][wybthon.ServerError]. |

Successful answers are sent with `cache-control: no-store`. A form that's posted without JavaScript gets a 303 redirect instead.

## Reference

::: wybthon.server_functions

## Next steps

- [Router](router.md): `query` and `form_action`, which build on server functions
- [Request](request.md): the request a server function is answering
- [Concepts: Full-stack apps](../concepts/full-stack.md)
