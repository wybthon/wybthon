---
description: Move from SolidJS to Wybthon with the differences that matter, translated components, and a full map of the Solid 2.0 API.
---

# Migrating from Solid

Wybthon follows SolidJS, down to the names. Components run once, signals update the exact spots that read them, owners clean up, and a compiler turns markup expressions into getters. If you know Solid 2.0, you mostly need the new spelling:

=== "Solid"

    ```tsx
    function Counter(props: { step?: number }) {
      const [count, setCount] = createSignal(0);
      const doubled = createMemo(() => count() * 2);

      return (
        <button onClick={() => setCount((n) => n + (props.step ?? 1))}>
          {count()} doubled is {doubled()}
        </button>
      );
    }
    ```

=== "Wybthon"

    ```python
    from wybthon import component, create_memo, create_signal, html


    @component
    def Counter(step: int = 1):
        count, set_count = create_signal(0)
        doubled = create_memo(lambda: count() * 2)

        def increment():
            set_count(lambda n: n + step)

        return html(t"""
          <button onclick={increment}>
            {count()} doubled is {doubled()}
          </button>
        """)
    ```

This guide maps from **Solid 2.0**, as of its release candidate 21. If you're coming from Solid 1.x, read [Coming from Solid 1.x](#coming-from-solid-1x) too.

## What's different

- **Props are parameters.** There's no `props` object. `title` is what `props.title` is in Solid, a tracked read of the parent's current value, so "destructuring" in the signature is safe. Reading one at the top level of the body (`label = title.upper()`) still reads once, and dev mode warns about it.
- **Callable props are declared.** Wybthon calls an accessor that a parent passes, so `count` and `count()` both arrive as a value. To receive a function itself, such as a callback or an accessor, annotate the parameter as callable: `on_save: Callable[[], None]` or `value: Accessor[int]`.
- **HTML names in markup.** Write `class`, `for`, and `onclick`. `on:click` is a native listener, as in Solid. `onClick` is a compile error.
- **No bare `lambda` in markup.** Python doesn't allow it. Name the handler, or put the lambda in parentheses.
- **Equality is `==`.** Signals and memos compare with [`is_equal`][wybthon.is_equal], which uses Python's `==`, not identity. Pass `equals=False` to always notify, or your own function.
- **Capitals matter in branches.** Markup and calls with a capitalized name are built only when their branch of `Show`, `Match`, `Loading`, or `Errored` appears, as in JSX. For a lowercase call, pass a function to delay it.
- **Refs hold a wrapper.** A ref gives you an [`Element`][wybthon.Element], and the DOM node is its `.element`.
- **Accessors have `.peek()`.** `count.peek()` is a short form of `untrack(count)`.
- **DOM changes are batched.** Python sends each flush's changes to JavaScript in one call. Your code can't tell, except that there's [a virtual DOM](../concepts/vdom.md) underneath.

Two of Solid 2.0's own rules surprise people who know 1.x, and apply here as well: a write isn't visible until the flush (`set_count(1)`, and then `count()` is still the old value), and writing a signal inside a memo or markup raises an error in dev mode.

## Markup

The compiler plays the role of Solid's JSX transform. An expression with a call, an attribute, or a subscript is dynamic, and so is a component parameter. Other names and constants are plain values.

| Solid | Wybthon |
| --- | --- |
| `<p>Hi, {name()}</p>` | `html(t"<p>Hi, {name()}</p>")` |
| `<Card title={user().name}>...</Card>` | `<{Card} title={user().name}>...</{Card}>`, or `{Card(title=user().name, children=...)}` |
| `onClick={save}`, `on:click={save}` | `onclick={save}`, `on:click={save}` |
| `onClick={() => save(id)}` | `onclick={(lambda: save(id))}`, with parentheses, or a named function |
| `<div {...attrs}>` | `<div {attrs}>` |
| `ref={el => ...}` | A callback ref: `ref={remember}` (or `ref={(lambda el: ...)}`), which receives an [`Element`][wybthon.Element] |
| `let el; <input ref={el} />` | `ref = Ref()` and `ref={ref}`; read `ref.current.element` in `on_settled` |
| `h(tag, props, ...children)` | [`h(tag, props, *children)`][wybthon.vnode.h] |

The tag form of a component is checked by [`wyb check`](typing.md#checking-tag-props-with-wyb-check), and the call form by any type checker. See [Templates](../concepts/templates.md).

## Components and props

=== "Solid"

    ```tsx
    interface CardProps extends ParentProps {
      title: string;
      body?: string;
      onClose?: () => void;
    }

    function Card(props: CardProps) {
      return (
        <section class="card">
          <h2>{props.title}</h2>
          <p>{props.body ?? "No details."}</p>
          {props.children}
          <button onClick={() => props.onClose?.()}>Close</button>
        </section>
      );
    }
    ```

=== "Wybthon"

    ```python
    from collections.abc import Callable

    from wybthon import Children, component, html


    @component
    def Card(
        title: str,
        body: str = "No details.",
        on_close: Callable[[], None] | None = None,
        children: Children = None,
    ):
        return html(t"""
          <section class="card">
            <h2>{title}</h2>
            <p>{body}</p>
            {children}
            <button onclick={on_close}>Close</button>
          </section>
        """)
    ```

| Solid | Wybthon |
| --- | --- |
| `interface CardProps`, `props: CardProps` | Parameters: `def Card(title: str, body: str = "")` |
| `props.title` | `title` |
| `ParentProps<T>` | A `children: Children = None` parameter ([`Children`][wybthon.Children]) |
| `const rest = omit(props, "label")` | A `**rest` parameter: `def Button(label: str, **rest: Any)` |
| `omit(props, ...keys)` | [`omit(attrs, *keys)`][wybthon.omit], on a dict or a `**rest` view |
| `omit(props, predicate)` | `omit(attrs, lambda key: ...)` |
| `merge(a, b)` | [`merge(a, b)`][wybthon.merge], over dicts and `**rest` views |
| `children(() => props.children)` | [`resolve_children(lambda: children)`][wybthon.resolve_children] |
| `children(...).toArray()` | `resolve_children(lambda: children).to_array()` |
| `flatten(children)` | [`flatten(children)`][wybthon.flatten] |
| `isStatic(props, "title")` | [`is_static(title)`][wybthon.is_static] |
| `createContext(default)` | [`create_context(default)`][wybthon.create_context] |
| `<Ctx value>` | `Ctx(value, *children)`: the context object is the provider |
| `useContext(Ctx)` | [`use_context(Ctx)`][wybthon.use_context] |
| `createUniqueId()` | [`create_unique_id()`][wybthon.create_unique_id] |

Components take no `key`. To remount one when a value changes, show it keyed on that value: `{Show(doc_id(), lambda current: Editor(doc_id=current), keyed=True)}`.

## Signals and effects

`create_effect` has Solid 2.0's two halves. `compute` is tracked and returns a value, and `apply` gets that value and the previous one, and can return a cleanup:

```python
from wybthon import create_effect, create_signal

count, set_count = create_signal(0)


def log(value: int, previous: int | None) -> None:
    print("count is", value)


create_effect(count, log)
```

| Solid | Wybthon |
| --- | --- |
| `createSignal(initial)` | [`create_signal(initial)`][wybthon.create_signal] |
| `createSignal(() => derived)` (function form) | `create_signal(lambda: derived())` |
| `createSignal(v, { ownedWrite: true })` | `create_signal(v, owned_write=True)` |
| `createMemo(fn, { equals })` | [`create_memo(fn, equals=...)`][wybthon.create_memo] |
| `isEqual(a, b)` | [`is_equal(a, b)`][wybthon.is_equal]: the default equality |
| `createEffect(compute, apply)` | [`create_effect(compute, apply)`][wybthon.create_effect] |
| `createEffect(fn)` (one function) | [`create_tracked_effect(fn)`][wybthon.create_tracked_effect] |
| `createRenderEffect(compute, apply)` | [`create_render_effect(compute, apply)`][wybthon.create_render_effect] |
| `createReaction(effect)` | [`create_reaction(effect)`][wybthon.reactivity.create_reaction] returns `track(fn)` |
| `onMount(fn)` | [`on_settled(fn)`][wybthon.on_settled] |
| `onFlush(fn)` | [`on_flush(fn)`][wybthon.on_flush] |
| `onCleanup(fn)` | [`on_cleanup(fn)`][wybthon.on_cleanup] |
| `batch(fn)` | Not needed: writes are always batched |
| `flush()`, `flush(fn)` | [`flush()`][wybthon.flush], `flush(fn)` |
| `untrack(fn)` | [`untrack(fn)`][wybthon.untrack], or `accessor.peek()` for a single read |
| `createRoot(dispose => ...)` | [`create_root(lambda dispose: ...)`][wybthon.create_root] |
| `getOwner()` / `runWithOwner(owner, fn)` | [`get_owner()`][wybthon.get_owner] / [`run_with_owner(owner, fn)`][wybthon.run_with_owner] |
| `isDisposed(owner)` | [`is_disposed(owner)`][wybthon.is_disposed] |
| `getObserver()` | [`get_observer()`][wybthon.reactivity.get_observer] |

## Async

Async memos, transitions, actions, and optimistic state behave as they do in Solid 2.0:

```python
from wybthon import Loading, component, create_memo, html, is_pending


@component
def Profile(user_id: str):
    async def load():
        from js import fetch

        response = await fetch(f"/api/users/{user_id}")
        return (await response.json()).to_py()

    user = create_memo(load)

    return Loading(
        html(t"<p class={'muted' if is_pending(user) else ''}>{user()['name']}</p>"),
        fallback=html(t"<p>Loading...</p>"),
    )
```

| Solid | Wybthon |
| --- | --- |
| `createMemo(async () => ...)` | `create_memo(async_fn)`: an `async def` body makes an async memo |
| `createMemo(fn, { loadingValue })` | `create_memo(fn, loading_value=...)` |
| `createDeferred(fn)` | [`create_deferred(fn)`][wybthon.create_deferred]: an async memo whose refetches never hold the rest of the UI |
| `isPending(fn)` | [`is_pending(fn)`][wybthon.is_pending] |
| `latest(fn)` | [`latest(fn)`][wybthon.latest] |
| `resolve(fn)` | [`await resolve(fn)`][wybthon.resolve] |
| `refresh(memo)` | [`await refresh(memo)`][wybthon.refresh] |
| `from(source)` | [`from_source(source)`][wybthon.from_source] (`from` is a Python keyword) |
| `action(fn)` | [`action(fn)`][wybthon.action], usable as `@action` |
| `createOptimistic(source)` | [`create_optimistic(source)`][wybthon.create_optimistic] |
| `affects(...)` | [`affects(...)`][wybthon.affects] |
| `until(pred)` | [`await until(pred)`][wybthon.until] |
| `TimeoutError` | `until(..., timeout=...)` raises the built-in `TimeoutError` |
| `NotReadyError` | [`NotReadyError`][wybthon.NotReadyError] |

## Stores

A store can start from a dict or a dataclass instance. A dataclass store reads as attributes (`state.items[0].title`), and a dict store with subscripts (`state["items"]`). Setters take a draft. A Python `lambda` can't assign, so use a `def` for that:

```python
from dataclasses import dataclass, field

from wybthon import create_store


@dataclass
class Cart:
    items: list[str] = field(default_factory=list)
    note: str = ""


cart, set_cart = create_store(Cart())


def add_gift_note(draft: Cart) -> None:
    draft.note = "It's a gift."


set_cart(add_gift_note)
set_cart(lambda draft: draft.items.append("Surf wax"))
```

| Solid | Wybthon |
| --- | --- |
| `createStore(initial)` (draft setter) | [`create_store(initial)`][wybthon.create_store], where `initial` is a dataclass instance, a dict, or a list |
| `reconcile(value, key)` | [`reconcile(value, key="id")`][wybthon.reconcile]; `key` may be a string, a function, or `None` |
| `createProjection(fn, initial)` | [`create_projection(fn, initial)`][wybthon.create_projection] |
| `createOptimisticStore(source)` | [`create_optimistic_store(source)`][wybthon.create_optimistic_store] |
| `unwrap(store)` | [`snapshot(store)`][wybthon.snapshot] |

`create_store(value, shallow=True)` makes only the top level reactive. See [Stores](../concepts/stores.md).

## Control flow

Call these in an interpolation, or write them as tags. `Match` is the exception, and is always a call:

```python
from wybthon import For, Show, create_signal, html

user, set_user = create_signal(None)
todos, set_todos = create_signal([])


def greeting(u):
    return html(t"<p>Hello, {u()['name']}</p>")


def row(todo, index):
    return html(t"<li>{index() + 1}. {todo['title']}</li>")


html(t"""
  <main>
    {Show(user(), greeting, fallback=html(t"<p>Sign in.</p>"))}
    <ul>{For(todos(), row)}</ul>
  </main>
""")
```

| Solid | Wybthon |
| --- | --- |
| `<Show when fallback>` | [`{Show(when, children, fallback=...)}`][wybthon.Show] |
| `<For each>` | [`{For(each, children)}`][wybthon.For] (keyed by identity) |
| `<For each keyed={fn}>` | `{For(each, children, keyed=lambda item: ...)}` |
| `<For each keyed={false}>` | `{For(each, children, keyed=False)}` |
| `<Repeat count>` | [`{Repeat(count, children)}`][wybthon.Repeat] |
| `<Switch>` / `<Match when>` | [`{Switch(...)}`][wybthon.Switch] / [`Match(when, children)`][wybthon.Match] |
| `<Loading fallback>` | [`Loading(children, fallback=...)`][wybthon.Loading] |
| `<Reveal order collapsed>` | [`Reveal(children, order=..., collapsed=...)`][wybthon.Reveal] |
| `<Errored fallback={(err, reset) => ...}>` | [`Errored(children, fallback=failed)`][wybthon.Errored], where `failed(err, reset)` reads `err()` |
| `<Portal mount>` | [`Portal(children, mount=...)`][wybthon.Portal] |
| `dynamic(source)` | [`dynamic(source)`][wybthon.dynamic], called like a component |
| `lazy(() => import(...))` | [`lazy(loader)`][wybthon.lazy] |
| `lazyModule(() => import(...))` | [`lazy_module(loader)`][wybthon.lazy_module]: a cached async import with `preload()` and `peek()` |
| `mapArray(list, fn, { fallback })` | [`map_array(list, fn, fallback=...)`][wybthon.reactivity.map_array] |
| `indexArray(list, fn)` | `map_array(list, fn, keyed=False)` |
| `repeat(count, fn, { from, fallback })` | [`repeat(count, fn, start=..., fallback=...)`][wybthon.reactivity.repeat] |

What a `For` callback receives depends on `keyed`, as in Solid 2.0:

| `keyed` | The callback receives |
| --- | --- |
| `True` (the default) | The item, and an accessor for the index |
| A function | Accessors for the item and the index |
| `False` | An accessor for the item, and the index |

Inside a template, `{For(todos(), row)}` stays live. In plain Python code, pass the accessor, `For(todos, row)`, because there's no expression for the compiler to wrap.

## Server rendering and server functions

| Solid | Wybthon |
| --- | --- |
| `renderToString(fn)` | [`render_to_string(view)`][wybthon.server.render_to_string] |
| `renderToStream(fn)` | [`render_to_stream(view)`][wybthon.server.render_to_stream]: iterate it for chunks |
| `await renderToStream(fn)` | `await render_to_stream(view)` returns the complete HTML |
| `hydrate(fn, el)` | [`hydrate(view, container)`][wybthon.hydrate] |
| `isServer` | [`is_server()`][wybthon.is_server] |
| `isHydrating()` | [`is_hydrating()`][wybthon.is_hydrating] |
| `onHydrationEnd(fn)` | [`on_hydration_end(fn)`][wybthon.on_hydration_end] |
| `<NoHydration>` | [`NoHydration(*children)`][wybthon.NoHydration] |
| `<Hydration>` | [`Hydration(*children)`][wybthon.Hydration], which only passes its children through |
| `clientOnly(() => import(...))` | [`client_only(children, fallback=...)`][wybthon.client_only] |
| `createMemo(fn, { ssrSource })` | `create_memo(fn, ssr_source=...)`, which takes `"server"`, `"hybrid"`, or `"client"` |
| `getRequestEvent()` | [`get_request_event()`][wybthon.get_request_event], in pages and server functions; set cookies with [`set_cookie`][wybthon.set_cookie] |
| `httpStatus(code)` | [`http_status(code)`][wybthon.http_status] |
| `httpHeader(name, value)` | [`http_header(name, value)`][wybthon.http_header] |
| `"use server"` (`@solidjs/web/server-functions`) | [`@server_function`][wybthon.server_function] on a module-level `async def` |
| `GET(fn)` | `@server_function(method="GET")` |
| `redirect`, `reload`, `respond` (`@solidjs/web`) | [`redirect`][wybthon.redirect], [`reload`][wybthon.reload], [`respond`][wybthon.respond]: raise or return them |

Three things about server functions differ from Solid's:

- **Arguments are validated** against the function's annotations, so annotate every parameter.
- **Single-flight mutations, live queries, and server components aren't implemented.** After a mutation, the browser refetches the queries it changed.
- **Error messages are hidden in production,** unless you raise [`ServerError`][wybthon.ServerError].

See [Full-stack apps](../concepts/full-stack.md) and [Server rendering](../concepts/server-rendering.md).

## Router

Solid Router 2.0 maps to [`wybthon.router`][wybthon.router]:

| Solid | Wybthon |
| --- | --- |
| `const Router = createRouter({ routes, base, preloadLinks })` | `router = create_router(routes, base=..., preload_links=True)` ([`create_router`][wybthon.router.create_router]) |
| `<Router>{props => <Layout>{props.children}</Layout>}</Router>` | `router(root=Layout)`, where `Layout` declares a `children` parameter |
| `{ path, component, children, preload }` | [`Route(path, component, children=[...], preload=...)`][wybthon.router.Route] |
| A route component's `props.params`, `props.data`, `props.children` | Parameters the route component declares: `params: dict[str, str]`, `search: SearchParams`, `data: Any`, `children: Children`; the router passes only the ones it declares |
| `fileRoutes(...)` from `@solidjs/router/fs` | [`file_routes("app.routes")`][wybthon.router.file_routes] |
| `<a href>` (router-handled) | `<a href>`, unchanged |
| `useLinkState(href)` | [`use_link_state(href)`][wybthon.router.use_link_state] |
| `useParams()`, `useSearchParams()`, `useLocation()` | [`use_params()`][wybthon.router.use_params], [`use_search_params()`][wybthon.router.use_search_params], [`use_location()`][wybthon.router.use_location] |
| `useRouteMatches()` | [`use_route_matches()`][wybthon.router.use_route_matches] |
| `usePreloadRoute()` | [`preload_route(href)`][wybthon.router.preload_route] |
| `useNavigate()` | [`navigate(path)`][wybthon.router.navigate] |
| `query(fn, "key")` | [`query(fn, "key")`][wybthon.router.query], or `@query` / `@query("key")` |
| `revalidate(key)` | [`revalidate(key)`][wybthon.router.revalidate]; a `Query` works as its key |
| `formAction(fn)`, `.with(...)` | [`form_action(fn)`][wybthon.router.form_action], `.bind(...)` (`with` is a Python keyword) |
| `.onSubmit(fn)`, `.onSettled(fn)` | `.on_submit(fn)`, `.on_settled(fn)` |
| `useSubmissions(action)` | [`use_submissions(action)`][wybthon.router.use_submissions] |
| Start mode (`solid({ start: true })`) | `server = true` in `wybthon.toml`; `wyb dev`, `wyb serve`, or [`wybthon.asgi`][wybthon.asgi] |

Router 2.0's typed `paths` have no counterpart, so write addresses as strings.

## Coming from Solid 1.x

Everything that Solid 2.0 removed is absent here too:

| Solid 1.x | Use |
| --- | --- |
| `createResource`, `createAsync` | An async `create_memo` |
| `Suspense`, `SuspenseList`, `ErrorBoundary` | `Loading`, `Reveal`, `Errored` |
| `useTransition` | Nothing to call; ask with `is_pending` |
| `createSelector` | A [projection](performance.md#change-less) |
| `produce`, path arguments to a store's setter | A draft: `set_store(lambda draft: ...)` |
| `createMutable` | `create_store`, with its setter |
| `splitProps`, `mergeProps` | A `**rest` parameter or `omit`, and `merge` |
| `Index` | `For(..., keyed=False)` |
| `on(deps, fn)` | `create_effect(compute, apply)`, whose first half names the dependencies |
| `createComputed` | `create_memo` |
| `renderToStringAsync` | `await render_to_stream(view)` |

## Next steps

- See what the compiler rewrites, exactly: [The compiler](../concepts/compiler.md).
- Learn the Python idioms: [Authoring patterns](authoring-patterns.md) and [Typing](typing.md).
- Browse the [API reference](../api/index.md).
