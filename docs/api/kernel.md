---
description: "Reference for wybthon.kernel: the batched DOM commands Python sends to JavaScript, and the in-memory backend for tests."
---

# `wybthon.kernel` { #wybthon.kernel }

The kernel is the one place where Wybthon touches the DOM. Python queues short commands, and `commit()` hands the whole queue to a small JavaScript program in a single call. [Concepts: Virtual DOM](../concepts/vdom.md) explains why.

You don't need this module to write an app. It's useful when you're working on Wybthon itself, or reading the command counts that [`profile`][wybthon.diagnostics.profile] reports. To test components, use [`wybthon.testing`](testing.md), which is built on it.

| Name | Description |
| --- | --- |
| [`commit`][wybthon.kernel.commit] | Send every queued command to the backend. Does nothing when the queue is empty. |
| [`BrowserBackend`][wybthon.kernel.BrowserBackend] | Runs the commands in the browser, through `_kernel.js`. It's created automatically. |
| [`PythonBackend`][wybthon.kernel.PythonBackend] | Runs the same commands on an in-memory document, for tests. |
| [`set_backend`][wybthon.kernel.set_backend] | Choose the backend. |
| [`reset`][wybthon.kernel.reset] | Clear the queue, the IDs, and the registered templates between tests, and optionally set a backend. |

```python
from wybthon import kernel

kernel.reset(kernel.PythonBackend(document))  # Any DOM-like document
kernel.html_templates = False  # Optional: build templates node by node
```

`kernel.stats()` returns the number of live nodes, templates, listeners, and roots, along with `hydration_mismatches`.

## Commands

A command is a JSON array that starts with a number for its kind. Python assigns each node an integer ID, so no browser objects cross between the two languages. A `null` anchor means "at the end".

### Create and place nodes

| Command | Fields | Effect |
| --- | --- | --- |
| `REGISTER_TPL` | `tpl_id, html, count, [text offsets], [[offset, event_type], ...], [addressed offsets], wrap` | Parse a template's skeleton once via `<template>`, and record its text slots, delegated listeners, and the node offsets Python addresses (all of them when the list is `null`). `wrap` is the SVG or MathML element to parse it in, or `null` |
| `CLONE` | `first_id, tpl_id, parent_id, anchor_id, *texts` | Clone the prototype, register the addressed nodes of a dense pre-order id block, fill the text slots, mark the delegated listeners, and insert before the anchor |
| `RELEASE_TPL` | `tpl_id` | Evict a native template prototype |
| `CREATE_ELEMENT` | `id, tag` | `document.createElement` |
| `CREATE_ELEMENT_NS` | `id, namespace, tag` | `document.createElementNS` (SVG, MathML) |
| `CREATE_TEXT` | `id, text` | `document.createTextNode` |
| `CREATE_COMMENT` | `id[, data]` | Comment marker (fragment and hole anchors); `Loading` boundaries carry a key in `data` during server rendering and hydration |
| `INSERT` | `parent_id, id, anchor_id` | `insertBefore` (a `null` anchor appends) |
| `MOVE_RANGE` | `parent_id, first_id, last_id, anchor_id` | Move a contiguous mounted range |

### Update nodes

| Command | Fields | Effect |
| --- | --- | --- |
| `SET_TEXT` | `id, text` | `nodeValue` assignment |
| `HOLE_TEXT` | `id, text` | Reuse a hole's placeholder as a visible text node; while hydrating, adopt the server's text in front of it instead |
| `SET_ATTR` | `id, name, value` | `setAttribute`, or `removeAttribute` when `value` is `null` |
| `SET_PROP` | `id, name, value` | DOM property assignment (`value`, `checked`, `selectedValues`, `innerHTML`) |
| `SET_STYLE` | `id, decls` | `style.setProperty` / `removeProperty` per kebab-case declaration |

### Remove nodes

| Command | Fields | Effect |
| --- | --- | --- |
| `DISPOSE` | `id` | Remove one node and release every registered node inside it |
| `DISPOSE_RANGE` | `first_id, last_id` | Remove a contiguous range of siblings and release every registered node inside it, walking the removed nodes natively |
| `RELEASE` | `[ids]` | Drop registry entries and listener sets (used for a disposed root's container) |

### Events

| Command | Fields | Effect |
| --- | --- | --- |
| `ROOT` / `UNROOT` | `id` | Start or stop delegating events from this container instead of `document` |
| `LISTEN` / `UNLISTEN` | `id, event_type[, options]` | Delegated bookkeeping for nodes outside a template, or a direct native listener with options; unlisten omits options |
| `INTERCEPT` | `event_type, on` | Send every event of this type to Python, even where no element has a handler for it. The router uses it to see link clicks and form submissions |

### Hydration

| Command | Fields | Effect |
| --- | --- | --- |
| `HYDRATE` | `root_id` | Start claiming server-rendered nodes under `root_id` |
| `CLAIM_TPL` | `first_id, tpl_id, parent_id, anchor_id, *hints, writes?` | Claim a server-rendered template instance: walk the template's skeleton against the server's nodes, register them under the IDs a `CLONE` would give them, and note where each slot's content starts. A hint is a text slot's text, or `0` when the slot holds nodes. `writes`, when present, are the instance's `SET_ATTR` and `SET_STYLE` commands, applied where they differ from the server's values; a `SET_STYLE` with a fourth field set replaces the server's whole style |
| `CLAIM_SLOT` | `parent_id, slot_id` | Point the parent's claim cursor at the server content of a claimed template's slot, before that content's own claims |
| `CLAIM_ELEMENT` | `id, parent_id, tag, namespace[, [[attr, value], ...]]` | Adopt the parent's next element, or create one in place on a mismatch. The list holds the element's static attributes |
| `CLAIM_TEXT` | `id, parent_id, text` | Adopt the next text node, splitting text the HTML parser merged; empty text is created |
| `CLAIM_COMMENT` | `id, parent_id, data` | Adopt the next comment; a keyed end marker (`/...`) resynchronizes by searching forward |
| `CLAIM_STATIC` | `parent_id, end_marker` | Keep the server nodes before the marker as static DOM (a [`NoHydration`][wybthon.NoHydration] region) |
| `HYDRATE_END` | none | Remove server nodes nobody claimed and stop claiming |

A template instance takes one `CLONE`, or one `CLAIM_TPL` when hydrating, which is why a table row costs a single command. The profiler names commands by number (`op_4` is `CLONE`). The numbers are the `OP_*` constants at the top of the module.

Events travel the other way. The kernel finds which elements on an event's path have handlers, and calls Python once with that list and a small JSON payload. See [Events](events.md).

## Reference

::: wybthon.kernel

## Next steps

- [Concepts: Virtual DOM](../concepts/vdom.md)
- [Reconciler](reconciler.md): what decides which commands to send
- [Testing](testing.md): the test renderer built on `PythonBackend`
