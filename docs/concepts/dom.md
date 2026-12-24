---
description: Reach real DOM nodes from Wybthon with refs and the Element wrapper to focus, measure, scroll, and use JavaScript widgets.
---

# DOM interop

Templates cover almost everything a page needs. Now and then you want the element itself: to focus an input, scroll a list, measure a box, or hand a node to a JavaScript library. A **ref** gives it to you.

## Refs

Create a [`Ref`][wybthon.Ref] and place it on an element with the `ref` attribute. Once the element is on the page, `ref.current` is an [`Element`][wybthon.Element], and `ref.current.element` is the browser's own node:

```python live title="rename.py"
from wybthon import Ref, component, html, render


@component
def Rename():
    field = Ref()

    def select():
        node = field.current.element
        node.focus()
        node.select()

    return html(t"""
      <label>File name <input value="waves.py" ref={field}></label>
      <button onclick={select}>Select it</button>
    """)


render(Rename(), "#app")
```

The browser's node has the methods and properties you know from JavaScript, such as `focus()`, `scrollTop`, and `getBoundingClientRect()`.

### When a ref is ready

A component's body runs before its markup is on the page, so `ref.current` is still `None` there. Read it later:

| Where | When it runs |
| --- | --- |
| An event handler | After the user does something |
| [`on_settled`][wybthon.on_settled] | Once, after the component is on the page |
| [`create_effect`][wybthon.create_effect] | After each update that changes what it tracks |

This effect keeps a log scrolled to its newest line. It runs after the new line is on the page, so `scrollHeight` already includes it:

```python live title="log.py"
from wybthon import For, Ref, component, create_effect, create_signal, html, render


@component
def Log():
    lines, set_lines = create_signal(["Wave 1", "Wave 2", "Wave 3"])
    box = Ref()

    def add():
        set_lines(lambda old: [*old, f"Wave {len(old) + 1}"])

    def follow(_lines):
        node = box.current.element
        node.scrollTop = node.scrollHeight

    def line(text, index):
        return html(t"<div>{text}</div>")

    create_effect(lines, follow)

    return html(t"""
      <button onclick={add}>Add a line</button>
      <div class="card" style="height: 5rem; overflow-y: auto" ref={box}>
        {For(lines(), line)}
      </div>
    """)


render(Log(), "#app")
```

When the element leaves the page, `ref.current` goes back to `None`.

### Callbacks and lists

The `ref` attribute also accepts:

- **A function.** It's called with the `Element` when the element mounts. If it returns a function, that one is called when the element is removed.

    ```python
    def focus(el):
        el.element.focus()


    html(t"<input ref={focus}>")
    ```

- **A list** of refs and functions. Each one gets the element, and a `None` in the list is ignored. That's how a component uses a ref of its own and [passes on its parent's](components.md#refs-through-components).

## Using a JavaScript library

Start the library in `on_settled`, and return a function that shuts it down when the component goes away:

```python
from wybthon import Ref, component, html, on_settled


@component
def Map(lat: float, lon: float):
    box = Ref()

    def start():
        from js import L  # Leaflet, loaded by a <script> tag in index.html
        from pyodide.ffi import to_js

        view = L.map(box.current.element).setView(to_js([lat, lon]), 13)
        return lambda: view.remove()

    on_settled(start)
    return html(t'<div style="height: 20rem" ref={box}></div>')
```

- Import `js` inside the function. It exists only in the browser, and your module is also imported by tests and server rendering. `on_settled` doesn't run on the server.
- Convert lists and dicts with `to_js`, as the library expects JavaScript arrays and objects. The [Pyodide guide](../guides/pyodide.md) lists the conversions.
- Leave the element's content to the library. Give it an empty element, as here, and Wybthon won't touch what's inside.

!!! warning "Let the markup own what it sets"
    Don't change an attribute, class, or child that a template also sets. Wybthon writes to the page only when a value changes, so it won't notice your edit, and the next update can overwrite it. Use refs for what templates don't express: focus, selection, scroll position, measurements, and widgets.

## The `Element` wrapper

`Element` has shortcuts for common operations, so you don't always need the raw node:

| Helper | What it does |
| --- | --- |
| `element` | The browser's node. |
| `value`, `checked`, `files` | A form control's state. You can assign the first two. |
| `find(selector)`, `find_all(selector)` | Matching elements inside this one. |
| `Element.query(selector)`, `Element.query_all(selector)` | Matching elements in the whole page. |
| `get_attr(name)`, `set_attr(name, value)`, `remove_attr(name)` | Attributes. `set_attr` converts the value with `str()`. |
| `add_class`, `remove_class`, `toggle_class`, `has_class` | Classes. |
| `set_style({"font-size": "14px"})` | Inline styles. Use CSS's names, with hyphens. |
| `set_text(text)` | Replaces the content with text. |
| `set_html(html)`, `await load_html(url)` | Replaces the content with HTML, which isn't sanitized. Never pass text from a user. |
| `append(child)`, `append_to(parent)`, `remove()` | Moves nodes you created. |

`find` and `Element.query` return `None` when nothing matches.

To make an `Element` yourself, use `Element("div")` for a new node, `Element("#app", existing=True)` for one that's on the page, or `Element(node=raw)` for a node you got from JavaScript.

### Rendering into an element

[`render`][wybthon.render] takes a selector or an `Element`, and returns a [`Root`][wybthon.Root]. Use it to put Wybthon inside a page that something else built. `dispose()` removes the view and runs its cleanups:

```python
from wybthon import Element, html, render

root = render(html(t"<h1>Hello</h1>"), Element("#sidebar", existing=True))
root.dispose()
```

## Under the hood

Wybthon refers to elements by number and sends its changes to the page in batches. An `Element` from a ref or an event holds only the number. The first time you read `.element`, pending changes are sent and the node is fetched, so what you see is always up to date. `find` and `query` send pending changes first, too.

This matters in one place. When a component is removed, its cleanups can still read `ref.current`, but a node that nobody fetched before then is gone, and `.element` is `None`. If a cleanup needs the node, fetch it while the component is mounted, as the `on_settled` example above does. [Lifecycle and ownership](lifecycle.md) has the exact order.

## Next steps

- [Events](events.md): handlers, native listeners, and events on the window.
- [Lifecycle and ownership](lifecycle.md): when setup and cleanup run.
- [Pyodide](../guides/pyodide.md): calling JavaScript from Python.
- [`dom` API reference](../api/dom.md): `Element` and `Ref` in full.
