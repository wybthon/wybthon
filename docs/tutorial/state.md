---
description: "Tutorial step 2: hold a value in a signal, change it from a click, and see only that part of the page update."
---

# State and events

The page from the last step never changes. In this one you'll count waves with a button.

```python live title="main.py"
from wybthon import component, create_signal, html, render


@component
def WaveCounter(spot: str):
    waves, set_waves = create_signal(0)

    def add():
        set_waves(lambda n: n + 1)

    def undo():
        set_waves(lambda n: n - 1)

    return html(t"""
      <h2>{spot}</h2>
      <p>{waves()} {"wave" if waves() == 1 else "waves"} so far</p>
      <button onclick={add}>Caught one</button>
      <button onclick={undo} disabled={waves() == 0}>Undo</button>
    """)


render(WaveCounter(spot="Malibu"), "#app")
```

## Signals hold state

[`create_signal`][wybthon.create_signal] makes a value that the page can follow. It returns two functions, one to read the value and one to change it:

```python
waves, set_waves = create_signal(0)
```

Call `waves()` to read it. The template reads it in three places: twice for the text and once for `disabled`. When the value changes, Wybthon updates those places and leaves the rest of the page alone.

!!! warning "Remember the parentheses"

    `waves` is the function that reads the signal, and `waves()` is the number. Write `{waves()}` in a template.

## Events call your functions

`onclick={add}` calls `add` when the button is clicked. Write the function's name without parentheses, since you're handing over the function and not calling it.

`add` passes `set_waves` a function that takes the current count and returns the next one. You can also pass a plain value: `set_waves(0)` starts over.

## The component runs once

Put a `print("running")` at the top of `WaveCounter` in the playground. It prints one time, however often you click. The function sets the component up: it creates the signal, defines the handlers, and returns the template. After that, only the expressions in braces run again, and only when something they read has changed.

That's also why a value computed outside the template stays as it was:

```python
label = f"{waves()} waves"  # worked out once, when the component starts
```

Read signals inside the template, or in a function that the template calls.

## Try it

- Add a "Start over" button.
- Show a message once the count passes 10: `{"What a day!" if waves() > 10 else ""}`.

## Next steps

- Continue to [Lists and forms](lists.md).
- [Mental model](../concepts/mental-model.md) explains how updates reach the page.
- [Events](../concepts/events.md) covers the event object, keyboard events, and more.
