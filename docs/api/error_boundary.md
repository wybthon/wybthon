---
description: "API reference for wybthon.error_boundary: the Errored component, its fallback, on_error, and reset_on."
---

# `wybthon.error_boundary` { #wybthon.error_boundary }

[`Errored`][wybthon.Errored] catches errors raised beneath it and shows a fallback instead, leaving the rest of the page alone. The [Error boundaries guide](../concepts/error-boundaries.md) has running examples and lists which errors are caught. Import it from `wybthon`.

| Name | Description |
| --- | --- |
| [`Errored`][wybthon.Errored] | `Errored(children, *, fallback=None, on_error=None, reset_on=None)`. |

| Argument | Meaning |
| --- | --- |
| `children` | A node, a function returning one, or a list of either. |
| `fallback` | A node, a string, or a function taking `(err, reset)`, `(err)`, or nothing. `err` is an [`Accessor`][wybthon.Accessor] for the exception, and `reset()` renders the children again. The default is the text "Something went wrong." |
| `on_error` | A function called with each exception, for logging. An exception it raises is ignored. |
| `reset_on` | An accessor whose change clears the error, such as the router's [`url`][wybthon.router.url]. |

```python
from wybthon import Errored, component, html
from wybthon.router import url


def failed(err, reset):
    return html(t"""
      <p>Something went wrong: {err()}</p>
      <button onclick={reset}>Try again</button>
    """)


@component
def Page():
    return html(t"""
      <{Errored} fallback={failed} on_error={report} reset_on={url}>
        <{Dashboard} />
      </{Errored}>
    """)
```

The boundary also clears the error when anything the failed code had read changes.

## Reference

::: wybthon.error_boundary

## Next steps

- [Concepts: Error boundaries](../concepts/error-boundaries.md)
- [`wybthon.loading`](loading.md): the waiting side of async data
- [Examples: Error handling](../examples/errors.md)
