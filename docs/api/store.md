---
description: "API reference for wybthon.store: create_store, drafts, projections, optimistic stores, reconcile, snapshot, and deep."
---

# `wybthon.store` { #wybthon.store }

A store wraps a dataclass instance, a dict, or a list. You read it like the data it holds, and edit it through a draft; each read subscribes to the exact field it touched. The [Stores guide](../concepts/stores.md) teaches the ideas with running examples. Import everything from `wybthon`.

| Name | Description |
| --- | --- |
| [`create_store`][wybthon.create_store] | `create_store(initial, seed=None, *, shallow=False)`: a `(view, setter)` pair. With a function as `initial`, the store is derived from what the function reads, starting from `seed`. |
| [`create_projection`][wybthon.create_projection] | `create_projection(fn, initial=None)`: a read-only store derived from tracked reads. `fn` returns data or edits a draft, and may be async or an async generator. |
| [`create_optimistic_store`][wybthon.create_optimistic_store] | `create_optimistic_store(source, initial=None)`: a store whose edits show at once and are removed when their [`action`][wybthon.action] ends. |
| [`reconcile`][wybthon.reconcile] | `reconcile(data, key="id")`: pass it to a setter to merge new data, keeping records that match by key. |
| [`snapshot`][wybthon.snapshot] | A plain, detached copy of a store or part of one, without tracking. |
| [`deep`][wybthon.deep] | The same copy, subscribed to everything inside it. |
| [`StoreSetter`][wybthon.StoreSetter] | What `create_store` returns for writing: call it with a draft callback, data, or `reconcile(...)`, or open a block with `.edit()`. |
| [`StoreObject`][wybthon.StoreObject] | The view of a dataclass: tracked attributes, plus the class's methods and properties. |
| [`Store`][wybthon.Store] | The view of a dict: a read-only `Mapping`. |
| [`StoreList`][wybthon.StoreList] | The view of a list: a read-only `Sequence`. |
| [`DraftExpiredError`][wybthon.DraftExpiredError] | Raised when a draft is used after its callback or block has ended. |

```python
from dataclasses import dataclass

from wybthon import create_store, flush, reconcile, snapshot


@dataclass
class Settings:
    theme: str = "light"
    tags: tuple[str, ...] = ()


settings, set_settings = create_store(Settings())

with set_settings.edit() as draft:  # several edits
    draft.theme = "dark"
    draft.tags = (*draft.tags, "beta")

flush()  # automatic in the browser
settings.theme  # "dark"

set_settings(lambda draft: setattr(draft, "theme", "light"))  # one edit
set_settings(reconcile({"theme": "dark", "tags": ("beta",)}))  # merge data
set_settings(Settings())  # replace the contents
snapshot(settings)  # a real Settings instance
```

## What a setter accepts

| Argument | Effect |
| --- | --- |
| A function returning `None` | Applies the edits it made to the draft. |
| A function returning data | Replaces the contents with that data. This is easy to do by accident with `pop`; see [Drafts](../concepts/stores.md#drafts). |
| A dict, a list, or a dataclass instance | Replaces the contents. |
| `reconcile(data)` | Merges the data into the contents. |

Edits are staged until the next flush. If the function raises, none of them apply. Writing a store inside a memo, a template expression, or an effect's compute function raises [`WriteInScopeError`][wybthon.WriteInScopeError] in dev mode. An `async def` callback raises `TypeError`.

## Reference

::: wybthon.store
    options:
      filters: ["!^_", "!^ListChange$"]

## Next steps

- [Concepts: Stores](../concepts/stores.md)
- [Guides: Typing](../guides/typing.md#stores): static types for stores
- [`For`](flow.md): render a store list
