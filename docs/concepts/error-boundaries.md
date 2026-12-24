---
description: Catch errors in one part of a Wybthon page with Errored, show a fallback, and recover with a retry or when the input changes.
---

# Error boundaries

[`Errored`][wybthon.Errored] catches errors raised beneath it and shows a fallback in their place. The rest of the page keeps working.

Set the number of friends to 0 to make the division fail, and then change it back:

```python live title="split.py"
from wybthon import Errored, component, create_signal, html, render


@component
def Share(total: int, friends: int):
    return html(t"<p>Each pays {total / friends:.2f} dollars.</p>")


def failed(err, reset):
    return html(t"""
      <p class="error">Can't split the bill: {err()}</p>
      <button onclick={reset}>Try again</button>
    """)


@component
def App():
    friends, set_friends = create_signal(3)

    def change(event):
        set_friends(int(event.target.value or 0))

    return html(t"""
      <label>Friends
        <input type="number" min="0" value={friends()} oninput={change}>
      </label>
      <{Errored} fallback={failed}>
        <{Share} total={120} friends={friends()} />
      </{Errored}>
      <p class="muted">The rest of the page is fine.</p>
    """)


render(App(), "#app")
```

"Try again" fails again, because the number is still 0. Fixing the number clears the error by itself.

## The fallback

`fallback` can be:

- markup or a string, shown as is;
- a function `(err, reset)`, or `(err)`, that returns either;
- left out, which shows "Something went wrong."

`err` is an accessor: call `err()` for the exception. `reset` takes no arguments, so it can go straight on a button. The function runs for each error, so it can show different things for different exceptions:

```python
def failed(err, reset):
    if isinstance(err(), PermissionError):
        return html(t"<p>You don't have access to this page.</p>")
    return html(t"<p>{err()} <button onclick={reset}>Try again</button></p>")
```

Write the fallback for the person using the page. To log the error for yourself, pass `on_error`, which receives the exception:

```python
html(t"""
  <{Errored} fallback={failed} on_error={report_to_monitoring}>
    <{Dashboard} />
  </{Errored}>
""")
```

## Recovering

A boundary leaves its fallback and renders its content again in three cases:

- **An input changes.** The boundary remembers what the failed code had read, and starts over when any of it changes. A load that failed for user 3 recovers when someone picks user 4.
- **You call `reset()`.** Use it when the cause is outside the graph, such as a network that has come back.
- **`reset_on` changes.** Pass an accessor. A page-level boundary usually watches the current address, so navigating away clears the error:

```python
from wybthon import Errored, html
from wybthon.router import Outlet, url

page = html(t"<{Errored} fallback={failed} reset_on={url}><{Outlet} /></{Errored}>")
```

If the content fails again, the fallback comes back.

## Failed loads

An [async memo](async-loading.md#async-memos) keeps its error and raises it wherever it's read, so a failed load reaches the boundary like any other error. Put `Errored` outside and `Loading` inside. This server fails on the first request:

```python live title="retry.py"
import asyncio

from wybthon import Errored, Loading, component, create_memo, html, render

requests = []


async def fetch_forecast():
    requests.append("forecast")
    await asyncio.sleep(1)
    if len(requests) == 1:
        raise ConnectionError("The buoy didn't answer")
    return "Two meters, light offshore wind"


@component
def Forecast():
    forecast = create_memo(fetch_forecast)
    return html(t"<p>{forecast()}</p>")


def failed(err, reset):
    return html(t"<p>{err()}. <button onclick={reset}>Try again</button></p>")


@component
def App():
    return html(t"""
      <{Errored} fallback={failed}>
        <{Loading} fallback={html(t"<p>Loading...</p>")}>
          <{Forecast} />
        </{Loading}>
      </{Errored}>
    """)


render(App(), "#app")
```

`reset` renders the content afresh. Because the memo lives in `Forecast`, inside the boundary, that creates a new memo and sends a new request. A memo created outside the boundary would keep its old error, so `reset` alone wouldn't help; call [`refresh`][wybthon.refresh] on it too.

A [lazy component](../api/lazy.md) also keeps a failed import. Call its `.retry()`, and the boundary recovers when the import succeeds.

## Which errors are caught

| Error raised in | Reaches the boundary? |
| --- | --- |
| A component body | Yes |
| A template expression, including an attribute | Yes |
| Either function of an effect | Yes, unless the effect has its own [`error` handler](#handle-an-effects-errors-yourself) |
| An async memo | Yes, where the memo is read |
| An `async def` [`action`][wybthon.action] | Yes, and it's raised to whoever awaits the call |
| An event handler | [No](#event-handlers) |
| An `on_settled` function or a cleanup | No, it's logged |

The nearest boundary handles the error, so an inner boundary protects one panel while an outer one covers the page:

```python
html(t"""
  <{Errored} fallback="This page failed.">
    <{Sidebar} />
    <{Errored} fallback="This chart failed."><{Chart} /></{Errored}>
  </{Errored}>
""")
```

Content that you write as markup or a component call, as in these examples, runs inside the boundary, its arguments included. The exception is a node you build before the boundary, in a variable or, outside a template, by calling a plain function: that code runs first, and its errors go past the boundary. Pass a function there: `Errored(lambda: build_report(raw), fallback=failed)`.

### Event handlers aren't caught { #event-handlers }

An exception in an `onclick` or other handler is logged to the console, with a traceback in dev mode. The page stays as it was, and no boundary is involved. Handle expected failures in the handler and show a message, or do the work in an `async def` action, whose errors do reach the boundary.

### Handle an effect's errors yourself

A background effect usually shouldn't replace part of the page when it fails. Pass `error` to [`create_effect`][wybthon.create_effect], and exceptions go to that function instead of the boundary:

```python
from wybthon import create_effect

create_effect(
    draft,
    lambda text: save_locally(text),
    error=lambda exc: set_status(f"Not saved: {exc}"),
)
```

## Next steps

- Load data with [Async and loading](async-loading.md).
- Walk through the [error handling example](../examples/errors.md).
- Browse the [`wybthon.error_boundary`](../api/error_boundary.md) API reference.
