---
description: Catch rendering errors in Wybthon with Errored, show a fallback, report the exception, and recover.
---

# Error handling

This speedometer breaks above 100. Press **Faster** twice, then **Slower**.

```python live title="errors.py"
from wybthon import Errored, component, create_signal, html, render


@component
def Speedometer(speed: int):
    def label():
        if speed > 100:
            raise ValueError(f"{speed} is off the dial")
        return f"{speed} km/h"

    return html(t"<p>Speed: <strong>{label()}</strong></p>")


@component
def App():
    speed, set_speed = create_signal(80)

    def faster():
        set_speed(lambda n: n + 15)

    def slower():
        set_speed(lambda n: n - 15)

    def broken(error, reset):
        return html(t"""
          <p class="error">{error()}</p>
          <button onclick={reset}>Try again</button>
        """)

    def report(error):
        print(f"Reported {type(error).__name__}: {error}")

    return html(t"""
      <button onclick={slower}>Slower</button>
      <button onclick={faster}>Faster</button>
      {Errored(Speedometer(speed=speed()), fallback=broken, on_error=report)}
    """)


render(App(), "#app")
```

## How it works

- [`Errored`][wybthon.Errored] is a boundary. When something inside it raises, its content is replaced by the `fallback`, and the rest of the page keeps working.
- The fallback receives `error`, which you call to get the exception, and `reset`, which tries the content again. Pressing **Try again** at 110 fails again, since the speed is still too high.
- Pressing **Slower** recovers by itself. The boundary knows that the failed code read `speed`, so it tries again when `speed` changes.
- `on_error` receives each exception, for logging or reporting. Here it prints, so open the example in the playground to see the message in the console. Don't change signals or stores in it.

## Recover when the page changes

`reset_on` clears the error when a value changes. With the router's [`url`][wybthon.router.url], one broken page doesn't stay broken after the reader leaves it:

```python
from wybthon import Errored
from wybthon.router import url

Errored(children, fallback=broken, reset_on=url)
```

## Handlers, effects, and async memos

- **Event handlers.** An exception in an `onclick` handler is logged to the console, and the page stays as it is. Use `try` and `except` in the handler to tell the reader about it.
- **Effects.** An exception reaches the boundary, unless you pass `error=` to [`create_effect`][wybthon.create_effect] to handle it on the spot.
- **Async memos.** A failed request reaches the boundary. To retry the request, refresh the memo before you call `reset`, as in [Async fetch](fetch.md).

## Next steps

- Read [Error boundaries](../concepts/error-boundaries.md) for where to put them and what they catch.
- See [Async and loading](../concepts/async-loading.md) for combining them with `Loading`.
