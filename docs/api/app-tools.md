---
description: Virtual lists, cooperative scheduling, runtime profiling, lazy chunks, and the functions behind wyb build.
---

# Application tools

Five small modules that most apps never import. None of them is re-exported from `wybthon`, so import each by name. The test renderer has [its own page](testing.md).

| Module | Use it to |
| --- | --- |
| [`wybthon.virtual`][wybthon.virtual] | Scroll through thousands of rows while mounting only the visible ones. |
| [`wybthon.scheduling`][wybthon.scheduling] | Spread CPU-heavy Python over many frames so the page stays responsive. |
| [`wybthon.diagnostics`][wybthon.diagnostics] | Count the work an update does and inspect the ownership graph. |
| [`wybthon.assets`][wybthon.assets] | Load a named chunk from a production build. |
| [`wybthon.build`][wybthon.build] | Create, build, and preview a project from Python instead of the `wyb` command. |

## Virtual lists { #wybthon.virtual }

[`VirtualFor`][wybthon.virtual.VirtualFor] is `For` for long lists with rows of one height. It disposes rows as they leave the window, so keep anything a row must remember in the store it reads from.

```python live title="ten_thousand_rows.py"
from wybthon import component, html, render
from wybthon.virtual import VirtualFor

WAVES = [f"Wave {n + 1}" for n in range(10_000)]


@component
def App():
    def row(wave, index):
        return html(t"<span>{wave}</span>")

    return VirtualFor(WAVES, row, height=160, row_height=32)


render(App(), "#app")
```

[`create_virtualizer`][wybthon.virtual.create_virtualizer] is the calculation without the markup, for when the container or the rows need markup of their own.

::: wybthon.virtual

## Scheduling { #wybthon.scheduling }

Python runs on the page's main thread, so a slow loop freezes scrolling and input. [`map_cooperative`][wybthon.scheduling.map_cooperative] does the same work in slices and lets the browser paint between them.

::: wybthon.scheduling

## Diagnostics { #wybthon.diagnostics }

Profiling is off until you ask for it. Wrap one operation in [`profile`][wybthon.diagnostics.profile] and compare the counts, not only the time: a number of computations is the same on every machine. [Performance](../guides/performance.md) shows it in use.

::: wybthon.diagnostics

## Chunks { #wybthon.assets }

`wyb build` can split modules into [named chunks](../guides/deployment.md). [`lazy`][wybthon.lazy] loads the chunk it needs by itself; call `load_chunk` only to fetch one ahead of time or outside a component.

::: wybthon.assets

## Building from Python { #wybthon.build }

These functions are what `wyb init`, `wyb build`, and `wyb preview` call. See [`wybthon.dev`](dev.md) for the command itself and [Deployment](../guides/deployment.md) for the configuration they read.

::: wybthon.build

## Next steps

- [Guides: Performance](../guides/performance.md)
- [Guides: Deployment](../guides/deployment.md)
- [`wybthon.dev`](dev.md): the `wyb` command
