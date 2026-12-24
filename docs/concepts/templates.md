---
description: Write HTML in Python with html(t"...") templates, covering interpolations, attributes, components, markup rules, and SVG.
---

# Templates

A template is HTML written inside Python. You pass a [t-string](https://peps.python.org/pep-0750/) (the `t"..."` literal added in Python 3.14) to [`html`][wybthon.html] and get back a node, which you can return from a component, place inside another template, or [`render`][wybthon.render].

```python live title="volume.py"
from wybthon import component, create_signal, html, render


@component
def Volume():
    level, set_level = create_signal(40)

    def change(event):
        set_level(int(event.target.value))

    return html(t"""
      <label>Volume <input type="range" value={level()} oninput={change}></label>
      <p class={"error" if level() > 80 else "muted"}>
        {level()}%{", which is loud" if level() > 80 else ""}
      </p>
    """)


render(Volume(), "#app")
```

Each `{...}` is an ordinary Python expression, highlighted and checked like any other code. Drag the slider and only the `class`, the number, and the warning change. `Volume` ran once, and nothing rebuilt the paragraph around them.

## Interpolations

Where an interpolation sits decides what it does:

| Position | Example | What it does |
| --- | --- | --- |
| Child | `<p>{name()}</p>` | Shows text, a node, or a list of either. |
| Attribute | `<a href={url()}>` | Sets the whole attribute. |
| Part of an attribute | `<div class="card card-{kind()}">` | Joins the parts into one string. |
| Event handler | `<button onclick={save}>` | Calls the function when the event fires; see [Events](events.md). |
| Ref | `<input ref={field}>` | Hands you the element; see [DOM interop](dom.md#refs). |
| Spread | `<input {attrs}>` | Applies a mapping of props to the element. |
| Component tag | `<{Card} title="Hi">...</{Card}>` | Renders a component; see [Components in templates](#components-in-templates). |

In a child position, `None`, `True`, and `False` render nothing, so `{error() and html(t"<p>{error()}</p>")}` shows a paragraph only when there's an error. Numbers, including `0`, render as text.

Text is always placed as text, never parsed as HTML, so a value from a user can't add markup to your page. When you do have trusted HTML in a string, set it with `<div inner_html={trusted}></div>`.

### Which expressions update

An expression is **dynamic** when it contains a call, an attribute access, or a subscript: `{count()}`, `{user().name}`, `{row["label"]}`. Inside a component, a parameter (`{title}`) is dynamic too. Wybthon's [compiler](compiler.md) turns each dynamic child or attribute into its own binding, which updates when a signal it read changes.

Anything else, such as a local name or a constant, is placed once. The exception is a name bound to an [accessor][wybthon.Accessor]: `{count}` and `{count()}` both stay live. Prefer `{count()}`, which reads like the value.

Event handlers, refs, and spreads are evaluated once, when the template is created. A spread can still carry live values: an entry that's an accessor gets its own binding. The [compiler page](compiler.md#the-rule-dynamic-or-static) has the complete rule.

### Attribute values

| Value | Result |
| --- | --- |
| A string or number | The attribute's text. |
| `True` | An empty attribute for HTML's boolean attributes (`disabled`, `hidden`), and `"true"` for any other name. |
| `False` or `None` | No attribute. |
| `class`: a list or a dict | The truthy items of the list, or the keys whose values are truthy. |
| `style`: a dict | One declaration per key. Keys may be written `font_size`, `fontSize`, or `"font-size"`. |
| `value`, `checked` | The control's live state, set as a DOM property. |

An ARIA state needs its text, since `False` removes the attribute: write `aria-expanded={"true" if is_open() else "false"}`.

To build a `class` or `style` from several signals, compute it in a function:

```python live title="swatch.py"
from wybthon import component, create_signal, html, render


@component
def Swatch():
    hue, set_hue = create_signal(200)
    is_round, set_round = create_signal(False)

    def pick(event):
        set_hue(int(event.target.value))

    def toggle(event):
        set_round(event.target.checked)

    def look():
        return {
            "background_color": f"hsl({hue()} 70% 55%)",
            "border_radius": "50%" if is_round() else "0.5rem",
            "width": "6rem",
            "height": "6rem",
        }

    return html(t"""
      <div style={look()}></div>
      <label>Hue <input type="range" max="360" value={hue()} oninput={pick}></label>
      <label><input type="checkbox" checked={is_round()} onchange={toggle}> Round</label>
    """)


render(Swatch(), "#app")
```

`look` is a plain function. Calling it in the template makes the expression dynamic, and the two signals it reads keep the style current.

### Formatting values

Conversions and format specs work as they do in f-strings, and they're applied again whenever the value changes:

```python
html(t"<td>{price():.2f}</td><td>{name()!r}</td>")
```

As in an f-string, `{{` and `}}` are literal braces. To interpolate a dict written in place, put a space inside the braces: `style={ {"color": color()} }`.

### Lambdas need parentheses

Python reads the `:` of a bare `lambda` inside `{...}` as the start of a format spec, so a lambda that's a whole interpolation needs parentheses:

```python
html(t"<button onclick={(lambda: set_open(False))}>Close</button>")
```

A named function usually reads better:

```python
def close():
    set_open(False)


html(t"<button onclick={close}>Close</button>")
```

## Markup rules

Templates are HTML with a few conveniences borrowed from JSX:

- **Names** are HTML's names: `class`, `for`, `aria-label`, `data-id`, `tabindex`.
- **Any element may self-close**, as in `<div />`. Void elements such as `<br>` and `<input>` need no closing tag.
- **Several top-level nodes** are fine. They become a fragment, with no wrapper element. A template with no elements is text.
- **Entities** such as `&amp;` and `&nbsp;` are decoded, and `<!-- comments -->` are dropped.
- **`<script>`, `<style>`, `<title>`, and `<textarea>`** hold static text only. Give a `<textarea>` its text with `value={...}`.
- **`<iframe>` and `<template>`** aren't supported in a template. Create them with [`h`](#templates-and-h).

Whitespace follows JSX's rules, so you can indent markup freely. Text that spans lines is trimmed and joined with single spaces, and whitespace that contains a line break disappears. When you need a space between two elements on separate lines, write one:

```python
html(t"""
  <b>Total</b>{" "}
  <span>{total()}</span>
""")
```

`<pre>` keeps its text as written.

### Markup the parser would rewrite is an error

A browser's HTML parser silently repairs some markup: it adds a missing `<tbody>` and closes a `<p>` before a `<div>`. Wybthon rejects markup like that and tells you what to write instead:

| Markup | Problem |
| --- | --- |
| `<table><tr>...</tr></table>` | The parser inserts a `<tbody>`. Write it yourself. |
| `<p><span><div>...</div></span></p>` | A block element closes an open `<p>`, however deeply it's nested. |
| `<a><span><a>...</a></span></a>` | Links, buttons, and forms can't nest. |
| `<li><div><li>...</li></div></li>` | A `<li>` closes an open `<li>` unless a list wraps it. `<dt>` and `<dd>` behave the same way. |
| `<tbody>text</tbody>` | Table sections can't hold text. |
| `<div><span></div>` | A tag is unclosed or mismatched. |

You see the error when the module is compiled, before anything renders. A template compiled at run time, in a REPL for example, raises [`TemplateError`][wybthon.TemplateError] when it's first used.

## Components in templates

A component goes in a template in either of two forms. The **call form** is a Python call inside an interpolation:

```python
html(t"""
  <main>
    {Header(title="Dashboard", user=user())}
    {For(panels(), panel_row)}
  </main>
""")
```

The **tag form** reads like the rest of the markup and passes what's nested inside it as `children`:

```python
html(t"""
  <{Card} title={project().name}>
    <p>Changes apply immediately.</p>
    <button onclick={reset}>Reset</button>
  </{Card}>
""")
```

Close the tag with `</{Card}>`, or self-close it with `<{Card} />`.

Both pass a dynamic argument as a live value, so `Header` keeps up with `user()` and `Card` with `project().name`. Your type checker checks the call form as it checks any call. It can't see inside a string, so for tags, run [`wyb check`](../guides/typing.md#checking-tag-props-with-wyb-check); dev mode also checks them at run time.

A tag's attribute names become Python parameter names:

| Attribute | Prop |
| --- | --- |
| `title`, `user-id` | `title`, `user_id` |
| `class`, `for` | `class_`, `html_for` |
| `onclick`, `onClick`, `on:click` | `on_click` |
| `onValueChange`, `on:confirm` | `on_value_change`, `on_confirm` |
| `online`, `once` | `online`, `once`, because `line` and `ce` aren't DOM events |

The built-ins work in both forms: `<{Show} when={user()}>...</{Show}>` is `{Show(user(), ...)}`. The call form is usual for [`Show`][wybthon.Show] and the other flow controls, because a type checker can then infer what their callbacks receive.

## Returning templates from functions

A function can return a template, and calling it in the markup makes a live region:

```python
def summary():
    if user().is_admin:
        return html(t"<b>{user().name} (admin)</b>")
    return html(t"<span>{user().name}</span>")


html(t"<div>{summary()}</div>")
```

`summary` runs again when `user` changes. If it returns the same template literal as before, the mounted `<b>` or `<span>` is updated in place. If it returns the other one, that one replaces it.

## Templates and `h()`

[`h(tag, props, *children)`][wybthon.vnode.h] builds a node from Python values. Use it when code decides the markup: a tag computed at run time, a recursive tree, or a generated form.

```python
from wybthon import html
from wybthon.vnode import h


def heading(level, text):
    return h(f"h{level}", {"class": "title"}, text)


html(t"<section>{heading(2, title())}{body}</section>")
```

The two mix freely, and a prop means the same thing in both. There are two differences:

- `h()` props and template spreads take Python names as well as HTML's: `class_`, `html_for`, `aria_label`, and `on_click`.
- The compiler doesn't rewrite `h()`. Its arguments are evaluated right away, so pass an accessor or a lambda where a value should stay live: `h("p", None, count)`.

## SVG and MathML

`<svg>` and `<math>` work like any other element. A function or component can return part of a drawing, such as a `<circle>`, and it lands in the right namespace wherever you place it:

```python live title="gauge.py"
from wybthon import Repeat, component, create_signal, html, render


@component
def Gauge():
    level, set_level = create_signal(2)

    def more():
        set_level(lambda n: (n + 1) % 6)

    def dot(i):
        def color():
            return "#3776ab" if i < level() else "#c8ccd4"

        return html(t'<circle cx={12 + i * 22} cy="12" r="8" fill={color()} />')

    return html(t"""
      <svg width="120" height="24" role="img" aria-label="{level()} of 5">
        {Repeat(5, dot)}
      </svg>
      <p><button onclick={more}>Turn it up</button></p>
    """)


render(Gauge(), "#app")
```

Write SVG names with their own capitals, as in `viewBox` and `linearGradient`.

## Why templates

A t-string's static text is fixed in your source code, so Wybthon can study each literal once, ahead of time. When a module is compiled:

- The static markup becomes a native `<template>` that the browser clones with one command per instance.
- Each interpolation becomes a slot at a known position, and each dynamic expression becomes a getter for that slot.
- Mounting becomes ordinary generated Python that fills the slots, with no virtual DOM tree for the static parts.

A production build therefore never parses markup or generates code in the browser. [Virtual DOM](vdom.md) describes how the result mounts and updates, and [Templates that weren't compiled](compiler.md#templates-that-werent-compiled) covers what happens in a REPL.

## Next steps

- [Components](components.md): props, children, and flow control.
- [Events](events.md): what handlers receive, and when they run.
- [The compiler](compiler.md): what it rewrites, and how to see the result.
