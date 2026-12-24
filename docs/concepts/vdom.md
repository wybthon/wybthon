---
description: "How Wybthon turns a change into DOM updates: compiled templates, batched commands, regions, matching, and keys."
---

# Virtual DOM

This page follows a change from the expression that reads it to the DOM. You don't need it to build an app. It's here for when you're chasing performance, building markup from code, or curious.

## Why there's a virtual DOM

Your Python runs in WebAssembly, and every call from there into the browser crosses a bridge that's slow compared with the call itself. A naive renderer would cross it thousands of times to build one table.

So Wybthon never touches the DOM directly. It writes short commands ("copy template 4", "set the text of node 17") to a list, and hands the whole list to a small JavaScript *kernel* in one crossing per update. The virtual DOM is the Python side's record of what's mounted, which it needs to work out those commands.

It isn't how Wybthon decides *what* to update. Signals do that: a change re-runs only the expressions that read it. Components never re-run, and the page is never compared as a whole.

You can count the commands an update sends:

```python live title="commands.py"
from wybthon import For, component, create_signal, flush, html, render
from wybthon.diagnostics import profile


@component
def Table():
    rows, set_rows = create_signal([])
    report, set_report = create_signal("Nothing sent yet.")

    def measure(change):
        with profile() as result:
            set_rows(change)
            flush()
        sent, crossings = result.counts["dom_ops"], result.counts["commits"]
        set_report(f"Commands sent: {sent}. Bridge crossings: {crossings}.")

    def fill():
        measure([f"Row {n}" for n in range(200)])

    def swap():
        measure(lambda old: old[-1:] + old[1:-1] + old[:1])

    def clear():
        measure([])

    def row(label, index):
        return html(t"<li>{label}</li>")

    return html(t"""
      <button onclick={fill}>Add 200 rows</button>
      <button onclick={swap}>Swap first and last</button>
      <button onclick={clear}>Clear</button>
      <p>{report()}</p>
      <ul>{For(rows(), row)}</ul>
    """)


render(Table(), "#app")
```

A row costs one command, its text included. Swapping two rows costs two, and clearing the list costs one, however long it is.

## Compiled templates

The [compiler](compiler.md) parses each [`html`][wybthon.html] template and splits it into two parts:

- **The skeleton** is the static HTML, with a placeholder where each expression goes. The browser parses it once, into a native `<template>`.
- **The slots** are the places your expressions fill: text, attributes, handlers, refs, and components.

Creating an instance is then one `CLONE` command that copies the skeleton. The command also carries the instance's first text values and marks which nodes have event handlers. Only the slots exist in Python, so a large template with three expressions costs about as much as a small one with three.

This is why the compiler rejects markup the browser would rearrange, such as a `<tr>` directly inside a `<table>`. Python and the kernel both count nodes to find a slot, so they have to agree on the structure.

### Where a template isn't cloned

Cloning is an optimization, and the result is the same without it. Wybthon builds a template node by node in a few cases:

- An SVG or MathML template with a name the HTML parser would change the case of, or one mounted inside an SVG that contains HTML tags such as `<div>`.
- A backend that can't parse HTML.

On the server, templates are written straight to HTML. During hydration, one command per instance adopts the server's nodes; see [Server rendering](server-rendering.md#hydration).

## Holes and bindings

Each reactive expression in a template gets a small computation of its own:

- In content, it's a **hole**: `<p>{count()}</p>`.
- In an attribute, it's a **binding**: `<p class={status()}>`.

When something it read changes, that computation runs again and updates its own node. Two expressions on the same element don't affect each other.

A hole can return text, markup, a list, or `None`. Text goes straight into the placeholder. Anything else is mounted in front of it. Components inside a hole survive when it runs again, as long as the new result matches the old one (see [Matching old and new](#matching-old-and-new)).

Expressions that turn out not to be reactive are free after the first run. If `{item.name}` read nothing reactive, Wybthon keeps the text and drops the computation.

## Regions

[`Show`][wybthon.Show], [`Switch`][wybthon.Switch], [`For`][wybthon.For], and [`Repeat`][wybthon.Repeat] aren't components. The renderer handles them directly:

- `Show` and `Switch` run one computation that picks a branch, and touch the DOM only when a different branch wins.
- `For` keeps one scope per row. When the list changes, it skips the unchanged start and end, spots swapped rows, and looks up what's left by key. Moved rows keep their DOM.

## Matching old and new

When a hole returns new markup, Wybthon compares it with what the hole showed before and keeps what it can:

| The new result is | What happens |
| --- | --- |
| The same node object | Nothing. |
| From the same template literal | Each slot is compared, and only changed values are written. |
| The same kind of region | Its new condition or list is passed in. Rows and branches keep their state. |
| The same component, with the same key | Its props are updated. Its body doesn't run again, and its state is kept. |
| The same `h()` element, with the same key | Its props and children are compared. |
| Anything else | The old markup is removed and the new markup is mounted in its place. |

Siblings are matched by identity, then by `key`, then by type and order. Reordering moves as few nodes as possible.

### Keys

A key says "this is the same item" when siblings can change order. In a template you rarely need one:

- For a list, use [`For`][wybthon.For], which matches rows by the items themselves.
- To start a component afresh when an ID changes, use a keyed `Show`:

    ```python
    html(t"<div>{Show(user_id(), lambda uid: Editor(user_id=uid), keyed=True)}</div>")
    ```

In an `h()` tree, pass `key` as a prop: `h(Editor, {"user_id": uid, "key": uid})`.

## Building markup from code

[Templates](templates.md) are the main way to write markup. When code decides the structure, such as a tree or a generated form, use [`h(tag, props, *children)`][wybthon.vnode.h]. The two mix freely.

```python live title="outline.py"
from wybthon import component, html, render
from wybthon.vnode import h

DOCS = {"Learn": {"Tutorial": {}, "Concepts": {"Signals": {}, "Templates": {}}}, "API": {}}


def outline(items):
    entries = []
    for name, children in items.items():
        nested = outline(children) if children else None
        entries.append(h("li", {}, name, nested))
    return h("ul", {"class": "outline"}, *entries)


@component
def Page():
    return html(t"<h2>Contents</h2>{outline(DOCS)}")


render(Page(), "#app")
```

The compiler doesn't rewrite `h()` calls, so their arguments are evaluated on the spot. To keep a value live, pass the signal itself or a lambda: `h("p", {}, count)`, not `h("p", {}, count())`. An `h()` element is created node by node, though still in one batch. The [`wybthon.vnode`](../api/vnode.md#prop-names-and-values) page lists how props are named and applied.

## Removing nodes

The kernel removes a range of siblings, and everything registered inside it, with one command. Python then disposes the scopes that lived there, which stops their computations and runs their cleanups. The memory is freed right away rather than waiting for Python's garbage collector.

## Events

Handlers don't attach a listener to each element. The kernel keeps one listener per event type on the container you rendered into. When an event fires, it finds the elements on the event's path that have handlers, and calls Python once with them. See [Events](events.md).

## The container

[`render(node, container)`][wybthon.render] mounts markup into a CSS selector or an [`Element`][wybthon.Element], and returns a [`Root`][wybthon.Root]. Rendering into the same container again updates what's there. `root.dispose()` removes the markup, stops its effects, and stops listening for events.

## The modules

| Module | Job |
| --- | --- |
| [`wybthon.compiler`](../api/compiler.md) | Rewrites templates and components before a module runs. |
| [`wybthon.templates`](../api/templates.md) | `html`, and creating and updating template instances. |
| [`wybthon.vnode`](../api/vnode.md) | `h`, `Fragment`, `hole`, and the node type itself. |
| [`wybthon.reconciler`](../api/reconciler.md) | Mounts, matches, and removes nodes. |
| [`wybthon.kernel`](../api/kernel.md) | The command list, the JavaScript kernel, and an in-memory backend for tests. |
| [`wybthon.events`](../api/events.md) | The Python half of event handling. |

Tests use the same commands as the browser. [`wybthon.testing`](../api/testing.md) applies them to an in-memory document.

## Next steps

- Read [The compiler](compiler.md) for what a template becomes in Python.
- Read [Performance](../guides/performance.md) for measuring and speeding up an app.
- Read the [RFCs](../rfcs/index.md) for how the design came about, and why.
