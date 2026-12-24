---
description: "Reference for wybthon.asgi: the ASGI application that serves a full-stack build, and its request and response types."
---

# `wybthon.asgi` { #wybthon.asgi }

`wybthon.asgi` serves a project built with `server = true`. It's what `wyb serve` runs, and it works with any ASGI server:

```bash
wyb build
WYBTHON_PROJECT=. uvicorn --factory wybthon.asgi:create_app
```

To configure it from Python, call [`create_app`][wybthon.asgi.create_app] yourself:

```python
from wybthon.asgi import create_app

app = create_app("/srv/my-app")
```

| Name | Description |
| --- | --- |
| [`create_app`][wybthon.asgi.create_app] | `create_app(project=None, *, dist=None, dev=False)`: the application. `project` defaults to `WYBTHON_PROJECT`, and then to the current directory. `dist` defaults to the project's `dist` directory. |
| [`App`][wybthon.asgi.App] | What `create_app` returns. |
| [`Request`][wybthon.asgi.Request] | `event.request` in middleware and handlers: `method`, `path`, `query`, `url`, `headers`, `body`, `scope`, `json()`, and `form()`. |
| [`Response`][wybthon.asgi.Response] | What middleware returns, and handlers can: `body`, `status`, `headers`, and `cookies`. |

## How a request is answered

The first match wins:

1. **A server function**, for a path under `_wyb/fn/`.
2. **A file from the build**, for GET and HEAD. Files with a hash in their name are cached for a year, and others are sent with `no-cache`.
3. **An HTTP handler**, if the route's module has one for the method. A browser asking for a page gets the page instead, when the module has both.
4. **A page**, prerendered or rendered now, and streamed as its data arrives. A URL that matches no route gets a 404 status.

[Middleware](../concepts/full-stack.md#middleware) wraps everything except files from the build. A request body over 10 MB gets a 413, a method that a page doesn't support gets a 405, and an exception in a handler gets a 500 and is logged.

## Reference

::: wybthon.asgi

## Next steps

- [Concepts: Full-stack apps](../concepts/full-stack.md)
- [Guides: Deployment](../guides/deployment.md)
- [Testing](testing.md): `Client` sends requests to an app without a network
