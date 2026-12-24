---
description: Recipes for Wybthon components, from props, callbacks, and children to forwarded attributes, remounts, refs, timers, and context.
---

# Authoring patterns

Recipes for the situations that come up in every app. They rest on one rule: a component's body runs **once**, and after that only the expressions in its markup, its memos, and its effects run again. If that's new to you, read [Components](../concepts/components.md) first.

## Pass values down and changes up

A component's parameters are its props. Keep the state in the parent, pass the current value down, and pass a function for the child to call when it wants a change:

```python live title="stepper.py"
from collections.abc import Callable

from wybthon import component, create_signal, html, render


@component
def Stepper(label: str, value: int, on_change: Callable[[int], None], step: int = 1):
    def increase():
        on_change(value + step)

    return html(t"""
      <p>
        {label}: {value}{" "}
        <button onclick={increase} aria-label="Increase {label}">+{step}</button>
      </p>
    """)


@component
def Rectangle():
    width, set_width = create_signal(3)
    height, set_height = create_signal(10)
    return html(t"""
      <{Stepper} label="Width" value={width()} on_change={set_width} />
      <{Stepper} label="Height" value={height()} on_change={set_height} step={5} />
      <p>Area: {width() * height()}</p>
    """)


render(Rectangle(), "#app")
```

- **Reading a parameter returns the parent's current value.** `{value}` follows `width()`, and `increase` reads the latest value each time it runs.
- **Annotate callbacks as `Callable[...]`.** It lets a type checker check the function the parent passes. An optional callback is `Callable[[int], None] | None = None`.
- **Defaults are ordinary Python defaults.** For a mutable one, use [`prop(default_factory=list)`][wybthon.prop], which runs once per instance.
- **Parameters are read-only.** Assigning to one is a `SyntaxError`; give the result a new name.

In dev mode, an unknown or missing prop raises `TypeError` at the call. Type checkers report the same mistakes before you run anything; see [Typing](typing.md).

## Read a prop at the right time

| You want | Write |
| --- | --- |
| The markup to follow the prop | `<p>{name}</p>` or `<p>{name.upper()}</p>` |
| A derived value to use in several places | `shout = create_memo(lambda: name.upper())`, then `{shout()}` |
| The value at mount, to seed local state | `create_signal(untrack(lambda: initial))` |

```python
from wybthon import component, create_memo, create_signal, html, untrack


@component
def Profile(name: str, initial_tab: str = "info"):
    tab, set_tab = create_signal(untrack(lambda: initial_tab))
    shout = create_memo(lambda: name.upper())
    return html(t"<h2>{shout()}</h2><p>{name} is on the {tab()} tab.</p>")
```

A plain read at the top level of the body, such as `greeting = f"Hi, {name}"`, runs once and never updates, so dev mode warns about it when the parent's value can change. [`untrack`][wybthon.untrack] says that a one-time read is what you mean.

For the same reason, an `if` in the body decides once. For a condition that can change, put [`Show`][wybthon.Show] or [`Switch`][wybthon.Switch] in the markup.

## Accept children

Declare a `children` parameter annotated with [`Children`][wybthon.Children], and place it in the markup:

```python
from wybthon import Children, component, html


@component
def Card(title: str, children: Children = None):
    return html(t'<section class="card"><h3>{title}</h3>{children}</section>')


# Nested markup, inside a template:
html(t'<{Card} title="Team"><p>Ada</p><p>Grace</p></{Card}>')

# The keyword, which type checkers check on their own:
Card(title="Team", children=html(t"<p>Ada</p><p>Grace</p>"))

# Item syntax, in Python code:
Card(title="Team")[html(t"<p>Ada</p>"), html(t"<p>Grace</p>")]
```

Positional arguments bind to parameters as in any Python call, so `Card("Team")` passes the title.

To count, wrap, or reorder children, resolve them first. [`resolve_children`][wybthon.resolve_children] takes a function, flattens nested lists, and drops `None` and booleans:

```python
from wybthon import Children, component, html, resolve_children


@component
def Bullets(children: Children = None):
    items = resolve_children(lambda: children)
    return html(t"<ul>{[html(t'<li>{item}</li>') for item in items.to_array()]}</ul>")
```

## Forward attributes to an element

A `**rest` parameter collects the props a component doesn't declare. Spread it inside a tag to bind each one as an attribute, an event handler, or a ref:

```python live title="button.py"
from typing import Any

from wybthon import component, create_signal, html, merge, omit, render


@component
def Button(label: str, **attrs: Any):
    forwarded = merge({"type": "button"}, omit(attrs, "icon"))
    return html(t"<button {forwarded}>{attrs.icon or ''} {label}</button>")


@component
def Upvote():
    votes, set_votes = create_signal(0)

    def vote():
        set_votes(lambda n: n + 1)

    return html(t"""
      <{Button}
        label="Upvote"
        icon="▲"
        onclick={vote}
        disabled={votes() == 3}
        title="Three votes each"
      />
      <p>{votes()} of 3 votes used</p>
    """)


render(Upvote(), "#app")
```

- The collected props are a reactive, read-only view: `attrs.icon` is a tracked read, and `disabled` follows `votes()`.
- [`merge`][wybthon.merge] combines dicts and views, and later sources win. [`omit`][wybthon.omit] leaves out the keys you name.
- A value of `None` or `False` removes the attribute.
- On a component tag, `onclick` arrives as the prop `on_click`, the name the call form uses: `Button(label="Upvote", on_click=vote)`.

## Remount when an identity changes

A component keeps its local state while its props change. When a new value means a new thing, such as another document, show the component through a keyed [`Show`][wybthon.Show]. Type a note in both fields, and then switch:

```python live title="notes.py"
from wybthon import Show, component, create_signal, html, render


@component
def Note(person: str, mode: str):
    text, set_text = create_signal("")

    def typed(event):
        set_text(event.target.value)

    return html(t"""
      <label>{mode} note about {person} <input value={text()} oninput={typed}></label>
    """)


@component
def Notes():
    person, set_person = create_signal("Ada")

    def switch():
        set_person("Grace" if person() == "Ada" else "Ada")

    return html(t"""
      <button onclick={switch}>Switch person</button>
      {Note(person=person(), mode="Shared")}
      {Show(person(), lambda name: Note(person=name, mode="Fresh"), keyed=True)}
    """)


render(Notes(), "#app")
```

The first field keeps its text, because its component stays mounted. The second starts over: with `keyed=True`, a new value disposes the old instance, runs its cleanups, and mounts another. [`Match`][wybthon.Match] takes `keyed=True` too.

Components don't take a `key` prop. In a list, [`For`][wybthon.For] keeps one instance per item.

## Choose a component at run time

[`dynamic`][wybthon.dynamic] turns an accessor for a component, or for a tag name, into a component:

```python
from wybthon import component, create_signal, dynamic, html


@component
def ListView():
    return html(t"<ul><li>one</li><li>two</li></ul>")


@component
def TextView():
    return html(t"<p>one, two</p>")


VIEWS = {"list": ListView, "text": TextView}


@component
def Gallery():
    mode, set_mode = create_signal("list")
    View = dynamic(lambda: VIEWS[mode()])
    return html(t"<div>{View()}</div>")
```

It forwards props and children, and remounts when the accessor returns a different component. For a computed heading level, resolve a tag name: `dynamic(lambda: f"h{level()}")(children="Title")`.

## Reach a DOM element

Give an element a [`Ref`][wybthon.Ref], and read it once the component has mounted. `ref.current` is an [`Element`][wybthon.Element], and `.element` is the browser's own node:

```python
from wybthon import Ref, component, html, on_settled


@component
def SearchBox(ref: Ref | None = None):
    local = Ref()

    def focus():
        local.current.element.focus()

    on_settled(focus)
    return html(t'<input type="search" aria-label="Search" ref={[local, ref]}>')
```

`ref` accepts a `Ref`, a function that receives the `Element`, or a list of either, so a component forwards its parent's ref by taking an ordinary parameter. See [DOM interop](../concepts/dom.md).

## Start something, and stop it

Start timers, sockets, and subscriptions in [`on_settled`][wybthon.on_settled], which runs once the component is in the document. Return a function that stops them, and it runs when the component unmounts:

```python live title="stopwatch.py"
import asyncio

from wybthon import Show, component, create_signal, html, on_settled, render


@component
def Stopwatch():
    seconds, set_seconds = create_signal(0)

    async def tick():
        while True:
            await asyncio.sleep(1)
            set_seconds(lambda n: n + 1)

    def start():
        task = asyncio.create_task(tick())
        return task.cancel

    on_settled(start)
    return html(t"<p>Running for {seconds()} seconds</p>")


@component
def App():
    running, set_running = create_signal(False)

    def toggle():
        set_running(lambda on: not on)

    return html(t"""
      <button onclick={toggle}>{"Stop" if running() else "Start"}</button>
      {Show(running(), Stopwatch())}
    """)


render(App(), "#app")
```

To react to a value instead of to mounting, use [`create_effect(compute, apply)`][wybthon.create_effect]: `compute` reads what to follow, and `apply` receives the value after the page has updated. It may return a cleanup too. [`on_cleanup`][wybthon.on_cleanup] registers one anywhere in a component or an effect. See [Lifecycle and ownership](../concepts/lifecycle.md).

## Share state without passing it

A [`Context`][wybthon.Context] hands a value to every component below its provider. Calling it provides the value, and [`use_context`][wybthon.use_context] reads it:

```python
from wybthon import component, create_context, create_signal, html, use_context

Theme = create_context(lambda: "light")


@component
def ThemedButton():
    theme = use_context(Theme)
    return html(t'<button class="btn-{theme()}">Save</button>')


@component
def App():
    theme, set_theme = create_signal("dark")
    return Theme(theme, ThemedButton())
```

Consumers get the value exactly as provided. Provide the accessor (`theme`), and they update when it changes. See [Context](../concepts/context.md).

## Checklist

- Read props and signals in the markup, a handler, a memo, or an effect, never at the top level of the body.
- Seed local state with `untrack(lambda: initial)`, and derive everything you can with [`create_memo`][wybthon.create_memo].
- Write signals from event handlers, [actions][wybthon.action], or an effect's `apply` function. A write inside a memo or a markup expression raises an error in dev mode.
- Render lists with `{For(items(), row)}`, and pick the [`keyed` strategy](../api/flow.md) that fits the data.
- Call a component, `{Card(title=name())}`, for anything that should mount once. A plain function in markup, `{card(name())}`, runs again in full on every change.

## Next steps

- See these patterns together in the [Authoring patterns example](../examples/authoring-patterns.md).
- Get the most from a type checker: [Typing](typing.md).
- Test them without a browser: [Testing](testing.md).
