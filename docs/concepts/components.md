---
description: Write Wybthon components, from props, children, and forwarded attributes to flow control, refs, fragments, and portals.
---

# Components

A component is a function that returns markup. Decorate it with [`@component`][wybthon.component], and its parameters become its **props**, the inputs its parent passes:

```python live title="counter.py"
from wybthon import component, create_signal, html, render


@component
def Counter(label: str, step: int = 1):
    count, set_count = create_signal(0)

    def add():
        set_count(lambda n: n + step)

    return html(t"""
      <p>
        <button onclick={add}>+{step}</button>
        {label}: {count()}
      </p>
    """)


@component
def App():
    return html(t"""
      <h3>Fruit</h3>
      {Counter(label="Apples")}
      {Counter(label="Pears", step=5)}
    """)


render(App(), "#app")
```

Each `Counter` has its own `count`. The body of a component **runs once**, when it's placed on the page. After that, only the live parts of its markup update.

## Declaring props

Props are ordinary parameters, so everything you know about signatures applies:

```python
from wybthon import component, html, prop


@component
def TagList(title: str, limit: int = 10, tags: list[str] = prop(default_factory=list)):
    return html(t"<p>{title}: {', '.join(tags[:limit])}</p>")
```

- A parameter without a default is required. In dev mode, leaving it out or misspelling a prop raises `TypeError` at the call, and your type checker reports it before that.
- For a mutable default, use [`prop(default_factory=...)`][wybthon.prop]. The factory runs once per component instance, so instances don't share a list.
- `**rest` collects the props you don't declare; see [Forwarding attributes](#forwarding-attributes).
- `*args` and positional-only parameters (`/`) aren't allowed, because a tag passes every prop by name.

Props are read-only. Assigning to a parameter is a `SyntaxError`, as is anything else that would rebind it. Give the new value a name of its own.

A component's module has to be [compiled](compiler.md#where-it-runs), which happens on its own under `wyb`, under pytest, and in modules imported after `wybthon`.

## Reading props

Reading a parameter gives you the parent's *current* value. When you read it decides whether you see later changes:

```python live title="greeting.py"
from wybthon import component, create_signal, html, render, untrack


@component
def Greeting(name: str):
    first = untrack(lambda: name)
    return html(t"<p>Hello, {name}! You were {first} at first.</p>")


@component
def App():
    name, set_name = create_signal("Ada")

    def edit(event):
        set_name(event.target.value)

    return html(t"""
      <label>Name <input value={name()} oninput={edit}></label>
      {Greeting(name=name())}
    """)


render(App(), "#app")
```

- **In the markup**, `{name}` updates whenever the parent's value does. So does a read in a memo or an effect.
- **In an event handler**, you get the latest value at the time the handler runs.
- **At the top level of the body**, you get the value once, and later changes never arrive. Dev mode warns about this, because it's usually a mistake. When you mean it, such as for a signal's starting value, say so with [`untrack`][wybthon.untrack], as `first` does.

So derive values in the markup, in a function the markup calls, or in a memo:

```python
@component
def Shout(text: str):
    loud = text.upper()  # wrong: computed once, and dev mode warns
    return html(t"<p>{loud}</p>")


@component
def Shout(text: str):
    return html(t"<p>{text.upper()}</p>")  # right: updates with text
```

### Values, accessors, and functions

The parent can pass a value, an expression, or an accessor (a signal or a memo). The component doesn't have to care which:

| The parent passes | A callable parameter reads as | Any other reads as |
| --- | --- | --- |
| `label="Hi"` | The value | The value |
| `label=user().name` in a template | The expression's current value | The expression's current value |
| `label=name` (a signal or memo) | The accessor itself | The accessor's current value |
| `on_pick=save` (a function) | The function | The function |

A **callable parameter** is one annotated `Callable[...]` or [`Accessor[...]`][wybthon.Accessor], alone or in a union with `None`. Every other parameter, including one annotated `Any` or not at all, gives the current value.

Reading a prop never calls a function the parent passed. A callback arrives as it is, and you call it when you need to:

```python
from collections.abc import Callable

from wybthon import For, component, html


def choice(option, index):
    return html(t"<option>{option}</option>")


@component
def Picker(options: list[str], on_pick: Callable[[str], None]):
    def choose(event):
        on_pick(event.target.value)

    return html(t"<select onchange={choose}>{For(options, choice)}</select>")
```

In a template, pass the value (`Badge(count=n())`), which is what type checkers expect. Outside one, the compiler doesn't make arguments live, so pass an accessor instead: `Badge(count=n)`.

## Using a component

Call the component inside an interpolation, or write it as a tag:

```python
html(t"""
  {Counter(label="Apples", step=2)}
  <{Counter} label="Apples" step={2} />
""")
```

In a tag, a quoted value is a string, so pass a number or any other value in braces. [Components in templates](templates.md#components-in-templates) compares the two forms and shows how a tag's attribute names map to props.

## Children

A component takes content through a parameter named `children`. Annotate it with [`Children`][wybthon.Children], and place it where the content belongs:

```python
from wybthon import Children, component, html


@component
def Card(title: str, children: Children = None):
    return html(t'<section class="card"><h3>{title}</h3>{children}</section>')
```

There are three ways to pass content:

```python
html(t'<{Card} title="Hi"><p>One</p><p>Two</p></{Card}>')  # nested in a tag
Card(title="Hi", children=[html(t"<p>One</p>"), html(t"<p>Two</p>")])  # as a keyword
Card(title="Hi")[html(t"<p>One</p>"), html(t"<p>Two</p>")]  # in brackets
```

To count the children or wrap each one, pass them through [`resolve_children`][wybthon.resolve_children]. It calls any accessors, flattens nested lists, and drops `None` and booleans. `to_array()` always returns a list:

```python
from wybthon import Children, component, html, resolve_children


@component
def BulletList(children: Children = None):
    kids = resolve_children(lambda: children)

    def items():
        return [html(t"<li>{kid}</li>") for kid in kids.to_array()]

    return html(t"<ul>{items()}</ul>")


BulletList()["Apples", "Pears"]
```

[`flatten`][wybthon.flatten] does the same once, without a memo.

## Forwarding attributes

A `**rest` parameter collects the props a component doesn't declare. Spread it onto an element, and each attribute stays live:

```python
from typing import Any

from wybthon import Children, component, html, merge


@component
def Button(variant: str = "solid", children: Children = None, **attrs: Any):
    props = merge({"type": "button"}, attrs)
    return html(t'<button {props} class="btn btn-{variant}">{children}</button>')
```

`Button(disabled=is_busy(), on_click=save)` now works without `Button` declaring either prop.

- [`merge`][wybthon.merge] combines dicts and `**rest` views, and later ones win. Here, the parent can replace `type`.
- [`omit`][wybthon.omit] leaves out some names: `omit(attrs, "title")`, or `omit(attrs, lambda key: key.startswith("on_"))`.

Both return live, read-only views, and so is `attrs` itself.

## Showing and repeating

An `if` or a `for` in a component's body runs once, like the rest of the body. For markup that comes and goes, use the flow controls:

```python live title="todos.py"
from wybthon import For, Show, component, create_signal, html, render


@component
def Todos():
    todos, set_todos = create_signal(["Wax the board", "Check the tide"])
    draft, set_draft = create_signal("")

    def edit(event):
        set_draft(event.target.value)

    def add(event):
        event.prevent_default()
        if draft().strip():
            set_todos(lambda items: [*items, draft()])
            set_draft("")

    def row(todo, index):
        def finish():
            set_todos(lambda items: [item for item in items if item != todo])

        return html(t"""
          <li>{index() + 1}. {todo} <button onclick={finish}>Done</button></li>
        """)

    return html(t"""
      <form onsubmit={add}>
        <label>New task <input value={draft()} oninput={edit}></label>
        <button>Add</button>
      </form>
      <ul>{For(todos(), row, fallback=html(t"<li>All done. Go surf.</li>"))}</ul>
      {Show(len(todos()) > 1, html(t"<p>{len(todos())} to go.</p>"))}
    """)


render(Todos(), "#app")
```

| Control | Use it for |
| --- | --- |
| [`Show(when, children, fallback)`][wybthon.Show] | Content that depends on a condition |
| [`Switch(Match(when, children), ..., fallback=...)`][wybthon.Switch] | The first of several conditions that's true |
| [`For(each, row)`][wybthon.For] | A row for each item of a list |
| [`Repeat(count, row)`][wybthon.Repeat] | A given number of rows |
| [`dynamic(lambda: views[mode()])(...)`][wybthon.dynamic] | A component or tag chosen at run time. `dynamic` returns a component, which you call with its props. |

Three things are worth knowing:

- **Content is built only when it shows**, as long as you write it in place as markup or a component call.
- **`Show` can hand its value to a function.** `Show(user, greeting)` calls `greeting(u)`, where `u()` is the user and never `None`.
- **`For` keeps a row as long as its item is in the list**, so rows move instead of being rebuilt. By default, the row function receives the item itself and an accessor for its position. With `keyed=lambda todo: todo.id`, rows follow a key, and the row receives an accessor for the item. [`For` keying shapes](../api/flow.md#for-keying-shapes) lists them all.

Pass `For` a live source: `todos()` in a template, or the accessor `todos` in Python code. A plain list renders once, with a warning in dev mode.

## Starting over when an identity changes

When a prop changes, a component keeps its state. An editor that switches to another document would keep the old draft. To get a new instance for each document, show it through a keyed `Show`:

```python
from wybthon import Show, html


def editor(current):
    return Editor(doc_id=current)


html(t"<div>{Show(doc_id(), editor, keyed=True)}</div>")
```

Each time `doc_id()` changes, the old `Editor` is disposed, its cleanups run, and a new one starts fresh. [Authoring patterns](../guides/authoring-patterns.md#remount-when-an-identity-changes) has a version you can run. Components don't take a `key`, and passing one raises `TypeError` in dev mode.

## Refs through components

A `ref` is a prop like any other, so declare it and pass it on. An element's `ref` accepts a list, which lets a component use one of its own as well:

```python
from collections.abc import Callable

from wybthon import Element, Ref, component, html, on_settled


@component
def FancyInput(ref: Ref | Callable[[Element], object] | None = None):
    local = Ref()

    def focus():
        local.current.element.focus()

    on_settled(focus)
    return html(t'<input class="fancy" ref={[local, ref]}>')
```

See [DOM interop](dom.md#refs) for what a ref gives you.

## What a component can return

Most components return a template. A component can also return:

- **Several elements at once.** `html(t"<dt>{term}</dt><dd>{meaning}</dd>")` is a fragment, with no wrapper element. In Python code, group nodes with [`Fragment(*nodes)`][wybthon.vnode.Fragment].
- **A string, a number, or a list** of nodes.
- **An accessor or a lambda**, which becomes one live region: `return create_memo(lambda: text.upper())`.
- **`None`**, which shows nothing.

## Portals

A dialog or a tooltip often has to sit outside the element its component lives in, so that a parent's `overflow` or `z-index` doesn't clip it. [`Portal`][wybthon.Portal] places its content in another element, by default the page's `<body>`:

```python live title="toast.py"
from collections.abc import Callable

from wybthon import Portal, Show, component, create_signal, html, render

CORNER = "position: fixed; right: 1rem; bottom: 1rem; font-family: system-ui"


@component
def Toast(text: str, on_close: Callable[[], None]):
    return Portal(
        html(t"""
          <div class="card" role="status" style={CORNER}>
            {text} <button onclick={on_close}>OK</button>
          </div>
        """)
    )


@component
def Settings():
    saved, set_saved = create_signal(False)

    def save():
        set_saved(True)

    def dismiss():
        set_saved(False)

    return html(t"""
      <h3>Settings</h3>
      <p><label><input type="checkbox"> Email me when the surf's up</label></p>
      <button onclick={save}>Save</button>
      {Show(saved(), Toast(text="Settings saved.", on_close=dismiss))}
    """)


render(Settings(), "#app")
```

The content still belongs to the component that rendered it. Its signals, context, and handlers work as usual, and it's removed with the component. To choose another target, pass `mount=` a CSS selector or an [`Element`][wybthon.Element] that's already on the page.

## Plain functions as tags

A function without `@component` can be a tag, too, if its only parameter is a dictionary of props:

```python
def Note(props):
    return html(t'<p class="note">{props["text"]}</p>')


html(t'<{Note} text="Saved" />')
```

It gets the props as they were passed, with no checks. A live value arrives as a getter, and when a surrounding region re-renders with different props, the function runs again from scratch. Use `@component` when you want typed, live props.

## What props cost

Very little. A component costs about what its markup costs, and a constant prop costs nothing beyond its value:

- Most components can never receive new props, because whatever placed them runs once. Reading a constant in one of these tracks nothing.
- A prop passed as an expression or an accessor is read straight through to its source, with nothing in between.
- A component in a region that re-renders, such as the result of a function called in the markup, can be handed new props. Its prop reads share one signal, created on the first tracked read.
- A binding whose expression reads nothing live is applied once and dropped.

A component library can go further and skip live work for a prop that can't change. [`is_static(name)`][wybthon.is_static] is `True` when the parent passed a plain value. Pass it the parameter itself, or a `**rest` view and a key, as in `is_static(attrs, "title")`.

## Dev-mode checks

Dev mode is on until you build for production. It reports the usual mistakes with components:

| Mistake | What happens |
| --- | --- |
| An unknown or missing prop, or a `key` | `TypeError` at the call |
| A component whose module wasn't compiled | `TypeError` at the call |
| A live value read at the top level of the body | A warning, once per component and value |
| A plain list passed to `For` | A warning, for the first one |
| A signal written from a memo or the markup | [`WriteInScopeError`][wybthon.WriteInScopeError] |

`wyb build` turns dev mode off. In tests, [`set_dev_mode`][wybthon.set_dev_mode] switches it. [Invalid markup](templates.md#markup-the-parser-would-rewrite-is-an-error) and assigning to a parameter are errors in every mode.

## Next steps

- [Events](events.md): respond to the user.
- [Lifecycle and ownership](lifecycle.md): run code when a component mounts and unmounts.
- [Authoring patterns](../guides/authoring-patterns.md): recipes for common situations.
- [`component` API reference](../api/component.md): the decorator and its details.
