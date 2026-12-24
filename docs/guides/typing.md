---
description: Type-check Wybthon components, templates, lists, and stores with mypy or pyright, and check component tags with wyb check.
---

# Typing

Wybthon's API is fully typed, and mypy and pyright (including Pylance) understand it with no plugin. A component is checked like the function it is, so a misspelled prop is an error in your editor before it's an error in the browser.

## Component props

To a type checker, an `@component` is its own function, returning a [`Node`][wybthon.Node]. Every call is checked against the function's signature:

```python
from collections.abc import Callable

from wybthon import Node, component, create_signal, html


@component
def Greeting(
    name: str,
    copies: int = 1,
    on_wave: Callable[[], None] | None = None,
) -> Node:
    return html(t"<p onclick={on_wave}>{name * copies}</p>")


name, set_name = create_signal("Ada")
html(t"<div>{Greeting(name=name(), copies=2)}</div>")

Greeting(name=42)  # error: incompatible type "int"; expected "str"
Greeting()  # error: missing "name"
Greeting(name="Ada", typo=1)  # error: unexpected keyword "typo"
Greeting(name=name)  # error: an Accessor[str] isn't a str
```

- Inside the component, a parameter has its annotated type: `name` is a `str`.
- In a template, pass the value, `name=name()`. The checker sees a `str`, and Wybthon's compiler keeps the prop reactive.
- `Greeting(name=name)`, the last call above, works at run time, because reading the prop reads the accessor. Only the checker objects.

At run time, dev mode raises `TypeError` for unknown and missing props. It doesn't check a value's type.

### Callbacks and accessors

A parameter annotated `Callable[...]` holds the function the parent passed, and `on_wave()` calls it.

Reading any other parameter reads through an accessor (a signal or a memo) that the parent passed, so the component gets its current value. To receive the accessor itself, for example to hand it on, annotate the parameter as [`Accessor[T]`][wybthon.Accessor]:

```python
from wybthon import Accessor, For, Node, component, create_signal, html


def tag_row(tag: str) -> Node:
    return html(t"<li>{tag}</li>")


@component
def TagList(tags: Accessor[list[str]]) -> Node:
    return html(t"<ul>{For(tags, tag_row)}</ul>")


tags, set_tags = create_signal(["python", "wasm"])
html(t"<div>{TagList(tags=tags)}</div>")  # the accessor by name, not tags()
```

### Defaults, children, and `**rest`

| Parameter | Declare it as | What's checked |
| --- | --- | --- |
| Optional | `copies: int = 1` | The type, when it's passed |
| Mutable default | `tags: list[str] = prop(default_factory=list)` | The factory's result matches the annotation |
| Content | `children: Children = None` | [`Children`][wybthon.Children] is an alias of `Any`, so anything passes |
| Extra attributes | `**attrs: Any` | Nothing; any extra keyword is accepted |

Positional arguments bind in order, so `Card(html(t"<p>Hi</p>"))` passes the markup as `Card`'s first parameter. If that's `title: str`, the checker reports an incompatible type.

### Return types

Under `mypy --strict`, annotate components, and functions that return markup, with `-> Node`. That's the type of [`html(...)`][wybthon.html] and of every component call.

## Templates

Interpolations are ordinary Python expressions, so a checker reports an undefined name or a wrong attribute in one. The rest of the template is text to it:

| In a template | A type checker | [`wyb check`](#checking-tag-props-with-wyb-check) |
| --- | --- | --- |
| `{user().name}` | Checked | Checked |
| `{Card(title=user().name)}` | Checked, props included | Checked, props included |
| `<{Card} title={user().name}>...</{Card}>` | `user().name` is checked; the props aren't | Checked, props included |
| The HTML itself | Not checked | Malformed markup is an error |

`html` takes a template, so a plain string is a type error (and a `TypeError` at run time): `html("<p>Hello</p>")` is missing its `t`.

### Checking tag props with `wyb check`

`wyb check` runs mypy or pyright on your project and checks every component tag as if it were a call:

```bash
wyb check                                   # mypy, on the current directory
wyb check app tests --checker pyright
```

```text
app/pages.py:12: error: in <{Card}>: Unexpected keyword argument "bogus" for "Card"  [call-arg]
app/pages.py:14: error: in <{Card}>: Missing positional argument "title" in call to "Card"  [call-arg]
Found 2 errors
```

It reports the checker's other errors too, so it can replace a plain mypy or pyright run. Install the checker you use in the same environment. It exits with status 1 when there are errors, and 2 when the checker isn't installed or couldn't run.

Good to know:

- **Configuration.** It reads `mypy.ini`, `setup.cfg`, `pyproject.toml`, or `pyrightconfig.json` from the current directory, and skips `.venv`, `venv`, `dist`, `build`, `node_modules`, and hidden directories.
- **Attribute types.** A static attribute is a `str`, a bare one is `True`, an attribute that mixes text and interpolations is a `str`, and an `{expression}` has its own type. Content is passed as `children`, so a component that doesn't take any is reported.
- **Unannotated functions.** By default, mypy doesn't check the body of a function without annotations, so tags there aren't checked. Turn on `check_untyped_defs`, or `strict`.
- **Exceptions.** Tags of Wybthon's own components (`<{Show}>`, `<{Loading}>`), of contexts, and of undecorated functions that take a props dictionary aren't checked.

## Control flow

[`For`][wybthon.For] and [`Show`][wybthon.Show] infer their callbacks' argument types from the data. With `For`, the `keyed` strategy decides which arguments are accessors:

| Call | Callback arguments |
| --- | --- |
| `For(items, row)` | `(item: T, index: Accessor[int])` |
| `For(items, row, keyed=False)` | `(item: Accessor[T], index: int)` |
| `For(items, row, keyed=lambda item: ...)` | `(item: Accessor[T], index: Accessor[int])` |
| `Show(value, view)` | `(value: Accessor[T])`, or none |
| `Show(value, view, keyed=True)` | `(value: T)`, or none |
| `Repeat(count, row)` | `(index: int)` |

A `For` callback may leave out the index. In a `Show` callback, `None` is narrowed away, because the branch renders only when the value is truthy:

```python
from typing import TypedDict

from wybthon import Accessor, For, Node, Show, create_memo, create_signal, html


class User(TypedDict):
    id: int
    name: str


users, set_users = create_signal([User(id=1, name="Ada")])
first = create_memo(lambda: next(iter(users()), None))  # Memo[User | None]


def row(user: User, index: Accessor[int]) -> Node:
    return html(t"<li>{index() + 1}. {user['name']}</li>")


def welcome(user: Accessor[User]) -> Node:
    return html(t"<p>Welcome, {user()['name']}</p>")


html(t"<ul>{For(users(), row)}</ul>{Show(first(), welcome)}")

For(users, lambda user, index: html(t"<li>{user['nam']}</li>"))  # error: no key "nam"
```

The lambda's parameters are inferred, so the misspelled key is reported. In a template, pass the value (`For(users(), row)`); in Python code, pass the accessor (`For(users, row)`). Both check the same way. The children of `Switch` and `Match` aren't typed.

## Signals, memos, and actions { #accessors-setters-and-memos }

The types are inferred, so you rarely write them. When you pass one around, these are the names:

| Type | What it is |
| --- | --- |
| [`Accessor[T]`][wybthon.Accessor] | Anything you read by calling it: a signal's getter or a memo |
| [`Setter[T]`][wybthon.Setter] | A signal's setter, which takes a `T` or a function from `T` to `T` |
| [`Memo[T]`][wybthon.Memo] | What `create_memo` returns; an `async def` gives a `Memo` of the awaited type |

```python
from wybthon import Accessor, Memo, Setter, action, create_memo, create_signal

count, set_count = create_signal(0)
read: Accessor[int] = count
write: Setter[int] = set_count
doubled: Memo[int] = create_memo(lambda: count() * 2)


@action
async def save(name: str) -> int:
    return len(name)
```

An [`action`][wybthon.action] keeps its parameters and its result type. Calling an async one, such as `save("Ada")`, returns an `asyncio.Future[int]`.

When a signal's first value is narrower than its type, widen it with `typing.cast`, which both checkers follow: `create_signal(cast("User | None", None))`.

## Stores

A store has the type of its own data. `create_store(initial)` returns that type and a [`StoreSetter`][wybthon.StoreSetter] for it, so reads and draft edits are checked against your annotations:

```python
from dataclasses import dataclass, field

from wybthon import create_store


@dataclass
class Task:
    title: str
    done: bool = False


@dataclass
class Board:
    tasks: list[Task] = field(default_factory=list)


board, edit = create_store(Board([Task("Write docs")]))  # board: Board


def finish(draft: Board) -> None:
    draft.tasks[0].done = True
    draft.tasks.append(Task("Ship it"))


edit(finish)
edit(Board())  # replacement data works too
edit(finnish)  # error: undefined name
print(board.tasks[0].titel)  # error: no attribute "titel"
```

- **Dict stores.** Give the initial data a `TypedDict` type: `initial: Person = {"name": "Ada"}`, then `create_store(initial)`.
- **Empty lists.** Pass the item type to the constructor: `create_store(list[Person]())`.
- **Helpers.** [`snapshot`][wybthon.snapshot] and [`deep`][wybthon.deep] return the type they're given, and [`create_projection(fn, initial)`][wybthon.create_projection] has the type of `initial`.

!!! note "At run time, a store is a view"
    A dict store is a [`Store`][wybthon.Store] (a `Mapping`, not a `dict`), and a list store is a [`StoreList`][wybthon.StoreList] (a `Sequence`, not a `list`). A dataclass store passes `isinstance` for your dataclass. The annotations describe your data; nothing validates it when the program runs.

## Configuring the checker

No Wybthon-specific settings are needed. For full strictness:

```toml
[tool.mypy]
python_version = "3.14"
strict = true

[tool.pyright]
pythonVersion = "3.14"
typeCheckingMode = "strict"
```

## Next steps

- Read [Components](../concepts/components.md) for how props behave at run time.
- See [Stores](../concepts/stores.md) for dataclass, dict, and list stores.
- Put `wyb check` next to your tests: [Testing](testing.md).
