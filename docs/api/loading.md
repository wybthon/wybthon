---
description: "API reference for wybthon.loading: the Loading boundary for async data and Reveal for ordering several boundaries."
---

# `wybthon.loading` { #wybthon.loading }

[`Loading`][wybthon.Loading] shows a fallback until the async data read inside it has a first value. [`Reveal`][wybthon.Reveal] coordinates several of them. The [Async and loading guide](../concepts/async-loading.md) has running examples. Import both from `wybthon`.

| Name | Description |
| --- | --- |
| [`Loading`][wybthon.Loading] | `Loading(children, *, fallback=None, on=None)`. |
| [`Reveal`][wybthon.Reveal] | `Reveal(children, *, order="sequential", collapsed=False)`. |

```python
from wybthon import Loading, component, create_memo, html, is_pending


@component
def UserCard(user_id: int):
    async def load_user():
        return await fetch_json(f"/api/users/{user_id}")  # loads again when user_id changes

    user = create_memo(load_user)

    return html(t"""
      <{Loading} fallback={html(t"<p>Loading...</p>")}>
        <p>{user()["name"]} <span>{"Refreshing..." if is_pending(user) else ""}</span></p>
      </{Loading}>
    """)
```

## `Loading`

- `children` is a node, a function returning one, or a list of either.
- `fallback` is a node, a string, or a function returning one.
- `on` is an accessor or a list of accessors. The boundary waits for them even if the content never reads them. When one changes and starts a load inside the boundary, the fallback shows again. Wrap a prop in a function: `on=lambda: user_id`.

The content mounts at once and stays mounted out of sight while the fallback shows, so memos created in it start loading right away. A memo that already has a value doesn't bring the fallback back when it loads again; use [`is_pending`][wybthon.is_pending] for a hint.

## `Reveal`

| Argument | Effect |
| --- | --- |
| `order="sequential"` (default) | Boundaries appear in page order, each waiting for the ones before it. |
| `order="together"` | All appear at once, when the last is ready. |
| `order="natural"` | Each appears when its own data is ready. |
| `collapsed=True` | In a sequential group, only the next fallback shows. |

All of the content loads in parallel whatever the order. A `Reveal` inside another counts as one boundary in the outer order. Boundaries inside another `Loading` coordinate with that boundary instead.

```python
from wybthon import Loading, Reveal, html

view = Reveal(
    [
        Loading(Profile(), fallback=html(t"<p>Loading the profile...</p>")),
        Loading(Activity(), fallback=html(t"<p>Loading activity...</p>")),
    ],
    collapsed=True,
)
```

## Reference

::: wybthon.loading

## Next steps

- [Concepts: Async and loading](../concepts/async-loading.md)
- [`wybthon.error_boundary`](error_boundary.md): the failure side
- [`wybthon.lazy`](lazy.md): lazy components wait in the nearest `Loading`
- [Examples: Async fetch](../examples/fetch.md)
