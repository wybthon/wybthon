---
description: Keep nested data in a store, read it like ordinary Python objects, edit it through a draft, and update only the parts of the page that changed.
---

# Stores

A store holds nested data: a list of todos, a form's settings, a response from a server. You read it like ordinary Python objects and edit it through a **draft**. Each read subscribes to the exact field it touched, so changing one field of one row updates only what shows that field.

In this example, each row counts how many times its title has been read. Press a button and watch which counts move:

```python live title="rows.py"
from dataclasses import dataclass, field

from wybthon import For, component, create_store, html, render


@dataclass
class Board:
    name: str
    waxed: bool = False


@dataclass
class Quiver:
    boards: list[Board] = field(default_factory=list)


@component
def App():
    boards = [Board("Longboard"), Board("Fish"), Board("Foamie")]
    quiver, set_quiver = create_store(Quiver(boards))

    def add_mark():
        with set_quiver.edit() as draft:
            draft.boards[1].name += "!"

    def reverse():
        set_quiver(lambda draft: draft.boards.reverse())

    def row(board):
        reads = []

        def title():
            reads.append(board.name)
            return f"{board.name} (reads: {len(reads)})"

        return html(t"<li>{title()}</li>")

    return html(t"""
      <button onclick={add_mark}>Rename the second board</button>
      <button onclick={reverse}>Reverse</button>
      <ul>{For(quiver.boards, row)}</ul>
    """)


render(App(), "#app")
```

Renaming updates one row. Reversing moves the rows without reading any title again.

Use a store when data is nested or a list has rows that change on their own. For a single value, or a list you always replace whole, a [signal](primitives.md#create_signal) is enough.

## Creating a store

[`create_store`][wybthon.create_store] takes a dataclass instance, a dict, or a list, and returns a view and a setter:

```python
from dataclasses import dataclass, field

from wybthon import create_store, flush


@dataclass
class Todo:
    id: int
    title: str
    done: bool = False


@dataclass
class State:
    filter: str = "all"
    todos: list[Todo] = field(default_factory=list)


state, set_state = create_store(State(todos=[Todo(1, "Wax the board")]))

with set_state.edit() as draft:
    draft.todos.append(Todo(2, "Check the tide"))
    draft.todos[0].done = True

flush()  # automatic in the browser
state.todos[0].done  # True
len(state.todos)  # 2
```

The view has the type of the data you passed. Here `state` is a `State`, so your editor and type checker know `state.todos[0].title` without a plugin.

Nested dataclasses, dicts, and lists are reactive too. Anything else, including tuples, sets, and other objects, is stored as a plain value: replace it to change it, as in `draft.tags = (*draft.tags, "new")`.

The view is read-only, and the store owns the data you give it. Don't keep mutating the original object. The store never changes it either: a container is copied the first time an edit touches it.

### Dataclass stores

Read fields as attributes. The class's methods and properties work as well, and they read through the store, so a property is reactive wherever you use it:

```python
@dataclass
class Todo:
    id: int
    title: str
    done: bool = False

    @property
    def label(self) -> str:
        return f"{self.title} (done)" if self.done else self.title

    def toggle(self) -> None:
        self.done = not self.done
```

`{todo.label}` updates when either field changes, and a draft can call `draft.todos[0].toggle()`.

- `isinstance(state, State)` is `True`, but the view isn't a real instance. Call `asdict`, `replace`, and `fields` on [`snapshot(state)`](#plain-copies-with-snapshot-and-deep).
- Assigning a name the class doesn't declare raises `AttributeError`.
- A `functools.cached_property` is computed on every read, so it stays current.

### Dict and list stores

A dict store reads like a dict, and a list store like a list: subscripts, iteration, `len`, `in`, `.get()`, `.items()`, and so on.

```python
config, set_config = create_store({"theme": {"accent": "blue"}, "rows": []})
config["theme"]["accent"]  # "blue"
config.get("missing", "default")  # tracked: updates if the key appears
set_config(lambda draft: draft["rows"].append({"id": 1}))
```

A dict store has no attribute access, so a key named `items` never collides with the method. A missing key raises `KeyError`, and a missing index raises `IndexError`; `.get()` raises neither and still subscribes. For static types, annotate the data with a `TypedDict`, as in the [Typing guide](../guides/typing.md#stores).

## Drafts

A draft is a mutable view of the store. You can open one in two ways, and both apply all their edits together:

```python
# A block, good for several edits.
with set_state.edit() as draft:
    draft.filter = "all"
    draft.todos[0].title = "Wax both boards"

# A callback, good for one.
set_state(lambda draft: draft.todos.append(Todo(3, "Pack a towel")))
```

Everything you'd do to the plain data works: assignment, `del`, `append`, `insert`, `pop`, slices, `sort`, `reverse`, and `update`. List drafts add `move(start, target, count=1)`.

- **Edits are staged,** like signal writes. Reads outside the draft return the old data until the next [flush](reactivity.md#staged-writes-and-flush-timing).
- **Edits are all or nothing.** If the block or callback raises, the store stays as it was.
- **Drafts expire.** Using one after its block or callback ends raises `DraftExpiredError`.
- **Drafts are synchronous.** An `async def` callback raises `TypeError`. Await first, usually in an [`action`][wybthon.action], and then open the draft.

!!! warning "A callback's return value replaces the store"
    When a callback returns anything but `None`, that value becomes the store's new contents. `append` and `sort` return `None`, but `pop` and `setdefault` don't:

    ```python
    set_state(lambda draft: draft["items"].pop(0))  # wrong: also returns the popped item
    ```

    In a dict store whose items are dicts, this silently replaces the whole store with the popped item. In most other cases it raises an exception, usually `TypeError`, and changes nothing. Use an `edit()` block, which ignores return values, or `del draft["items"][0]` in a function.

### Replacing the contents

Pass data instead of a callback to replace everything: `set_state(State())` resets the store. A store's root keeps its type, so a `State` store accepts another `State` or a mapping with the same field names, and raises `TypeError` for a different dataclass.

## Rendering a store list

Pass a store list straight to [`For`][wybthon.For]:

```python
from wybthon import For, html


def row(todo, index):
    return html(t"<li>{index() + 1}. {todo.title}</li>")


view = html(t"<ol>{For(state.todos, row)}</ol>")
```

`For` learns from the store which rows were added, moved, or removed, so an append to a long list costs one row. `todo` is the row's own view: read its fields in the template to subscribe to them. A row with one parameter gets the item alone.

## Merging new data with `reconcile`

A server usually sends a whole new list, not a set of edits. Assigning it would replace every row. [`reconcile`][wybthon.reconcile] compares it with what's there, matches records by `id`, and changes only the fields that differ. Refresh, and only the wind that changed is read again:

```python live title="reconcile.py"
from wybthon import For, component, create_store, html, reconcile, render

REPORTS = [
    [{"id": 1, "spot": "Malibu", "wind": 8}, {"id": 2, "spot": "Pipeline", "wind": 12}],
    [{"id": 2, "spot": "Pipeline", "wind": 21}, {"id": 1, "spot": "Malibu", "wind": 8}],
]


@component
def Report():
    spots, set_spots = create_store(REPORTS[0])
    visits = []

    def refresh():
        visits.append(1)
        set_spots(reconcile(REPORTS[len(visits) % 2]))

    def row(spot):
        reads = []

        def wind():
            reads.append(spot["wind"])
            return f"{spot['wind']} knots (reads: {len(reads)})"

        return html(t"<li>{spot['spot']}: {wind()}</li>")

    return html(t"""
      <button onclick={refresh}>Refresh from the server</button>
      <ul>{For(spots, row)}</ul>
    """)


render(Report(), "#app")
```

- `key` names another identifying field, or is a function such as `key=lambda row: (row["kind"], row["id"])`. With `key=None`, nothing in a list matches, and every nested record is replaced.
- A dataclass store accepts a mapping, so `set_state(reconcile({"filter": "all", "todos": rows}))` merges decoded JSON into a `State`.
- Matched records keep their class. A *new* record in the data is stored as it arrives, so a new JSON object in a list of dataclasses stays a dict. Build the instances first, `[Todo(**row) for row in rows]`, when the list holds a dataclass.

## Plain copies with `snapshot` and `deep`

[`snapshot(value)`][wybthon.snapshot] returns ordinary data, detached from the store: real dataclass instances, dicts, and lists you can serialize or change freely. It doesn't subscribe to anything.

[`deep(value)`][wybthon.deep] returns the same copy and subscribes to everything inside it. Use it when an effect depends on a whole subtree:

```python
from wybthon import create_effect, deep

create_effect(lambda: state.todos[0].title, print)  # one field
create_effect(lambda: deep(state.todos), save_to_local_storage)  # any change to any todo
```

Lengths, membership, and the set of keys are tracked separately from the values, so an effect that reads `len(state.todos)` ignores a renamed todo.

## Derived stores

[`create_projection(fn, seed)`][wybthon.create_projection] builds a read-only store from other reactive values. The function returns data, which is reconciled by `id`, or edits the draft it receives. It can be `async def`, or an async generator that yields updates.

```python
from wybthon import create_projection, is_pending, refresh


async def load_user():
    return await fetch_user(user_id())


user = create_projection(load_user, {"name": ""})
```

An async projection behaves like an [async memo](async-loading.md#async-memos): read `user["name"]` inside [`Loading`][wybthon.Loading], check `is_pending(lambda: user["name"])`, and reload with `await refresh(user)`. If it fails, the error surfaces where it's read, for [`Errored`][wybthon.Errored] to catch.

A projection is also the efficient way to mark a selected row; see [Selection](primitives.md#selection-with-create_projection). To derive a store and keep a setter for it, call `create_store(fn, seed)`.

## Optimistic stores

[`create_optimistic_store`][wybthon.create_optimistic_store] shows an edit before the server confirms it, and takes it back when the action finishes. [Async and loading](async-loading.md#actions-and-optimistic-state) covers it with a running example.

## Shallow stores

`create_store(initial, shallow=True)` makes only the top level reactive. Nested values are stored and returned as they are:

```python
config, set_config = create_store({"theme": {"accent": "blue"}}, shallow=True)
set_config(lambda draft: draft.update(theme={"accent": "red"}))
```

Use it for large values you always replace whole. Changing a nested value in place notifies nobody.

You don't need it for speed at creation: a regular store wraps each nested container the first time something reads it, so creating one costs the same for 10 rows or 10,000.

## Next steps

- Share a store with a subtree through [Context](context.md).
- Save edits with [Actions and optimistic state](async-loading.md#actions-and-optimistic-state).
- Add static types with the [Typing guide](../guides/typing.md#stores).
- Browse the [`wybthon.store`](../api/store.md) API reference.
