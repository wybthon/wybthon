---
description: "Tutorial step 5: load data with an async memo, show a loading message, and recover from an error."
---

# Async data

Surfers check the forecast. This one takes most of a second to arrive, and the buoy at Mavericks is broken, so choose each spot in turn.

```python live title="main.py"
import asyncio
import random

from wybthon import (
    Errored,
    Loading,
    component,
    create_memo,
    create_signal,
    html,
    is_pending,
    render,
)


async def fetch_forecast(spot: str) -> dict:
    await asyncio.sleep(0.8)  # stands in for a real request
    if spot == "Mavericks":
        raise ConnectionError("the buoy at Mavericks isn't answering")
    height = round(random.uniform(0.5, 3), 1)
    return {"height": height, "wind": random.choice(["offshore", "onshore"])}


@component
def Reading(spot: str):
    forecast = create_memo(lambda: fetch_forecast(spot))
    return html(t"""
      <p class={"muted" if is_pending(forecast) else ""}>
        {forecast()["height"]} m, wind {forecast()["wind"]}
      </p>
    """)


@component
def Forecast(spot: str):
    def failed(error, reset):
        return html(t"""
          <p class="error">No forecast: {error()}.</p>
          <button onclick={reset}>Try again</button>
        """)

    return html(t"""
      <{Errored} fallback={failed}>
        <{Loading} fallback={html(t"<p class='muted'>Checking the buoys...</p>")}>
          <{Reading} spot={spot} />
        </{Loading}>
      </{Errored}>
    """)


@component
def App():
    spot, set_spot = create_signal("Malibu")

    def choose(event):
        set_spot(event.target.value)

    return html(t"""
      <label>Spot
        <select onchange={choose}>
          <option>Malibu</option>
          <option>Trestles</option>
          <option>Mavericks</option>
        </select>
      </label>
      {Forecast(spot=spot())}
    """)


render(App(), "#app")
```

## A memo can be async

`fetch_forecast` is an `async` function. Give [`create_memo`][wybthon.create_memo] a function that returns its coroutine, and the memo waits for the result:

```python
forecast = create_memo(lambda: fetch_forecast(spot))
```

`forecast()` gives you the dictionary itself, so the template needs no `await`. The memo reads `spot`, so choosing another spot fetches again. If you switch twice in quick succession, the answer to the first request is dropped.

!!! note "A real request"

    `asyncio.sleep` stands in for the network here. In a browser, call the browser's own `fetch`:

    ```python
    async def fetch_forecast(spot: str) -> dict:
        from js import fetch

        response = await fetch(f"/api/forecast/{spot}")
        return (await response.json()).to_py()
    ```

## `Loading` covers the wait

Until the first forecast arrives, there's nothing to show. [`Loading`][wybthon.Loading] displays its `fallback` in the meantime.

After that, the old forecast stays on the page while a new one loads, so the page doesn't flicker. [`is_pending`][wybthon.is_pending] tells you when that's happening, and the example uses it to gray the text.

## `Errored` catches a failure

[`Errored`][wybthon.Errored] shows its `fallback` when something inside it raises an exception. The fallback is a function that receives the error, which you read with `error()`, and a `reset` function that creates the content again.

That's why the memo is in `Reading`, a component inside the boundary. "Try again" makes a new `Reading` with a new memo, so the forecast is fetched again. Choosing another spot clears the error without any help from you.

Components can be written as tags. `<{Reading} spot={spot} />` in a template is the same as calling `Reading(spot=spot)`, and a tag such as `<{Loading} fallback=...>` reads better around a block of markup.

## Try it

- Make the wait three seconds, then switch spots and watch the text gray out.
- Show a second `Forecast` with `spot="Trestles"`. Each one loads and fails by itself.

## Next steps

- Continue to [Pages](pages.md).
- [Async and loading](../concepts/async-loading.md) covers actions, optimistic updates, and streaming results.
- [Error boundaries](../concepts/error-boundaries.md) covers what they catch and where to put them.
