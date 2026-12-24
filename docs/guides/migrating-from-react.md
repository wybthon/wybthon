---
description: Move from React to Wybthon with a side-by-side table of hooks and JSX, worked translations, and the habits to change.
---

# Migrating from React

Wybthon looks a lot like React: components are functions, markup sits next to logic, and data flows down through props. One thing is different, and most of this page follows from it. **A component's body runs once**, when the component mounts. After that, only the expressions in its markup run again.

Click the button and watch the console. The body prints once, and the count still updates:

```python live title="counter.py"
from wybthon import component, create_memo, create_signal, html, render


@component
def Counter(step: int = 1):
    count, set_count = create_signal(0)
    doubled = create_memo(lambda: count() * 2)
    print("The body ran.")

    def increment():
        set_count(lambda n: n + step)

    return html(t"""
      <button onclick={increment}>Add {step}</button>
      <p>{count()} doubled is {doubled()}.</p>
    """)


render(Counter(step=3), "#app")
```

`count` is a function, and calling it in the markup is what subscribes that spot to it. So there are no dependency arrays, no rules of hooks, and nothing to memoize for the sake of identity.

## Find the equivalent

### Hooks and components

| React | Wybthon |
| --- | --- |
| `const [n, setN] = useState(0)` | `n, set_n = create_signal(0)`, and read it with `n()` |
| `useMemo(() => ..., deps)` | [`create_memo(fn)`][wybthon.create_memo], with no dependency list |
| `useEffect(fn, deps)` | [`create_effect(compute, apply)`][wybthon.create_effect], or [`on_settled(fn)`][wybthon.on_settled] for `[]` |
| `useReducer` | A [`create_store`][wybthon.create_store], or a signal and plain functions |
| `useContext(Theme)`, `<Theme.Provider value={v}>` | [`use_context(Theme)`][wybthon.use_context], `Theme(v, children)` |
| `useRef(null)` for an element | [`Ref()`][wybthon.Ref] |
| `useRef(value)` for a mutable value | A plain variable in the body, with `nonlocal` |
| `useId()` | [`create_unique_id()`][wybthon.create_unique_id] |
| `useCallback`, `React.memo` | Nothing. The body runs once, so functions keep their identity. |
| `useTransition`, `isPending` | Built in. Ask with [`is_pending(memo)`][wybthon.is_pending]. |
| `useOptimistic` | [`create_optimistic`][wybthon.create_optimistic] inside an [`action`][wybthon.action] |
| `use(promise)` | An async [`create_memo`][wybthon.create_memo], read like any other |
| `<Suspense fallback>` | [`Loading(children, fallback=...)`][wybthon.Loading] |
| An error boundary class | [`Errored(children, fallback=...)`][wybthon.Errored] |
| `lazy(() => import("./Chart"))` | [`lazy(lambda: ("app.chart", "Chart"))`][wybthon.lazy] |
| `createPortal(children, node)` | [`Portal(children, mount=node)`][wybthon.Portal] |

### JSX

| React | Wybthon |
| --- | --- |
| `className`, `htmlFor`, `onClick` | `class`, `for`, `onclick` |
| `` {`Count: ${count}`} `` | `Count: {count()}` |
| `<Card title="Hi">...</Card>` | `<{Card} title="Hi">...</{Card}>`, or `{Card(title="Hi")[...]}` |
| `<input {...attrs} />` | `<input {attrs}>` |
| `onClick={() => save(id)}` | `onclick={(lambda: save(id))}`, with parentheses, or a named function |
| `{ready && <Panel />}`, `{a ? <A /> : <B />}` | [`{Show(ready(), Panel())}`][wybthon.Show], `{Show(a(), A(), fallback=B())}` |
| A chain of ternaries, `switch` | [`Switch`][wybthon.Switch] and [`Match`][wybthon.Match] |
| `items.map(item => <Row key={item.id} />)` | [`{For(items(), row)}`][wybthon.For] |
| `<Editor key={docId} />` to reset state | `{Show(doc_id(), lambda current: Editor(doc_id=current), keyed=True)}` |
| `onChange` on a text field | `oninput`. In HTML, `change` fires when the field loses focus. |

## Props

Destructured props become parameters. Defaults, types, and rest props carry over:

=== "React"

    ```tsx
    type Props = {
      name: string;
      excited?: boolean;
      onWave?: () => void;
    };

    function Greet({ name, excited = false, onWave, ...rest }: Props) {
      return (
        <p onClick={onWave} {...rest}>
          Hello, {name}{excited ? "!" : "."}
        </p>
      );
    }
    ```

=== "Wybthon"

    ```python
    from collections.abc import Callable
    from typing import Any

    from wybthon import component, html


    @component
    def Greet(
        name: str,
        excited: bool = False,
        on_wave: Callable[[], None] | None = None,
        **rest: Any,
    ):
        return html(t"""
          <p onclick={on_wave} {rest}>
            Hello, {name}{"!" if excited else "."}
          </p>
        """)
    ```

A parameter always gives the parent's current value, so `{name}` updates when the parent's data changes, even though the body doesn't run again. That's also why the place you read it matters:

```python
from wybthon import component, create_memo, html


@component
def Badge(name: str):
    frozen = name.upper()  # runs once: never updates
    label = create_memo(lambda: name.upper())  # updates

    return html(t"<b title={name.title()}>{label()}</b>")  # both update
```

In dev mode, the `frozen` line logs a warning. Parameters are read-only, so assign a derived value to a new name.

## State

A write is applied when the event handler finishes, as in React. To build on the latest value, pass a function: `set_count(lambda n: n + 1)`.

For nested data, you don't copy to update. A store's setter hands you a draft, much like Immer, and only the parts of the page that read what you changed update:

```python live title="todos.py"
from wybthon import For, Show, component, create_store, html, render


@component
def Todos():
    store, set_store = create_store(
        {
            "todos": [
                {"id": 1, "text": "Learn signals", "done": True},
                {"id": 2, "text": "Port a component", "done": False},
            ]
        }
    )

    def row(todo):
        def toggle():
            def edit(draft):
                target = next(t for t in draft["todos"] if t["id"] == todo["id"])
                target["done"] = not target["done"]

            set_store(edit)

        return html(t"""
          <li>
            <label class={"done" if todo["done"] else ""}>
              <input type="checkbox" checked={todo["done"]} onchange={toggle}> {todo["text"]}
            </label>
          </li>
        """)

    all_done = html(t"<p class='success'>All done!</p>")
    return html(t"""
      <ul>{For(store["todos"], row)}</ul>
      {Show(all(t["done"] for t in store["todos"]), all_done)}
    """)


render(Todos(), "#app")
```

[`For`][wybthon.For] runs `row` once per item, and matches items by identity, so most lists need no key. When a refetch replaces every item with a new object, match them by a field instead: `For(users(), row, keyed=lambda user: user["id"])`. The row then receives the item as an accessor, and reads it with `user()`. See [Stores](../concepts/stores.md).

## Effects

Most effects in React derive state or react to an event. Use a memo for the first and a handler for the second. For what's left, which is updating something outside the page, `create_effect` takes two functions: one that reads, and one that acts.

=== "React"

    ```jsx
    useEffect(() => {
      const timer = setTimeout(() => save(draft), 500);
      return () => clearTimeout(timer);
    }, [draft]);
    ```

=== "Wybthon"

    ```python
    import asyncio

    from wybthon import component, create_effect, create_signal, html


    @component
    def Editor():
        draft, set_draft = create_signal("")

        def save_later(text, previous):
            async def wait_and_save():
                await asyncio.sleep(0.5)
                await save(text)

            task = asyncio.create_task(wait_and_save())
            return task.cancel  # runs before the next save, and on unmount

        create_effect(draft, save_later, defer=True)

        def edit(event):
            set_draft(event.target.value)

        return html(t"<textarea aria-label='Draft' oninput={edit}></textarea>")
    ```

The first function's reads are the dependencies, so there's no list to get wrong. `defer=True` skips the first run. To do something once after mounting, use [`on_settled`][wybthon.on_settled]:

```python
from wybthon import Ref, component, html, on_settled


@component
def SearchField():
    field = Ref()

    def focus():
        field.current.element.focus()

    on_settled(focus)
    return html(t"<input ref={field} type='search' aria-label='Search'>")
```

## Children and context

Declare a `children` parameter, and place it in the markup. A context is its own provider, and accepts an accessor as its value, so consumers follow it:

```python
from wybthon import Children, component, create_context, create_signal, html, use_context

Theme = create_context("light")


@component
def Card(title: str, children: Children = None):
    theme = use_context(Theme)
    return html(t'<section class="card {theme()}"><h3>{title}</h3>{children}</section>')


@component
def App():
    theme, set_theme = create_signal("dark")
    return Theme(theme, html(t'<{Card} title="Hello"><p>Body text</p></{Card}>'))
```

`use_context` returns exactly what the provider was given, which here is the accessor, so read it with `theme()`.

## Data fetching

There's no need for an effect, a `loading` flag, or a query library to show data. A memo can be async, and the nearest `Loading` waits for it:

```python
from wybthon import Errored, Loading, component, create_memo, html, refresh


@component
def Profile(user_id: str):
    async def load():
        from js import fetch

        response = await fetch(f"/api/users/{user_id}")
        return (await response.json()).to_py()

    user = create_memo(load)

    def failed(error, reset):
        def retry():
            refresh(user)
            reset()

        return html(t"""
          <p class="error">{error()}</p>
          <button onclick={retry}>Try again</button>
        """)

    return Errored(
        Loading(html(t"<h2>{user()['name']}</h2>"), fallback=html(t"<p>Loading...</p>")),
        fallback=failed,
    )
```

When `user_id` changes, the request runs again, a stale response is dropped, and the old name stays until the new one arrives. For changes, wrap an async function in [`action`][wybthon.action], and use [`create_optimistic`][wybthon.create_optimistic] to show the result before the server confirms it. See [Async and loading](../concepts/async-loading.md).

## Habits to change

- **Call accessors.** `{count()}`, not `{count}`, and `if count():`, not `if count:`, which is always true.
- **Don't branch in the body.** An `if` with an early `return` runs once. Put the choice in the markup with `Show` or `Switch`.
- **Don't write state while computing.** Setting a signal inside a memo or markup raises [`WriteInScopeError`][wybthon.WriteInScopeError] in dev mode. Compute the value with a memo instead.
- **Read after the handler.** `set_count(5)` doesn't change `count()` until the handler finishes.
- **Define components at module level.** A component created inside another component's markup is a new one each time that expression runs, and loses its state.
- **Compile scripts.** Templates are compiled when a module is imported after `wybthon`, and by the `wyb` commands. Run a single script with `wyb run script.py`, not `python script.py`.

## Next steps

- Build something small with the [tutorial](../tutorial/index.md).
- Understand why updates work this way: [Mental model](../concepts/mental-model.md).
- Learn the recipes: [Authoring patterns](authoring-patterns.md).
