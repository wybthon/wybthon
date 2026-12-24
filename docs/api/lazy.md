---
description: "API reference for wybthon.lazy: load components with lazy and other modules with lazy_module, only when they're needed."
---

# `wybthon.lazy` { #wybthon.lazy }

[`lazy`][wybthon.lazy] imports a component the first time it mounts, and [`lazy_module`][wybthon.lazy_module] imports any other module the first time you ask for it. On their own they delay the import; with a [`chunk`](#chunks), they also keep the code out of the first download. Import them from `wybthon`.

| Name | Description |
| --- | --- |
| [`lazy`][wybthon.lazy] | `lazy(loader, *, chunk=None)`: a component that loads on first mount. |
| [`LazyComponent`][wybthon.lazy.LazyComponent] | What `lazy` returns. `.preload()` starts the load early, and `.retry()` tries again after a failure. |
| [`lazy_module`][wybthon.lazy_module] | `lazy_module(loader, *, chunk=None)`: a module that loads on first use. |
| [`LazyModule`][wybthon.LazyModule] | What `lazy_module` returns. Call it for an awaitable of the module; `.preload()` starts the load early, and `.peek()` returns the module, or `None` if it hasn't loaded. |

## Lazy components

```python
from wybthon import Loading, component, html, lazy

Chart = lazy(lambda: ("app.chart", "Chart"))


@component
def Report():
    return html(t"""
      <{Loading} fallback={html(t"<p>Loading the chart...</p>")}>
        <{Chart} data={points()} />
      </{Loading}>
    """)
```

While the import runs, the nearest [`Loading`][wybthon.Loading] shows its fallback. Props and children are passed on to the loaded component, which stays loaded for every later mount.

The loader is a function without parameters, sync or async. It may return:

| Loader result | Component used |
| --- | --- |
| `("app.chart", "Chart")` | `Chart` from the module `app.chart` |
| `"app.chart"`, or an imported module | The module's `Page`, then `default`, then its first callable in alphabetical order, imports included. Name the component if it isn't called `Page`. |
| A component | That component |

An async loader can prepare first, for example by installing a package in Pyodide:

```python
async def load_chart():
    import micropip

    await micropip.install("app-charts")
    import app_charts

    return app_charts.Chart


Chart = lazy(load_chart)
```

If the load fails, the error goes to the nearest [`Errored`][wybthon.Errored] boundary and is kept. Resetting the boundary doesn't load again; `Chart.retry()` does, and the boundary recovers when it succeeds.

### Routes

Pass a lazy component to a [`Route`][wybthon.router.Route] to split the app by page. The import starts when the pointer rests on a link to the route, or when the link gets focus, so it's often done before the click. Call `.preload()` to start it at another moment.

```python
from wybthon import lazy
from wybthon.router import Route, create_router

router = create_router([Route("/about", lazy(lambda: "app.about"))])
```

The loaded component receives only the route props it declares: `params`, `search`, `data`, and `children`.

## Lazy modules

```python
from wybthon import lazy_module

parser = lazy_module(lambda: "app.parser")


async def import_file(text):
    module = await parser()  # imports on the first call, then reuses it
    return module.parse(text)
```

The loader returns a module, a module path, or an awaitable of either.

## Chunks

`chunk` names a build chunk to download before the loader runs, so the module isn't part of the first download: `lazy(lambda: "app.admin", chunk="admin")`. The build configuration lists the files in each chunk; see [Deployment](../guides/deployment.md#explicit-lazy-chunks).

## Reference

::: wybthon.lazy

## Next steps

- [Concepts: Async and loading](../concepts/async-loading.md#load-code-on-demand)
- [`wybthon.loading`](loading.md) and [`wybthon.error_boundary`](error_boundary.md)
- [Router](router.md): pages, links, and preloading
- [Guides: Performance](../guides/performance.md)
