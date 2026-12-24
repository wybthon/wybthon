---
description: Make a Wybthon app start fast and update little, with prerendering, lazy chunks, small bindings, projections, long lists, and profiling.
---

# Performance

Most of a Wybthon app's waiting happens before it starts, while the browser downloads and boots Python. After that, an update costs roughly what it changes. So work in this order: start faster, change less, and mount fewer rows.

## Start faster

On a first visit, starting Python takes most of a second even from a warm cache. Builds already avoid what they can: they start downloads while the page parses, ship compiled bytecode, trim the standard library, and restore a [memory snapshot](deployment.md#boot-snapshots) on later visits. The rest is up to you:

- **Prerender the pages people land on.** Their content shows at first paint, and the page becomes interactive once Python is ready. List routes under `prerender`, or render per request with `server = true`. See [Server rendering](../concepts/server-rendering.md).
- **Load rarely used code later.** Load a route or a heavy component with [`lazy`][wybthon.lazy], and move its files into [a chunk](deployment.md#explicit-lazy-chunks) so that the first visit doesn't download them.
- **Avoid Pyodide packages you don't need.** Each one is a download, and a build with `packages` or `wheels` can't use boot snapshots or the trimmed standard library.
- **Build with Python 3.14.** A build made with another version than the page's Python ships source, and the browser has to compile it. See [Bytecode](deployment.md#bytecode).

## Change less

**Read values where they're shown.** `<b title={role()}>{name()}</b>` is two bindings, and a change to `name` writes one text node.

**Use components, not functions, for pieces of a page.** `{UserCard(name=user().name)}` mounts once, and a new name updates the text that shows it. A plain function call, `{user_card(user())}`, is one expression, so all of it runs again when `user` changes.

**Keep the body of a component for setup.** It runs once, so expensive work there happens once. Put work that depends on a signal in a [`create_memo`][wybthon.create_memo], which runs when its inputs change and is shared by everything that reads it.

**Select rows with a projection.** If every row asks `selected() == seat`, every row runs again on each click. A projection notifies only the keys that changed:

```python live title="seats.py"
from wybthon import For, component, create_projection, create_signal, flush, html, render

SEATS = [f"{row}{number}" for row in "ABC" for number in range(1, 6)]


@component
def Seats(title: str, indexed: bool = False):
    selected, set_selected = create_signal("A1")
    is_selected = create_projection(lambda: {selected(): True})
    report, set_report = create_signal("Pick a seat.")
    runs = []

    def check(seat):
        runs.append(seat)
        return is_selected.get(seat) if indexed else selected() == seat

    def seat_button(seat):
        def pick():
            runs.clear()
            set_selected(seat)
            flush()  # apply the change now, to count its work
            set_report(f"{len(runs)} of {len(SEATS)} seats ran.")

        return html(t"<button onclick={pick}>{'✓ ' if check(seat) else ''}{seat}</button>")

    return html(t"""
      <h3>{title}</h3>
      <div>{For(lambda: SEATS, seat_button)}</div>
      <p>{report()}</p>
    """)


@component
def App():
    return html(t"""
      <{Seats} title="Every seat compares" />
      <{Seats} title="Every seat reads its own key" indexed />
    """)


render(App(), "#app")
```

`is_selected.get(key)` tracks that one key, and returns `None` when it's missing.

## Mount fewer rows

- **Virtualize long lists.** [`VirtualFor`][wybthon.virtual.VirtualFor] mounts only the rows in view, for rows of one height. There's a [live example with 10,000 rows](../api/app-tools.md#wybthon.virtual). Rows are disposed when they scroll away, so keep anything they must remember in a store.
- **Give [`For`][wybthon.For] a store's list, or a signal's.** Editing a store's list tells `For` exactly what changed. A list built on the spot, `{For([t for t in todos() if t.done], row)}`, has to be matched against the old one, which is fine for hundreds of rows and noticeable for many thousands.
- **Use [`Repeat`][wybthon.Repeat] for a number of slots.** Growing it mounts only the new ones.
- **Store large read-only data in a shallow store.** `create_store(response, shallow=True)` makes only the top level reactive, so a big API response stays plain data. Replace a value to change it.
- **Write rows as [`html`][wybthon.html] templates.** Each row is then one clone of a native template. Markup built with [`h`][wybthon.vnode.h] is created node by node.

A row that's a component costs about twice as much to mount as the same markup inline. That's rarely worth avoiding, but it can matter in a table with thousands of rows.

## Keep the page responsive

Python runs on the page's main thread, so a slow loop freezes scrolling and typing. [`map_cooperative`][wybthon.scheduling.map_cooperative] works through a list in short slices, and lets the browser respond in between:

```python
from wybthon import create_memo, create_signal
from wybthon.scheduling import map_cooperative

records, set_records = create_signal([3, 1, 2])


def score(record):
    return record**2


async def score_all():
    return await map_cooperative(records(), score, budget_ms=8)


scores = create_memo(score_all)
```

It can't interrupt a single slow call. Move that kind of work to a server or a web worker.

## Measure

Count the work an update does before you try to speed it up. Counts don't vary from run to run, so they also make good regression tests:

```python
from wybthon import create_signal, flush, html
from wybthon.diagnostics import profile
from wybthon.testing import render

count, set_count = create_signal(0)
render(html(t"<p>{count()}</p><p>{count() * 2}</p>"))

with profile() as measured:
    set_count(1)
    flush()

print(measured.as_dict())  # {'elapsed_ms': ..., 'computations': 2, 'commits': 1, 'dom_ops': 2, ...}
```

| Counter | Meaning |
| --- | --- |
| `computations` | Memos, effects, and markup expressions that ran |
| `dom_ops` | Commands sent to the page |
| `commits` | Trips from Python to JavaScript |
| `rows_created` | List rows mounted |
| `template_clones` | Templates mounted by cloning |

In a browser, `window.__WYB.timings` breaks down startup, and the browser's own profiler shows layout and paint, which often cost more than the Python that caused them. Measure a production build (`wyb build`, and then `wyb preview`), because dev mode does extra checks.

[`wybthon.diagnostics`][wybthon.diagnostics] can also show what's alive (`runtime_stats()`), what depends on what (`inspect_graph(owner)`), and which async work is holding an update back (`inspect_transitions()`).

## Under the hood

You don't need any of this to write a fast app, but it explains the costs:

- **One trip per flush.** A flush collects its DOM changes and sends them to JavaScript in one call, because crossing between Python and JavaScript is slow. See [Virtual DOM](../concepts/vdom.md).
- **Templates are cloned.** The [compiler](../concepts/compiler.md) prepares each template ahead of time. An instance is one command, plus one binding per expression that reads something reactive.
- **Static expressions are free after mount.** An expression that turns out to read nothing reactive leaves no binding behind, so a prop passed as a constant costs nothing to follow.
- **Hidden branches aren't built.** The content of a closed `Show`, an unmatched `Match`, or an unused fallback creates no nodes until it shows.
- **Moves are moves.** `For` keeps each row's nodes and state when the list is reordered, and moves the fewest nodes it can.
- **Garbage collection waits.** Python's cycle collector pauses during a mount or a flush, and catches up when the page is idle.

## Benchmarks

The repository measures the js-framework-benchmark table operations in a real browser and in plain CPython. [`benchmarks/README.md`](https://github.com/wybthon/wybthon/blob/main/benchmarks/README.md) explains how to run them and how to compare two checkouts, and [`benchmarks/results/`](https://github.com/wybthon/wybthon/tree/main/benchmarks/results) has recorded measurements with the hardware and versions they came from.

## Next steps

- Set up prerendering, chunks, and caching: [Deployment](deployment.md).
- See when expressions run, and why: [Reactivity](../concepts/reactivity.md).
- Find the tools on this page in the [application tools reference](../api/app-tools.md).
