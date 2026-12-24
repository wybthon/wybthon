---
description: "Tutorial step 3: keep a list in a store, show it with For, and add to it with a form."
---

# Lists and forms

A log holds many sessions. This step keeps them in a list, with a form to add one and a button to remove one.

```python live title="main.py"
from dataclasses import dataclass, field

from wybthon import For, component, create_signal, create_store, html, render


@dataclass
class Session:
    id: int
    spot: str
    waves: int


@dataclass
class Log:
    sessions: list[Session] = field(default_factory=list)


@component
def App():
    log, set_log = create_store(Log([Session(1, "Malibu", 12), Session(2, "Trestles", 7)]))
    spot, set_spot = create_signal("")
    waves, set_waves = create_signal("5")

    def edit_spot(event):
        set_spot(event.target.value)

    def edit_waves(event):
        set_waves(event.target.value)

    def add(event):
        event.prevent_default()  # don't let the browser load a new page
        new_id = max((session.id for session in log.sessions), default=0) + 1
        session = Session(new_id, spot(), int(waves()))
        set_log(lambda draft: draft.sessions.append(session))
        set_spot("")

    def row(session, index):
        def remove():
            def edit(draft):
                del draft.sessions[index()]

            set_log(edit)

        return html(t"""
          <li>
            <strong>{session.spot}</strong>, {session.waves} waves
            <button onclick={remove}>Remove</button>
          </li>
        """)

    return html(t"""
      <h1>Surf log</h1>
      <form onsubmit={add}>
        <label>Spot <input value={spot()} oninput={edit_spot} required></label>
        <label>Waves
          <input type="number" min="0" value={waves()} oninput={edit_waves} required>
        </label>
        <button>Add</button>
      </form>
      <ul>{For(log.sessions, row)}</ul>
    """)


render(App(), "#app")
```

## A store holds structured data

A signal holds one value. A **store** holds nested data, such as lists, dictionaries, and dataclasses, and lets the page follow each part of it separately. [`create_store`][wybthon.create_store] also returns two things:

```python
log, set_log = create_store(Log([Session(1, "Malibu", 12)]))
```

You read `log` like the object it holds, without parentheses: `log.sessions[0].spot`. To change it, pass `set_log` a function. The function receives a **draft**, which you change as you would any Python object:

```python
set_log(lambda draft: draft.sessions.append(session))
```

Editing `log` itself raises an error, so every change goes through `set_log`.

!!! tip "When the edit returns something"

    If the function returns a value, the store is replaced with that value. `append` returns `None`, so it's safe in a lambda. `pop` returns the item it removed, so `remove` uses a named function and `del`.

## `For` shows a list

[`For`][wybthon.For] takes the list and a function that returns the markup for one item. When you add a session, `For` creates one row. When you remove one, it removes one row. The others stay as they are, along with any text selected or typed in them.

The function also receives `index`, which you call to get the row's current position. Row 3 becomes row 2 when an earlier row goes away, and `index()` always gives the current number.

## Forms

Each input is tied to a signal in both directions. `value={spot()}` shows the signal, and `oninput` stores what was typed:

```python
def edit_spot(event):
    set_spot(event.target.value)
```

Because the signal decides what the box shows, `set_spot("")` empties it after a session is added.

The submit handler starts with `event.prevent_default()`. Without it, the browser would send the form to a server and load a new page.

## Try it

- Log a session, then remove the first row.
- Add a `board` field to `Session` and to the form.

## Next steps

- Continue to [Derived values](derived.md).
- [Stores](../concepts/stores.md) covers nested edits and reconciling data from a server.
- [Forms](../concepts/forms.md) covers validation and the binding helpers.
