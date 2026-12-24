---
description: "Everything you can import from the top-level wybthon package, by area, and the modules you import by name."
---

# `wybthon` { #wybthon }

Most of what an app needs comes from one import:

```python
from wybthon import component, create_signal, html, render


@component
def Counter():
    count, set_count = create_signal(0)

    def increment():
        set_count(lambda n: n + 1)

    return html(t"<button onclick={increment}>Count: {count()}</button>")


render(Counter(), "#app")
```

## Names in the package

Each area links to its own page.

| Area | Names |
| --- | --- |
| [Templates](templates.md) | `html`, `TemplateError`, `Node` |
| [Components](component.md) | `component`, `Component`, `Children`, `prop`, `merge`, `omit`, `is_static`, `resolve_children`, `flatten`, `ChildrenAccessor` |
| [Signals, memos, and effects](reactivity.md) | `create_signal`, `create_memo`, `create_effect`, `create_deferred`, `create_tracked_effect`, `create_render_effect`, `untrack`, `flush`, `Accessor`, `Setter`, `Signal`, `Memo`, `is_equal`, `WriteInScopeError` |
| [Lifecycle and ownership](reactivity.md) | `on_settled`, `on_cleanup`, `on_flush`, `create_root`, `get_owner`, `run_with_owner`, `is_disposed`, `create_unique_id` |
| [Async and actions](reactivity.md) | `is_pending`, `latest`, `refresh`, `resolve`, `until`, `from_source`, `action`, `Action`, `affects`, `create_optimistic`, `NotReadyError`, `ServerError` |
| [Stores](store.md) | `create_store`, `create_projection`, `create_optimistic_store`, `reconcile`, `snapshot`, `deep`, `Store`, `StoreList`, `StoreObject`, `StoreSetter`, `DraftExpiredError` |
| [Flow control](flow.md) | `Show`, `For`, `Repeat`, `Switch`, `Match`, `dynamic`, `client_only` |
| Boundaries | [`Loading`, `Reveal`](loading.md), [`Errored`](error_boundary.md), [`Portal`](portal.md), [`lazy`, `lazy_module`, `LazyModule`](lazy.md) |
| [Context](context.md) | `create_context`, `use_context`, `Context`, `ContextNotFoundError` |
| DOM and events | [`Element`, `Ref`](dom.md), [`DomEvent`, `EventHandler`, `event`](events.md) |
| Rendering | [`render`, `hydrate`, `Root`](reconciler.md), [`is_server`, `is_hydrating`, `on_hydration_end`, `NoHydration`, `Hydration`](flow.md) |
| [Requests](request.md) | `get_request_event`, `http_status`, `http_header`, `set_cookie`, `RequestEvent`, `ResponseHead` |
| [Server functions](server_functions.md) | `server_function`, `ServerFunction`, `redirect`, `reload`, `respond`, `FormData`, `UploadedFile` |
| [Dev mode](warnings.md) | `is_dev_mode`, `set_dev_mode`, `WybthonWarning` |

## Modules to import by name

| Module | What it's for |
| --- | --- |
| [`wybthon.router`](router.md) | Routes, links, navigation, queries, and form actions |
| [`wybthon.forms`](forms.md) | Form state, bindings, and validators |
| [`wybthon.testing`](testing.md) | Rendering and querying components in tests |
| [`wybthon.server`](server.md) | Rendering to HTML |
| [`wybthon.asgi`](asgi.md) | Serving a full-stack app |
| [`wybthon.vnode`](vnode.md) | Building markup from code: `h`, `hole`, and `Fragment` |
| [`wybthon.reactivity`](reactivity.md) | A few lower-level reactive tools, such as `map_array` and `Owner` |
| [`wybthon.virtual`, `wybthon.scheduling`, `wybthon.diagnostics`](app-tools.md) | Long lists, slow work, and profiling |
| [`wybthon.compiler`](compiler.md) | Compiling templates in generated code |

## In the browser and in Python

Signals, stores, forms, and components are plain Python, so they run in an ordinary interpreter as well as in the browser. That's how tests and server rendering work. Only the DOM needs a browser: rendering into a page, using an [`Element`][wybthon.Element], and navigating with history. In tests, [`wybthon.testing`](testing.md) provides an in-memory DOM.

## Reference

::: wybthon

## Next steps

- [Getting started](../getting-started.md)
- [Concepts: Mental model](../concepts/mental-model.md)
- [Guides: Typing](../guides/typing.md)
