---
description: "Tutorial step 1: write HTML in a t-string, split it into components, and pass them values."
---

# Components

A Wybthon page is made of **components**: functions that return HTML. This step puts two surf sessions on the page.

```python live title="main.py"
from wybthon import component, html, render


@component
def SessionCard(spot: str, waves: int):
    return html(t"""
      <li class="card">
        <strong>{spot}</strong>
        <div class="muted">{waves} waves</div>
      </li>
    """)


@component
def App():
    return html(t"""
      <h1>Surf log</h1>
      <ul style="list-style: none; padding: 0">
        {SessionCard(spot="Malibu", waves=12)}
        {SessionCard(spot="Trestles", waves=7)}
      </ul>
    """)


render(App(), "#app")
```

## HTML in a template

[`html`][wybthon.html] takes a *t-string*, a Python 3.14 string that starts with `t` instead of `f`, and turns it into part of the page. The markup is ordinary HTML, and you put a Python value in it with braces:

```python
from wybthon import html

spot = "Malibu"
html(t"<strong>{spot}</strong>")
```

A value is always inserted as text. If a spot is named `<script>`, the page shows those characters and runs nothing.

## A component is a function

[`@component`][wybthon.component] makes a function usable as a piece of the page. Its parameters are its inputs, called **props**. `SessionCard` takes two, and calling it is an ordinary Python call, so your editor can check the arguments:

```python
SessionCard(spot="Malibu", waves=12)
```

`App` calls it twice inside its own template. Larger pages are built the same way, from components inside components.

By convention, component names start with a capital letter.

## Try it

Choose **Edit in playground** above, then:

- Add a third session.
- Give `SessionCard` a `board: str = "longboard"` prop and show it. The sessions that don't pass a board get the default.

## Next steps

- Continue to [State and events](state.md).
- [Templates](../concepts/templates.md) covers the rest of the markup, including attributes and fragments.
- [Components](../concepts/components.md) covers props and children in full.
