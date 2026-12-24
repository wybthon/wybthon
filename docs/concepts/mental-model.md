---
description: "How Wybthon works in five ideas: signals, components that run once, live markup, batched updates, and ownership."
---

# Mental model

A Wybthon page is built once and then updated in place. Your component function runs a single time and returns markup. After that, when a value changes, only the expressions that read it run again, and only the text or attributes they fill in change.

Click the button and watch the second line:

```python live title="runs_once.py"
from wybthon import component, create_signal, html, render

runs = []


@component
def Counter():
    runs.append("run")
    count, set_count = create_signal(0)

    def increment():
        set_count(lambda n: n + 1)

    def report():
        return f"Clicks: {count()}. Times the component ran: {len(runs)}."

    return html(t"""
      <button onclick={increment}>Count: {count()}</button>
      <p>{report()}</p>
    """)


render(Counter(), "#app")
```

`Counter` ran once. Each click re-ran `{count()}` and `{report()}`, because both read `count`, and nothing else. The rest of this page is what follows from that.

## Signals hold what changes

A [`create_signal`][wybthon.create_signal] call returns two functions: `count()` reads the value, and `set_count(...)` changes it. A read does one more thing: it records who's reading. That's how a change finds the expressions it affects, with no list of dependencies for you to keep.

Pass the setter a new value, or a function that takes the old value and returns the new one, as `increment` does.

A value you can work out from other values doesn't need a signal of its own. Put the expression in the markup (`{count() * 2}`), or wrap it in [`create_memo`][wybthon.create_memo] when it's slow or used in several places. A memo is a cached function that recomputes only after something it read has changed.

## The markup is live, and the body isn't

An expression inside `html(t"...")` that makes a call, or reads an attribute or an item, runs again whenever something it read changes. This works through function calls too: `{report()}` above updates because `report` reads `count`.

The body of the function is ordinary Python that runs from top to bottom, once. A value you read there is a snapshot:

```python
doubled = count() * 2  # Read once. It never changes.
```

Dev mode warns when you do this with a signal. Move the read into the markup, a memo, an effect, or an event handler.

!!! note "How can `{count() * 2}` run again?"
    Python would normally evaluate it once. Wybthon compiles your modules as they're imported and turns each of these expressions into a small function it can call later. [The compiler](compiler.md) shows the result.

## Parameters stay up to date

A component's parameters are its props, and each read of a parameter gives the parent's *current* value. In this example, `Greeting` runs once, yet `{name}` follows the text box:

```python live title="props.py"
from wybthon import component, create_signal, html, render, untrack


@component
def Greeting(name: str):
    first = untrack(lambda: name)
    return html(t"<p>Hello, {name}! You started out as {first}.</p>")


@component
def App():
    name, set_name = create_signal("Ada")

    def rename(event):
        set_name(event.target.value)

    return html(t"""
      <label>Name <input value={name()} oninput={rename}></label>
      <{Greeting} name={name()} />
    """)


render(App(), "#app")
```

The rule from the last section applies to parameters as well: `first` was read in the body, so it's a snapshot. [`untrack`][wybthon.untrack] says that's on purpose, which keeps dev mode from warning about it.

## Changes arrive together

Setting a signal doesn't update the page on the spot. Wybthon collects every change an event handler makes, then applies them in one pass called a *flush*:

```mermaid
flowchart TD
    A["An event handler<br>sets some signals"] --> B["The handler returns<br>and the flush starts"]
    B --> C["Memos and markup that<br>read those signals run again"]
    C --> D["The page changes,<br>all at once"]
    D --> E["Effects run"]
```

Two things follow:

- **A signal keeps its old value until the flush.** After `set_count(5)`, `count()` still returns the previous value for the rest of the handler. If the new value depends on the old one, pass a function: `set_count(lambda n: n + 1)`.
- **The page never shows half of a change.** Two signals set in the same handler appear together.

Outside an event handler, such as in a task or a timer, the flush runs as soon as control returns to the event loop. In a test, call [`flush`][wybthon.flush] to run it now.

[`create_effect`][wybthon.create_effect] is for work outside the page's markup, such as saving to local storage or drawing on a canvas. It runs after the page has changed. Most components don't need one.

## Cleanup is automatic

The memos, effects, and child components that a component creates belong to it. When the component leaves the page, they stop. When your own code opens something that needs closing, such as a socket or a timer, register the closing step with [`on_cleanup`][wybthon.on_cleanup] in the same place. [Lifecycle and ownership](lifecycle.md) has the details.

## Async values are ordinary values

A memo can be an `async def` function. You read it like any other memo, and a [`Loading`][wybthon.Loading] boundary around the markup shows a placeholder until the first value arrives. There's no "is it loaded yet?" branch in the component. See [Async and loading](async-loading.md).

## If you know another framework

**React.** Components don't re-render, so there are no hook rules, dependency arrays, or `useCallback`. A parent's update doesn't re-run its children; it changes the props they read. See [Migrating from React](../guides/migrating-from-react.md).

**SolidJS.** This is Solid's model, and Wybthon follows the 2.0 release candidates closely, including staged writes, async memos, `Loading`, and draft-first stores. The markup is a t-string in place of JSX, and props are typed function parameters that you can use directly without losing reactivity. See [Migrating from Solid](../guides/migrating-from-solid.md).

## Next steps

- Build something with it in the [tutorial](../tutorial/index.md).
- Read [Templates](templates.md) for everything you can write in the markup.
- Read [Reactivity](reactivity.md) for signals, memos, and effects in depth.
